#!/usr/bin/env bash
# Parallel recon+probe untuk lab. Usage: lab_parallel.sh <target> [workers]
set -euo pipefail
T="${1:?target, mis. http://dvwa.co.uk}"
W="${2:-4}"
OUT="${WY_LAB_OUT:-$HOME/.wayangge/lab/runs/$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT"
echo "[lab_parallel] target=$T workers=$W out=$OUT"

# Jalankan paralel — tiap command ke file sendiri, wait semua
probe() {
  local name="$1"; shift
  ( "$@" >"$OUT/$name.txt" 2>&1 || true ) &
}

probe httpx       httpx -u "$T" -silent -status-code -title
probe whatweb     whatweb -a 1 "$T"
probe header      curl -skI -m 10 "$T"
probe robots      curl -sk -m 10 "$T/robots.txt"
probe sitemap     curl -sk -m 10 "$T/sitemap.xml"
probe security    curl -sk -m 10 "$T/.well-known/security.txt"

wait
echo "[lab_parallel] selesai -> $OUT"
ls -la "$OUT"
