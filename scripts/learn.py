#!/usr/bin/env python3
import datetime
import json
import pathlib
import sys

SK = pathlib.Path.home()/".wayangge"/"skills"; SK.mkdir(parents=True, exist_ok=True)
KB = pathlib.Path.home()/".wayangge"/"kb.jsonl"
tool, y, win = sys.argv[1], int(sys.argv[2]), sys.argv[3]; losers = sys.argv[4:]
p = SK/f"{tool}.json"; d = json.loads(p.read_text()) if p.exists() else {"tool": tool, "v": 0, "yield_avg": 0, "dead_args": []}
if y > 0:
    d["best_args"] = win; d["yield_avg"] = round((d.get("yield_avg", 0)+y)/2, 1)
    d["dead_args"] = sorted({*d.get("dead_args", []), *[l for l in losers if l != win]})[:8]
d["v"] = d.get("v", 0)+1; d["last"] = datetime.date.today().isoformat(); p.write_text(json.dumps(d))
with KB.open("a") as f: f.write(json.dumps({"ts": datetime.datetime.now().isoformat(timespec="seconds"), "tool": tool, "yield": y, "win": win})+"\n")
print(f"{tool} v{d['v']}")
