from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable

from darkcode.llm.base import Message, Provider, ToolCall
from darkcode.tools.base import CTX, registry

Emitter = Callable[[str, str], Awaitable[None]]
REPEAT_LIMIT = 3


def max_turns(cfg) -> int:
    for source in (getattr(cfg, "model", None), cfg):
        if source is None:
            continue
        value = getattr(source, "max_steps", None) or getattr(source, "max_turns", None)
        if isinstance(value, int) and value > 0:
            return value
    return 25


def _budget(cfg) -> int:
    model = getattr(cfg, "model", None)
    if not getattr(model, "auto_compact", True):
        return 0
    return int(getattr(model, "context_budget", 0) or 0)


def _tokens(history: list[Message]) -> int:
    total = 0
    for message in history:
        total += 4 + len(json.dumps(message.content, default=str)) // 4
    return total


def _compact(history: list[Message], budget: int) -> bool:
    # Buang pasangan assistant/tool_result tertua, task awal tetap disimpan.
    if budget <= 0 or _tokens(history) <= budget:
        return False
    changed = False
    while _tokens(history) > budget and len(history) > 5:
        del history[1:3]
        changed = True
    return changed


def _blocks(text: str, calls: list[ToolCall]) -> list[dict] | str:
    if not calls:
        return text
    blocks: list[dict] = []
    if text.strip():
        blocks.append({"type": "text", "text": text})
    for call in calls:
        blocks.append({"type": "tool_use", "id": call.id, "name": call.name, "input": call.args})
    return blocks


async def _invoke(call: ToolCall, emit: Emitter) -> str:
    try:
        output = await registry.call(call.name, call.args)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        output = f"ERROR: {type(exc).__name__}: {exc}"
    await emit("tool", f"{call.name} -> {output[:200]}")
    return output


async def run_turn(
    provider: Provider,
    cfg,
    history: list[Message],
    system: str,
    emit: Emitter,
    ctx: object | None = None,
) -> str:
    token = CTX.set(ctx) if ctx is not None else None
    last_text = ""
    last_signature: tuple | None = None
    repeats = 0
    try:
        for _ in range(max_turns(cfg)):
            if _compact(history, _budget(cfg)):
                await emit("tool", "history dipangkas (budget konteks)")

            parts: list[str] = []
            calls: list[ToolCall] = []
            async for event in provider.stream(system, list(history), registry.specs()):
                kind = event.get("type")
                if kind == "delta":
                    parts.append(event["text"])
                    await emit("delta", event["text"])
                elif kind == "final":
                    calls = event.get("tool_calls") or []
                    if event.get("text") and not parts:
                        parts.append(event["text"])
                        await emit("delta", event["text"])

            text = "".join(parts)
            history.append(Message("assistant", _blocks(text, calls)))
            if not calls:
                return text

            last_text = text
            signature = tuple(
                (call.name, json.dumps(call.args, sort_keys=True, default=str)) for call in calls
            )
            repeats = repeats + 1 if signature == last_signature else 0
            last_signature = signature

            results = [{"type": "tool_result", "tool_use_id": c.id,
                        "content": await _invoke(c, emit)} for c in calls]
            history.append(Message("user", results))

            if repeats >= REPEAT_LIMIT - 1:
                await emit("tool", f"tool sama berulang {repeats + 1}x, berhenti")
                return text or last_text

        await emit("tool", f"max turns ({max_turns(cfg)}) tercapai")
        return last_text
    finally:
        if token is not None:
            CTX.reset(token)
