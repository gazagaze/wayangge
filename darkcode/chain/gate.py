"""gate.py - gerbang bukti rantai penuh.

Aturan: satu teknik hanya TERBUKTI kalau ada artefak bukti yang bisa dibaca ulang
(request + respons/jejak), bukan sekadar exit 0 atau teks yang mirip payload.
"""
from __future__ import annotations

import json
import pathlib
import re
from dataclasses import dataclass, field

from darkcode.chain.catalog import KATALOG_BY_NAMA


@dataclass
class Bukti:
    tek: str
    artefak: str          # path file bukti
    ringkas: str = ""     # satu baris yang bisa dibaca manusia
    ulang: int = 0        # berapa kali bisa direproduksi
    sah: bool = False
    alasan: str = ""


def _ada(p: pathlib.Path) -> bool:
    try:
        return p.is_file() and p.stat().st_size > 0
    except OSError:
        return False


def _penanda(bukti: tuple[str, ...]) -> list[str]:
    """Ambil penanda konkret dari deskripsi bukti.

    'isi file lokal terbaca (mis. root:x:0)' -> ['root:x:0', 'file lokal terbaca']
    Kalimat penjelas panjang dibuang; yang dicocokkan adalah token teknis.
    """
    out: list[str] = []
    for k in bukti:
        for bagian in re.split(r"[|/]", k.replace("(", "|").replace(")", "|")):
            bagian = bagian.strip().lower()
            if bagian.startswith("mis."):
                bagian = bagian[4:].strip()
            if not bagian:
                continue
            if len(bagian) > 3 and not bagian.startswith(("dump ", "isi ")):
                out.append(bagian)
    return out


def nilai(b: Bukti, whitebox: bool = False) -> Bukti:
    """Tentukan sah/tidaknya satu bukti terhadap syarat katalog."""
    t = KATALOG_BY_NAMA.get(b.tek)
    if t is None:
        b.alasan = "teknik tidak ada di katalog"
        return b
    if not t.blackbox and not whitebox:
        b.alasan = "whitebox-only, dilewati di black box"
        return b
    p = pathlib.Path(b.artefak).expanduser()
    if not _ada(p):
        b.alasan = "artefak bukti tidak ada/kosong"
        return b
    isi = p.read_text(errors="replace")[:8000].lower()
    penanda = _penanda(t.bukti)
    cocok = [k for k in penanda if k in isi]
    if penanda and not cocok:
        b.alasan = f"isi tidak memuat penanda bukti: {', '.join(penanda[:4])}"
        return b
    if b.ulang < 1:
        b.alasan = "tidak ada reproduksi kedua"
        return b
    b.sah = True
    b.alasan = "bukti sah" + (f" ({', '.join(cocok)})" if cocok else "")
    b.ringkas = b.ringkas or isi.strip().splitlines()[0][:120]
    return b


def rantai_penuh(bukti: list[Bukti], whitebox: bool = False) -> dict:
    """Nilai satu set bukti: apakah membentuk rantai penuh (recon -> dampak tinggi)?"""
    hasil = [nilai(b, whitebox) for b in bukti]
    sah = [b for b in hasil if b.sah]
    dampak = max((KATALOG_BY_NAMA[b.tek].dampak for b in sah), default=0)
    kategori = {KATALOG_BY_NAMA[b.tek].kategori for b in sah}
    penuh = len(sah) >= 3 and dampak >= 4 and {"recon", "web"} <= kategori
    return {
        "penuh": penuh,
        "jumlah_sah": len(sah),
        "dampak_maks": dampak,
        "kategori": sorted(kategori),
        "bukti": [
            {"tek": b.tek, "sah": b.sah, "alasan": b.alasan, "ringkas": b.ringkas}
            for b in hasil
        ],
    }
