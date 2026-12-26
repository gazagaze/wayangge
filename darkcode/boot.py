"""Gerbang start: semua bagian wayang wajib nyambung sebelum sesi boleh jalan."""
from __future__ import annotations

import os
import pathlib
import shutil
import time
from pathlib import Path

VENV_BIN = Path(__file__).resolve().parents[1] / ".venv" / "bin"

WAJIB = ("AGENTS.md", "tool-router.yaml")
TOOL_WAJIB = ("save_evidence", "write_report", "screenshot")


_CACHE = pathlib.Path.home() / ".wayangge" / "boot.cache"


def _cache_get(ttl: int = 3600) -> str:
    try:
        if _CACHE.exists() and time.time() - _CACHE.stat().st_mtime < ttl:
            return _CACHE.read_text()
    except OSError:
        pass
    return ""


def boot(print_out=print) -> bool:
    cached = _cache_get()
    if cached:
        print_out(cached, end="")
        return "PUTUS" not in cached

    from darkcode.tools import base as tbase

    masalah: list[str] = []

    hb = None
    try:
        import importlib

        import darkcode.tools.hack_bin as hb
        importlib.reload(hb)
    except Exception as e:
        masalah.append(f"hack_bin gagal dimuat: {type(e).__name__}: {e}")
    if hb:
        celah = hb.gaps()
        if celah:
            masalah.append(f"{len(celah)} tool tanpa implementasi: {', '.join(celah[:6])}")

    try:
        from darkcode.tools import wayang
        wayang.register_all()
    except Exception as e:
        masalah.append(f"skrip wy_* gagal didaftarkan: {type(e).__name__}: {e}")

    from darkcode.tools.base import REGISTRY as _R
    for t in TOOL_WAJIB:
        if t not in _R:
            masalah.append(f"tool {t} tidak terdaftar")

    for rel in WAJIB:
        if not Path(rel).is_file():
            masalah.append(f"{rel} tidak ada di {Path.cwd()}")
    persona = Path.home() / ".wayangge" / "persona.md"
    if not persona.is_file():
        masalah.append(f"persona tidak ada: {persona}")

    mode = os.environ.get("WY_MODE", "")
    if mode not in ("hack", "deep", "scan", "ask", "chat"):
        mode = os.environ["WY_MODE"] = "hack"
    if mode != "scan":
        tbase.set_filter(None)

    def _ada(b: str) -> bool:
        if not b:
            return True
        if shutil.which(b):
            return True
        return any((d / b).is_file() for d in (VENV_BIN, Path.home() / ".wayangge" / "bin"))

    try:
        from darkcode.tools.catalog import BIN
        hilang = sorted({b for b in BIN.values() if not _ada(b)})
    except Exception:
        hilang = []

    try:
        from darkcode.tools.shot import backend as _be
        _shot = _be()
    except Exception:
        _shot = None
    if not _shot:
        masalah.append("tidak ada backend screenshot (gowitness/chromium/wkhtmltoimage)")

    print_out(f"[boot] {len(_R)} tool · {len(hilang)} binary hilang · mode={mode}")
    print_out(f"[boot] screenshot: {_shot or 'TIDAK ADA'}")
    if hilang:
        print_out(f"[boot] tanpa binary: {', '.join(hilang)}")
    for m in masalah:
        print_out(f"[boot] PUTUS: {m}")
    if not masalah:
        print_out("[boot] semua tersambung")
    return not masalah
