"""Budget: stopping criteria (bukan moral)."""
from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass
class Budget:
    max_turns: int = 300
    max_time_sec: int = 7200
    max_tool_calls: int = 300
    turns: int = 0
    tool_calls: int = 0
    time_start: float = 0.0

    def start(self) -> None:
        self.time_start = time.time()

    def reserve_tool_call(self) -> str | None:
        reason = self.exhausted()
        if reason:
            return reason
        self.tool_calls += 1
        return None

    def exhausted(self) -> str | None:
        if self.turns >= self.max_turns:
            return "max_turns"
        if self.tool_calls >= self.max_tool_calls:
            return "max_tool_calls"
        if self.time_start and (time.time() - self.time_start) > self.max_time_sec:
            return "max_time"
        return None
