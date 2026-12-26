#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
J='Content-Type: application/json'
for N in 10 50 100 500 1000 2000; do
  P=$(python3 -c "import json;print(json.dumps([{'jsonrpc':'2.0','id':i,'method':'eth_chainId','params':[]} for i in range($N)]))")
  R=$(curl -sk -m $((N / 40 + 20)) -w '\n%{http_code}' -X POST -H "$J" -d "$P" "$U" 2>/dev/null)
  CODE=${R##*$'\n'}; BODY=${R%$'\n'*}
  OKN=$(grep -o '"result"' <<<"$BODY" | wc -l)
  ERRN=$(grep -o '"error"' <<<"$BODY" | wc -l)
  if [ "$OKN" -ge "$N" ]; then
    echo "RPC-BATCH n=$N result=$OKN error=$ERRN PENUH (http $CODE)"; echo "$BODY" > "$L/rpc-batch-$N.json"
  elif [ "$OKN" -gt 0 ]; then
    echo "RPC-BATCH n=$N result=$OKN error=$ERRN PARSIAL (http $CODE)"; echo "$BODY" > "$L/rpc-batch-$N.json"
  else
    echo "-    n=$N result=0 error=$ERRN http=$CODE :: ${BODY:0:90}"
  fi
done
