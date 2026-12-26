#!/usr/bin/env python3
"""Diagnosa kesehatan ML: sebaran arm, arm basi, tool kurang data, cakupan tech."""
from __future__ import annotations

import os
import sqlite3
import sys
import time
from pathlib import Path

KB = Path(os.environ.get("WY_KB", Path.home() / ".wayangge" / "kb"))
DB = KB / "ml.db"
BASi = 7 * 86400


def main() -> int:
    if not DB.exists():
        print(f"db tidak ada: {DB}")
        return 1
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    total = c.execute("SELECT COUNT(*) n FROM arm").fetchone()["n"]
    print(f"arm: {total}")
    if not total:
        return 0
    basi = c.execute("SELECT COUNT(*) n FROM arm WHERE last_seen < ?",
                     (time.time() - BASi,)).fetchone()["n"]
    print(f"arm basi (>7 hari): {basi} ({basi * 100 // total}%)")
    print("\ntool paling sering dipilih:")
    for r in c.execute("SELECT tool, SUM(n) n, ROUND(AVG(a/NULLIF(n,0)),3) win "
                       "FROM arm GROUP BY tool ORDER BY n DESC LIMIT 10"):
        print(f"  {r['tool']:<24} n={r['n']:<6} win={r['win']}")
    print("\ntool kurang data (n<5, tapi pernah dipilih):")
    for r in c.execute("SELECT tool, SUM(n) n FROM arm GROUP BY tool HAVING SUM(n) < 5 "
                       "ORDER BY n DESC LIMIT 10"):
        print(f"  {r['tool']:<24} n={r['n']}")
    print("\narm dengan win-rate terendah (n>=20):")
    for r in c.execute("SELECT tool, bucket, ROUND(a/NULLIF(n,0),3) win, n FROM arm "
                       "WHERE n >= 20 ORDER BY win ASC LIMIT 8"):
        print(f"  {r['tool']:<20} {r['bucket']:<28} win={r['win']} n={r['n']}")
    print("\ncakupan bucket:")
    for r in c.execute("SELECT bucket, COUNT(*) k FROM arm GROUP BY bucket "
                       "ORDER BY k DESC LIMIT 8"):
        print(f"  {r['bucket']:<28} {r['k']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
