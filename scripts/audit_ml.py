#!/usr/bin/env python3
import pathlib
import sys
import time

R = pathlib.Path(__file__).resolve().parent.parent
K = pathlib.Path.home() / ".wayangge"
F, W = [], []
def ok(l, c, d=""):
    print(f"{'PASS' if c else 'FAIL'}  {l}{(' — ' + d) if d else ''}")
    if not c: F.append(l)
def warn(l, d=""):
    print(f"WARN  {l}{(' — ' + d) if d else ''}"); W.append(l)
txt = "\n".join(p.read_text(errors="ignore") for p in (R / "darkcode").rglob("*.py"))
ok("ml.core diimpor loop", "darkcode.ml import core" in txt)
ok("ml.evidence dipakai", "darkcode.ml import evidence" in txt)
ok("hook.hint dipanggil", "ml_hook.hint" in txt)
ok("hint menerima target", 'getattr(self.ctx, "target"' in txt)
ok("lessons disuntik", "self._lessons()" in txt)
ok("method _lessons ada", "def _lessons" in txt)
ok("rotasi outcomes", "_rotate(OUT)" in txt)
ok("record menulis outcomes", "outcomes.jsonl" in txt)
for n in ("lessons", "eval", "findings", "evolve", "outcomes"):
    p = {"lessons": K/"kb/lessons.jsonl", "eval": K/"kb/eval.jsonl",
         "findings": K/"findings.jsonl", "evolve": K/"evolve.txt",
         "outcomes": K/"kb/outcomes.jsonl"}[n]
    if not p.exists(): warn(f"{n} tidak ada")
    else:
        age = (time.time() - p.stat().st_mtime) / 86400
        print(f"  {n}: {p.stat().st_size} B, {age:.1f} hari")
        if age > 7: warn(f"{n} basi")
ok("target_plan ada", (R / "darkcode/tools/hack_target.py").exists())
print(f"=== {len(F)} FAIL, {len(W)} WARN ===")
sys.exit(1 if F else 0)
