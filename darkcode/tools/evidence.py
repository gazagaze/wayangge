"""Bukti dan laporan: dua tool yang dirujuk prompt tapi belum pernah ada."""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from darkcode.tools.base import REGISTRY, ToolSpec
from darkcode.tools.shot import capture

SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def _dir(sub: str) -> Path:
    d = Path.home() / ".wayangge" / sub
    d.mkdir(parents=True, exist_ok=True)
    return d


def _slug(text: str, n: int = 60) -> str:
    return SAFE.sub("-", text.strip())[:n].strip("-") or "bukti"


async def _save(name: str, payload: str = "", response: str = "",
                note: str = "", target: str = "") -> str:
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    shot = await capture(target, name) if target else "screenshot: tanpa target"
    d = _dir("out/evidence")
    f = d / f"{ts}-{_slug(target or name)}.txt"
    f.write_text(
        f"# {name}\ntarget: {target}\nwaktu: {ts}\ncatatan: {note}\n\n"
        f"--- payload ---\n{payload}\n\n--- respons ---\n{response}\n\n{shot}\n",
        encoding="utf-8")
    return f"bukti: {f}"


async def _report(title: str, body: str, severity: str = "info",
                  target: str = "") -> str:
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    shot = await capture(target, title) if target else ""
    visual = ""
    if shot.startswith("screenshot: /"):
        png = shot.split(": ", 1)[1]
        visual = f"\n## Bukti visual\n\n![{title}]({png})\n\n`{png}`\n"
    d = _dir("reports")
    f = d / f"{ts}-{_slug(title)}.md"
    f.write_text(
        f"# {title}\n\n- waktu: {ts}\n- target: {target}\n- severity: {severity}\n\n{body}\n{visual}",
        encoding="utf-8")
    return f"laporan: {f}"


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
