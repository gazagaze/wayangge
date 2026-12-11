from __future__ import annotations
import json, subprocess, sys, asyncio
from pathlib import Path
import httpx
from .config import Policy

def _clip(s: str, p: Policy) -> str:
    return s if len(s) <= p.max_output_chars else s[:p.max_output_chars] + "\n...[dipotong]"

async def run(name: str, args: dict, p: Policy) -> str:
    try:
        if name == "shell":
            if not p.allow_shell:
                return "shell dimatikan"
            r = await asyncio.to_thread(subprocess.run, args["cmd"], shell=True,
                                        cwd=p.workdir, capture_output=True, text=True,
                                        timeout=p.timeout_s)
            return _clip(f"exit={r.returncode}\n{r.stdout}\n{r.stderr}", p)

        if name == "python":
            if not p.allow_shell:
                return "python dimatikan"
            r = await asyncio.to_thread(subprocess.run, [sys.executable, "-c", args["code"]],
                                        cwd=p.workdir, capture_output=True, text=True,
                                        timeout=p.timeout_s)
            return _clip(f"exit={r.returncode}\n{r.stdout}\n{r.stderr}", p)

        if name == "http":
            if not p.allow_network:
                return "network dimatikan"
            async with httpx.AsyncClient(timeout=p.timeout_s, follow_redirects=True) as c:
                r = await c.request(args.get("method", "GET"), args["url"],
                                    headers=args.get("headers") or {},
                                    content=(args.get("body") or "").encode() or None)
                return _clip(f"{r.status_code}\n{dict(r.headers)}\n{r.text}", p)

        if name == "read":
            return _clip(Path(p.workdir, args["path"]).read_text(errors="replace"), p)

        if name == "write":
            if not p.allow_fs_write:
                return "write dimatikan"
            f = Path(p.workdir, args["path"])
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(args["content"])
            return f"ok, {len(args['content'])} byte -> {args['path']}"

        return f"tool tak dikenal: {name}"
    except subprocess.TimeoutExpired:
        return f"timeout {p.timeout_s}s"
    except Exception as e:
        return f"{type(e).__name__}: {e}"