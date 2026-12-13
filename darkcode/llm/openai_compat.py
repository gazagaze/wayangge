"""Provider OpenAI-compatible. Mencakup OpenAI, Groq, DeepSeek, OpenRouter,
Together, Mistral, xAI, vLLM, LM Studio, dan Ollama (/v1)."""
from __future__ import annotations

import json
import uuid

import httpx

from darkcode.config import ModelConfig
from darkcode.llm.base import Provider, ToolCall


class OpenAICompatProvider(Provider):
    def init(self, cfg: ModelConfig, verify: bool = True):
        self.cfg = cfg
        self.client = httpx.AsyncClient(
            base_url=cfg.base_url.rstrip("/"),
            timeout=httpx.Timeout(cfg.timeout, connect=20.0),
            verify=verify,
            headers={"Authorization": f"Bearer {cfg.api_key}"} if cfg.api_key else {},
        )

    async def stream(self, messages, tools, system):
        payload: dict = {
            "model": self.cfg.name,
            "messages": [{"role": "system", "content": system}] + [m.to_openai() for m in messages],
            "temperature": self.cfg.temperature,
            "max_tokens": self.cfg.max_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if tools:
            payload["tools"] = tools

        text: list[str] = []
        slots: dict[int, dict] = {}
        usage = {}

        async with self.client.stream("POST", "/chat/completions", json=payload) as resp:
            if resp.status_code >= 400:
                body = (await resp.aread()).decode("utf-8", "replace")
                raise RuntimeError(f"HTTP {resp.status_code}: {body[:2000]}")
            async for line in resp.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if chunk.get("usage"):
                    usage = chunk["usage"]
                for choice in chunk.get("choices") or []:
                    delta = choice.get("delta") or {}
                    if delta.get("content"):
                        text.append(delta["content"])
                        yield {"type": "text", "text": delta["content"]}
                    for tc in delta.get("tool_calls") or []:
                        slot = slots.setdefault(
                            tc.get("index", 0), {"id": "", "name": "", "args": ""}
                        )
                        if tc.get("id"):
                            slot["id"] = tc["id"]
                        fn = tc.get("function") or {}
                        if fn.get("name"):
                            slot["name"] = fn["name"]
                        if fn.get("arguments"):
                            slot["args"] += fn["arguments"]

        calls = []
        for slot in slots.values():
            if not slot["name"]:
                continue
            try:
                args = json.loads(slot["args"] or "{}")
            except json.JSONDecodeError:
                args = {"_raw": slot["args"]}
            calls.append(ToolCall(slot["id"] or f"call_{uuid.uuid4().hex[:12]}", slot["name"], args))

        yield {"type": "final", "text": "".join(text), "tool_calls": calls, "usage": usage}

    async def close(self):
        await self.client.aclose()