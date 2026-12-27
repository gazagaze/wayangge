#!/usr/bin/env python3
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from darkcode.ml import core

c = sys.argv[1] if len(sys.argv) > 1 else "rank"
if c == "record": print(core.record(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6] if len(sys.argv) > 6 else ""))
elif c == "rank": print("\n".join(core.rank(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 5)))
elif c == "index": print("terindeks:", core.index())
elif c == "retrieve": print("\n".join(core.retrieve(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")))
elif c == "bucket": print(core.base_bucket(sys.argv[2]))
elif c == "show":
    core.init_db()
    c = core.db()
    try:
        rows = c.execute("SELECT tool,a,b,n FROM arm WHERE bucket=? ORDER BY (a/(a+b)) DESC", (core.base_bucket(sys.argv[2]),))
        for tool, a, b, n in rows:
            print(f"{tool:<12} win={a-1:.0f} lose={b-1:.0f} rate={(a-1)/(a+b-2) if a+b > 2 else 0:.2f}")
    finally:
        c.close()
elif c == "migrate":
    print("dimigrasi:", core.migrate())
elif c == "qa":
    f = pathlib.Path.home()/".wayangge/kb/eval.jsonl"
    for line in f.read_text().splitlines() if f.exists() else []:
        r = json.loads(line)
        if sys.argv[2].lower() in r["q"].lower(): print(r["q"], "->", r["want"])
elif c not in ("status", "train"):
    print("record|rank|index|retrieve|bucket|migrate|show|qa|status|train")


def _status() -> None:
    import json
    from darkcode.ml import drift, ranker
    from darkcode.ml import calib as cal
    d = {"ranker": ranker.status(), "layak": ranker.layak(),
         "drift": drift.hitung(), "terkalibrasi": len(cal.bangun())}
    print(json.dumps(d, indent=1))
    out = pathlib.Path.home() / ".wayangge" / "kb" / "ml-status.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d))


def _train() -> None:
    import runpy
    runpy.run_path(str(pathlib.Path(__file__).with_name("train_ranker.py")), run_name="__main__")


SUB = {"status": _status, "train": _train}

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] in SUB:
    SUB[sys.argv[1]]()
