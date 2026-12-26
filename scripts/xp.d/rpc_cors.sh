#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
for O in 'https://evil.example' 'null'; do
  R=$(curl -sk -m 10 -D - -o /dev/null -X OPTIONS -H "Origin: $O" -H 'Access-Control-Request-Method: POST' -H 'Access-Control-Request-Headers: content-type' "$U" 2>/dev/null | tr -d '\r')
  A=$(grep -i 'access-control-allow-origin' <<<"$R" | head -1)
  C=$(grep -i 'access-control-allow-credentials' <<<"$R" | head -1)
  if [ -n "$A" ]; then
    echo "RPC-CORS origin=$O | $A | ${C:-tanpa-credentials}"
    echo "$R" >> "$L/rpc-cors.txt"
  else echo "-    origin=$O"; fi
done
