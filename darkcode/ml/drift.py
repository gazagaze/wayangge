"""Pantau mutu: presisi top-5 terhadap yang benar-benar terverifikasi, per minggu."""
from __future__ import annotations
import json
import math, pathlib, time

O = pathlib.Path.home() / ".wayangge" / "kb" / "outcomes.jsonl"
S = pathlib.Path.home() / ".wayangge" / "kb" / "drift.json"
JENDELA = 7 * 86400


def hitung() -> dict:
    kini = time.time()
    per_minggu: dict[int, list[int]] = {}
    for line in O.read_text(errors="ignore").splitlines()[-100000:]:
        try:
            d = json.loads(line)
        except Exception:
            continue
        _t = d.get("ts")
        try:
            ts = float(_t)
        except (TypeError, ValueError):
            try:
                import datetime as _dt
                ts = _dt.datetime.fromisoformat(str(_t).replace("Z", "")).timestamp()
            except Exception:
                ts = kini
        minggu = int((kini - ts) // JENDELA)
        if minggu > 8:
            continue
        s = per_minggu.setdefault(minggu, [0, 0])
        s[0] += 1
        if d.get("verified"):
            s[1] += 1
    hasil = {str(k): round(v[1] / v[0], 4) for k, v in per_minggu.items() if v[0] >= 20}
    n_per = {str(k): v[0] for k, v in per_minggu.items() if v[0] >= 20}
    try:
        S.parent.mkdir(parents=True, exist_ok=True)
        S.write_text(json.dumps({"ts": kini, "per_minggu": hasil, "n_per_minggu": n_per}))
    except OSError:
        pass
    return hasil


def turun() -> bool:
    h = hitung()
    if "0" not in h or "1" not in h:
        return False
    p0, p1 = h["0"], h["1"]
    try:
        d = json.loads(S.read_text())
        n_map = d.get("n_per_minggu") or {}
    except Exception:
        n_map = {}
    n0 = int(n_map.get("0", 20))
    n1 = int(n_map.get("1", 20))
    if n0 < 5 or n1 < 5:
        return False  # sampel terlalu kecil — jangan klaim drift
    se = math.sqrt(p0*(1-p0)/n0 + p1*(1-p1)/n1)
    z = (p0 - p1) / se if se > 0 else 0.0
    return z < -1.96
