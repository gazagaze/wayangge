#!/usr/bin/env bash
set -u; U=${1:?url}
curl -sk -A 'Mozilla/5.0' "$U" | grep -oE 'href="[^"]+"' | sed 's/href="//; s/"$//' | sort -u | tee ${WY_LOOT:-${WY_T:-/tmp/delen}/loot}/$(date +%H%M%S)-listing.txt | head -40
