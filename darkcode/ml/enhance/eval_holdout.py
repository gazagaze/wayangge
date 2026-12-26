"""Evaluasi ranker ke evalset/holdout. Jalankan: python -m darkcode.ml.enhance.eval_holdout"""
from __future__ import annotations

import json
import pathlib
import sys

from darkcode.ml import core

HOLDOUT = pathlib.Path(__file__).resolve().parents[3] / "evalset" / "holdout"


def _tech_of(case: dict) -> str:
    tech = case.get("tech") or []
    if isinstance(tech, list):
        return " ".join(str(t) for t in tech)
    return str(tech)


def evaluate(k: int = 5, seed: int = 7, ctx: dict | None = None) -> dict:
    cases = []
    hits = 0
    n = 0
    for path in sorted(HOLDOUT.glob("*.json")):
        try:
            case = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        n += 1
        tech = _tech_of(case)
        expect = set(case.get("expect") or [])
        ranked = core.rank(tech, k, ctx=ctx, seed=seed)
        top = set(ranked[:k])
        hit = bool(expect & top)
        hits += int(hit)
        cases.append({
            "file": path.name,
            "target": case.get("target"),
            "tech": tech,
            "expect": sorted(expect),
            "ranked": ranked,
            "hit_at_k": hit,
            "first_hit_rank": next(
                (i + 1 for i, t in enumerate(ranked) if t in expect), None
            ),
        })
    return {
        "k": k,
        "seed": seed,
        "n": n,
        "hits": hits,
        "hit_rate": (hits / n) if n else 0.0,
        "cases": cases,
    }


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    k = int(argv[0]) if argv else 5
    out = evaluate(k=k)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"\nhit@{out['k']} = {out['hit_rate']:.2%} ({out['hits']}/{out['n']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
