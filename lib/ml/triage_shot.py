#!/usr/bin/env python3
"""triage_shot SHOTDIR [--thr 0.22] [--csv out.csv] [--open]"""
import argparse
import csv
import glob
import os
import sys

import numpy as np
from PIL import Image
from sentence_transformers import SentenceTransformer

LABELS = ["admin dashboard","grafana","jenkins","phpmyadmin","gitlab","kibana",
 "kubernetes dashboard","swagger api docs","spring boot actuator","default nginx page",
 "apache default page","wordpress admin","jupyter notebook","rabbitmq management",
 "sonarqube","minio console","elasticsearch head","login form","error page 404",
 "directory listing","file upload form","graphql playground","webmail","tomcat manager"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shotdir"); ap.add_argument("--csv", default="triage.csv")
    ap.add_argument("--thr", type=float, default=0.22); ap.add_argument("--open", action="store_true")
    a = ap.parse_args()
    files = sorted(sum([glob.glob(os.path.join(a.shotdir, e)) for e in ("*.png","*.jpg","*.jpeg")], []))
    if not files: sys.exit("kosong: " + a.shotdir)
    m = SentenceTransformer("clip-ViT-B-32")
    T = m.encode(LABELS, normalize_embeddings=True, batch_size=32, convert_to_numpy=True)
    emb, rows = [], []
    for i in range(0, len(files), 32):
        batch, keep = [], []
        for f in files[i:i+32]:
            try: batch.append(Image.open(f).convert("RGB")); keep.append(f)
            except Exception: pass
        if not batch: continue
        E = m.encode(batch, normalize_embeddings=True, convert_to_numpy=True)
        s = (100 * E @ T.T)
        s = np.exp(s - s.max(1, keepdims=True)); s /= s.sum(1, keepdims=True)
        emb.append(E)
        for f, sc in zip(keep, s):
            top = int(sc.argmax()); rows.append([f, LABELS[top], float(sc[top]), ""])
        print(f"  {min(i+32,len(files))}/{len(files)}", file=sys.stderr, end="\r")
    if not rows: sys.exit("tidak ada gambar terbaca")
    emb = np.vstack(emb)
    hit = [i for i, r in enumerate(rows) if r[2] >= a.thr]
    miss = [i for i, r in enumerate(rows) if r[2] < a.thr]
    if len(miss) >= 5:
        import hdbscan
        lab = hdbscan.HDBSCAN(min_cluster_size=max(3, len(miss)//40)).fit_predict(emb[miss])
        for j, i in enumerate(miss):
            rows[i][1] = "?" if lab[j] < 0 else f"cluster_{lab[j]}"
            rows[i][3] = int(lab[j])
    with open(a.csv, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["file","label","score","cluster"]); w.writerows(rows)
    hit.sort(key=lambda i: -rows[i][2])
    print(f"\n{len(hit)} hit / {len(files)} total  -> {a.csv}")
    for i in hit:
        print(f"  {rows[i][2]:.2f}  {rows[i][1]:22s} {rows[i][0]}")
        if a.open: os.system(f'xdg-open "{rows[i][0]}" >/dev/null 2>&1 &')
    cl = {}
    for r in rows:
        if r[1].startswith("cluster_"): cl[r[1]] = cl.get(r[1], 0) + 1
    for k, v in sorted(cl.items(), key=lambda x: -x[1])[:10]: print(f"  [klaster] {k}: {v}")

if __name__ == "__main__": main()
