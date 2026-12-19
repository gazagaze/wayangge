#!/usr/bin/env bash
set +e
t=$(curl -sk -o /dev/null -w '%{time_total}' --max-time 12 -H 'Transfer-Encoding: chunked' \
  -H 'Content-Length: 4' --data-binary $'5c\r\nGPOST / HTTP/1.1\r\n\r\n0\r\n\r\n' "$1")
awk -v t="$t" 'BEGIN{exit !(t>4)}' && echo "HIT indikasi CL.TE (timeout $t)"
c=$(curl -sk -o /dev/null -w '%{http_code}' --max-time 8 -X POST -H 'Transfer-Encoding: chunked' \
  -H 'Content-Length: 6' --data-binary $'0\r\n\r\nG' "$1")
[ "$c" != 400 ] && [ "$c" != 501 ] && echo "STATE TE diterima ($c)"
