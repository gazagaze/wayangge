"""plan.py - urutkan attack path dari katalog berdasarkan artefak yang tersedia."""
from __future__ import annotations

from dataclasses import dataclass, field

from darkcode.chain.catalog import KATALOG, Tek

BUKTI_MINIM = 5

_MODEL = None
def _muat_model():
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    try:
        import json, pathlib
        pp = pathlib.Path.home()/".wayangge"/"kb"/"plan_weights.json"
        _MODEL = json.loads(pp.read_text())
    except Exception:
        _MODEL = None
    return _MODEL


def _skor_model(t, n_norm=0.0):
    """Skor heuristik + hit_rate dari outcomes. None jika tidak ada hit_rate."""
    m = _muat_model()
    if not m:
        return None
    hr = m.get("hit_rate", {})
    if t.nama not in hr:
        return None
    _dibuka = 0
    try:
        from darkcode.chain.catalog import KATALOG as _KAT
        for _o in _KAT:
            if _o.nama == t.nama: continue
            if t.hasil and any(h in _o.butuh for h in t.hasil):
                _dibuka += 1
    except Exception:
        pass
    # heuristik + hit_rate (skala 0-10, tanpa normalisasi)
    _hr = float(hr.get(t.nama, 0.0))
    return (t.dampak * 2.0 - t.biaya * 0.5
            + min(_dibuka, 5) * 0.6
            + _hr * 3.0)


@dataclass
class Simpul:
    tek: Tek
    skor: float
    alasan: str
    dibuka: list[str] = field(default_factory=list)


def _tersedia(butuh: tuple[str, ...], punya: set[str]) -> bool:
    return all(b in punya for b in butuh)


def susun(punya: set[str], whitebox: bool = False,
          sudah: set[str] | None = None) -> list[Simpul]:
    """Urutkan teknik yang layak dijalankan berikutnya."""
    sudah = sudah or set()
    kandidat: list[Simpul] = []
    for t in KATALOG:
        if t.nama in sudah:
            continue
        if not t.blackbox and not whitebox:
            continue
        if not _tersedia(t.butuh, punya):
            continue
        dibuka = [o.nama for o in KATALOG if t.hasil and any(h in o.butuh for h in t.hasil)]
        skor_m = _skor_model(t, n_norm=0.0)
        if skor_m is not None:
            skor = skor_m
            alasan = "model"
        else:
            skor = t.dampak * 2.0 - t.biaya * 0.5 + min(len(dibuka), 5) * 0.6
            if not t.butuh:
                skor += 1.0
            alasan = "heuristik"
        if dibuka:
            alasan += f"; membuka {len(dibuka)} teknik"
        kandidat.append(Simpul(t, round(skor, 2), alasan, dibuka))
    kandidat.sort(key=lambda s: (-s.skor, s.tek.biaya, s.tek.nama))
    return kandidat


def path_ke(target_hasil: str, punya: set[str], whitebox: bool = False,
            max_langkah: int = 8) -> list[Simpul]:
    """Rantai menuju artefak target: BFS, biaya rendah lebih dulu."""
    from collections import deque

    awal = frozenset(punya)
    q = deque([(awal, [])])
    lihat = {awal}
    while q:
        state, jalan = q.popleft()
        if len(jalan) >= max_langkah:
            continue
        for s in susun(set(state), whitebox, sudah={x.tek.nama for x in jalan}):
            baru = set(state) | set(s.tek.hasil)
            if target_hasil in baru:
                return jalan + [s]
            fs = frozenset(baru)
            if fs not in lihat:
                lihat.add(fs)
                q.append((fs, jalan + [s]))
    return []


def longest_chain(punya: set[str], whitebox: bool = False) -> list[Simpul]:
    """Rantai terpanjang menuju dampak tertinggi (untuk bukti full chain)."""
    best: list[Simpul] = []
    for s in susun(punya, whitebox):
        if s.tek.dampak < 4:
            continue
        for target in s.tek.hasil:
            jalan = path_ke(target, punya, whitebox)
            if len(jalan) > len(best):
                best = jalan
    return best
