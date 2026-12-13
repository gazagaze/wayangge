from __future__ import annotations

import asyncio
import os
from pathlib import Path

from darkcode.tools.base import get_ctx, tool


@tool("run_command", "Jalankan perintah shell. Timeout default 120s.",
      {"type": "object", "properties": {
          "command": {"type": "string"}, "cwd": {"type": "string"},
          "timeout": {"type": "integer"}},
       "required": ["command"]}, danger="exec", category="shell")
async def run_command(command: str, cwd: str = ".", timeout: int = 120) -> str:
    ctx = get_ctx()
    workdir: Path = ctx.resolve(cwd)
    env = {**os.environ, "PAGER": "cat", "GIT_PAGER": "cat", "TERM": "dumb"}
    proc = await asyncio.create_subprocess_shell(
        command, cwd=workdir, env=env,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
    except TimeoutError:
        proc.kill()
        return f"ERROR: timeout {timeout}s; proses dibunuh"
    body = out.decode(errors="replace")
    return f"[exit {proc.returncode}]\n{body}"


@tool("run_background", "Mulai proses latar belakang, kembalikan PID.",
      {"type": "object", "properties": {"command": {"type": "string"}},
       "required": ["command"]}, danger="exec", category="shell")
async def run_background(command: str) -> str:
    ctx = get_ctx()
    proc = await asyncio.create_subprocess_shell(
        command, cwd=ctx.root, stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL, start_new_session=True)
    return f"PID {proc.pid}: {command}"