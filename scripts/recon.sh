#!/usr/bin/env bash
set -u
D="${1:?domain}"
O="${2:-${WY_T:-/tmp/delen}/$D}"
mkdir -p "$O"
for i in 1 2 3; do
  curl -sf --max-time 60 "https://crt.sh/?q=%25.$D&output=json" -o "$O/crt.json" && [ -s "$O/crt.json" ] && break
  sleep $((i*10))
done
if [ ! -s "$O/crt.json" ]; then
  curl -sf "https://api.certspotter.com/v1/issuances?domain=$D&include_subdomains=true&expand=dns_names" -o "$O/cs.json" \
    && .venv/bin/python -c "import json,sys;d=json.load(open('$O/cs.json'));print('\n'.join(sorted({n for i in d for n in i['dns_names']})))" > "$O/cs.txt"
fi
curl -s --max-time 60 "https://api.hackertarget.com/hostsearch/?q=$D" -o "$O/ht.txt"
sleep 6
echo "crt=$( [ -s "$O/crt.json" ] && echo ada || echo kosong ) cs=$( [ -s "$O/cs.txt" ] && echo ada || echo kosong ) ht=$(wc -l < "$O/ht.txt" 2>/dev/null || echo 0)"
