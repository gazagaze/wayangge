#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
missing=0
for doc in AGENTS.md memory.md; do
  [ -f "$doc" ] || { echo "HILANG: $doc"; missing=1; continue; }
  while read -r path; do
    [ -e "$path" ] || { echo "MISSING: $path (di $doc)"; missing=1; }
  done < <(grep -oE '(scripts|darkcode|tests)/[A-Za-z0-9_./-]+' "$doc" | sed 's/[.,:;)]*$//' | sort -u)
done
[ "$missing" -eq 0 ] && echo "memcheck: ok"
exit "$missing"
