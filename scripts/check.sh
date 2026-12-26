#!/usr/bin/env bash
# Gerbang mutu sebelum commit. Jalankan: bash scripts/check.sh
set -u
cd "$(dirname "$0")/.."
gagal=0

echo "[1] kompilasi"
.venv/bin/python -m compileall -q darkcode scripts || gagal=1

echo "[2] kontrak ML"
.venv/bin/python -m pytest -q tests/test_ml_contract.py 2>&1 | tail -5 || gagal=1

echo "[3] wiring"
DARKCODE_PROVIDER=fake .venv/bin/python -c "from darkcode.boot import boot; raise SystemExit(0 if boot() else 1)" || gagal=1

echo "[4] lint"
command -v ruff >/dev/null && ruff check darkcode 2>&1 | tail -5 || echo "  ruff tidak ada, dilewati"

[ "$gagal" = 0 ] && echo "LULUS" || echo "GAGAL"
exit "$gagal"
