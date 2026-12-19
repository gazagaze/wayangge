#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"; F=$L/$(date +%H%M%S)-redir
curl -sk -o /dev/null -w 'code:%{http_code} loc:%{redirect_url}\n' "$U" | tee "$F.txt"
printf '<meta http-equiv="refresh" content="0;url=%s">\n' "$U" > "$F.poc.html"
echo "poc: $F.poc.html | TERVERIF hanya kalau host loc != host target"
