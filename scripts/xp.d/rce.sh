#!/usr/bin/env bash
set +e
U="${1%/}"
for p in "/actuator/env" "/actuator/heapdump" "/script" "/?cmd=id" "/cgi-bin/test.cgi"; do
  b=$(curl -sk --max-time 12 "$U$p")
  echo "$b" | grep -qE 'java.version|"activeProfiles"|uid=0|Jenkins' && echo "HIT $p"
done
