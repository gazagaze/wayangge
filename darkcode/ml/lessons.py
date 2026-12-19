"""Pengalaman mati/hidup per bucket, dari lessons.jsonl."""
from __future__ import annotations

import json
import pathlib

from darkcode.ml import core

K = pathlib.Path.home()/".wayangge"/"kb"/"lessons.jsonl"

def hint(tech: str = "") -> str:
    if not K.exists(): return ""
    bk = core.bucket(tech); hit, dead = set(), set()
    for line in K.read_text().splitlines()[-60:]:
        try: r = json.loads(line)
        except Exception: continue
        if bk not in r.get("tech", []): continue
        hit |= set(r.get("hit") or []); dead |= set(r.get("dead") or [])
    if not hit and not dead: return ""
    s = []
    if hit: s.append("dulu HIDUP di konteks ini: " + ", ".join(sorted(hit)))
    if dead: s.append("dulu MATI: " + ", ".join(sorted(dead)))
    qa = K.parent/"eval.jsonl"
    if qa.exists():
        key = bk if bk != "unknown" else tech
        hits = [json.loads(l)["q"] for l in qa.read_text().splitlines()
                if l.strip() and key in l.lower()][:3]
        if hits:
            s.append("catatan KB: " + "; ".join(hits))
    return "PENGALAMAN TARGET:\n" + "\n".join(s)
