#!/usr/bin/env bash
set +e
h=$(curl -sk -D - -o /dev/null --max-time 12 -H 'Origin: https://evil.ota' "$1")
echo "$h" | grep -qi 'access-control-allow-origin: https://evil.ota' && echo "HIT ACAO reflect"
echo "$h" | grep -qiE 'access-control-allow-origin: \*' && echo "HIT ACAO wildcard"
echo "$h" | grep -qi 'access-control-allow-credentials: true' && echo "STATE kredensial diizinkan"
