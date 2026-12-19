#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
H=$(curl -sk -m 15 -D - -o /dev/null "$U")
grep -qiE 'cloudflare|akamai|imperva|sucuri|f5|big-ip|barracuda|aws.?waf' <<< "$H" && echo "WAF: $(grep -ioE 'cloudflare|akamai|imperva|sucuri|big-ip|aws.?waf' <<< "$H" | head -1)"
for i in 1 2 3 4 5 6 7 8 9 10; do curl -sk -m 10 -o /dev/null -w '%{http_code} ' "$U"; done; echo
echo "429/403 di tengah = rate limit aktif"
