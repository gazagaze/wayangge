from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from darkcode.util.text import truncate

CTX: ContextVar[Any] = ContextVar("darkcode_ctx", default=None)

REGISTRY: dict[str, ToolSpec] = {}


def get_ctx() -> Any:
    return CTX.get()


@dataclass
class ToolSpec:
    name: str
    description: str
    schema: dict
    func: Callable[..., Awaitable[Any]]
    danger: str = "safe"
    category: str = "misc"


class Registry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = REGISTRY

    def register(
        self,
        name: str,
        description: str,
        schema: dict | None = None,
        danger: str = "safe",
        category: str = "misc",
    ):
        def decorator(func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
            self._tools[name] = ToolSpec(
                name=name,
                description=description,
                schema=schema or {"type": "object", "properties": {}},
                func=func,
                danger=danger,
                category=category,
            )
            return func

        return decorator

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def __contains__(self, name: object) -> bool:
        return name in self._tools

    def __len__(self) -> int:
        return len(self._tools)

    def names(self) -> list[str]:
        return sorted(self._tools)

    def categories(self) -> dict[str, list[str]]:
        cats: dict[str, list[str]] = {}
        for spec in self._tools.values():
            cats.setdefault(spec.category, []).append(spec.name)
        return cats

    def specs(self) -> list[dict]:
        return [
            {"name": t.name, "description": t.description, "input_schema": t.schema}
            for t in self._tools.values()
        ]

    async def call(self, name: str, args: dict, max_chars: int = 8000) -> str:
        spec = self._tools.get(name)
        if spec is None:
            return f"error: unknown tool {name!r}"
        return await _invoke(spec, args, max_chars)


registry = Registry()


def tool(
    name: str,
    description: str,
    schema: dict | None = None,
    danger: str = "safe",
    category: str = "misc",
    **_extra: Any,
):
    return registry.register(name, description, schema, danger=danger, category=category)


async def _invoke(spec: ToolSpec, args: dict, max_chars: int) -> str:
    ctx = CTX.get()
    if ctx is not None and not await ctx.guard(spec.danger, spec.category):
        return f"ERROR: {spec.name} diblokir (perm={ctx.perm})"
    try:
        result = spec.func(**args)
        if inspect.isawaitable(result):
            result = await result
    except TypeError as exc:
        return f"ERROR: argumen salah untuk {spec.name}: {exc}"
    except Exception as exc:
        return f"ERROR: {type(exc).__name__}: {exc}"
    return truncate(result, max_chars)


async def execute(name: str, args: dict, max_chars: int = 8000) -> str:
    spec = REGISTRY.get(name)
    if spec is None:
        return f"ERROR: unknown tool {name!r}"
    return await _invoke(spec, args, max_chars)
