from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx

from darkcode.llm.base import Message, Provider, ToolCall, Usage

API_VERSION = "2023-06-01"


class AnthropicProvider(Provider):
    name = "anthropic"

    def __init__(self, cfg) -> None:
        self.cfg = cfg
        self.client = httpx.AsyncClient(
            base_url=cfg.base_url or "https://api.anthropic.com",
            timeout=httpx.Timeout(600.0, connect=20.0),
            verify=cfg.verify_tls,
            headers={
                "x-api-key": cfg.api_key,
                "anthropic-version": API_VERSION,
                "content-type": "application/json",
            },
        )

    async def stream(
        self,
        system: str,
        messages: list[Message],
        tools: list[dict] | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[dict]:
        payload: dict[str, Any] = {
            "model": kwargs.get("model") or self.cfg.model,
            "max_tokens": kwargs.get("max_tokens") or self.cfg.max_tokens,
            "temperature": kwargs.get("temperature", 0.2),
            "system": system,
            "messages": [m.as_dict() if isinstance(m, Message) else m for m in messages],
            "stream": True,
        }
        if tools:
            payload["tools"] = tools

        slots: dict[int, dict] = {}
        text: list[str] = []
        usage = Usage()

        async with self.client.stream("POST", "/v1/messages", json=payload) as resp:
            if resp.status_code >= 400:
                body = await resp.aread()
                detail = body.decode("utf-8", "replace")
                yield {"type": "final", "text": f"[http {resp.status_code}] {detail}", "tool_calls": [], "usage": usage}
                return

            async for line in resp.aiter_lines():
                if not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                if not raw or raw == "[DONE]":
                    continue
                try:
                    event = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                kind = event.get("type")
                if kind == "message_start":
                    u = (event.get("message") or {}).get("usage") or {}
                    usage.input_tokens = u.get("input_tokens", 0)
                elif kind == "content_block_start":
                    block = event.get("content_block") or {}
                    if block.get("type") == "tool_use":
                        slots[event["index"]] = {
                            "id": block.get("id", ""),
                            "name": block.get("name", ""),
                            "args": "",
                        }
                elif kind == "content_block_delta":
                    delta = event.get("delta") or {}
                    if delta.get("type") == "text_delta":
                        chunk = delta.get("text", "")
                        if chunk:
                            text.append(chunk)
                            yield {"type": "delta", "text": chunk}
                    elif delta.get("type") == "input_json_delta":
                        slot = slots.get(event["index"])
                        if slot is not None:
                            slot["args"] += delta.get("partial_json", "")
                elif kind == "message_delta":
                    u = event.get("usage") or {}
                    if "output_tokens" in u:
                        usage.output_tokens = u["output_tokens"]
                elif kind == "error":
                    err = event.get("error") or {}
                    yield {"type": "delta", "text": f"\n[stream error] {err.get('message', err)}"}

        calls: list[ToolCall] = []
        for slot in slots.values():
            if not slot["name"]:
                continue
            try:
                args = json.loads(slot["args"] or "{}")
            except json.JSONDecodeError:
                args = {}
            calls.append(ToolCall(slot["id"] or f"call_{uuid.uuid4().hex[:10]}", slot["name"], args))

        yield {"type": "final", "text": "".join(text), "tool_calls": calls, "usage": usage}

    async def close(self) -> None:
        await self.client.aclose()
