"""Jalankan rantai tool pilihan bandit untuk satu target, dengan batas waktu."""
from __future__ import annotations

import asyncio
import time

from darkcode.agent import target as T
from darkcode.ml import core, evidence
from darkcode.tools import mlbridge
from darkcode.tools.base import REGISTRY, get_ctx, registry, tool

SEV = ("critical", "high", "medium", "low", "info")


async def _satu(nama: str, args: dict, tmo: float) -> str:
    try:
        return await asyncio.wait_for(registry.call(nama, args), tmo)
    except TimeoutError:
        return f"(timeout {tmo:.0f}s)"
    except Exception as e:
        return f"ERROR: {type(e).__name__}: {e}"


@tool("chain_run", "Jalankan n tool teratas menurut bandit ke target, berbatas waktu per tool.",
      {"type": "object", "properties": {
          "tech": {"type": "string"}, "n": {"type": "integer"},
          "tmo": {"type": "number"}, "url": {"type": "string"}}},
      danger="exec", category="meta")
async def chain_run(tech: str = "", n: int = 5, tmo: float = 45.0, url: str = "") -> str:
    ctx = get_ctx()
    tech = tech or getattr(ctx, "tech", "") or T.current()
    sudah = getattr(ctx, "_paksa", None)
    if sudah is None:
        sudah = set()
        ctx._paksa = sudah
    batas = time.monotonic() + max(tmo * n, tmo)
    baris: list[str] = []
    jalan = 0
    for nama in mlbridge._urut(tech, max(n * 2, n)):
        if jalan >= n or time.monotonic() > batas:
            break
        if nama in sudah:
            continue
        args = mlbridge._isi_arg(nama)
        if args is None:
            continue
        if url and "url" in (REGISTRY[nama].schema.get("properties") or {}):
            args["url"] = url
        sudah.add(nama)
        jalan += 1
        out = await _satu(nama, args, tmo)
        nilai, terverifikasi = evidence.classify(nama, out, 0)
        core.record(nama, tech, 0, nilai, target=T.current(), verified=terverifikasi)
        tanda = "KENA" if terverifikasi else ("-" if nilai else "kosong")
        baris.append(f"[{tanda}] {nama}  ({len(out)}b)")
        if terverifikasi:
            from darkcode.tools.evidence import _save
            await _save(f"{nama} {tech}", args, out[:1500], tanda, T.current())
    return "\n".join(baris) or "(tidak ada tool yang cocok)"


@tool("verify_finding", "Uji ulang satu temuan dengan payload divariasikan, pastikan bukan kebetulan.",
      {"type": "object", "properties": {
          "tool": {"type": "string"}, "args": {"type": "object"}}},
      danger="exec", category="meta")
async def verify_finding(tool: str, args: dict | None = None) -> str:
    if tool not in REGISTRY:
        return f"ERROR: tool '{tool}' tidak ada"
    dasar = dict(args or {})
    kunci = next((k for k, v in dasar.items() if isinstance(v, str)), "")
    hasil = []
    for ubah in ("", "'", "%00"):
        a = dict(dasar)
        if kunci:
            a[kunci] = str(dasar[kunci]) + ubah
        out = await _satu(tool, a, 40.0)
        nilai, ver = evidence.classify(tool, out, 0)
        hasil.append(f"{kunci or '-'}+{ubah or 'asli'}: nilai={nilai} ver={ver} ({len(out)}b)")
    stabil = len({h.split('ver=')[1][:5] for h in hasil}) == 1
    return ("STABIL\n" if stabil else "BERUBAH (cek manual)\n") + "\n".join(hasil)
