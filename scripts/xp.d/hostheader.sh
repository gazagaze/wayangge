#!/usr/bin/env bash
set -u; U=${1:?url}
for hv in "Host: evil.ota" "X-Forwarded-Host: evil.ota" "X-Forwarded-For: 127.0.0.1" "X-Original-URL: /admin"; do
  R=$(curl -sk -m 15 -H "$hv" -A 'Mozilla/5.0' -w '\n%{http_code}' "$U")
  C=${R##*$'\n'}; B=${R%$'\n'*}
  printf '%-30s code=%s pantul=%s\n' "$hv" "$C" "$(printf '%s' "$B" | grep -c 'evil.ota')"
done
