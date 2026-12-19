from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    id: str
    name: str
    args: dict = field(default_factory=dict)

@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    def __add__(self, o: Usage) -> Usage:
        return Usage(self.input_tokens + o.input_tokens, self.output_tokens + o.output_tokens)

@dataclass
class Message:
    role: str
    content: Any
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_call_id: str = ""
    name: str = ""

    def as_dict(self) -> dict:
        return {"role": self.role, "content": self.content}

    def to_openai(self) -> dict:
        if self.role == "tool":
            return {"role": "tool", "tool_call_id": self.tool_call_id,
                    "content": str(self.content)}
        if self.tool_calls:
            import json
            return {"role": "assistant", "content": str(self.content) or None,
                    "tool_calls": [{"id": c.id, "type": "function",
                                    "function": {"name": c.name,
                                                 "arguments": json.dumps(c.args)}}
                                   for c in self.tool_calls]}
        return {"role": self.role, "content": str(self.content)}

    def to_anthropic(self) -> dict:
        if self.role == "tool":
            return {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": self.tool_call_id,
                 "content": str(self.content)}]}
        blocks: list[dict] = []
        if str(self.content).strip():
            blocks.append({"type": "text", "text": str(self.content)})
        for c in self.tool_calls:
            blocks.append({"type": "tool_use", "id": c.id, "name": c.name, "input": c.args})
        return {"role": self.role, "content": blocks or str(self.content)}

class Provider:
    name = "base"
    async def stream(self, system: str, messages: list[Message],
                     tools: list[dict] | None = None, **kw: Any) -> AsyncIterator[dict]:
        raise NotImplementedError
        yield {}
    async def close(self) -> None:
        return None
