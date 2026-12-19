#!/usr/bin/env bash
set -u; U=${1:?url-tanpa-param}
B=$(curl -sk -m 20 -o /dev/null -w '%{size_download}' "$U")
while read -r P; do
  S=$(curl -sk -m 20 -o /dev/null -w '%{size_download}' "$U?$P=ota1")
  [ "$S" != "$B" ] && echo "BEDA $P ($S vs $B)"
done < scripts/wordlists/params.txt
