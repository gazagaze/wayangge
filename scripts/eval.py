#!/usr/bin/env python3
"""eval.py — hit@1, hit@5, MRR, nDCG@5. Default evalset/dev."""
import argparse
import json
import math
import os
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from darkcode.ml import core

ALIAS = {"open_redirect": "redirect", "spoof": "api", "saml": "api", "gql": "graphql",
         "minio": "blob", "bucket": "blob", "listing": "fuzz"}


def _tech(e): 
    v = e.get("tech"); return v if isinstance(v, str) else ",".join(v or [])


def mrr(order, exp):
    for i, t in enumerate(order, 1):
        if t in exp: return 1.0/i
    return 0.0


def ndcg(order, exp, k=5):
    rel = [1 if t in exp else 0 for t in order[:k]]
    dcg = sum(r/math.log2(i+2) for i, r in enumerate(rel))
    ideal = sum(1/math.log2(i+2) for i in range(min(len(exp), k)))
    return dcg/ideal if ideal else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=40); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--dir", default="evalset/dev"); ap.add_argument("--mode", choices=["bandit", "prior", "ranker", "ranker_murni", "linucb"], default="bandit")
    ap.add_argument("--record", action="store_true"); ap.add_argument("--save", action="store_true")
    a = ap.parse_args()
    if a.save:
        os.environ["WY_BANDIT_DB"] = str(pathlib.Path(a.dir).resolve()/".."/"bandit-eval.db")
    files = sorted(pathlib.Path(a.dir).glob("*.json"))
    if not files: print("kosong:", a.dir, file=sys.stderr); return 1
    agg = []
    for f in files:
        e = json.loads(f.read_text()); exp = {ALIAS.get(x, x) for x in (e.get("expect") or e.get("expected") or [])}; ctx = e.get("ctx") or {}
        h1 = h5 = mr = nd = 0.0
        for i in range(a.n):
            if a.mode == "ranker":
                from darkcode.tools.mlbridge import urutan_teknik
                top = urutan_teknik(_tech(e), 5, ctx=ctx)
            elif a.mode == "ranker_murni":
                from darkcode.ml import ranker
                from darkcode.agent.kelas import KELAS, URUT_FASE
                from darkcode.ml.features import bucket as fbucket
                band = core.rank_prior(_tech(e), max(5 * 4, 5), ctx=ctx)
                b = fbucket(_tech(e), ctx)
                pasangan = []
                for t in band:
                    v = KELAS.get(t)
                    if v is None:
                        pasangan.append((t, {"af_tech": 0.0, "fase_dini": 0.0, "punya_verify": 0.0, "jarak_kelas": 0.0, "biaya": 0.0}))
                        continue
                    b_kelas = fbucket(" ".join(v.get("tech") or ()), ctx)
                    pasangan.append((t, {
                        "af_tech": 1.0 if b and b in (v.get("tech") or ()) else 0.0,
                        "fase_dini": 1.0 / (1 + URUT_FASE.get(v["phase"], 9)),
                        "punya_verify": 1.0 if v.get("verify") else 0.0,
                        "jarak_kelas": 1.0 if b == b_kelas else 0.0,
                        "biaya": 0.0}))
                top = ranker.urut(pasangan)[:5]
            elif a.mode == "linucb":
                from darkcode.ml.policy import rank_linucb
                rows = core._rows_for(_tech(e), ctx) if hasattr(core, "_rows_for") else {}
                top = rank_linucb(rows, 5, tech=_tech(e), ctx=ctx) if rows else core.rank(_tech(e), 5, ctx=ctx, seed=a.seed*100003+i)
            else:
                top = (core.rank_prior(_tech(e), 5, ctx=ctx) if a.mode == "prior"
                   else core.rank(_tech(e), 5, ctx=ctx, seed=a.seed*100003+i))
            h1 += 1.0 if top and top[0] in exp else 0.0
            h5 += len(set(top) & exp)/len(exp); mr += mrr(top, exp); nd += ndcg(top, exp)
            if a.record:
                import os as _os
                _os.environ["WY_OUTCOMES_EVAL"] = "1"
                for ri, cand in enumerate(top[:5]):
                    core.record(cand, _tech(e), 0, 1 if cand in exp else 0, target=e["target"], ctx=ctx)
        h1, h5, mr, nd = h1/a.n, h5/a.n, mr/a.n, nd/a.n
        agg.append((h5, nd, mr))
        print(f"{e['target']:<24} h@1={h1:.2f} h@5={h5:.2f} mrr={mr:.3f} ndcg={nd:.3f}")
    h5 = statistics.mean(x[0] for x in agg); nd = statistics.mean(x[1] for x in agg)
    score = 0.5*nd + 0.3*h5 + 0.2*statistics.mean(x[2] for x in agg)
    print(f"SKOR={score:.3f} ndcg={nd:.3f} n={a.n} mode={a.mode}")
    if a.save:
        (pathlib.Path.home()/".wayangge/kb/eval-score.json").write_text(json.dumps({"score": score}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
