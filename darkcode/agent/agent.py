from __future__ import annotations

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
    perm = str(getattr(cfg, "permissions", None) or getattr(cfg, "perm", None) or "readonly")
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
            self.provider, self.cfg, self.history, self.system, self.ui.emit, self.ctx
        )

    async def close(self) -> None:
        close = getattr(self.provider, "close", None)
        if close is not None:
            with contextlib.suppress(Exception):
                await close()
