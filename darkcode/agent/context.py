from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass, field
from pathlib import Path

from darkcode.config import Config
from darkcode.ui.render import UI

READONLY_OK = {"network"}


async def _ask(ui: UI, label: str) -> tuple[bool, bool]:
    confirm = getattr(ui, "confirm", None)
    if confirm is not None:
        result = confirm(label)
        if inspect.isawaitable(result):
            result = await result
        if isinstance(result, tuple):
            return bool(result[0]), bool(result[1])
        return bool(result), False
    from rich.prompt import Confirm
    ok = await asyncio.to_thread(lambda: Confirm.ask(f"izinkan {label}?", default=True))
    always = ok and await asyncio.to_thread(
        lambda: Confirm.ask("  selalu izinkan kategori ini?", default=False))
    return ok, always


@dataclass
class ToolContext:
    cfg: Config
    ui: UI
    root: Path
    perm: str = "auto"
    todos: list[str] = field(default_factory=list)
    allow: set[str] = field(default_factory=set)
    tech: str = ""
    ctx: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.root = Path(self.root).expanduser().resolve()

    def resolve(self, path: str) -> Path:
        if not isinstance(path, str) or not path or "\x00" in path:
            raise ValueError("path tidak valid")

        p = Path(path).expanduser()
        p = (self.root / p).resolve() if not p.is_absolute() else p.resolve()

        try:
            p.relative_to(self.root)
        except ValueError:
            raise ValueError(
                f"path berada di luar direktori proyek: {path}"
            ) from None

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
