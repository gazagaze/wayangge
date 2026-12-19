"""Antrean penahan: temuan yang ditahan, bukan dieksekusi sendiri."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

PATH = Path(os.getenv("WY_DETAIN") or (Path.home() / ".wayangge" / "detain.jsonl"))


def _rows() -> list[dict]:
    if not PATH.is_file():
        return []
    out = []
    for line in PATH.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _write(rows: list[dict]) -> None:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text("".join(json.dumps(r) + chr(10) for r in rows))


def hold(kind: str, target: str, reason: str, evidence: str = "",
         risk: str = "medium") -> dict:
    rows = _rows()
    rec = {"id": len(rows) + 1, "ts": time.strftime("%FT%T"), "kind": kind,
           "target": target, "reason": reason, "evidence": evidence,
           "risk": risk, "state": "ditahan"}
    rows.append(rec)
    _write(rows)
    return rec


def listing(state: str = "ditahan") -> list[dict]:
    return [r for r in _rows() if state == "*" or r["state"] == state]


def release(item_id: int, note: str = "") -> dict | None:
    rows = _rows()
    for rec in rows:
        if rec["id"] == item_id:
            rec["state"] = "dirilis"
            rec["note"] = note
            rec["released_at"] = time.strftime("%FT%T")
            _write(rows)
            return rec
    return None


def render(state: str = "ditahan") -> str:
    rows = listing(state)
    if not rows:
        return "(tidak ada yang ditahan)"
    return chr(10).join(
        f"#{r['id']} [{r['risk']}] {r['kind']} @ {r['target']} — {r['reason']}"
        + (f" | bukti: {r['evidence']}" if r["evidence"] else "")
        for r in rows
    )
