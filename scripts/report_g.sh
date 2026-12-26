#!/usr/bin/env bash
set -u
T="${1:-}"; [ -n "$T" ] || exit 0
H="${T#*://}"; H="${H%%/*}"
D="/mnt/g/wayangge/reports"; mkdir -p "$D" /mnt/g/wayangge/loot
TS="$(date +%Y%m%d-%H%M%S)"
F="$D/${H}-${TS}.md"
{
  echo "# Laporan — $H"; echo; echo "- waktu: $(date -Is)"; echo "- target: $T"
  echo "- mode: ${WY_MODE:-?}"; echo "- profile: ${WY_PROFILE:-?} model: ${DARKCODE_MODEL:-?}"
  echo; echo "## Temuan (findings.jsonl)"; echo '```json'
  grep -F "\"$H\"" ~/.wayangge/findings.jsonl 2>/dev/null | tail -100
  echo '```'; echo; echo "## State"; echo '```json'
  cat ~/.wayangge/state/"$H".json 2>/dev/null | head -400
  echo '```'; echo; echo "## Loot"
  find /tmp/wy/loot /tmp/delen -maxdepth 2 -newermt '-6 hours' 2>/dev/null | head -80
} > "$F"

# Laporan ringkas format Recon & Attack Report (kalau data tersedia)
if [ -f /tmp/wy/meta.json ] || [ -f /tmp/wy/claims.json ]; then
  printf '{"target":"%s","start":"%s"}\n' "$H" "$(date -Is)" > /tmp/wy/meta.json
  R3="$D/${H}-${TS}-ringkas.md"
  python3 scripts/report3.py /tmp/wy > "$R3" 2>/dev/null && echo "[laporan ringkas] $R3"
fi
cp -a "$F" "$D/" 2>/dev/null
echo "[laporan] $F"
