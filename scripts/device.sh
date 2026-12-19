#!/usr/bin/env bash
# device.sh start|stop|har
set -u; L=${WY_T:-/tmp/delen}; mkdir -p "$L"
case "${1:-start}" in
start)
  pgrep -f 'mitmdump -p 8080' >/dev/null || mitmdump -q -p 8080 -w "$L/mitm.flows" --set hardump="$L/traffic.har" >"$L/mitm.log" 2>&1 &
  sleep 2
  mkdir -p ~/.bx-profile
  google-chrome --no-sandbox --disable-gpu --proxy-server=http://127.0.0.1:8080 \
    --ignore-certificate-errors --user-data-dir=$HOME/.bx-profile about:blank >/dev/null 2>&1 &
  echo "proxy 127.0.0.1:8080 | HAR $L/traffic.har | login manual di chrome, terus 'wy device stop'" ;;
stop) pkill -f 'mitmdump -p 8080'; echo "stop. HAR: $L/traffic.har ($(wc -c <"$L/traffic.har" 2>/dev/null || echo 0) B)" ;;
har)  python3 scripts/har2curl.py "${2:-$L/traffic.har}" ;;
esac
