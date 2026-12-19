from __future__ import annotations

import json
import uuid

import httpx

from darkcode.llm.base import Provider, ToolCall


class AnthropicProvider(Provider):
    name = "anthropic"
    def __init__(self, cfg, verify: bool = True) -> None:
        self.cfg = cfg
        self.client = httpx.AsyncClient(
            base_url=(cfg.base_url or "https://api.anthropic.com").rstrip("/"),
            timeout=httpx.Timeout(cfg.timeout, connect=20.0), verify=verify,
            headers={"x-api-key": cfg.api_key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"})

    async def stream(self, system, messages, tools=None, **kw):
        payload = {"model": self.cfg.name, "max_tokens": self.cfg.max_tokens,
                   "temperature": self.cfg.temperature, "system": system,
                   "messages": [m.to_anthropic() for m in messages], "stream": True}
        if tools:
            payload["tools"] = [{"name": t["name"], "description": t.get("description", ""),
                                 "input_schema": t.get("input_schema", {"type": "object"})}
                                for t in tools]
        slots: dict[int, dict] = {}; text: list[str] = []
        async with self.client.stream("POST", "/v1/messages", json=payload) as r:
            if r.status_code >= 400:
                raise RuntimeError(f"HTTP {r.status_code}: {(await r.aread()).decode()[:1500]}")
            async for line in r.aiter_lines():
                if not line.startswith("data:"): continue
                raw = line[5:].strip()
                try: ev = json.loads(raw)
                except json.JSONDecodeError: continue
                t = ev.get("type")
                if t == "content_block_start" and (ev.get("content_block") or {}).get("type") == "tool_use":
                    b = ev["content_block"]
                    slots[ev["index"]] = {"id": b.get("id", ""), "name": b.get("name", ""), "args": ""}
                elif t == "content_block_delta":
                    d = ev.get("delta") or {}
                    if d.get("type") == "text_delta" and d.get("text"):
                        text.append(d["text"]); yield {"type": "delta", "text": d["text"]}
                    elif d.get("type") == "input_json_delta" and ev["index"] in slots:
                        slots[ev["index"]]["args"] += d.get("partial_json", "")
        calls = []
        for s in slots.values():
            if not s["name"]: continue
            try: args = json.loads(s["args"] or "{}")
            except json.JSONDecodeError: args = {}
            calls.append(ToolCall(s["id"] or f"call_{uuid.uuid4().hex[:10]}", s["name"], args))
        yield {"type": "final", "text": "".join(text), "tool_calls": calls}

    async def close(self): await self.client.aclose()
