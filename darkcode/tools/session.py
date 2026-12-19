"""Sesi shell & listener persisten. Hidup selama REPL, lintas turn."""
from __future__ import annotations

import asyncio
import shlex
from typing import Any

from darkcode.tools.base import get_ctx, tool

_SESS: dict[str, dict[str, Any]] = {}
MAXBUF = 600


def _cwd():
    from pathlib import Path
    ctx = get_ctx()
    return ctx.root if ctx is not None else Path.cwd()


async def _pump(name: str) -> None:
    sess = _SESS.get(name)
    if not sess:
        return
    proc = sess["proc"]
    while True:
        chunk = await proc.stdout.read(4096)
        if not chunk:
            break
        sess["buf"].append(chunk.decode(errors="replace"))
        if len(sess["buf"]) > MAXBUF:
            del sess["buf"][: MAXBUF // 2]
    sess["alive"] = False


async def _spawn(name: str, argv: list[str]) -> str:
    get_ctx()
    if name in _SESS and _SESS[name].get("alive"):
        return f"ERROR: sesi {name} masih hidup, tutup dulu"
    proc = await asyncio.create_subprocess_exec(
        *argv, cwd=_cwd(),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        start_new_session=True)
    _SESS[name] = {"proc": proc, "buf": [], "alive": True}
    asyncio.create_task(_pump(name))
    return f"OK: sesi {name} pid {proc.pid}: {' '.join(shlex.quote(a) for a in argv)}"


def close_all() -> None:
    for sess in _SESS.values():
        proc = sess.get("proc")
        if proc and proc.returncode is None:
            try:
                proc.terminate()
            except ProcessLookupError:
                pass
    _SESS.clear()


@tool("shell_open", "Buka sesi shell/interaktif persisten (mis. bash, nc, msfconsole).",
      {"type": "object", "properties": {
          "name": {"type": "string"}, "command": {"type": "string"}},
       "required": ["name", "command"]}, danger="exec", category="shell")
async def shell_open(name: str, command: str) -> str:
    return await _spawn(name, shlex.split(command))


@tool("listener_start", "Buka listener TCP (penangkap reverse shell).",
      {"type": "object", "properties": {
          "port": {"type": "integer"}, "name": {"type": "string"}},
       "required": ["port"]}, danger="exec", category="shell")
async def listener_start(port: int, name: str = "") -> str:
    return await _spawn(name or f"l{port}", ["nc", "-lvnp", str(port)])


@tool("shell_send", "Kirim baris ke sesi.",
      {"type": "object", "properties": {
          "name": {"type": "string"}, "text": {"type": "string"}},
       "required": ["name", "text"]}, danger="exec", category="shell")
async def shell_send(name: str, text: str) -> str:
    sess = _SESS.get(name)
    if not sess or not sess.get("alive"):
        return f"ERROR: sesi {name} tidak hidup"
    proc = sess["proc"]
    if proc.stdin is None:
        return f"ERROR: sesi {name} tanpa stdin"
    proc.stdin.write((text + "\n").encode())
    try:
        await proc.stdin.drain()
    except (BrokenPipeError, ConnectionResetError):
        sess["alive"] = False
        return f"ERROR: pipe {name} putus"
    return f"OK: kirim {len(text)} byte"


@tool("shell_read", "Baca output sesi (tunggu sebentar dulu).",
      {"type": "object", "properties": {
          "name": {"type": "string"}, "wait": {"type": "number"}},
       "required": ["name"]}, category="shell")
async def shell_read(name: str, wait: float = 2.0) -> str:
    sess = _SESS.get(name)
    if not sess:
        return f"ERROR: sesi {name} tidak ada"
    await asyncio.sleep(max(0.0, min(wait, 30.0)))
    out = "".join(sess["buf"])
    sess["buf"].clear()
    if not out:
        return "(belum ada output)" if sess.get("alive") else "(sesi sudah mati)"
    return out


@tool("shell_close", "Tutup sesi.",
      {"type": "object", "properties": {"name": {"type": "string"}},
       "required": ["name"]}, danger="exec", category="shell")
async def shell_close(name: str) -> str:
    sess = _SESS.pop(name, None)
    if not sess:
        return f"ERROR: sesi {name} tidak ada"
    proc = sess["proc"]
    if proc.returncode is None:
        try:
            proc.terminate()
            await asyncio.wait_for(proc.wait(), 5)
        except (ProcessLookupError, TimeoutError):
            try:
                proc.kill()
            except ProcessLookupError:
                pass
    return f"OK: {name} ditutup"


@tool("shell_list", "Daftar sesi aktif.",
      {"type": "object", "properties": {}}, category="shell")
async def shell_list() -> str:
    if not _SESS:
        return "(tidak ada sesi)"
    return "\n".join(
        f"{n}: pid {s['proc'].pid} {'hidup' if s.get('alive') else 'mati'}"
        for n, s in _SESS.items())
