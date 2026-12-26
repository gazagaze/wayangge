from __future__ import annotations

import re

from darkcode.tools.base import get_ctx, tool


@tool(
    "read_file",
    "Baca file teks dengan nomor baris.",
    {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "start": {"type": "integer"},
            "limit": {"type": "integer"},
        },
        "required": ["path"],
    },
)
async def read_file(path: str, start: int = 1, limit: int = 2000) -> str:
    ctx = get_ctx()
    p = ctx.resolve(path)
    if not p.is_file():
        return f"ERROR: bukan file: {path}"
    lines = p.read_text(errors="replace").splitlines()
    off = max(start - 1, 0)
    chunk = lines[off : off + max(limit, 1)]
    if not chunk:
        return "(kosong)"
    return "\n".join(f"{i:>5}  {line}" for i, line in enumerate(chunk, start=off + 1))


@tool(
    "write_file",
    "Tulis file (buat direktori induk bila perlu).",
    {
        "type": "object",
        "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
        "required": ["path", "content"],
    },
    danger="write",
)
async def write_file(path: str, content: str) -> str:
    ctx = get_ctx()
    p = ctx.resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return f"OK: tulis {p.name} ({len(content)} byte)"


@tool(
    "edit_file",
    "Ganti satu kemunculan teks unik di file.",
    {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "old": {"type": "string"},
            "new": {"type": "string"},
        },
        "required": ["path", "old", "new"],
    },
    danger="write",
)
async def edit_file(path: str, old: str, new: str) -> str:
    ctx = get_ctx()
    p = ctx.resolve(path)
    if not p.is_file():
        return f"ERROR: bukan file: {path}"
    text = p.read_text()
    n = text.count(old)
    if n == 0:
        return f"ERROR: teks lama tidak ditemukan di {path}"
    if n > 1:
        return f"ERROR: teks lama muncul {n}x di {path}, perjelas konteksnya"
    p.write_text(text.replace(old, new, 1))
    return f"OK: edit {p.name}"


@tool(
    "list_dir",
    "Daftar isi direktori.",
    {"type": "object", "properties": {"path": {"type": "string"}}},
)
async def list_dir(path: str = ".") -> str:
    ctx = get_ctx()
    p = ctx.resolve(path)
    if not p.is_dir():
        return f"ERROR: bukan direktori: {path}"
    entries = sorted(p.iterdir(), key=lambda e: (e.is_file(), e.name.lower()))
    return "\n".join(e.name + ("/" if e.is_dir() else "") for e in entries[:500]) or "(kosong)"


@tool(
    "grep",
    "Cari pola regex di isi file (glob opsional).",
    {
        "type": "object",
        "properties": {"pattern": {"type": "string"}, "include": {"type": "string"}},
        "required": ["pattern"],
    },
)
async def grep(pattern: str, include: str = "") -> str:
    ctx = get_ctx()
    target = ctx.resolve(".")
    rx = re.compile(pattern)
    hits = []
    for f in target.rglob(include or "*"):
        try:
            resolved = f.resolve()
            resolved.relative_to(ctx.root)
        except (ValueError, OSError, RuntimeError):
            continue

        if not resolved.is_file():
            continue

        try:
            lines = resolved.read_text(errors="replace").splitlines()
        except OSError:
            continue

        for i, line in enumerate(lines, 1):
            if rx.search(line):
                hits.append(f"{f.relative_to(ctx.root)}:{i}: {line.strip()[:200]}")
    return "\n".join(hits[:500]) or "(tidak ada hasil)"
