#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
for E in /otp /api/otp /login/otp /2fa /api/2fa /auth/otp /v1/otp/verify /api/v1/otp; do
  R=$(curl -sk -m 15 -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{"code":"000000"}' "${U%/}$E" 2>/dev/null)
  case "$R" in 200|400|401|422) echo "OTP $E -> $R" ;; *) echo "-    $E ($R)" ;; esac
done
