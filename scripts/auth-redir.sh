#!/usr/bin/env bash
set -u
H=https://delenappsimulator.acpt.delen.lu
for v in "https://evil.ota/" "//evil.ota/" "/foo" "https://evil.ota/%2F..%2F" "@evil.ota/"; do
  u=$(curl -s -o /dev/null -w '%{redirect_url}' -G "$H/.auth/login/aad" --data-urlencode "post_login_redirect_url=$v")
  printf 'login  %-28s -> %s\n' "$v" "$(printf '%s' "$u" | grep -o 'state=[^&]*' || echo 'state:KOSONG')"
done
for v in "https://evil.ota/" "//evil.ota/"; do
  u=$(curl -s -o /dev/null -w '%{redirect_url}' -G "$H/.auth/logout" --data-urlencode "post_logout_redirect_uri=$v")
  printf 'logout %-28s -> %s\n' "$v" "$u"
done
