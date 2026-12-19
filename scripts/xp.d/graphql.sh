#!/usr/bin/env bash
set -u; U=${1:?url}
Q='{"query":"{__schema{types{name kind fields{name}}}}"}'
B=$(curl -sk -m 25 -X POST -H 'Content-Type: application/json' --data-raw "$Q" "$U")
printf '%s' "$B" | head -c 600; echo
printf '%s' "$B" | python3 -c 'import json,sys;d=json.load(sys.stdin);t=d["data"]["__schema"]["types"];print("TIPE:",len(t))' 2>/dev/null
