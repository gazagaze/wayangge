#!/usr/bin/env bash
set +e
U="${1%/}"
for f in config HEAD packed-refs; do
  c=$(curl -sk -o /tmp/.xp -w '%{http_code}' --max-time 12 "$U/.git/$f")
  [ "$c" = 200 ] && grep -qE '\[core\]|^ref:' /tmp/.xp && echo "HIT .git/$f $c"
done
