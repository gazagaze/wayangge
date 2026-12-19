#!/usr/bin/env bash
set +e
U="${1%/}"
for f in .env .env.local .env.prod .env.dev .env.example; do
  c=$(curl -sk -o /tmp/.xp -w '%{http_code}' --max-time 12 "$U/$f")
  [ "$c" = 200 ] && grep -qE '=|KEY|SECRET' /tmp/.xp && echo "HIT $f $c"
done
