#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
OK=0; LIM=0
for i in $(seq 1 20); do
  C=$(curl -sk -m 10 -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}' "$U" 2>/dev/null)
  case "$C" in 200) OK=$((OK+1));; 429|503) LIM=$((LIM+1));; esac
done
echo "RPC-RATE ok=$OK limited=$LIM dari 20"
[ "$LIM" -eq 0 ] && echo "RPC-RATE tanpa rate-limit = brute/enumerasi bebas"
