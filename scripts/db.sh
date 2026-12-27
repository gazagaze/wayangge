#!/usr/bin/env bash
set -uo pipefail
U=$(grep '^SUPABASE_URL=' .env | cut -d= -f2- | tr -d '"'"'"' \r')
K=$(grep '^SUPABASE_SERVICE_KEY=' .env | cut -d= -f2- | tr -d '"'"'"' \r')
[ -n "$U" ] && [ -n "$K" ] || { echo "SUPABASE_URL / SUPABASE_SERVICE_KEY kosong"; exit 2; }
H=(-H "apikey: $K" -H "Authorization: Bearer $K")
cmd=${1:-tables}; shift || true
case "$cmd" in
  tables)
    curl -sS "${H[@]}" "$U/rest/v1/" | python3 -c 'import json,sys;d=json.load(sys.stdin);print(chr(10).join(sorted(k.rsplit("/",1)[-1] for k in d.get("paths",{}))))' ;;
  q)
    t=${1:?tabel}; shift
    curl -sS "${H[@]}" "$U/rest/v1/$t?$*" ;;
  count)
    t=${1:?tabel}
    curl -sS -o /dev/null -w '%{http_code}' "${H[@]}" -H 'Prefer: count=exact' "$U/rest/v1/$t?select=*&limit=1" ;;
  sql)
    curl -sS "${H[@]}" -H 'Content-Type: application/json' -X POST -d "${1:?json}" "$U/rest/v1/rpc/${2:-exec_sql}" ;;
  *) echo "pakai: db tables | db q <tabel> <query> | db count <tabel> | db sql <json> [fn]" ;;
esac
