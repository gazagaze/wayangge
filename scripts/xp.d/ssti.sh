#!/usr/bin/env bash
set -u; U=${1:?url-FUZZ}
while read -r P; do
  E=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=""))' "$P")
  B=$(curl -sk -m 20 "${U//FUZZ/$E}")
  grep -qE '>49<|\b49\b' <<< "$B" && echo "SSTI $P" || echo "-    $P"
done < scripts/payloads/ssti.txt
