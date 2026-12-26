#!/usr/bin/env bash
# Verifikasi finding di lab lewat proof_guard (yang sudah ada). Tidak diubah.
set -euo pipefail
CLAIM="${1:?usage: lab_verify.sh <claim.json> <target>}"
TARGET="${2:?}"
python3 - "$CLAIM" "$TARGET" <<'PY'
import json, sys, pathlib
root = pathlib.Path.cwd()
sys.path.insert(0, str(root))
try:
    from scripts import proof_guard
except Exception:
    import importlib.util
    spec = importlib.util.spec_from_file_location("proof_guard", root / "scripts" / "proof_guard.py")
    proof_guard = importlib.util.module_from_spec(spec); spec.loader.exec_module(proof_guard)
claim = json.loads(pathlib.Path(sys.argv[1]).read_text())
ok, msg, _ = proof_guard.validate_claim(claim, sys.argv[2])
print(f"{'OK' if ok else 'FAIL'}: {msg}")
sys.exit(0 if ok else 2)
PY
