#!/usr/bin/env bash
# Recon lab wrapper. Usage: lab_recon.sh <lab-host> [ports]
set -euo pipefail
HOST="${1:-dvwa.co.uk}"
PORTS="${2:-80,443,8080,8000}"
OUTDIR="${WY_LAB_OUT:-$HOME/.wayangge/lab/runs/$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUTDIR"
echo "[lab_recon] host=$HOST ports=$PORTS out=$OUTDIR"
nmap -sV -Pn -p "$PORTS" "$HOST" -oN "$OUTDIR/nmap.txt" || true
httpx -u "http://$HOST" -u "https://$HOST" -silent -o "$OUTDIR/httpx.txt" || true
echo "[lab_recon] done -> $OUTDIR"
