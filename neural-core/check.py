import importlib, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
for m in ["core.config", "core.providers", "core.router", "core.memory",
          "core.distill", "core.tools", "core.core", "core.bus", "core.server", "core.cli"]:
    importlib.import_module(m)
    print("ok", m)
from core.config import load_models, load_policy
models, _ = load_models()
load_policy()
MAX_PROVIDER = 20
print("model terdaftar:", len(models))
if len(models) > MAX_PROVIDER:
    print(f"PERINGATAN: {len(models)} model > batas {MAX_PROVIDER}")
print("tanpa api key:", [k for k, v in models.items() if not v.api_key] or "tidak ada")
from core import backend
print("backend:", backend.BACKEND)
r = backend.get()
if r is not None:
    print("ping backend:", "ok" if r.ping() else "GAGAL")
