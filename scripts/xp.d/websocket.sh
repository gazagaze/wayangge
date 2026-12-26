#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
for E in /ws /websocket /socket.io/?EIO=4\&transport=websocket /graphql /live; do
  R=$(curl -sk -m 12 -i -N -H "Connection: Upgrade" -H "Upgrade: websocket" -H "Sec-WebSocket-Version: 13" -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" -H "Origin: https://evil.example" "${U%/}$E" 2>/dev/null | head -1)
  if grep -q 101 <<<"$R"; then echo "WEBSOCKET $E -> $R"; else echo "-    $E"; fi
done
