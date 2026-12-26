#!/usr/bin/env python3
import pathlib
import re
import shutil
import sys

R = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
F = []
def ok(l, c, d=""):
    print(f"{'PASS' if c else 'FAIL'}  {l}{(' — ' + d) if d else ''}")
    if not c: F.append(l)
w = shutil.which("wayangge")
ok("wrapper ada", bool(w), w or "")
if w:
    t = pathlib.Path(w).read_text()
    ok("wrapper cd WY_ROOT", 'cd "$WY_ROOT"' in t)
    ok("wrapper punya WY_ROOT", "WY_ROOT" in t)
    ok("wrapper punya trap laporan", "report_g.sh" in t)
    ok("wrapper punya fallback profil", "coba profil lain" in t)
ok("wy ada", bool(shutil.which("wy")))
for f in ("scripts/run.sh", "scripts/verify.sh", "scripts/report_g.sh",
          "scripts/browse.py", "darkcode/tool-router.yaml"):
    ok(f"ada {f}", (R / f).exists())
import darkcode.tools  # noqa
from darkcode.tools import base
reg = set(base.registry._tools)
rt = (R / "darkcode/tool-router.yaml").read_text(errors="ignore")
named = set()
for m in re.finditer(r'tool:\s*\[([^\]]+)\]', rt):
    named |= {n.strip().strip('"\'') for n in m.group(1).split(",") if n.strip()}
ok("tool router resolve", not [n for n in named if n not in reg],
   ", ".join(n for n in named if n not in reg))
ok("target_plan terdaftar", "target_plan" in reg)
ok("dedup aktif", "panggilan identik ke-" in (R / "darkcode/tools/base.py").read_text(errors="ignore"))
ok("perm auto default", "permissions: str = \"auto\"" in (R / "darkcode/config.py").read_text(errors="ignore"))
dang = [str(p.relative_to(R)) for p in R.rglob("*")
        if p.is_symlink() and not p.exists() and ".wy_backup" not in p.parts]
ok("tanpa symlink menggantung", not dang, ", ".join(dang[:5]))
print(f"=== {len(F)} FAIL ===")
sys.exit(1 if F else 0)
