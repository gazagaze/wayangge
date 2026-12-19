#!/usr/bin/env bash
# auto.sh <domain> [--yes] — recon -> route -> chain -> loot -> laporan
set -u; cd "$(dirname "$0")/.." || exit 1
D=${1:?domain}; YES=${2:-}; T=/tmp/$D; mkdir -p "$T/loot"
subfinder -d "$D" -silent > "$T/all.txt" 2>/dev/null
curl -sk "https://crt.sh/?q=%25.$D&output=json" | python3 -c 'import json,sys;d=json.load(sys.stdin);[print(n) for r in d for n in r["name_value"].split("\n")]' 2>/dev/null | sort -u >> "$T/all.txt"
sort -u "$T/all.txt" -o "$T/all.txt"; echo "sub: $(wc -l <"$T/all.txt")"
httpx -l "$T/all.txt" -silent -sc -title -td -o "$T/live.txt" 2>/dev/null
cut -d' ' -f1 "$T/live.txt" | grep -E '^https?://' | sort -u > "$T/live_urls.txt"; echo "live: $(wc -l <"$T/live_urls.txt")"
sudo naabu -list "$T/all.txt" -top-ports 1000 -rate 1000 -silent -o "$T/ports.txt" 2>/dev/null
: > "$T/q.txt"
while read -r U; do
  echo "git_exposure $U" >> "$T/q.txt"; echo "env_exposure $U" >> "$T/q.txt"
  echo "backup_file $U" >> "$T/q.txt"; echo "cors $U" >> "$T/q.txt"
done < "$T/live_urls.txt"
bash scripts/chain.sh "$T/q.txt" $YES
grep -h . "$T/loot"/* 2>/dev/null | head -200 > "$T/loot/_index.txt"
python3 scripts/report.py "$T" > "reports/$D-$(date +%Y%m%d-%H%M).md"
echo "laporan: reports/$D-$(date +%Y%m%d-%H%M).md"
