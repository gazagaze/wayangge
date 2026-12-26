#!/usr/bin/env bash
# sess.sh <url> [email] [pass] — coba bikin sesi sendiri, simpan cookie.
set -u
U="${1:?url}"; H="${U#*://}"; H="${H%%/*}"
D="$HOME/.wayangge/run/$H"; mkdir -p "$D"; J="$D/cookies.txt"
E="${2:-$(date +%s)@mailinator.com}"; P="${3:-Str0ng!pass$RANDOM}"
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"
c(){ curl -sk -A "$UA" -b "$J" -c "$J" --max-time 20 "$@"; }
echo "[sess] $U jar=$J"
for p in /api/register /register /signup /api/signup /api/v1/register /users; do
  code=$(c -o /tmp/sess.body -w '%{http_code}' -X POST -H 'Content-Type: application/json' \
    -d "{\"email\":\"$E\",\"password\":\"$P\",\"name\":\"ota\"}" "$U$p")
  echo "  POST $p -> $code $(head -c 120 /tmp/sess.body | tr -d '\n')"
  [ "$code" = 200 ] || [ "$code" = 201 ] && break
done
for p in /api/login /login /api/v1/login /auth; do
  code=$(c -o /tmp/sess.body -w '%{http_code}' -X POST -H 'Content-Type: application/json' \
    -d "{\"email\":\"$E\",\"password\":\"$P\"}" "$U$p")
  echo "  LOGIN $p -> $code"
  [ "$code" = 200 ] || [ "$code" = 201 ] && break
done
n=$(grep -vc '^#' "$J" 2>/dev/null || echo 0)
echo "[sess] cookie tersimpan: $n"
[ "$n" -gt 0 ] && grep -v '^#' "$J" | awk '{print "  "$6"="$7}'
