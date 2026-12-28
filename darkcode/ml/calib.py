"""Kalibrasi: peluang terverifikasi per tool, dengan penghalusan Laplace."""
from __future__ import annotations
import json, pathlib

O = pathlib.Path.home() / ".wayangge" / "kb" / "outcomes.jsonl"
C = pathlib.Path.home() / ".wayangge" / "kb" / "calib.json"
MIN_N = 12
V = pathlib.Path.home() / ".wayangge" / "kb" / "verified.jsonl"


def bangun() -> dict:
    stat: dict[str, list[int]] = {}
    for line in O.read_text(errors="ignore").splitlines()[-100000:]:
        try:
            d = json.loads(line)
        except Exception:
            continue
        n = d.get("tool") or ""
        if not n:
            continue
        s = stat.setdefault(n, [0, 0])
        s[0] += 1
        if d.get("verified"):
            s[1] += 1
    if V.exists():
        for line in V.read_text(errors="ignore").splitlines()[-20000:]:
            try:
                d = json.loads(line)
            except Exception:
                continue
            n = d.get("tool") or ""
            if not n:
                continue
            s2 = stat.setdefault(n, [0, 0])
            s2[0] += 1
            s2[1] += 1
    hasil = {k: round((v[1] + 10.0 * 0.15) / (v[0] + 10.0), 4) for k, v in stat.items() if v[0] >= MIN_N}
    try:
        C.parent.mkdir(parents=True, exist_ok=True)
        C.write_text(json.dumps(hasil))
    except OSError:
        pass
    return hasil


def p(tool: str) -> float | None:
    try:
        d = json.loads(C.read_text())
    except Exception:
        return None
    return d.get(tool)


def urut(kandidat: list[str]) -> list[str]:
    d = {}
    try:
        d = json.loads(C.read_text())
    except Exception:
        return kandidat
    return sorted(kandidat, key=lambda t: -(d.get(t, 0.15)))
