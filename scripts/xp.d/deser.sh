#!/usr/bin/env bash
set +e
for p in 'O:8:"stdClass":1:{s:1:"a";s:1:"b";}' 'rO0ABXNyAA==' 'a:1:{s:1:"a";s:1:"b";}'; do
  b=$(curl -sk --max-time 10 -X POST -H 'Content-Type: application/json' -d "\"$p\"" "$1")
  echo "$b" | grep -qiE 'unserializ|deserial|SerializationException|InvalidClass' && echo "HIT $p"
done
