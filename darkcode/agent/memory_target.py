"""Memory per-target: persist findings antar sesi."""
from __future__ import annotations

import json
import pathlib


class TargetMemory:
    def __init__(self, target: str) -> None:
        safe = target.replace("https://", "").replace("http://", "").split("/")[0]
        self.target = safe
        self.path = pathlib.Path.home() / ".wayangge" / "targets" / f"{safe}.json"
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text())
            except Exception:
                self.data = self._blank()
        else:
            self.data = self._blank()

    def _blank(self) -> dict:
        return {
            "target": self.target, "phase": "recon",
            "subdomains": [], "endpoints": [], "vulns": [],
            "creds": [], "loot": [], "history": [],
        }

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2))

    def add(self, key: str, value) -> None:
        if key not in self.data:
            self.data[key] = []
        if value not in self.data[key]:
            self.data[key].append(value)
            self.save()

    def set_phase(self, phase: str) -> None:
        self.data["phase"] = phase
        self.save()
