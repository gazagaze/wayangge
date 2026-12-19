#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
PY="$ROOT/.venv/bin/python"
[ -x "$PY" ] || { echo "venv rusak: $PY" >&2; exit 1; }
mkdir -p ${WY_T:-/tmp/delen}/bx ${WY_LOOT:-${WY_T:-/tmp/delen}/loot}

sub="${1:-}"
[ -n "$sub" ] || { echo "usage: run.sh <auth|spoof|redir|aad|recon|browse|fetch|js> <url> [...]"; exit 2; }
shift || true
url="${1:-}"
[ -n "$url" ] || { echo "url kosong"; exit 2; }
shift || true

case "$sub" in
  browse)
       if [ -z "${DISPLAY:-}" ] && command -v xvfb-run >/dev/null 2>&1; then
         xvfb-run -a "$PY" "$ROOT/scripts/browse.py" "$@"
       else
         "$PY" "$ROOT/scripts/browse.py" "$@"
       fi
       ;;
  fetch)
    exec "$PY" scripts/bx.py "$url" "$@" ;;
  js)
    expr="${1:-}"
    shift || true
    exec "$PY" scripts/bx.py "$url" --expr "$expr" "$@" ;;
  auth)
    user="${1:-}"; pass="${2:-}"
    [ -n "$user" ] || { echo "usage: run.sh auth <url> <user> <pass>"; exit 2; }
    curl -sS -i -u "$user:$pass" "$url" | head -60 ;;
  spoof)
    ip="${1:-127.0.0.1}"
    curl -sS -i -H "X-Forwarded-For: $ip" -H "X-Real-IP: $ip" \
      -H "X-Originating-IP: $ip" -H "X-Client-IP: $ip" "$url" | head -60 ;;
  redir)
    "$PY" scripts/bx.py "$url" >/dev/null
    "$PY" - "$url" <<'PY'
import json
import sys
from pathlib import Path

state = json.loads(Path("${WY_T:-/tmp/delen}/bx/state.json").read_text())
loc = (state.get("response_headers") or {}).get("location", "")
host = sys.argv[1].split("/")[2]
print(f"status={state['status']} location={loc or '-'}")
print("VERIF" if loc and host not in loc else "DUGAAN")
PY
    ;;
  aad)
    base="${url%/}"
    for path in /.well-known/openid-configuration /common/discovery/instance; do
      code=$(curl -sS -o ${WY_T:-/tmp/delen}/aad.json -w '%{http_code}' "$base$path" 2>/dev/null || true)
      echo "$path -> ${code:-000}"
    done
    head -c 400 ${WY_T:-/tmp/delen}/aad.json 2>/dev/null
    echo ;;
  recon)
    "$PY" scripts/bx.py "$url" >/dev/null
    for path in robots.txt sitemap.xml .git/HEAD .env security.txt; do
      printf '%-16s ' "$path"
      "$PY" scripts/bx.py "${url%/}/$path" | head -1
    done ;;
  *)
    echo "sub tidak dikenal: $sub"; exit 2 ;;
esac
