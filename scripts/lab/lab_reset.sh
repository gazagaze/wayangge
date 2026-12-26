#!/usr/bin/env bash
# Reset DB lab buat iterasi training. Backup dulu, baru reset.
set -euo pipefail
DB="${WY_BANDIT_DB:-$HOME/.wayangge/kb/bandit.db}"
OUT="${WY_OUT:-$HOME/.wayangge/kb/outcomes.jsonl}"
STAMP="$(date +%Y%m%d-%H%M%S)"
BAK="$HOME/.wayangge/lab/backup-$STAMP"
mkdir -p "$BAK"
[ -f "$DB" ] && cp -p "$DB" "$BAK/"
[ -f "$OUT" ] && cp -p "$OUT" "$BAK/"
read -r -p "Reset bandit.db + outcomes.jsonl? (y/N) " a
[[ "$a" == "y" || "$a" == "Y" ]] || { echo "abort"; exit 1; }
rm -f "$DB" "$OUT"
echo "[lab_reset] cleared. backup di $BAK"
