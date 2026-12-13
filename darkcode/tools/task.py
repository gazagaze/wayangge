from __future__ import annotations

from darkcode.tools.base import get_ctx, tool


@tool("spawn_agent", "Jalankan subagent untuk tugas terisolasi; kembalikan ringkasan.",
      {"type": "object", "properties": {
          "task": {"type": "string"},
          "readonly": {"type": "boolean", "description": "batasi ke tool read-only"}},
       "required": ["task"]}, danger="exec", category="agent")
async def spawn_agent(task: str, readonly: bool = False) -> str:
    from darkcode.agent.subagent import run_subagent
    return await run_subagent(task, get_ctx(), readonly=readonly)


@tool("todo_write", "Simpan daftar tugas sesi (timpa seluruhnya).",
      {"type": "object", "properties": {
          "items": {"type": "array", "items": {"type": "string"}}},
       "required": ["items"]}, category="agent")
async def todo_write(items: list[str]) -> str:
    ctx = get_ctx()
    ctx.todos = list(items)
    return "\n".join(f"{i}. {t}" for i, t in enumerate(ctx.todos, 1)) or "(kosong)"


@tool("remember", "Simpan catatan persisten proyek (ditulis ke .darkcode/MEMORY.md).",
      {"type": "object", "properties": {"note": {"type": "string"}},
       "required": ["note"]}, danger="write", category="agent")
async def remember(note: str) -> str:
    ctx = get_ctx()
    path = ctx.root / ".darkcode" / "MEMORY.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as fh:
        fh.write(f"- {note}\n")
    return f"OK: dicatat ke {path.relative_to(ctx.root)}"