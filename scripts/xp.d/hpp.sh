#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
B=$(curl -sk -m 15 -o /dev/null -w '%{size_download}' "$U" 2>/dev/null)
case "$U" in *\?*) SEP='&' ;; *) SEP='?' ;; esac
for Q in 'a=1' 'a=1&a=2' 'a=2&a=1' 'q=1&q=2' 'id=1&id=2' 'p=1&p=2'; do
  S2=$(curl -sk -m 15 -o /dev/null -w '%{size_download}' "${U%/}$SEP$Q" 2>/dev/null)
  if [ "$S2" != "$B" ]; then echo "HPP $Q ($B -> $S2)"; else echo "-    $Q"; fi
done
