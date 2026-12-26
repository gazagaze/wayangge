#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
case "$U" in *FUZZ*) ;; *) U="${U%/}?q=FUZZ" ;; esac
while read -r P; do
  E=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=""))' "$P")
  B=$(curl -sk -m 20 "${U//FUZZ/$E}" 2>/dev/null)
  if grep -qE '1\+1|SUM\(1' <<<"$B"; then echo "CSV $P"; else echo "-    $P"; fi
done <<'EOF'
=1+1
@SUM(1+1)
+1+1
-1+1
EOF
