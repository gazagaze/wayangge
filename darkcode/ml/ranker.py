"""Ranker linear: regulasi L2, normalisasi fitur, gerbang mutu berbasis NDCG."""
from __future__ import annotations

import json
import random
import math
import pathlib

W = pathlib.Path.home() / ".wayangge" / "kb" / "ranker.json"
M = pathlib.Path.home() / ".wayangge" / "kb" / "ranker.meta.json"
FITUR = ("af_tech", "fase_dini", "punya_verify", "jarak_kelas", "biaya")
LR = 0.05
EPOCH = 40
L2 = 0.002
AMBANG_NDCG = 0.60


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


def meta() -> dict:
    try:
        return json.loads(M.read_text())
    except Exception:
        return {}


def _meta_tulis(d: dict) -> None:
    try:
        M.parent.mkdir(parents=True, exist_ok=True)
        M.write_text(json.dumps(d))
    except OSError:
        pass


def normal(f: dict) -> dict:
    """Skala fitur ke 0..1 supaya bobot sebanding."""
    out = dict(f)
    out["fase_dini"] = float(f.get("fase_dini") or 0.0)
    for k in ("af_tech", "punya_verify", "jarak_kelas"):
        out[k] = min(max(float(f.get(k) or 0.0), 0.0), 1.0)
    out["biaya"] = min(float(f.get("biaya") or 0.0), 1.0)
    return out


def skor(b: dict, f: dict) -> float:
    f = normal(f)
    return sum(b.get(k, 0.0) * f.get(k, 0.0) for k in FITUR)


def latih(pasangan: list[tuple[dict, dict]], holdout_ratio: float = 0.2) -> dict:
    b = _muat()
    ps = list(pasangan)
    rng = random.Random(42)
    rng.shuffle(ps)
    n_hold = max(1, int(len(ps) * holdout_ratio)) if len(ps) > 4 else 0
    train, hold = ps[n_hold:], ps[:n_hold]
    for _ in range(EPOCH):
        for a, c in train:
            a, c = normal(a), normal(c)
            d = skor(b, a) - skor(b, c) - 0.1
            g = 1.0 / (1.0 + math.exp(min(max(d, -30), 30)))
            for k in FITUR:
                b[k] = b.get(k, 0.0) + LR * (g * (a.get(k, 0.0) - c.get(k, 0.0)) - L2 * b.get(k, 0.0))
    # evaluasi holdout -> set meta ndcg_holdout
    nd = []
    for a, c in hold:
        ranked = sorted([("a", a), ("c", c)], key=lambda x: -skor(b, x[1]))
        nd.append(ndcg([n for n, _ in ranked], {"a"}, k=2))
    m = meta()
    m["ndcg_holdout"] = round(sum(nd) / len(nd), 4) if nd else 0.0
    _meta_tulis(m)
    # af_tech negatif = korelasi terbalik di data production — clip ke 0
    if b.get("af_tech", 0.0) < 0:
        b["af_tech"] = 0.0
    _simpan(b)
    return b


def urut(kandidat: list[tuple[str, dict]]) -> list[str]:
    b = _muat()
    if not b:
        return [n for n, _ in kandidat]
    return [n for n, _ in sorted(kandidat, key=lambda x: -skor(b, x[1]))]


def ndcg(urut_hasil: list[str], benar: set[str], k: int = 5) -> float:
    dcg = sum(1.0 / math.log2(i + 2) for i, n in enumerate(urut_hasil[:k]) if n in benar)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(min(len(benar), k)))
    return dcg / idcg if idcg else 0.0


def layak() -> bool:
    b = _muat()
    if not b:
        return False
    aktif = sum(1 for k in ("af_tech", "fase_dini", "punya_verify") if abs(b.get(k, 0.0)) > 1e-3)
    if aktif < 2:
        return False
    m = meta()
    if float(m.get("ndcg_holdout") or 0.0) < AMBANG_NDCG:
        return False
    # cek skor eval vs prior — kalau ranker lebih buruk, jangan aktif
    ev = m.get("eval_score")
    pr = m.get("prior_score")
    if ev is None or pr is None:
        return False  # tidak tahu — jangan aktifkan ranker
    return float(ev) >= float(pr)


def status() -> str:
    b = _muat()
    if not b:
        return "ranker: belum dilatih"
    m = meta()
    return (f"ranker: ndcg_holdout={m.get('ndcg_holdout', 0):.3f} "
            f"layak={layak()} " + ", ".join(f"{k}={v:.3f}" for k, v in sorted(b.items(), key=lambda x: -x[1])[:4]))
