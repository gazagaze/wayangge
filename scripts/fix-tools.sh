#!/usr/bin/env bash
set -Eeuo pipefail
cd "$HOME/wayangge"
PY=".venv/bin/python"

cat > darkcode/llm/openai_compat.py <<'OA'
"""Provider OpenAI-compatible dengan retry 429/5xx dan backoff."""
from __future__ import annotations
import asyncio
import json
import os
import re
import uuid

import httpx

from darkcode.llm.base import Provider, ToolCall

RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}
EMPTY = {"type": "object", "properties": {}}


class HttpError(Exception):
    def __init__(self, status: int, body: str, headers) -> None:
        self.status = status
        self.body = body
        self.headers = headers or {}
        super().__init__(f"HTTP {status}: {body[:300]}")


def _delay(exc: Exception, attempt: int) -> float:
    headers = getattr(exc, "headers", None) or {}
    for key in ("retry-after", "x-ratelimit-reset-requests"):
        raw = headers.get(key)
        if raw:
            try:
                return min(float(str(raw).rstrip("s")), 60.0)
            except ValueError:
                pass
    match = re.search(r"try again in ([\d.]+)s", str(getattr(exc, "body", exc)))
    if match:
        return min(float(match.group(1)) + 0.7, 60.0)
    return min(2.0 ** attempt, 30.0)


def _schema(tool: dict) -> dict:
    params = tool.get("input_schema") or tool.get("parameters") or EMPTY
    if not isinstance(params, dict) or "properties" not in params:
        params = EMPTY
    return params


def _payload_tools(tools: list[dict]) -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": _schema(t),
            },
        }
        for t in tools
    ]


class OpenAICompatProvider(Provider):
    name = "openai"

    def __init__(self, cfg, verify: bool = True) -> None:
        self.cfg = cfg
        self.retries = int(os.environ.get("DARKCODE_RETRIES", "4"))
        self.client = httpx.AsyncClient(
            base_url=cfg.base_url.rstrip("/"),
            timeout=httpx.Timeout(cfg.timeout, connect=20.0),
            verify=verify,
            headers={"Authorization": f"Bearer {cfg.api_key}"} if cfg.api_key else {},
        )

    async def stream(self, system, messages, tools=None, **kw):
        payload: dict = {
            "model": self.cfg.name,
            "messages": [{"role": "system", "content": system}]
            + [m.to_openai() for m in messages],
            "temperature": self.cfg.temperature,
            "max_tokens": self.cfg.max_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if tools:
            payload["tools"] = _payload_tools(tools)
            payload["tool_choice"] = "auto"

        text: list[str] = []
        slots: dict[int, dict] = {}
        attempt = 0

        while True:
            try:
                async with self.client.stream("POST", "/chat/completions", json=payload) as r:
                    if r.status_code >= 400:
                        body = (await r.aread()).decode("utf-8", "replace")
                        raise HttpError(r.status_code, body, r.headers)
                    async for line in r.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                        except json.JSONDecodeError:
                            continue
                        for ch in chunk.get("choices") or []:
                            d = ch.get("delta") or {}
                            if d.get("content"):
                                text.append(d["content"])
                                yield {"type": "delta", "text": d["content"]}
                            for tc in d.get("tool_calls") or []:
                                s = slots.setdefault(
                                    tc.get("index", 0), {"id": "", "name": "", "args": ""})
                                if tc.get("id"):
                                    s["id"] = tc["id"]
                                fn = tc.get("function") or {}
                                if fn.get("name"):
                                    s["name"] = fn["name"]
                                if fn.get("arguments"):
                                    s["args"] += fn["arguments"]
                break
            except (HttpError, httpx.TransportError) as exc:
                retryable = isinstance(exc, httpx.TransportError) or exc.status in RETRY_STATUS
                if text or not retryable or attempt >= self.retries:
                    raise
                attempt += 1
                wait = _delay(exc, attempt)
                reason = getattr(exc, "status", "jaringan")
                yield {"type": "notice",
                       "text": f"{reason} — tunggu {wait:.1f}s lalu coba lagi ({attempt}/{self.retries})"}
                await asyncio.sleep(wait)

        calls = []
        for s in slots.values():
            if not s["name"]:
                continue
            raw = (s["args"] or "").strip()
            try:
                args = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                args = {}
            if not isinstance(args, dict):
                args = {}
            calls.append(ToolCall(s["id"] or f"call_{uuid.uuid4().hex[:10]}", s["name"], args))
        yield {"type": "final", "text": "".join(text), "tool_calls": calls}

    async def close(self) -> None:
        try:
            await self.client.aclose()
        except BaseException:
            pass
OA

cat > darkcode/agent/loop.py <<'LOOP'
from __future__ import annotations
import asyncio
import json
from collections.abc import Awaitable, Callable

from darkcode.llm.base import Message, Provider, ToolCall
from darkcode.tools.base import CTX, registry

Emitter = Callable[[str, str], Awaitable[None]]
REPEAT_LIMIT = 3
ERROR_RETRIES = 8


def max_turns(cfg) -> int:
    for src in (getattr(cfg, "agent", None), cfg):
        if src is None:
            continue
        v = getattr(src, "max_steps", None) or getattr(src, "max_turns", None)
        if isinstance(v, int) and v > 0:
            return v
    return 25


def _invoke(call: ToolCall, emit: Emitter) -> Awaitable[str]:
    async def go() -> str:
        try:
            out = await registry.call(call.name, call.args)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            out = f"ERROR: {type(e).__name__}: {e}"
        await emit("tool", f"{call.name} -> {out[:200]}")
        return out
    return go()


async def run_turn(provider: Provider, cfg, history: list[Message], system: str,
                   emit: Emitter, ctx: object | None = None) -> str:
    token = CTX.set(ctx) if ctx is not None else None
    last = ""
    sig: tuple | None = None
    reps = 0
    try:
        for _ in range(max_turns(cfg)):
            parts: list[str] = []
            calls: list[ToolCall] = []
            async for ev in provider.stream(system, list(history), registry.specs()):
                k = ev.get("type")
                if k == "delta":
                    parts.append(ev["text"])
                    await emit("delta", ev["text"])
                elif k == "notice":
                    await emit("tool", ev["text"])
                elif k == "final":
                    calls = ev.get("tool_calls") or []
                    if ev.get("text") and not parts:
                        parts.append(ev["text"])
                        await emit("delta", ev["text"])

            text = "".join(parts)
            history.append(Message("assistant", text, tool_calls=calls))
            if not calls:
                return text

            last = text
            cur = tuple((c.name, json.dumps(c.args, sort_keys=True, default=str)) for c in calls)
            reps = reps + 1 if cur == sig else 0
            sig = cur

            failed = False
            for c in calls:
                res = await _invoke(c, emit)
                if res.startswith("ERROR"):
                    failed = True
                history.append(Message("tool", res, tool_call_id=c.id, name=c.name))

            budget = ERROR_RETRIES if failed else REPEAT_LIMIT - 1
            if reps >= budget:
                await emit("tool", f"panggilan sama berulang {reps + 1}x, berhenti")
                return text or last

        await emit("tool", f"max turns ({max_turns(cfg)}) tercapai")
        return last
    finally:
        if token is not None:
            CTX.reset(token)
LOOP

python3 - <<'BASE'
import pathlib
p = pathlib.Path("darkcode/tools/base.py"); s = p.read_text()
old = '''    except TypeError as e:
        return f"ERROR: argumen salah untuk {spec.name}: {e}"'''
new = '''    except TypeError as e:
        need = ", ".join((spec.schema.get("required") or [])) or "-"
        got = ", ".join(sorted(args)) or "(kosong)"
        return (f"ERROR: argumen salah untuk {spec.name}: {e}\\n"
                f"  wajib: {need}\\n  diterima: {got}")'''
assert old in s, "pola pesan TypeError tidak ketemu"
p.write_text(s.replace(old, new))
print("base.py OK")
BASE

"$PY" - <<'SMOKE'
import asyncio, json, os
os.environ["DARKCODE_PROVIDER"] = "fake"
from darkcode.llm import fake
from darkcode.llm.openai_compat import _payload_tools
from darkcode.tools.base import REGISTRY

specs = [{"name": s.name, "description": s.description, "input_schema": s.schema}
         for s in REGISTRY.values()]
out = _payload_tools(specs)
by_name = {o["function"]["name"]: o["function"] for o in out}
assert "parameters" in by_name["run_command"], "parameters tidak dikirim"
assert by_name["run_command"]["parameters"]["required"] == ["command"]
assert "input_schema" not in by_name["run_command"]
print(f"OK — {len(out)} skema dikonversi ke format OpenAI")

fake.SCRIPT = [{"text": "", "calls": [{"id": "c1", "name": "external_status", "args": {}}]},
               {"text": "selesai"}]
from darkcode.cli import _config, UI
from darkcode.agent.agent import Agent

async def main():
    cfg = _config(); cfg.permissions = "auto"
    a = Agent(cfg, UI(quiet=True))
    r = await a.run("cek binary")
    await a.close()
    assert r == "selesai", r
    print("OK — tool call berargumen jalan")

asyncio.run(main())
SMOKE

echo "SELESAI. Coba lagi: wayangge"
