"""Penyambung mandiri: katalog, status, dan perbaikan otomatis."""
from __future__ import annotations

import asyncio
import shutil

from darkcode.tools.base import REGISTRY, tool

SKIP_CAT = {"meta"}


def catalog() -> str:
    cats: dict[str, list[str]] = {}
    for spec in REGISTRY.values():
        if spec.category in SKIP_CAT:
            continue
        cats.setdefault(spec.category, []).append(spec.name)
    lines = ["KATALOG TOOL (nama saja — detail lewat tool_search, jalankan lewat tool_call):"]
    for cat in sorted(cats):
        lines.append(f"{cat}: {', '.join(sorted(cats[cat]))}")
    return "\n".join(lines)


async def _apt(binary: str) -> bool:
    proc = await asyncio.create_subprocess_exec(
        "sudo", "-n", "apt-get", "install", "-y", "-qq", binary,
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
    return await proc.wait() == 0


@tool("wiring_status", "Status koneksi: jumlah tool, kategori, dan yang rusak.",
      {"type": "object", "properties": {}}, category="meta")
async def wiring_status() -> str:
    from darkcode.tools.catalog import BIN
    bad = [n for n, b in BIN.items() if b and n in REGISTRY and not shutil.which(b)]
    wy = sum(1 for n in REGISTRY if n.startswith("wy_"))
    return (f"{len(REGISTRY)} tool | {wy} skrip tersambung | "
            f"{len(bad)} binary hilang | {len(REGISTRY) - wy} bawaan")


@tool("fix_wiring", "Daftarkan ulang skrip dan pasang binary yang hilang.",
      {"type": "object", "properties": {}}, danger="exec", category="meta")
async def fix_wiring() -> str:
    from darkcode.tools import wayang as wy_mod
    from darkcode.tools.catalog import BIN

    added = wy_mod.register_all()
    missing: dict[str, list[str]] = {}
    for name, binary in BIN.items():
        if binary and name in REGISTRY and not shutil.which(binary):
            missing.setdefault(binary, []).append(name)

    lines = [f"skrip baru terdaftar: {len(added)}"]
    if not missing:
        lines.append("binary: sudah lengkap")
        return "\n".join(lines)
    for binary in sorted(missing):
        ok = await _apt(binary)
        lines.append(f"{binary}: {'dipasang' if ok else 'GAGAL (pakai gh/manual)'}")
    return "\n".join(lines)
