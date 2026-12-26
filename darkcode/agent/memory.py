from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from rich.prompt import Confirm

from darkcode.config import Config
from darkcode.ui.render import UI


@dataclass
class ToolContext:
    cfg: Config
    ui: UI
    root: Path
    perm: str = "auto"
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
            self.ui.warn(f"{label}: diblokir (readonly)")
            return False
        if label in self.allow:
            return True
        conf = getattr(self.ui, "confirm", None)
        if conf is not None:
            ok, always = await conf(label)
        else:
            ok = Confirm.ask(f"[yellow]izinkan[/] {label}?", default=True)
            always = Confirm.ask("  selalu izinkan kategori ini?", default=False) if ok else False
        if ok and always:
            self.allow.add(label)
        return ok

    def memory(self) -> str:
        path = self.root / ".darkcode" / "MEMORY.md"
        if path.is_file():
            return "Catatan proyek:\n" + path.read_text()[:4000]
        return ""