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
                if text and isinstance(exc, httpx.TransportError):
                    # timeout di tengah stream: pakai teks yang sudah diterima, jangan jatuhkan sesi
                    yield {"type": "notice", "text": f"stream terputus ({type(exc).__name__}), pakai teks yang ada"}
                    break
                if not retryable or attempt >= self.retries:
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
