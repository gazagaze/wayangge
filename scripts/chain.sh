#!/usr/bin/env bash
# chain.sh <queue> [--yes] [--max N]
# queue per baris: "tipe_verify url [param] [payload]"
set -u
cd "$(dirname "$0")/.." || exit 1
Q=${1:?queue}; shift || true
YES=0; MAX=25
while [ $# -gt 0 ]; do case "$1" in --yes) YES=1;; --max) MAX=$2; shift;; esac; shift; done
LOG=${WY_T:-/tmp/delen}/chain.log; : > "$LOG"; SEEN=${WY_T:-/tmp/delen}/chain.seen; : > "$SEEN"
MAP="git_exposure:git env_exposure:env cors:cors open_redirect:redirect xss:xss sqli:sqli backup:backup dir_listing:listing subdomain_takeover:takeover jwt:jwt idor:idor clickjack:clickjack host_header:hostheader method:method"
map(){ for p in $MAP; do [ "${p%%:*}" = "$1" ] && { echo "${p##*:}"; return; }; done; }
DESTR=" takeover default "
n=0
while read -r t u rest; do
  [ -z "${t:-}" ] && continue; [ -z "${u:-}" ] && continue
  h=$(printf '%s' "$u" | sed -E 's#https?://##; s#/.*##'); k="$t|$h"
  grep -qxF "$k" "$SEEN" && { echo "SKIP dup $k" >>"$LOG"; continue; }
  echo "$k" >>"$SEEN"; n=$((n+1))
  [ "$n" -gt "$MAX" ] && { echo "STOP batas $MAX" >>"$LOG"; break; }
  printf '[%s] VERIFY %s %s\n' "$(date +%T)" "$t" "$u" >>"$LOG"
  if ! bash scripts/verify.sh "$t" "$u" ${rest:-} >>"$LOG" 2>&1; then echo "  -> GAGAL" >>"$LOG"; continue; fi
  echo "  -> TERVERIF" >>"$LOG"
  x=$(map "$t"); [ -z "$x" ] && { echo "  -> tanpa handler" >>"$LOG"; continue; }
  case "$DESTR" in *" $x "*)
      if [ "$YES" -eq 1 ]; then echo "  -> XP $x" >>"$LOG"; bash scripts/xp.sh "$x" "$u" ${rest:-} >>"$LOG" 2>&1
      else echo "  -> XP $x DITUNDA (butuh --yes)" >>"$LOG"; fi ;;
    *) echo "  -> XP $x" >>"$LOG"; bash scripts/xp.sh "$x" "$u" ${rest:-} >>"$LOG" 2>&1 ;;
  esac
done < "$Q"
echo "=== ringkas"; grep -E 'TERVERIF|XP|GAGAL|DITUNDA|STOP' "$LOG" | tail -40; echo "log: $LOG"
