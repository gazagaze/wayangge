"""Tangkapan layar target sebagai bukti visual laporan."""
from __future__ import annotations

import asyncio
import datetime as dt
import re
import shutil
from pathlib import Path

from darkcode.tools.base import REGISTRY, ToolSpec

SAFE = re.compile(r"[^A-Za-z0-9._-]+")
CAND = ("gowitness", "chromium", "chromium-browser", "google-chrome",
        "google-chrome-stable", "wkhtmltoimage")
TIMEOUT = 60


def _cari(nama: str) -> str | None:
    p = shutil.which(nama)
    if p:
        return p
    for d in (Path.home() / ".wayangge" / "bin",
              Path(__file__).resolve().parents[2] / ".venv" / "bin"):
        q = d / nama
        if q.is_file():
            return str(q)
    return None


def backend() -> str | None:
    for c in CAND:
        if _cari(c):
            return c
    return None


def _dir() -> Path:
    from darkcode.tools.evidence import _dir as _ev
    return _ev("artifacts")


def _argv(bin_name: str, exe: str, url: str, out: Path) -> list[str]:
    if bin_name == "gowitness":
        return [exe, "single", "-u", url, "--screenshot-path", str(out.parent)]
    if bin_name == "wkhtmltoimage":
        return [exe, "--width", "1440", "--height", "900", "--quiet", url, str(out)]
    return [exe, "--headless=new", "--no-sandbox", "--disable-gpu",
            "--disable-dev-shm-usage", "--hide-scrollbars", "--window-size=1440,900",
            "--virtual-time-budget=8000", f"--screenshot={out}", url]


async def capture(url: str, label: str = "") -> str:
    b = backend()
    if not b:
        return "screenshot: tidak ada backend (gowitness/chromium/wkhtmltoimage)"
    exe = _cari(b)
    if not exe:
        return f"screenshot: {b} tidak bisa dipanggil"
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = _dir() / f"{ts}-{SAFE.sub('-', (label or url).strip())[:50].strip('-')}.png"
    try:
        p = await asyncio.create_subprocess_exec(
            *_argv(b, exe, url, out),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    except OSError as e:
        return f"screenshot: gagal eksekusi: {e}"
    try:
        await asyncio.wait_for(p.communicate(), TIMEOUT)
    except TimeoutError:
        p.kill()
        return f"screenshot: timeout {TIMEOUT}s"
    if out.is_file() and out.stat().st_size > 1024:
        return f"screenshot: {out}"
    return f"screenshot: gagal, file kosong ({b})"


async def _tool(url: str, label: str = "") -> str:
    return await capture(url, label)


REGISTRY["screenshot"] = ToolSpec(
    name="screenshot",
    description="Tangkap layar URL sebagai bukti visual (gowitness/chromium).",
    schema={"type": "object",
            "properties": {"url": {"type": "string"},
                           "label": {"type": "string"}},
            "required": ["url"]},
    func=_tool, danger="safe", category="misc")
