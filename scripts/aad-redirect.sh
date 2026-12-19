#!/usr/bin/env bash
set -u
TEN=ef04a14f-58e5-4e87-8182-4f285a778630
declare -A C=( [acpt_app]=751cde7c-3afb-4f48-908c-215c16cccea4 [dvlp_app]=1a2bb8de-1a60-4534-b46c-ad1d96f6bb7a [acpt_ch]=e4ae09b4-863a-45b6-bc9b-a3412c02766b [dvlp_ch]=76eaf47d-167a-4e8f-bc92-0164045bd958 )
R=("https://evil.ota/" "https://delenappsimulator.acpt.delen.lu" "https://delenappsimulator.acpt.delen.lu.evil.ota/" "https://delenappsimulator.dvlp.delen.lu/.auth/login/aad/callback" "https://localhost")
for k in "${!C[@]}"; do for r in "${R[@]}"; do
  curl -s -o /tmp/rd.html -G "https://login.windows.net/$TEN/oauth2/authorize" \
    --data-urlencode "response_type=id_token" --data-urlencode "client_id=${C[$k]}" \
    --data-urlencode "redirect_uri=$r" --data-urlencode "scope=openid profile email" \
    --data-urlencode "response_mode=form_post" --data-urlencode "nonce=n1" >/dev/null
  if grep -q AADSTS50011 /tmp/rd.html; then res=REJECT
  elif grep -q AADSTS /tmp/rd.html; then res=$(grep -o 'AADSTS[0-9]*' /tmp/rd.html | head -1)
  else res=ACCEPT; fi
  printf '%-9s %-62s %s\n' "$k" "$r" "$res"
done; done
