#!/usr/bin/env python3
import json
import pathlib
import re
import subprocess
import sys
import urllib.parse

u = sys.argv[1]; h = urllib.parse.urlsplit(u).netloc
cfg = subprocess.run(["python3", "scripts/creds.py", "cfg", h], check=False, capture_output=True, text=True).stdout.strip()
out = pathlib.Path("/tmp/wy/loot")/(re.sub(r"\W+", "_", u)[:60]+".jsonl"); out.parent.mkdir(parents=True, exist_ok=True)
n = 0
while u and n < 50:
    b = subprocess.run(["curl", "-sk", "-m", "25", "-K", cfg, u], check=False, capture_output=True, text=True).stdout
    with out.open("a") as f: f.write(b+"\n")
    n += 1
    try: j = json.loads(b)
    except Exception: break
    u = (j.get("next") or j.get("nextPage") or (j.get("links") or {}).get("next")) if isinstance(j, dict) else None
print(f"{n} halaman -> {out}")
