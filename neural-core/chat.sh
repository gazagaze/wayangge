#!/usr/bin/env bash
set -uo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Load .env
if [ -f .env ]; then
    set -a
    . ./.env
    set +a
fi

# Cek minimal satu API key
FOUND=0
for K in DEEPSEEK_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY VENICE_API_KEY GROQ_API_KEY OLLAMA_KEY; do
    if [ -n "${!K:-}" ]; then
        FOUND=1
        echo "  ✓ $K terdeteksi" >&2
    fi
done

if [ "$FOUND" -eq 0 ]; then
    echo "ERROR: Tidak ada API key. Isi salah satu di .env:" >&2
    echo "  DEEPSEEK_API_KEY=sk-..." >&2
    echo "  ANTHROPIC_API_KEY=sk-ant-..." >&2
    echo "  GEMINI_API_KEY=..." >&2
    exit 1
fi

exec python3 chat.py
