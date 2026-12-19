#!/usr/bin/env bash
set -u; U=${1:?base-url}
for p in swagger.json openapi.json swagger/v1/swagger.json api-docs v2/api-docs v3/api-docs .well-known/openapi.json; do
  C=$(curl -sk -m 15 -o /tmp/sw.json -w '%{http_code}/%{size_download}' "$U/$p")
  echo "$C  /$p"
  grep -q '"paths"' /tmp/sw.json 2>/dev/null && { echo "  -> PATHS: $(grep -o '"\/[^"]*"' /tmp/sw.json | wc -l)"; cp /tmp/sw.json ${WY_LOOT:-${WY_T:-/tmp/delen}/loot}/swagger-$(date +%H%M%S).json; }
done
