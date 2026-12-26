#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
for E in /wp-json/wp/v2/users /wp-json/ /xmlrpc.php /wp-login.php "/?rest_route=/wp/v2/users" /readme.html; do
  B=$(curl -sk -m 15 "${U%/}$E" 2>/dev/null)
  if grep -qiE '"slug"|wp-json|xmlrpc|WordPress|wp-content' <<<"$B"; then
    echo "WP $E"; echo "$B" > "$L/wp-$(date +%H%M%S).txt"
  else echo "-    $E"; fi
done
