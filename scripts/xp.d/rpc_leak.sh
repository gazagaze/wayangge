#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
J='Content-Type: application/json'
while read -r D; do
  R=$(curl -sk -m 10 -X POST -H "$J" -d "$D" "$U" 2>/dev/null)
  if grep -qiE 'goroutine|panic|traceback|exception|java\.|at [a-z_]+\.[a-z_]+|internal|127\.0\.0\.1|localhost|/home/|/opt/' <<<"$R"; then
    echo "RPC-LEAK ${D:0:44} -> ${R:0:180}"; echo "$R" >> "$L/rpc-leak.txt"
  else echo "-    ${D:0:44}"; fi
done <<'EOF'
{"jsonrpc":"2.0"
{bad}
{"jsonrpc":"2.0","id":1,"method":"eth_call","params":["0x","latest"]}
{"jsonrpc":"2.0","id":1,"method":"eth_getBlockByNumber","params":["99999999999999999999",false]}
{"jsonrpc":"2.0","id":1,"method":"eth_getLogs","params":[{"fromBlock":"0x0"}]}
{"jsonrpc":"2.0","id":1,"method":"eth_getProof","params":["0x0",[],"latest"]}
EOF
