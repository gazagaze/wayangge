from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass, field
from pathlib import Path

from rich.prompt import Confirm

from darkcode.config import Config
from darkcode.ui.render import UI

READONLY_OK = {"network"}


async def _ask(ui: UI, label: str) -> tuple[bool, bool]:
    # (izinkan, selalu_izinkan). UI server nyediain confirm() async; kalau
    # nggak ada, jatuh ke prompt rich lewat thread biar loop nggak ke-blok.
    confirm = getattr(ui, "confirm", None)
    if confirm is None:
        ok = await asyncio.to_thread(Confirm.ask, f"[yellow]izinkan[/] {label}?", True)
        always = ok and await asyncio.to_thread(Confirm.ask, "  selalu izinkan kategori ini?", False)
        return ok, always
    result = confirm(label)
    if inspect.isawaitable(result):
        result = await result
    if isinstance(result, tuple):
        return bool(result[0]), bool(result[1])
    return bool(result), False


@dataclass
class ToolContext:
    cfg: Config
    ui: UI
    root: Path
    perm: str = "ask"
    todos: list[str] = field(default_factory=list)
    allow: set[str] = field(default_factory=set)

    def resolve(self, path: str) -> Path:
        p = Path(path).expanduser()
        p = (self.root / p).resolve() if not p.is_absolute() else p.resolve()
        try:
            p.relative_to(self.root.resolve())
        except ValueError:
            pass
        return p

    async def guard(self, danger: str, label: str) -> bool:
        if danger == "safe" or self.perm == "auto":
            return True
        if self.perm == "readonly":
            if danger in READONLY_OK:
                return True
            self.ui.warn(f"{label}: diblokir (readonly)")
            return False
        if label in self.allow:
            return True
        ok, always = await _ask(self.ui, label)
        if ok and always:
            self.allow.add(label)
        return ok

    def memory(self) -> str:
        path = self.root / ".darkcode" / "MEMORY.md"
        if path.is_file():
            return "Catatan proyek:\n" + path.read_text()[:4000]
        return ""
