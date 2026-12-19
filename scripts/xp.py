#!/usr/bin/env python3
"""xp.py <teknik> <url> [param] [--timeout N] [--ctx JSON] [--no-record]"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

S = pathlib.Path(__file__).resolve().parent
K = pathlib.Path.home() / ".wayangge"
sys.path.insert(0, str(S.parent))
RUN = K / "run"; RUN.mkdir(parents=True, exist_ok=True)
GAP = float(os.getenv("WY_GAP", "1.2"))
WALL = int(os.getenv("WY_403WALL", "5"))
DESTRUKTIF = {"brute", "upload", "sqli", "rce", "takeover"}

def arg(f, d=None):
    if f in sys.argv:
        i = sys.argv.index(f)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else d
    return d

tek = sys.argv[1] if len(sys.argv) > 1 else ""
url = sys.argv[2] if len(sys.argv) > 2 else ""
par = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else ""
cap = int(arg("--timeout", "180"))
if not tek or not url:
    sys.exit("pakai: xp.py <teknik> <url> [param]")
skrip = S / "xp.d" / f"{tek}.sh"
if not skrip.is_file():
    sys.exit(f"teknik gak ada: {tek}")

host = url.split("/")[2] if "//" in url else url.split("/")[0]
gf = RUN / f"{host}.guard.json"
st = {"last": 0.0, "403": 0}
if gf.exists():
    try:
        st.update(json.loads(gf.read_text()))
    except Exception:
        pass
if time.time() - st.get("last", 0) < GAP:
    time.sleep(GAP - (time.time() - st.get("last", 0)))
if st.get("403", 0) >= WALL:
    print(f"[!] {host}: {st['403']}x 403 beruntun, pakai evade/proxy", file=sys.stderr)

t0 = time.time()
try:
    p = subprocess.run(check=False, ["bash", str(skrip), url, par], capture_output=True, text=True, timeout=cap)
    out, rc = p.stdout, p.returncode
except subprocess.TimeoutExpired:
    out, rc = "", 124

st["last"] = time.time()
neg = ("tidak", "not found", "gagal", "kosong", "0 ")
yield_ = 1 if out.strip() and not all(any(n in l.lower() for n in neg) for l in out.strip().splitlines()) else 0
state = 1 if "STATE" in out else 0

if "403" in out[:2000]:
    st["403"] = st.get("403", 0) + 1
else:
    st["403"] = 0
gf.write_text(json.dumps(st))

verified = None
if yield_:
    ok = 0
    for _ in range(2):
        v = subprocess.run(check=False, ["bash", str(K / "bin" / "verify.sh"), tek, url, par],
                           capture_output=True, text=True, timeout=90)
        if v.returncode == 0:
            ok += 1
    verified = True if ok == 2 else None
    if ok == 2:
        state = 1

from darkcode.ml import playbook as _pb

_c = {}
try:
    _c = json.loads(subprocess.run(check=False, [sys.executable, str(S / "ctxcap.py"), url],
                                   capture_output=True, text=True, timeout=40).stdout or "{}")
except Exception:
    pass
_rules = [r for r in _pb.match("", _c) if tek in r["teknik"]]
res = {"tek": tek, "url": url, "param": par, "exit": rc, "yield": yield_,
       "state": state, "verified": verified, "dur": round(time.time() - t0, 1),
       "out": out[:1500]}

pf = RUN / f"{host}.proofs"
h = (hashlib.sha256(out.strip().encode()).hexdigest()[:16] + ":" + time.strftime("%Y-%m-%d")) if out.strip() else ""
seen = pf.read_text().splitlines() if pf.exists() else []
dup = bool(h) and h in seen
if h and not dup:
    pf.write_text("\n".join(seen[-200:] + [h]))
res["dup"] = dup
if _rules:
    res["impact"] = _rules[0]["impact"]
    res["stop"] = _rules[0]["stop"]

if "--no-record" not in sys.argv:
    ctx = {}
    raw = arg("--ctx")
    if raw:
        try:
            ctx = json.loads(raw)
        except Exception:
            pass
    else:
        c = subprocess.run(check=False, [sys.executable, str(S / "ctxcap.py"), url],
                           capture_output=True, text=True, timeout=40)
        try:
            ctx = json.loads(c.stdout or "{}")
        except Exception:
            ctx = {}
    ctx["param_kind"] = "numeric" if par and any(ch.isdigit() for ch in url.split(par + "=")[-1][:3]) else ctx.get("param_kind", "")
    try:
        subprocess.run(check=False, [sys.executable, str(S / "ml.py"), "record", tek,
                        ctx.get("lang", ""), str(rc), str(yield_), host,
                        "--ctx", json.dumps(ctx)] +
                       (["--verified"] if verified else []) +
                       (["--state"] if state else []) + (["--dup"] if dup else []),
                       capture_output=True, timeout=30)
    except Exception as e:
        res["record_err"] = str(e)

print(json.dumps(res, ensure_ascii=False))
sys.exit(0 if yield_ else 1)
