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

    def __add__(self, other: Usage) -> Usage:
        return Usage(self.input_tokens + other.input_tokens, self.output_tokens + other.output_tokens)


@dataclass
class Message:
    role: str
    content: Any

    def as_dict(self) -> dict:
        return {"role": self.role, "content": self.content}


class Provider:
    name = "base"

    async def stream(
        self,
        system: str,
        messages: list[Message],
        tools: list[dict] | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[dict]:
        raise NotImplementedError
        yield {}

    async def close(self) -> None:
        return None
