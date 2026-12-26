#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
A=$(curl -sk -m 15 -D - -o /dev/null "$U" 2>/dev/null | grep -i '^set-cookie:' | head -1)
for E in /login /api/login /signin /auth/login; do
  B=$(curl -sk -m 15 -D - -o /dev/null -X POST -H 'Content-Type: application/json' -d '{"email":"test@example.com","password":"x"}' "${U%/}$E" 2>/dev/null | grep -i '^set-cookie:' | head -1)
  if [ -n "$B" ]; then echo "SESSION $E -> $B"; else echo "-    $E"; fi
done
[ -n "$A" ] && echo "SESSION cookie awal: $A"
