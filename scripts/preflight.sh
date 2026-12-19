#!/usr/bin/env bash
set -u
declare -A FB=(
  [subjack]="dig CNAME + body-match"
  [dnsx]="dig +short CNAME"
  [katana]="curl + grep href"
  [hakrawler]="curl + grep href"
  [gf]="grep -E pola param"
  [anew]="sort -u"
  [qsreplace]="sed loop"
  [dalfox]="payload manual + verify.sh"
)
miss=0
for t in "${!FB[@]}"; do
  command -v "$t" >/dev/null 2>&1 || { echo "MISSING $t -> ${FB[$t]}"; miss=$((miss+1)); }
done
echo "---"; echo "hilang: $miss"
[ "$miss" -gt 0 ] && echo "stage terkait WAJIB degrade, jangan 127"
exit 0
