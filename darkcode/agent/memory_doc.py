from __future__ import annotations

import os
from pathlib import Path

MAX_CHARS = 20000
DOCS = ("AGENTS.md", "memory.md")


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip() if path.is_file() else ""
    except OSError:
        return ""


def load_memory() -> str:
    parts: list[str] = []
    for name in DOCS:
        override = os.getenv("DARKCODE_" + name.split(".")[0].upper())
        for candidate in (override, name, "darkcode/" + name, str(Path.home() / ".darkcode" / name)):
            if not candidate:
                continue
            text = _read(Path(candidate))
            if text:
                parts.append(text)
                break
    return "\n\n---\n\n".join(parts)[:MAX_CHARS]


def memory_block() -> str:
    text = load_memory()
    if not text:
        return ""
    return "\n\n# KONTRAK PROYEK (WAJIB, baca sebelum recon)\n\n" + text + "\n"
