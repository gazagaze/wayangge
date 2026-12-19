#!/usr/bin/env bash
set -u; U=${1:?url}; H=$(curl -sk -A 'Mozilla/5.0' -D - -o /dev/null "$U")
if grep -qi 'x-frame-options' <<< "$H"; then echo "XFO: $(grep -i x-frame-options <<< "$H")"
elif grep -qi 'frame-ancestors' <<< "$H"; then echo "CSP: $(grep -i frame-ancestors <<< "$H")"
else echo "TIDAK ADA proteksi frame -> rentan"; bash scripts/poc.sh clickjack "$U" | tail -1; fi
