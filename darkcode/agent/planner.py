"""Planner: goal decomposition + step reaktif."""
from __future__ import annotations

from dataclasses import dataclass, field
import shlex


@dataclass
class Step:
    phase: str
    action: str
    target: str
    params: dict = field(default_factory=dict)
    status: str = "pending"
    result: str = ""
    attempts: int = 0


@dataclass
class Plan:
    goal: str
    target: str
    steps: list[Step] = field(default_factory=list)
    done: bool = False

    def next_step(self) -> Step | None:
        # batas total langkah agar planner tidak muter tanpa henti
        if getattr(self, "_steps_run", 0) >= 40:
            self.done = True
            return None
        for s in self.steps:
            if s.status in ("pending", "failed") and s.attempts < 2:
                self._steps_run = getattr(self, "_steps_run", 0) + 1
                return s
        return None

    def add_reactive(self, step: Step) -> None:
        key = (step.action, step.target)
        for s in self.steps:
            if (s.action, s.target) == key:
                return
        self.steps.append(step)


def initial_plan(target: str, tech: str = "") -> Plan:
    url = target if target.startswith(("http://", "https://")) else "https://" + target
    host = target.replace("https://", "").replace("http://", "").split("/")[0]
    steps = [
        Step("recon", "run_command", target,
             {"command": f"curl -sS -L -D - -o /dev/null --max-time 15 {shlex.quote(url)}"}),
        Step("recon", "whatweb", target, {"url": url}),
        Step("recon", "wafw00f", target, {"url": url}),
        Step("recon", "header_audit", target, {"url": url}),
        Step("enum", "katana", target, {"url": url}),
        Step("enum", "dir_bruteforce", target, {"url": url}),
        Step("enum", "http_methods", target, {"url": url}),
        Step("recon", "cors_check", target, {"url": url}),
        Step("recon", "robots", target, {"url": url}),
        Step("vuln_scan", "nuclei", target, {"url": url}),
    ]
    return Plan(goal=f"assess {host}", target=target, steps=steps)
