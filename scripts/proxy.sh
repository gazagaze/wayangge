#!/usr/bin/env bash
set -u; L=${WY_T:-/tmp/delen}; mkdir -p "$L"
case "${1:-env}" in
start) pgrep -f 'mitmdump -p 8081' >/dev/null || mitmdump -q -p 8081 -w "$L/proxy.flows" >"$L/proxy.log" 2>&1 &
       sleep 2; echo "curl: -x http://127.0.0.1:8081 --proxy-insecure" ;;
stop)  pkill -f 'mitmdump -p 8081'; echo stop ;;
env)   echo 'export https_proxy=http://127.0.0.1:8081 http_proxy=http://127.0.0.1:8081' ;;
esac
