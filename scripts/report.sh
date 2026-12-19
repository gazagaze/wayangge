#!/usr/bin/env bash
# skrip bantu (belum ada deskripsi)
set -u; cd "$(dirname "$0")/.." || exit 1
D=${1:?dir-hasil}; mkdir -p reports
F=reports/$(basename "$D")-$(date +%Y%m%d-%H%M).md
python3 scripts/report.py "$D" > "$F.raw" 2>/dev/null
python3 - "$F.raw" "$F" <<'PY'
import re, sys
t = open(sys.argv[1], encoding="utf-8", errors="replace").read()
t = re.sub(r'(eyJ[\w-]{8})[\w.\-]+', r'\1…', t)
t = re.sub(r'(AIza[\w-]{6})[\w-]+', r'\1…', t)
t = re.sub(r'((?:AKIA|ghp_|sk_live_|xox[baprs]-)[\w-]{4})[\w-]+', r'\1…', t)
t = re.sub(r'((?i:pass|secret|token|key)\w*\s*[=:]\s*)\S{6,}', r'\1<redacted>', t)
open(sys.argv[2], "w").write(t)
PY
rm -f "$F.raw"
printf 'laporan: %s (%s baris)\n' "$F" "$(grep -c . "$F")"
