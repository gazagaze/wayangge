#!/usr/bin/env bash
set -u
D="$(cd "$(dirname "$0")" && pwd)"
PY="$D/.venv/bin/python"; [ -x "$PY" ] || PY=python3
case "${1:-}" in
  shots) mkdir -p "$D/shots"; httpx -l "$2" -ss -silent -o "$D/shots/" >/dev/null 2>&1 || true
         "$PY" "$D/triage_shot.py" "$D/shots" --open ;;
  idor)  katana -list "$2" -jc -d 3 -kf all -silent > "$D/urls_$$.txt"
         "$PY" "$D/idor_rank.py" "$D/urls_$$.txt" --out "$D/cand_$$.txt" ;;
  *) echo "pakai: ml.sh shots live.txt | ml.sh idor live.txt" ;;
esac
