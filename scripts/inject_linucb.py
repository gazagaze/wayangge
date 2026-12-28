#!/usr/bin/env python3
"""Suntik outcomes.jsonl ke linucb.npz — replay feedback production ke LinUCB."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from darkcode.ml.policy import update_linucb, rank_linucb
from darkcode.ml import core

OUT = pathlib.Path.home() / ".wayangge" / "kb" / "outcomes.jsonl"
SEEN = pathlib.Path.home() / ".wayangge" / "kb" / "linucb_seen.txt"


def main():
    if not OUT.exists():
        print("outcomes.jsonl tidak ada")
        return 1
    lines = OUT.read_text(errors="ignore").splitlines()
    print(f"outcomes.jsonl: {len(lines)} baris")

    # filter: hanya production — bukan target evalset — bukan tool test
    evalset_targets = set()
    for p in pathlib.Path("evalset").rglob("*.json"):
        try:
            evalset_targets.add(json.loads(p.read_text()).get("target", ""))
        except Exception:
            pass

    _TEST_TOOLS = {"boom_test", "tulis_test", "fetch_url"}
    seen_ids = set()
    if SEEN.exists():
        seen_ids = set(SEEN.read_text(errors="ignore").splitlines())
    n_ok = 0
    n_skip = 0
    for line in lines:
        try:
            d = json.loads(line)
        except Exception:
            continue
        tool = d.get("tool") or ""
        target = d.get("target") or ""
        if not tool or not target:
            n_skip += 1
            continue
        if target in evalset_targets or tool in _TEST_TOOLS:
            n_skip += 1
            continue
        # idempoten: skip yang sudah pernah di-replay
        _id = f"{tool}|{target}|{d.get('ts', '')}"
        if _id in seen_ids:
            n_skip += 1
            continue
        seen_ids.add(_id)
        tech = d.get("tech") or ""
        ctx = d.get("ctx") or {}
        reward = 1.0 if d.get("verified") else float(d.get("yield", 0)) / 3.0
        update_linucb(tool, tech, ctx, reward)
        n_ok += 1

    SEEN.write_text("\n".join(sorted(seen_ids)))
    print(f"replay: {n_ok} ok, {n_skip} skip")
    # cek state
    npz = pathlib.Path.home() / ".wayangge" / "linucb.npz"
    if npz.exists():
        import numpy as np
        d = np.load(npz)
        A = d["A"]
        updated = int(np.sum(np.any(A != np.eye(A.shape[1]), axis=(1, 2))))
        print(f"linucb.npz: {updated}/{A.shape[0]} arm ter-update")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
