#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"; H=$L/$(date +%H%M%S)-csrf.hdr
B=$(curl -sk -A 'Mozilla/5.0' -D "$H" "$U")
echo "-- token field"; grep -oiE 'name="[^"]*(csrf|xsrf|token|authenticity)[^"]*"' <<< "$B" | sort -u || echo "  TIDAK ADA"
echo "-- cookie"; grep -i 'set-cookie' "$H" | sed -E 's/=[^;]+/=<redacted>/' || echo "  tidak ada"
grep -qi 'samesite=strict' "$H" || echo "  !! tidak ada SameSite=Strict"
grep -qi 'samesite=none' "$H" && echo "  !! SameSite=None (butuh Secure, rentan)"
echo "-- ACAO"; grep -i 'access-control-allow-origin' "$H" || echo "  tidak ada"
bash scripts/poc.sh csrf "$U" 2>/dev/null | tail -1
