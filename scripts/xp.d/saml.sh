#!/usr/bin/env bash
set -u; U=${1:?url}; L=${WY_LOOT:-${WY_T:-/tmp/delen}/loot}; mkdir -p "$L"
for E in /saml/metadata /sso/saml/metadata /SAML/SSO /saml2/metadata /auth/saml/metadata /.well-known/saml-configuration; do
  B=$(curl -sk -m 15 "${U%/}$E" 2>/dev/null)
  if grep -qiE 'EntityDescriptor|AssertionConsumerService|X509Certificate|urn:oasis' <<<"$B"; then
    echo "SAML $E"; echo "$B" > "$L/saml-$(date +%H%M%S).txt"
  else echo "-    $E"; fi
done
