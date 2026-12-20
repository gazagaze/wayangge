#!/usr/bin/env bash
# fuzz.sh <url> [param] — fuzz parameter/path dengan payload umum
set -euo pipefail
URL="${1:-}"; PARAM="${2:-}"
[ -z "$URL" ] && { echo "usage: fuzz.sh <url> [param]"; exit 2; }
BASE="${URL%%\?*}"
if [ -n "$PARAM" ]; then
  for p in "../" "../../" "....//" "%2e%2e%2f" "'" "\"" "<" ">" "|" ";" "&" "=" "%00"; do
    curl -sS -o /dev/null -w "%{http_code} $p\n" --max-time 8 \
      "$BASE?$PARAM=$p" 2>/dev/null || true
  done
else
  for p in admin login api graphql swagger .git .env backup backup.zip config.php; do
    curl -sS -o /dev/null -w "%{http_code} /$p\n" --max-time 8 \
      "$BASE/$p" 2>/dev/null || true
  done
fi
