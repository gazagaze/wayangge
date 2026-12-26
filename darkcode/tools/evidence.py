"""Bukti dan laporan: dua tool yang dirujuk prompt tapi belum pernah ada."""
from __future__ import annotations

import datetime as dt
import os
import re
import shutil
from pathlib import Path

from darkcode.tools.base import REGISTRY, ToolSpec
from darkcode.tools.shot import capture

SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def _export(src: Path, target: str) -> str:
    base = Path(os.environ.get("WY_EXPORT", "/mnt/g/wayangge"))
    try:
        base.mkdir(parents=True, exist_ok=True)
    except OSError:
        return "export: /mnt/g tidak bisa diakses"
    sub = base / (_slug(target or "umum", 60) or "umum")
    sub.mkdir(parents=True, exist_ok=True)
    dst = sub / src.name
    shutil.copy2(src, dst)
    return f"export: {dst}"


def _slug(text: str, n: int = 60) -> str:
    return SAFE.sub("-", text.strip())[:n].strip("-") or "bukti"


def _bersih(t: str) -> str:
    t = re.sub(r"[?#].*$", "", (t or "").strip())
    return _slug(re.sub(r"^[a-z]+://", "", t), 40)


def _akar(target: str = "") -> Path:
    if target:
        return Path.home() / ".wayangge" / "out" / _bersih(target)
    t = (os.environ.get("WY_TARGET") or "").strip()
    if not t:
        try:
            t = (Path.home() / ".wayangge" / "last_target").read_text().strip()
        except OSError:
            t = ""
    return Path.home() / ".wayangge" / "out" / (_bersih(t) or "_umum")


def _dir(sub: str, target: str = "") -> Path:
    d = _akar(target) / sub
    d.mkdir(parents=True, exist_ok=True)
    return d


async def _save(name: str, payload: str = "", response: str = "",
                note: str = "", target: str = "") -> str:
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    shot = await capture(target, name) if target else "screenshot: tanpa target"
    d = _dir("evidence", target)
    f = d / f"{ts}-{_slug(target or name)}.txt"
    f.write_text(
        f"# {name}\ntarget: {target}\nwaktu: {ts}\ncatatan: {note}\n\n"
        f"--- payload ---\n{payload}\n\n--- respons ---\n{response}\n\n{shot}\n",
        encoding="utf-8")
    ld = _dir("out/loot")
    dasar = f"{ts}-{_slug(target or name)}"
    (ld / f"{dasar}-body.txt").write_text(response[:200000], encoding="utf-8")
    poc = ld / f"{dasar}-poc.sh"
    isi = payload if payload.lstrip().startswith(("#!", "curl")) else f"curl -sS '{payload}'"
    poc.write_text("#!/usr/bin/env bash\nset -eu\n" + isi + "\n", encoding="utf-8")
    poc.chmod(0o755)
    return (f"bukti: {f}\nloot: {_export(ld / f'{dasar}-body.txt', target)}\n"
            f"poc: {_export(poc, target)}\n" + _export(f, target))


async def _report(title: str, body: str, severity: str = "info",
                  target: str = "") -> str:
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    shot = await capture(target, title) if target else ""
    visual = ""
    if shot.startswith("screenshot: /"):
        png = shot.split(": ", 1)[1]
        visual = f"\n## Bukti visual\n\n![{title}]({png})\n\n`{png}`\n"
    d = _dir("reports", target)
    f = d / f"{ts}-{_slug(title)}.md"
    kepala = f"# {title}\n\n- waktu: {ts}\n- target: {target}\n"
    if severity and severity != "info":
        kepala += f"- severity: {severity}\n"
    f.write_text(kepala + "\n" + body + "\n" + visual, encoding="utf-8")
    return f"laporan: {f}\n" + _export(f, target)


_SCHEMA_BUKTI = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "description": "nama temuan"},
        "payload": {"type": "string"},
        "response": {"type": "string"},
        "note": {"type": "string"},
        "target": {"type": "string"},
    },
    "required": ["name"],
}

REGISTRY["save_evidence"] = ToolSpec(
    name="save_evidence",
    description="Simpan bukti mentah: payload + respons utuh ke ~/.wayangge/out/evidence.",
    schema=_SCHEMA_BUKTI, func=_save, danger="safe", category="misc")

REGISTRY["write_report"] = ToolSpec(
    name="write_report",
    description="Tulis laporan markdown ke ~/.wayangge/reports.",
    schema={
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "body": {"type": "string"},
            "severity": {"type": "string", "enum": ["critical", "high", "medium", "low", "info"]},
            "target": {"type": "string"},
        },
        "required": ["title", "body"],
    },
    func=_report, danger="safe", category="misc")


def export_reports(target: str = "", since: float = 0.0) -> str:
    """Salin laporan & screenshot sesi ini ke folder ekspor."""
    pola = _slug(target, 60) if target else ""
    n = 0
    for d in (Path.home() / ".wayangge" / "reports", Path.home() / ".wayangge" / "out"):
        for f in d.rglob("*"):
            if not f.is_file() or f.suffix not in (".md", ".png", ".txt", ".sh"):
                continue
            if since and f.stat().st_mtime < since:
                continue
            if pola and pola not in str(f):
                continue
            if _export(f, target or "umum").startswith("export: /"):
                n += 1
    return f"export: {n} berkas ke /mnt/g/wayangge"
