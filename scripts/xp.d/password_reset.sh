#!/usr/bin/env bash
set -u
D=$(cd "$(dirname "$0")" && pwd)
exec bash "$D/resetpoison.sh" "$@"
