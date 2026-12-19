#!/usr/bin/env bash
set -u; U=${1:?url}
while IFS= read -r P; do
  C=$(curl -sk -m 20 -X POST -H 'Content-Type: application/json' --data-raw "$P" -o /dev/null -w '%{http_code}/%{size_download}' "$U")
  echo "$C  $P"
done < scripts/payloads/nosql.txt
