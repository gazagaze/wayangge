#!/usr/bin/env python3
"""Convert findings.jsonl into linked, non-overwriting proof records."""
import hashlib
import json
import pathlib
import re
import uuid

FJ = pathlib.Path.home() / ".wayangge/findings.jsonl"
OUT = pathlib.Path("/tmp/wy/proof")
OUT.mkdir(parents=True, exist_ok=True)

if not FJ.is_file():
    raise SystemExit("findings.jsonl kosong")

def fingerprint(tek, url, response):
    raw = "\0".join((tek, url, response)).encode("utf-8", "replace")
    return hashlib.sha256(raw).hexdigest()

known = set()
for path in OUT.glob("*.json"):
    try:
        item = json.loads(path.read_text(encoding="utf-8"))
        known.add(fingerprint(
            str(item.get("tek") or "").strip().lower(),
            str(item.get("url") or "").strip(),
            str(item.get("response") or "").strip()
        ))
    except (OSError, ValueError, TypeError):
        continue

written = 0
duplicates = 0
invalid = 0

for line in FJ.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]:
    try:
        data = json.loads(line)
        if not isinstance(data, dict):
            invalid += 1
            continue

        tek = str(data.get("type") or "").strip().lower()
        url = str(data.get("url") or "").strip()
        response = str(data.get("proof") or "").strip()

        if not tek or not url or not response or response in {"-", "?"}:
            invalid += 1
            continue

        digest = fingerprint(tek, url, response)
        if digest in known:
            duplicates += 1
            continue

        safe_tek = re.sub(r"[^a-z0-9_-]+", "_", tek)[:40] or "unknown"
        stem = f"{safe_tek}-{digest[:12]}-{uuid.uuid4().hex[:8]}"
        output = OUT / f"{stem}.json"

        record = {
            "tek": tek,
            "url": url,
            "severity": "unassessed",
            "impact_assessed": False,
            "verification_status": "unassessed",
            "request": url,
            "response": response,
            "ts": data.get("ts", "-"),
            "source": "findings.jsonl"
        }

        output.write_text(
            json.dumps(record, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8"
        )
        known.add(digest)
        written += 1

    except (OSError, ValueError, TypeError):
        invalid += 1

print(f"proof ditulis: {written}")
print(f"duplikat dilewati: {duplicates}")
print(f"record tidak valid: {invalid}")
