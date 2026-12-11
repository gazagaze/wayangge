#!/usr/bin/env bash
set -euo pipefail
export VENICE_API_KEY=${VENICE_API_KEY:?}
export CORE_TOKEN=$(openssl rand -hex 24)
mkdir -p workspace var
pip install -q -r requirements.txt
echo "token bus: $CORE_TOKEN"
python -m core.cli task "$*"