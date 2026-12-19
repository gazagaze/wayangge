#!/usr/bin/env bash
set -u; U=${1:?url}; T=${2:?token}
for v in "Authorization: Bearer $T" "Authorization: $T" "Cookie: token=$T" "X-Auth-Token: $T"; do
  printf '%-18s %s\n' "${v%%:*}" "$(curl -sk -m 15 -H "$v" -o /dev/null -w '%{http_code}/%{size_download}' "$U")"
done
printf '%-18s %s\n' "query" "$(curl -sk -m 15 -o /dev/null -w '%{http_code}/%{size_download}' "$U?token=$T")"
printf '%-18s %s\n' "noauth" "$(curl -sk -m 15 -o /dev/null -w '%{http_code}/%{size_download}' "$U")"
