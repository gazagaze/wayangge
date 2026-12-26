#!/usr/bin/env bash
# alive.sh <url> [jeda] -> exit 0 hidup, 1 mati (5xx/000 3x)
U=${1:?url}; W=${2:-20}; bad=0
for i in 1 2 3; do
  C=$(curl -sk -m 12 -o /dev/null -w '%{http_code}' -A 'Mozilla/5.0' "$U" 2>/dev/null || echo 000)
  case "$C" in 5*|000) bad=$((bad+1)); printf 'cek%s %s ' "$i" "$C" ;; *) printf 'cek%s %s HIDUP\n' "$i" "$C"; exit 0 ;; esac
  [ "$i" -lt 3 ] && sleep "$W"
done
echo; exit 1
