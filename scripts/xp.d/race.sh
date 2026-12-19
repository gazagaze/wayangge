#!/usr/bin/env bash
set +e
U="$1"; D="${2:-}"
for i in 1 2 3; do curl -sk --max-time 15 -X POST ${D:+-d "$D"} -o /tmp/.r$i -w "%{http_code}\n" "$U" & done
wait
h=$(sha256sum /tmp/.r1 /tmp/.r2 /tmp/.r3 | cut -d' ' -f1 | sort -u | wc -l)
[ "$h" -gt 1 ] && echo "STATE $h respons beda dari 3 tembakan paralel"
