from __future__ import annotations

import asyncio

from darkcode.llm.base import Provider, ToolCall

# Skrip dipakai test / demo offline: [{"text": "...", "calls": [...], "sleep": 1}]
SCRIPT: list[dict] = []


class FakeProvider(Provider):
    name = "fake"

    def __init__(self, cfg=None) -> None:
        self.cfg = cfg
        self.step = 0

    async def stream(self, system, messages, tools=None, **kwargs):
        script = SCRIPT or [{"text": "ok"}]
        item = script[min(self.step, len(script) - 1)]
        self.step += 1
        if item.get("sleep"):
            await asyncio.sleep(item["sleep"])
        text = item.get("text", "")
        for char in text:
            yield {"type": "delta", "text": char}
        yield {"type": "final", "text": text,
               "tool_calls": [ToolCall(**c) for c in item.get("calls", [])]}

    async def close(self) -> None:
        return None
