#!/usr/bin/env bash
set -u; U=${1:?url}
for m in GET POST PUT PATCH DELETE OPTIONS TRACE HEAD; do
  printf '%-8s %s\n' "$m" "$(curl -sk -m 15 -X "$m" -o /dev/null -w '%{http_code}/%{size_download}' "$U")"
done
for o in "X-HTTP-Method-Override: PUT" "X-Method-Override: PUT" "X-Original-URL: /" "X-Rewrite-URL: /"; do
  printf '%-30s %s\n' "$o" "$(curl -sk -m 15 -H "$o" -o /dev/null -w '%{http_code}/%{size_download}' "$U")"
done
