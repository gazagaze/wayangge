from __future__ import annotations

from darkcode.tools.base import get_ctx, tool
from darkcode.tools.shell import run_process


@tool("git_status", "git status ringkas.", {"type": "object", "properties": {}},
      danger="safe", category="git")
async def git_status() -> str:
    return await run_process(["git", "status", "--short", "--branch"])


@tool("git_diff", "git diff (staged bila staged=true).",
      {"type": "object", "properties": {
          "staged": {"type": "boolean"}, "path": {"type": "string"}}},
      danger="safe", category="git")
async def git_diff(staged: bool = False, path: str = "") -> str:
    if not isinstance(staged, bool):
        return "ERROR: staged harus boolean"
    if not isinstance(path, str) or "\0" in path:
        return "ERROR: path tidak valid"

    ctx = get_ctx()
    if ctx is None:
        return "ERROR: ToolContext tidak tersedia"

    argv = ["git", "diff"]
    if staged:
        argv.append("--cached")
    argv.append("--")
    if path:
        target = ctx.resolve(path)
        try:
            relative = target.relative_to(ctx.root.resolve())
        except ValueError:
            return "ERROR: path berada di luar direktori proyek"
        argv.append(str(relative))

    return await run_process(argv)


@tool("git_commit", "Stage semua perubahan dan commit.",
      {"type": "object", "properties": {"message": {"type": "string"}},
       "required": ["message"]}, danger="write", category="git")
async def git_commit(message: str) -> str:
    if not isinstance(message, str) or not message.strip() or "\0" in message:
        return "ERROR: pesan commit tidak valid"

    staged = await run_process(["git", "add", "-A"])
    if not staged.startswith("[exit 0]"):
        return staged

    return await run_process(["git", "commit", "-m", message])


@tool("git_log", "Log commit terakhir.", {"type": "object", "properties": {
    "limit": {"type": "integer"}}}, category="git")
async def git_log(limit: int = 15) -> str:
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        return "ERROR: limit harus antara 1 dan 100"
    return await run_process(["git", "log", "--oneline", "-n", str(limit)])


@tool("git_branch", "Buat/pindah branch.",
      {"type": "object", "properties": {
          "name": {"type": "string"}, "create": {"type": "boolean"}},
       "required": ["name"]}, danger="write", category="git")
async def git_branch(name: str, create: bool = False) -> str:
    if not isinstance(name, str) or not name or "\0" in name:
        return "ERROR: nama branch tidak valid"
    if name.startswith("-") or any(c.isspace() for c in name):
        return "ERROR: nama branch tidak valid"
    args = ["git", "switch"]
    if create:
        args.append("-c")
    args.append(name)
    return await run_process(args)