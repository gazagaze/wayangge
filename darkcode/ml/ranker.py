"""Ranker linear ringan, dilatih pairwise dari outcomes berperingkat. Tanpa torch."""
from __future__ import annotations
import json, math, pathlib

W = pathlib.Path.home() / ".wayangge" / "kb" / "ranker.json"
FITUR = ("af_tech", "fase_dini", "punya_verify", "pernah_menang", "jarak_kelas", "biaya")
LR = 0.05
EPOCH = 40


def _muat() -> dict:
    try:
        return json.loads(W.read_text())
    except Exception:
        return {}


def _simpan(b: dict) -> None:
    try:
        W.parent.mkdir(parents=True, exist_ok=True)
        W.write_text(json.dumps(b))
    except OSError:
        pass


def skor(b: dict, f: dict) -> float:
    return sum(b.get(k, 0.0) * float(f.get(k, 0.0)) for k in FITUR)


def latih(pasangan: list[tuple[dict, dict]]) -> dict:
    b = _muat()
    for _ in range(EPOCH):
        for a, c in pasangan:
            d = skor(b, a) - skor(b, c)
            g = 1.0 / (1.0 + math.exp(min(max(d, -30), 30)))
            for k in FITUR:
                b[k] = b.get(k, 0.0) + LR * g * (float(a.get(k, 0.0)) - float(c.get(k, 0.0)))
    _simpan(b)
    return b


def urut(kandidat: list[tuple[str, dict]]) -> list[str]:
    b = _muat()
    if not b:
        return [n for n, _ in kandidat]
    return [n for n, _ in sorted(kandidat, key=lambda x: -skor(b, x[1]))]


def status() -> str:
    b = _muat()
    if not b:
        return "ranker: belum dilatih"
    return "ranker: " + ", ".join(f"{k}={v:.3f}" for k, v in sorted(b.items(), key=lambda x: -x[1])[:4])
