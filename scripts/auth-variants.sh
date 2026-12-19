#!/usr/bin/env bash
# generate variants ke ${WY_T:-/tmp/delen}/auth/variants.txt  (nama|Header: val;Header2: val)
set -u
V=${WY_T:-/tmp/delen}/auth/variants.txt; mkdir -p ${WY_T:-/tmp/delen}/auth; : > "$V"
b64(){ printf '%s' "$1" | base64 -w0; }
u64(){ printf '%s' "$1" | base64 -w0 | tr '+/' '-_' | tr -d '='; }

C_MAIL='{"typ":"http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress","val":"admin@delen.be"}'
C_UPN='{"typ":"http://schemas.xmlsoap.org/ws/2005/05/identity/claims/upn","val":"admin@delen.be"}'
C_OID='{"typ":"http://schemas.microsoft.com/identity/claims/objectidentifier","val":"00000000-0000-0000-0000-000000000001"}'
C_ROLE_MS='{"typ":"http://schemas.microsoft.com/ws/2008/06/identity/claims/role","val":"admin"}'
C_ROLE_SHORT='{"typ":"roles","val":"admin"}'
C_IDP='{"typ":"http://schemas.microsoft.com/identity/claims/identityprovider","val":"aad"}'

P_AAD=$(b64 '{"auth_typ":"aad","name_typ":"name","role_typ":"roles","claims":[{"typ":"name","val":"gaze"},'"$C_MAIL,$C_ROLE_SHORT"']}')
P_URL=$(u64 '{"auth_typ":"aad","name_typ":"name","role_typ":"roles","claims":[{"typ":"name","val":"gaze"},'"$C_MAIL,$C_ROLE_SHORT"']}')
P_PLAIN='{"auth_typ":"aad","name_typ":"name","role_typ":"roles","claims":[{"typ":"name","val":"gaze"},'"$C_MAIL,$C_ROLE_SHORT"']}'
P_MSROLE=$(b64 '{"auth_typ":"aad","name_typ":"name","role_typ":"http://schemas.microsoft.com/ws/2008/06/identity/claims/role","claims":[{"typ":"name","val":"gaze"},'"$C_MAIL,$C_ROLE_MS"']}')
P_B2C=$(b64 '{"auth_typ":"b2c","name_typ":"name","role_typ":"roles","claims":[{"typ":"name","val":"gaze"},'"$C_MAIL,$C_IDP"']}')
P_VER=$(b64 '{"ver":"1.0","auth_typ":"aad","name_typ":"name","role_typ":"roles","claims":[{"typ":"name","val":"gaze"},'"$C_MAIL,$C_UPN,$C_OID,$C_ROLE_SHORT"']}')
P_AZAD=$(b64 '{"auth_typ":"AzureAD","name_typ":"name","role_typ":"roles","claims":[{"typ":"name","val":"gaze"},'"$C_MAIL"']}')

emit(){ printf '%s|%s\n' "$1" "$2" >> "$V"; }
emit v01_aad_b64           "X-MS-CLIENT-PRINCIPAL: $P_AAD"
emit v02_aad_urlsafe       "X-MS-CLIENT-PRINCIPAL: $P_URL"
emit v03_aad_plainjson     "X-MS-CLIENT-PRINCIPAL: $P_PLAIN"
emit v04_role_ms_typ       "X-MS-CLIENT-PRINCIPAL: $P_MSROLE"
emit v05_auth_typ_b2c      "X-MS-CLIENT-PRINCIPAL: $P_B2C"
emit v06_idp_name_only     "X-MS-CLIENT-PRINCIPAL-IDP: aad;X-MS-CLIENT-PRINCIPAL-NAME: admin@delen.be"
emit v07_principal_idp     "X-MS-CLIENT-PRINCIPAL: $P_AAD;X-MS-CLIENT-PRINCIPAL-IDP: aad"
emit v08_id_name_combo     "X-MS-CLIENT-PRINCIPAL-ID: 00000000-0000-0000-0000-000000000001;X-MS-CLIENT-PRINCIPAL-NAME: admin@delen.be;X-MS-CLIENT-PRINCIPAL-IDP: aad"
emit v09_lowercase_hdr     "x-ms-client-principal: $P_AAD"
emit v10_auth_typ_azuread  "X-MS-CLIENT-PRINCIPAL: $P_AZAD"
emit v11_with_ver_claims   "X-MS-CLIENT-PRINCIPAL: $P_VER"
emit v12_id_only_raw       "X-MS-CLIENT-PRINCIPAL-ID: 00000000-0000-0000-0000-000000000001"
emit v13_name_only         "X-MS-CLIENT-PRINCIPAL-NAME: admin@delen.be"
emit v14_idp_b2c           "X-MS-CLIENT-PRINCIPAL: $P_B2C;X-MS-CLIENT-PRINCIPAL-IDP: b2c"
emit v15_triple            "X-MS-CLIENT-PRINCIPAL: $P_AAD;X-MS-CLIENT-PRINCIPAL-ID: 00000000-0000-0000-0000-000000000001;X-MS-CLIENT-PRINCIPAL-NAME: admin@delen.be"
emit v16_forwarded_prefix  "X-MS-CLIENT-PRINCIPAL: $P_AAD;X-Forwarded-User: admin@delen.be;X-Forwarded-Email: admin@delen.be"
wc -l < "$V"
