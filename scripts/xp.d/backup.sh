#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"; F=$L/$(date +%H%M%S)-$(basename "$U")
curl -sk -A 'Mozilla/5.0' "$U" -o "$F"; echo "saved $F ($(wc -c <"$F") B)"; file -b "$F"
case "$(file -b "$F")" in
  *Zip*) unzip -oq "$F" -d "$F.d" && trufflehog filesystem "$F.d" --only-verified 2>&1 | grep -iE 'found|verified' | head ;;
  *gzip*) gunzip -c "$F" > "$F.d"; head -c 400 "$F.d" ;;
  *) head -c 400 "$F" ;;
esac
