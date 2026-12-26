#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
J='Content-Type: application/json'
while read -r M; do
  R=$(curl -sk -m 10 -X POST -H "$J" -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"$M\",\"params\":[]}" "$U" 2>/dev/null)
  V=$(python3 - "$R" <<'PY'
import json, sys
try:
    d = json.loads(sys.argv[1])
except Exception:
    print("MISS"); raise SystemExit
e = d.get("error") or {}
m = str(e.get("message", "")).lower()
bad = e.get("code") == -32601 or "not supported" in m or "method not found" in m or "does not exist" in m
print("MISS" if bad else "HIT")
PY
)
  if [ "$V" = HIT ]; then echo "RPC $M -> ${R:0:170}"; echo "$R" >> "$L/rpc-methods.txt"
  else echo "-    $M"; fi
done <<'EOF'
web3_clientVersion
web3_sha3
net_version
net_peerCount
net_listening
eth_syncing
eth_accounts
eth_coinbase
eth_mining
eth_hashrate
eth_protocolVersion
txpool_status
txpool_content
eth_gasPrice
eth_chainId
EOF
