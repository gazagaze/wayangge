#!/usr/bin/env bash
set +e
U="${1%/}"
d=$(curl -sk --max-time 12 "$U/.well-known/openid-configuration")
echo "$d" | grep -q authorization_endpoint && echo "STATE oidc discovery kebuka"
a=$(echo "$d" | python3 -c 'import sys,json;print(json.load(sys.stdin).get("authorization_endpoint",""))' 2>/dev/null)
[ -z "$a" ] && exit 0
loc=$(curl -sk -o /dev/null -w '%{redirect_url}' --max-time 12 \
  "$a?client_id=x&redirect_uri=https://evil.ota/cb&response_type=code&scope=openid")
case "$loc" in *evil.ota*) echo "HIT redirect_uri diterima apa adanya";; esac
echo "$loc" | grep -qi 'error=' && echo "STATE error: $(echo "$loc" | grep -oE 'error=[a-z_]+')"
