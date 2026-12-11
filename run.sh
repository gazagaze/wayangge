#!/usr/bin/env bash
set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Load .env jika ada
if [ -f .env ]; then
    set -a
    . ./.env
    set +a
fi

# Token bus
export CORE_TOKEN="${CORE_TOKEN:-$(openssl rand -hex 24 2>/dev/null || python3 -c 'import secrets;print(secrets.token_hex(24))')}"
echo "token bus: $CORE_TOKEN" >&2

# Install dependensi jika belum
if [ ! -f .deps_installed ]; then
    pip install -q -r requirements.txt && touch .deps_installed
fi

# Jalankan
if [ $# -eq 0 ]; then
    echo "Usage: $0 <perintah> [argumen...]" >&2
    echo "Perintah: task, skills, prune, id, stats, grow-once, db, node-list, node-sync, node-add, goal, web, serve, peer, instruct, broadcast, review" >&2
    exit 1
fi

exec python -m core.cli "$@"
