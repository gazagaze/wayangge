#!/usr/bin/env bash
set -u; U=${1:?url-FUZZ}
while read -r P; do
  curl -sk -m 20 -D - -o /dev/null "${U//FUZZ/$P}" | grep -qi '^set-cookie:.*ota=' && echo "CRLF $P" || echo "-    $P"
done < scripts/payloads/crlf.txt
