#!/usr/bin/env bash
set +e
U="$1"; D="${2:-{\"role\":\"admin\",\"isAdmin\":true,\"verified\":true}}"
r=$(curl -sk --max-time 12 -X PATCH -H 'Content-Type: application/json' -d "$D" "$U")
echo "$r" | grep -qiE '"(role|isadmin|admin)"' && echo "STATE field sensitif diterima"
echo "$r" | grep -qiE 'admin|true' && echo "HIT nilai privileged masuk"
