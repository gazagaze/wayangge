#!/usr/bin/env bash
set -u; U=${1:?url}
sqlmap -u "$U" --batch --level 2 --risk 2 --smart --threads 4 2>&1 | grep -Ei 'parameter|injectable|back-end DBMS|Payload:' | head -20
