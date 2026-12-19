#!/usr/bin/env bash
set -Eeuo pipefail
cd "$HOME/wayangge"
PY=".venv/bin/python"

cat > darkcode/agent/context.py <<'CTX'
from __future__ import annotations
import asyncio
import inspect
from dataclasses import dataclass, field
from pathlib import Path

from darkcode.config import Config
from darkcode.ui.render import UI

READONLY_OK = {"network"}


async def _ask(ui: UI, label: str) -> tuple[bool, bool]:
    confirm = getattr(ui, "confirm", None)
    if confirm is not None:
        result = confirm(label)
        if inspect.isawaitable(result):
            result = await result
        if isinstance(result, tuple):
            return bool(result[0]), bool(result[1])
        return bool(result), False
    from rich.prompt import Confirm
    ok = await asyncio.to_thread(lambda: Confirm.ask(f"izinkan {label}?", default=True))
    always = ok and await asyncio.to_thread(
        lambda: Confirm.ask("  selalu izinkan kategori ini?", default=False))
    return ok, always


@dataclass
class ToolContext:
    cfg: Config
    ui: UI
    root: Path
    perm: str = "ask"
    todos: list[str] = field(default_factory=list)
    allow: set[str] = field(default_factory=set)

    def resolve(self, path: str) -> Path:
        p = Path(path).expanduser()
        p = (self.root / p).resolve() if not p.is_absolute() else p.resolve()
        try:
            p.relative_to(self.root.resolve())
        except ValueError:
            pass
        return p

    async def guard(self, danger: str, label: str) -> bool:
        if danger == "safe" or self.perm == "auto":
            return True
        if self.perm == "readonly":
            if danger in READONLY_OK:
                return True
            self.ui.warn(f"{label}: diblokir (readonly)")
            return False
        if label in self.allow:
            return True
        ok, always = await _ask(self.ui, label)
        if ok and always:
            self.allow.add(label)
        return ok

    def memory(self) -> str:
        path = self.root / ".darkcode" / "MEMORY.md"
        if path.is_file():
            return "Catatan proyek:\n" + path.read_text()[:4000]
        return ""
CTX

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
            payload["tools"] = [{"type": "function", "function": t} for t in tools]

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
            try:
                args = json.loads(s["args"] or "{}")
            except json.JSONDecodeError:
                args = {}
            calls.append(ToolCall(s["id"] or f"call_{uuid.uuid4().hex[:10]}", s["name"], args))
        yield {"type": "final", "text": "".join(text), "tool_calls": calls}

    async def close(self) -> None:
        try:
            await self.client.aclose()
        except BaseException:
            pass
OA

cat > darkcode/tools/base.py <<'TB'
from __future__ import annotations
import inspect
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from darkcode.util.text import truncate

CTX: ContextVar[Any] = ContextVar("darkcode_ctx", default=None)

LITE = {
    "read_file", "write_file", "edit_file", "list_dir", "grep", "run_command",
    "python", "web_search", "fetch_url", "todo_write", "external_status",
    "port_scan", "header_audit", "dns_lookup", "sqlmap_scan", "http_fingerprint",
}

FILTER: set[str] | None = None


def set_filter(names: set[str] | None) -> None:
    global FILTER
    FILTER = names


@dataclass
class ToolSpec:
    name: str
    description: str
    schema: dict
    func: Callable[..., Awaitable[Any]]
    danger: str = "safe"
    category: str = "misc"


REGISTRY: dict[str, ToolSpec] = {}


def get_ctx() -> Any:
    return CTX.get()


class Registry:
    def __init__(self) -> None:
        self._tools = REGISTRY

    def register(self, name, description, schema=None, danger="safe", category="misc"):
        def deco(func):
            self._tools[name] = ToolSpec(
                name, description,
                schema or {"type": "object", "properties": {}},
                func, danger, category)
            return func
        return deco

    def get(self, name):
        return self._tools.get(name)

    def __contains__(self, n):
        return n in self._tools

    def __len__(self):
        return len(self._tools)

    def names(self):
        return sorted(self._tools)

    def categories(self):
        c: dict[str, list[str]] = {}
        for s in self._tools.values():
            c.setdefault(s.category, []).append(s.name)
        return c

    def specs(self) -> list[dict]:
        return [
            {"name": t.name, "description": t.description, "input_schema": t.schema}
            for t in self._tools.values()
            if FILTER is None or t.name in FILTER
        ]

    async def call(self, name, args, max_chars=8000):
        s = self._tools.get(name)
        if s is None:
            return f"error: unknown tool {name!r}"
        return await _invoke(s, args, max_chars)


registry = Registry()


def tool(name, description, schema=None, danger="safe", category="misc", **_x):
    return registry.register(name, description, schema, danger=danger, category=category)


async def _invoke(spec: ToolSpec, args: dict, max_chars: int) -> str:
    ctx = CTX.get()
    if ctx is not None and not await ctx.guard(spec.danger, spec.category):
        return f"ERROR: {spec.name} diblokir (perm={ctx.perm})"
    try:
        r = spec.func(**args)
        if inspect.isawaitable(r):
            r = await r
    except TypeError as e:
        return f"ERROR: argumen salah untuk {spec.name}: {e}"
    except Exception as e:
        return f"ERROR: {type(e).__name__}: {e}"
    return truncate(r, max_chars)


async def execute(name, args, max_chars=8000):
    s = REGISTRY.get(name)
    if s is None:
        return f"ERROR: unknown tool {name!r}"
    return await _invoke(s, args, max_chars)
TB

cat > darkcode/agent/agent.py <<'AG'
from __future__ import annotations
import asyncio
import contextlib
from pathlib import Path
from typing import Any

from darkcode.agent.context import ToolContext
from darkcode.agent.loop import run_turn
from darkcode.agent.prompt import SYSTEM
from darkcode.llm.base import Message
from darkcode.llm.registry import build


def _make_ctx(cfg: Any, ui: Any) -> ToolContext:
    root = Path(str(getattr(cfg, "root", ".") or ".")).expanduser()
    perm = str(getattr(cfg, "permissions", None) or "readonly")
    return ToolContext(cfg=cfg, ui=ui, root=root, perm=perm)


class Agent:
    def __init__(self, cfg: Any, ui: Any) -> None:
        self.cfg = cfg
        self.ui = ui
        self.ctx = _make_ctx(cfg, ui)
        base = getattr(cfg, "system", None) or SYSTEM
        memory = self.ctx.memory()
        self.system = f"{base}\n\n{memory}" if memory else base
        self.history: list[Message] = []
        self.provider = build(cfg)

    async def run(self, task: str) -> str:
        self.history.append(Message("user", task))
        return await run_turn(
            self.provider, self.cfg, self.history, self.system, self.ui.emit, self.ctx)

    async def close(self) -> None:
        close = getattr(self.provider, "close", None)
        if close is None:
            return
        with contextlib.suppress(Exception, asyncio.CancelledError):
            await close()
AG

python3 - <<'LOOPFIX'
import pathlib
p = pathlib.Path("darkcode/agent/loop.py"); s = p.read_text()
old = '''                elif k == "final":'''
new = '''                elif k == "notice":
                    await emit("tool", ev["text"])
                elif k == "final":'''
if old in s and "notice" not in s:
    p.write_text(s.replace(old, new, 1))
assert '"notice"' in p.read_text(), "loop gagal ditambal"
print("loop.py OK")
LOOPFIX

cat > darkcode/cli.py <<'CLI'
from __future__ import annotations
import argparse
import asyncio
import os
import sys
from pathlib import Path


def _dotenv() -> None:
    for p in (Path.cwd() / ".env", Path.home() / ".darkcode" / ".env"):
        if not p.is_file():
            continue
        for line in p.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def _config(provider=None, perm=None, model=None):
    from darkcode.config import Config
    cfg = Config.load()
    if provider:
        cfg.model.provider = provider
    if model:
        cfg.model.name = model
    if perm:
        cfg.permissions = perm
    cfg.model.api_key = (cfg.model.api_key
                         or os.environ.get("DARKCODE_API_KEY")
                         or os.environ.get("OPENAI_API_KEY")
                         or os.environ.get("ANTHROPIC_API_KEY", ""))
    cfg.model.base_url = cfg.model.base_url or os.environ.get("DARKCODE_BASE_URL", "")
    cfg.resolve_model()
    return cfg


class UI:
    def __init__(self, quiet=False):
        self.quiet = quiet

    async def emit(self, kind, text):
        if kind == "delta":
            print(text, end="", flush=True)
        elif not self.quiet:
            print(f"\n· {text}", flush=True)

    def warn(self, t):
        print(f"! {t}", flush=True)

    def info(self, t):
        print(t, flush=True)

    def error(self, t):
        print(f"[error] {t}", file=sys.stderr, flush=True)

    async def confirm(self, label):
        def ask():
            try:
                return input(f"izinkan {label}? [Y/n/a=selalu] ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                return "n"
        ans = await asyncio.to_thread(ask)
        if ans in ("", "y", "ya", "yes"):
            return (True, False)
        if ans in ("a", "always", "selalu"):
            return (True, True)
        return (False, False)


async def _one(task, cfg):
    from darkcode.agent.agent import Agent
    a = Agent(cfg, UI())
    try:
        print(await a.run(task))
    finally:
        await a.close()


async def _chat(cfg):
    from darkcode.agent.agent import Agent
    from darkcode.tools import base as tbase

    a = Agent(cfg, UI())
    print(f"wayangge · provider={cfg.model.provider} model={cfg.model.name} perm={cfg.permissions}")
    print("perintah: /reset /perm <ask|auto|readonly> /model <nama> /tools <all|lite> /exit\n")
    try:
        while True:
            try:
                line = input("kamu > ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not line:
                continue
            if line in ("/exit", "/quit"):
                break
            if line == "/reset":
                a.history.clear()
                print("(konteks dibersihkan)")
                continue
            if line.startswith("/perm "):
                a.ctx.perm = cfg.permissions = line.split(None, 1)[1].strip()
                print(f"perm={a.ctx.perm}")
                continue
            if line.startswith("/model "):
                cfg.model.name = line.split(None, 1)[1].strip()
                print(f"model={cfg.model.name}")
                continue
            if line == "/tools lite":
                tbase.set_filter(tbase.LITE)
                print(f"(tool dibatasi ke {len(tbase.specs())} — payload lebih kecil)")
                continue
            if line == "/tools all":
                tbase.set_filter(None)
                print(f"(semua tool aktif: {len(tbase.specs())})")
                continue
            print("wayangge > ", end="", flush=True)
            try:
                await a.run(line)
            except KeyboardInterrupt:
                print("\n(dihentikan)")
            except Exception as e:
                print(f"\n[error] {type(e).__name__}: {e}")
            print("\n")
    finally:
        await a.close()


def main(argv=None) -> int:
    _dotenv()
    p = argparse.ArgumentParser(prog="wayangge")
    p.add_argument("task", nargs="*")
    p.add_argument("--provider")
    p.add_argument("--model")
    p.add_argument("--perm", default=None)
    p.add_argument("--print", action="store_true")
    a = p.parse_args(argv)
    cfg = _config(a.provider, a.perm, a.model)
    try:
        if a.task:
            return asyncio.run(_one(" ".join(a.task), cfg)) or 0
        return asyncio.run(_chat(cfg)) or 0
    except KeyboardInterrupt:
        print("\nbye")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
CLI

"$PY" - <<'SMOKE'
import asyncio, os
os.environ["DARKCODE_PROVIDER"] = "fake"
from darkcode.llm import fake
fake.SCRIPT = [{"text": "halo"}]
from darkcode.cli import _config, UI
from darkcode.agent.agent import Agent
from darkcode.tools import base as tbase

async def main():
    a = Agent(_config(), UI(quiet=True))
    out = await a.run("tes")
    await a.close()
    assert out == "halo", out
    assert len(tbase.specs()) == len(tbase.REGISTRY)
    tbase.set_filter(tbase.LITE)
    assert len(tbase.specs()) < 20
    tbase.set_filter(None)
    print(f"OK — {len(tbase.REGISTRY)} tool, filter lite jalan")

asyncio.run(main())
SMOKE

echo
echo "SELESAI. Jalankan: wayangge"
