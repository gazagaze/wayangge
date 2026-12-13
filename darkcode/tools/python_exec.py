from __future__ import annotations

import asyncio
import sys
import tempfile
from pathlib import Path

from darkcode.tools.base import get_ctx, tool


@tool("python", "Jalankan skrip Python di subprocess dengan root sebagai cwd.",
      {"type": "object", "properties": {
          "code": {"type": "string"}, "timeout": {"type": "integer"}},
       "required": ["code"]}, danger="exec", category="exec")
async def python(code: str, timeout: int = 120) -> str:
    ctx = get_ctx()
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as fh:
        fh.write(code)
        path = Path(fh.name)
    try:
        proc = await asyncio.create_subprocess_exec(
            sys.executable, str(path), cwd=ctx.root,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
        return f"[exit {proc.returncode}]\n{out.decode(errors='replace')}"
    except TimeoutError:
        proc.kill()
        return f"ERROR: timeout {timeout}s"
    finally:
        path.unlink(missing_ok=True)