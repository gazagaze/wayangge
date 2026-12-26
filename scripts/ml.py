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
else: print("record|rank|index|retrieve|bucket|migrate|show|qa")
