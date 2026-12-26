#!/usr/bin/env python3
"""idor_rank URLS.txt [--hdr 'K: V'] [--limit 15] [--max 300] [--rate 4] [--out cand.txt]"""
import argparse
import random
import re
import sys
import time
import urllib.parse as up
import uuid

import numpy as np
import requests
from sentence_transformers import SentenceTransformer

HINT = re.compile(r"(^|_)(id|uid|user|account|tenant|org|order|invoice|txn|transaction|doc|file|pid|sid|no|ref)$", re.IGNORECASE)
UUIDRE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("urls"); ap.add_argument("--hdr", action="append", default=[])
    ap.add_argument("--limit", type=int, default=15); ap.add_argument("--max", type=int, default=300)
    ap.add_argument("--rate", type=float, default=4.0); ap.add_argument("--out", default="cand.txt")
    a = ap.parse_args()
    hdrs = dict(h.split(": ", 1) for h in a.hdr)
    seen, cand = set(), []
    for line in open(a.urls):
        u = line.strip()
        if not u or "?" not in u: continue
        p = up.urlsplit(u)
        for k, v in up.parse_qsl(p.query, keep_blank_values=True):
            key = (p.netloc + p.path, k)
            if key in seen: continue
            seen.add(key)
            if HINT.search(k) or v.isdigit() or UUIDRE.match(v):
                cand.append((p.netloc, p.scheme, p.path, k, v, p.query))
    cand = cand[: a.max]
    if not cand: sys.exit("tidak ada param kandidat")
    print(f"{len(cand)} endpoint/param kandidat", file=sys.stderr)
    m = SentenceTransformer("BAAI/bge-small-en-v1.5")
    s = requests.Session(); s.verify = False; s.headers.update(hdrs)
    s.headers.setdefault("User-Agent", "Mozilla/5.0")
    import urllib3; urllib3.disable_warnings()
    gap = 1.0 / a.rate
    out = open(a.out, "w")
    for n, (host, scheme, path, k, base, oq) in enumerate(cand, 1):
        if UUIDRE.match(base):
            vals = [base] + [str(uuid.uuid4()) for _ in range(a.limit - 1)]
        elif base.isdigit():
            vals = [base] + [str(random.randint(1, 99999)) for _ in range(a.limit - 1)]
        else:
            vals = [base] + ["1", "2", "null", "test", "admin"]
        bodies, codes, used = [], [], []
        for v in vals:
            q = dict(up.parse_qsl(oq, keep_blank_values=True)); q[k] = v
            try:
                r = s.get(f"{scheme}://{host}{path}", params=q, timeout=10, allow_redirects=False)
                bodies.append(r.text[:4000]); codes.append(r.status_code); used.append(v)
            except Exception: pass
            time.sleep(gap)
        if len(bodies) < 4: continue
        E = m.encode(bodies, normalize_embeddings=True)
        d = 1 - (E @ E.mean(0))
        modal = max(set(codes), key=codes.count)
        score = d + np.array([0.35 if c != modal else 0.0 for c in codes])
        print(f"\n[{n}/{len(cand)}] {k}  {path}", file=sys.stderr)
        for i in np.argsort(-score)[:3]:
            line = f"{score[i]:.3f} {codes[i]} len={len(bodies[i])} {scheme}://{host}{path}?{k}={used[i]}"
            print("  " + line, file=sys.stderr); out.write(line + "\n")
        out.flush()
    print(f"\n-> {a.out}", file=sys.stderr)

if __name__ == "__main__": main()
