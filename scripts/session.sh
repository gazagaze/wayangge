#!/usr/bin/env bash
# session.sh init <url> | token <url> | login <url> <fuser> <fpass> <user> <pass> | cfg
set -u; J=/tmp/wy/jar.txt; C=/tmp/wy/curl.cfg; mkdir -p /tmp/wy
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
case "${1:-cfg}" in
init) curl -sk -m 15 -A "$UA" -c "$J" -b "$J" -o /tmp/wy/s0.html "${2:?url}"; echo "jar: $(grep -c . "$J" 2>/dev/null || echo 0) cookie" ;;
token) B=$(curl -sk -m 15 -A "$UA" -c "$J" -b "$J" "${2:?url}")
       T=$(printf '%s' "$B" | grep -oiE 'name="(_?csrf[^"]*|__requestverificationtoken|authenticity_token)"[^>]*value="[^"]+"' | grep -oE 'value="[^"]+"' | head -1 | cut -d'"' -f2)
       TK=$(printf '%s' "$B" | grep -oE '"token"\s*:\s*"[^"]+"' | head -1 | cut -d'"' -f4)
       : > "$C"; grep -qE '^[^#]' "$J" 2>/dev/null && echo "cookie = \"$J\"" >> "$C"
       [ -n "${T:-}" ] && echo "header = \"X-CSRF-Token: $T\"" >> "$C"
       [ -n "${TK:-}" ] && echo "header = \"X-XSRF-TOKEN: $TK\"" >> "$C"
       echo "cfg: $C ($(grep -c . "$C" 2>/dev/null || echo 0) baris)" ;;
login) U=${2:?url}; FU=${3:?field-user}; FP=${4:?field-pass}; NU=${5:?user}; NP=${6:?pass}
       bash "$0" init "$U" >/dev/null
       T=$(curl -sk -m 15 -A "$UA" -c "$J" -b "$J" "$U" | grep -oE 'name="__RequestVerificationToken"[^>]*value="[^"]+"' | grep -oE 'value="[^"]+"' | cut -d'"' -f2)
       ST=$(curl -sk -m 20 -A "$UA" -c "$J" -b "$J" -X POST --data-urlencode "$FU=$NU" --data-urlencode "$FP=$NP" \
         ${T:+--data-urlencode "__RequestVerificationToken=$T"} -o /tmp/wy/login.html -w '%{http_code}' "$U")
       echo "form-login: $ST"
       if [ "$ST" = "405" ] || [ "$ST" = "404" ] || [ "$ST" = "000" ]; then
         echo "form ditolak -> lewat browser"
         python3 scripts/bxlogin.py "$U" "$FU" "$FP" "$NU" "$NP" && cp /tmp/wy/bxjar.txt "$J"
       fi
       bash "$0" token "$U" ;;
cfg) [ -f "$C" ] && echo "$C" || echo /dev/null ;;
esac
