#!/usr/bin/env bash
# profile.sh <url> -> cetak id profil
set -u
U=${1:?url}; UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
H=$(curl -sk -m 12 -A "$UA" -D - -o /tmp/.pb "$U" 2>/dev/null || echo "")
B=$(head -c 6000 /tmp/.pb 2>/dev/null | tr 'A-Z' 'a-z')
C=$(printf '%s' "$H" | head -1 | grep -oE '[0-9]{3}' | head -1)
s=0; P=generic

pick(){ [ "$2" -gt "$s" ] && { s=$2; P=$1; }; }
case "${C:-000}" in 5*|000) echo down; exit 0 ;; esac
case "${C:-}" in 301|302|307|308) pick redirector 3 ;; esac
printf '%s' "$B" | grep -q '__viewstate' && pick aspnet-forms 8
printf '%s' "$B" | grep -qE 'type="file"|enctype="multipart' && pick upload 7
printf '%s' "$B" | grep -qE 'wp-content|drupal|joomla|/sites/default/' && pick cms 8
printf '%s' "$B" | grep -qiE 'graphql|__schema' && pick graphql 7
printf '%s' "$B" | grep -qiE 'atlassian|servicedesk|jira' && pick jira 7
printf '%s' "$B" | grep -qiE 'x-amz|blob\.core|bucket' && pick storage 7
printf '%s' "$B" | grep -qiE 'oauth2|openid|okta|login\.windows|b2c|saml' && pick idp-oauth 8
printf '%s' "$B" | grep -qiE 'app\.js|main\.[a-f0-9]{6,}\.js|chunk-[a-z0-9]{6,}\.js|__next' && pick api-spa 6
curl -sk -m 8 -A "$UA" "$U/.well-known/openid-configuration" 2>/dev/null | grep -q issuer && pick idp-oauth 9
curl -sk -m 8 -A "$UA" "$U/api" 2>/dev/null | grep -qE '^\s*[\[{]' && pick api-spa 6
echo "$P"
