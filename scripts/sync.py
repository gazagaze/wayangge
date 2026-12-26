#!/usr/bin/env python3
"""sync.py push|pull — idempoten lewat uid hash. Baca .env lokal."""
import hashlib
import json
import os
import pathlib
import sys
import time

import httpx

ROOT = pathlib.Path(__file__).resolve().parents[1]
env = ROOT / ".env"
if env.exists():
    for line in env.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

U = os.getenv("SUPABASE_URL", "").rstrip("/")
K = os.getenv("SUPABASE_SERVICE_KEY", "")
KB = pathlib.Path.home() / ".wayangge" / "kb"
H = {"apikey": K, "Authorization": f"Bearer {K}", "Content-Type": "application/json"}

def _post(table, rows, conflict):
    if not rows:
        return 0
    r = httpx.post(f"{U}/rest/v1/{table}?on_conflict={conflict}",
                   headers={**H, "Prefer": "resolution=merge-duplicates"},
                   json=rows, timeout=60)
    if r.status_code >= 300:
        print(table, r.status_code, r.text[:200]); return 0
    return len(rows)

def push():
    f = KB / "outcomes.jsonl"
    if not (U and K and f.exists()):
        print("env atau outcomes kosong"); return 1
    rows, n = [], 0
    for line in f.read_text().splitlines():
        try:
            r = json.loads(line)
        except Exception:
            continue
        r["uid"] = hashlib.sha1(line.encode()).hexdigest()[:32]
        rows.append(r)
        if len(rows) >= 200:
            n += _post("outcome", rows, "uid"); rows = []
    n += _post("outcome", rows, "uid")
    print("outcome terkirim:", n); return 0

def pull():
    if not (U and K):
        print("SUPABASE_URL atau SUPABASE_SERVICE_KEY kosong")
        return 1
    response = httpx.get(f"{U}/rest/v1/arm?select=*", headers=H, timeout=60)
    if response.status_code >= 300:
        print(response.status_code, response.text[:200])
        return 1
    rows = response.json()
    if not isinstance(rows, list):
        print("respons arm tidak valid")
        return 1

    sys.path.insert(0, str(ROOT))
    from darkcode.ml import core

    now = time.time()
    with core.write_lock():
        core._init_db_locked()
        c = core.db()
        try:
            c.execute("BEGIN IMMEDIATE")
            for row in rows:
                try:
                    tool, bucket = str(row["tool"]), str(row["bucket"])
                    a, b, n = float(row["a"]), float(row["b"]), int(row["n"])
                    if not tool or not bucket or a < 0 or b < 0 or n < 0:
                        continue
                except (KeyError, TypeError, ValueError):
                    continue
                c.execute(
                    "INSERT INTO arm(tool,bucket,a,b,n,kind,updated_at) "
                    "VALUES(?,?,?,?,?,'tech',?) ON CONFLICT(tool,bucket) DO UPDATE SET "
                    "a=excluded.a,b=excluded.b,n=excluded.n,kind='tech',updated_at=excluded.updated_at",
                    (tool, bucket, a, b, n, now),
                )
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()
    print("arm ditarik:", len(rows))
    return 0

if __name__ == "__main__":
    cmd = sys.argv[1:2]
    sys.exit(push() if cmd == ["push"] else pull() if cmd == ["pull"] else (print("push|pull") or 1))
