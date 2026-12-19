#!/usr/bin/env bash
set +e
U="$1"
n=$(echo "$U" | grep -oE '[0-9]+' | tail -1)
[ -z "$n" ] && { echo "butuh id numerik"; exit 1; }
a=$(curl -sk --max-time 12 "${U/$n/$((n+1))}" | sha256sum | cut -d' ' -f1)
b=$(curl -sk --max-time 12 "$U" | sha256sum | cut -d' ' -f1)
[ "$a" != "$b" ] && echo "HIT id beda -> body beda"
