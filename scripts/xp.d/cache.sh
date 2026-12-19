#!/usr/bin/env bash
set -u; U=${1:?url}
for h in "X-Forwarded-Host: evil.ota" "X-Host: evil.ota" "X-Forwarded-Server: evil.ota"; do
  A=$(curl -sk -m 15 -H "$h" -o /dev/null -w '%{http_code}' "$U")
  B=$(curl -sk -m 15 -o /dev/null -w '%{http_code}' "$U")
  echo "$h anon=$B cache=$A"
  curl -sk -m 15 -H "$h" "$U" | grep -c 'evil.ota' | sed 's/^/  pantul: /'
done
