from __future__ import annotations

from darkcode.tools.base import tool
from darkcode.tools.shell import run_command


@tool("git_status", "git status ringkas.", {"type": "object", "properties": {}},
      danger="safe", category="git")
async def git_status() -> str:
    return await run_command("git status --short --branch")


@tool("git_diff", "git diff (staged bila staged=true).",
      {"type": "object", "properties": {
          "staged": {"type": "boolean"}, "path": {"type": "string"}}},
      danger="safe", category="git")
async def git_diff(staged: bool = False, path: str = "") -> str:
    flag = "--cached " if staged else ""
    return await run_command(f"git diff {flag}-- {path}")


@tool("git_commit", "Stage semua perubahan dan commit.",
      {"type": "object", "properties": {"message": {"type": "string"}},
       "required": ["message"]}, danger="write", category="git")
async def git_commit(message: str) -> str:
    staged = await run_command("git add -A")
    committed = await run_command(f"git commit -m {message!r}")
    return staged + "\n" + committed


@tool("git_log", "Log commit terakhir.", {"type": "object", "properties": {
    "limit": {"type": "integer"}}}, category="git")
async def git_log(limit: int = 15) -> str:
    return await run_command(f"git log --oneline -n {limit}")


@tool("git_branch", "Buat/pindah branch.",
      {"type": "object", "properties": {
          "name": {"type": "string"}, "create": {"type": "boolean"}},
       "required": ["name"]}, danger="write", category="git")
async def git_branch(name: str, create: bool = False) -> str:
    return await run_command(f"git switch {'-c ' if create else ''}{name}")