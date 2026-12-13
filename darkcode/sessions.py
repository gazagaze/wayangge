from __future__ import annotations

from pathlib import Path


def listing(root: Path) -> list[str]:
    d = root / ".darkcode" / "sessions"
    if not d.is_dir():
        return []
    return sorted(p.stem for p in d.glob("*.jsonl"))[::-1]


def transcript(root: Path, session_id: str) -> str:
    p = root / ".darkcode" / "sessions" / f"{session_id}.jsonl"
    return p.read_text() if p.is_file() else "(sesi tidak ada)"