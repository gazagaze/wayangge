#!/usr/bin/env python3
"""Create an unassessed proof record; never execute PoCs or contact targets."""
import datetime
import json
import pathlib
import re
import sys
import uuid

if len(sys.argv) != 4:
    raise SystemExit("Pakai: proof.py <teknik> <url> <hit.json>")

tek = sys.argv[1].strip().lower()
url = sys.argv[2].strip()
hit = pathlib.Path(sys.argv[3])

if not tek or not url:
    raise SystemExit("TOLAK: teknik atau URL kosong")

try:
    raw_input = hit.read_text(encoding="utf-8", errors="replace")
except OSError:
    raise SystemExit("TOLAK: file bukti tidak bisa dibaca")

try:
    data = json.loads(raw_input)
except ValueError:
    data = None

if isinstance(data, dict):
    response = str(data.get("out") or "").strip()
elif data is None:
    response = raw_input.strip()
else:
    raise SystemExit("TOLAK: format bukti tidak valid")
if len(response) < 8:
    raise SystemExit("TOLAK: respons kosong atau terlalu pendek")

markers = (
    r"VERIFIED|RENTAN|PROVIDER=|NXDOMAIN|LFI |SSRF |SSTI |CRLF |"
    r"RCE |EXEC|DIALOG|Set-Cookie:ota|ACAO"
)
marker_match = bool(re.search(markers, response, re.I))

out_dir = pathlib.Path("/tmp/wy/proof")
out_dir.mkdir(parents=True, exist_ok=True)

record = {
    "tek": tek,
    "url": url,
    "request_url": url,
    "severity": "unassessed",
    "impact_assessed": False,
    "verification_status": "unassessed",
    "ts": datetime.datetime.now().isoformat(timespec="seconds"),
    "response": response[:2500],
    "raw": str(hit),
    "marker_match": marker_match,
    "source": "local_hit_file"
}

while True:
    output = out_dir / f"{re.sub(r'[^a-z0-9_-]', '_', tek)}-{uuid.uuid4().hex}.json"
    try:
        with output.open("x", encoding="utf-8") as f:
            json.dump(record, f, indent=2, ensure_ascii=False)
            f.write("\n")
        break
    except FileExistsError:
        continue

print(output)
print("STATUS: UNASSESSED — belum ada verifikasi independen atau penilaian dampak")
