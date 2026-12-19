#!/usr/bin/env bash
set +e
b=$(curl -sk --max-time 20 "$1")
echo "$b" | grep -qE '<ListBucketResult|<EnumerationResults' && echo "HIT listing bucket"
echo "$b" | grep -qE '<Key>' && echo "STATE objek kebaca"
