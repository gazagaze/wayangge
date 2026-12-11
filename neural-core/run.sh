#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p workspace var
python3 -m pip install -q -r requirements.txt
if [ -z "${VENICE_API_KEY:-}${DEEPSEEK_API_KEY:-}${ANTHROPIC_API_KEY:-}${GEMINI_API_KEY:-}" ]; then
  echo "warning: belum ada API key provider di env" >&2
fi
export CORE_TOKEN=${CORE_TOKEN:-$(python3 -c "import secrets;print(secrets.token_hex(24))")}
exec python3 -m core.cli task "$*"
