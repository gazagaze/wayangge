#!/usr/bin/env python3
"""creds.py cfg|set|show|del|login — simpan cookie/header per host buat -K curl."""
import hashlib
import json
import pathlib
import subprocess
import sys
import time

D = pathlib.Path.home() / ".wayangge/creds"
D.mkdir(parents=True, exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"


def ho(u: str) -> str:
    return u.split("//")[-1].split("/")[0].split("?")[0]


def fp(h: str) -> pathlib.Path:
    return D / (hashlib.sha1(h.encode()).hexdigest()[:12] + ".json")


def load(h: str) -> dict:
    p = fp(h)
    return json.loads(p.read_text()) if p.exists() else {}


def save(h: str, d: dict) -> None:
    d["ts"] = time.strftime("%FT%T")
    fp(h).write_text(json.dumps(d, indent=1))


def flag(name: str):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


c = sys.argv[1] if len(sys.argv) > 1 else "show"

if c == "set":
    h = ho(sys.argv[2]); d = load(h)
    raw = flag("--cookie") or ""
    ck = dict(kv.split("=", 1) for kv in raw.split("; ") if "=" in kv)
    d.setdefault("cookie", {}).update(ck)
    hd = flag("--header")
    if hd:
        k, _, v = hd.partition(": ")
        d.setdefault("header", {})[k] = v
    save(h, d)
    print(f"{h}: {len(d.get('cookie', {}))} cookie, {len(d.get('header', {}))} header")

elif c == "cfg":
    h = ho(sys.argv[2]); d = load(h)
    if not d:
        print("/dev/null"); sys.exit(0)
    out = pathlib.Path("/tmp/.wycred." + hashlib.sha1(h.encode()).hexdigest()[:8])
    L = []
    if d.get("cookie"):
        L.append('header = "Cookie: ' + "; ".join(f"{k}={v}" for k, v in d["cookie"].items()) + '"')
    for k, v in (d.get("header") or {}).items():
        L.append(f'header = "{k}: {v}"')
    out.write_text("\n".join(L) + "\n")
    print(out)

elif c == "show":
    for p in sorted(D.glob("*.json")):
        d = json.loads(p.read_text())
        print(p.stem, d.get("host", "?"), d.get("ts", ""),
              f"ck={len(d.get('cookie', {}))} hd={len(d.get('header', {}))}")

elif c == "del":
    fp(ho(sys.argv[2])).unlink(missing_ok=True); print("hapus")

elif c == "login":
    url = sys.argv[2]
    uf = flag("--user-field") or "username"
    pf = flag("--pass-field") or "password"
    u = flag("--user") or ""
    p = flag("--pass") or ""
    chk = flag("--check") or url
    anon = subprocess.run(["curl", "-sk", "-A", UA, "-o", "/dev/null", "-w", "%{size_download}", chk], check=False,
                          capture_output=True, text=True).stdout
    r = subprocess.run(["curl", "-sk", "-A", UA, "-D", "-", "-o", "/dev/null", "-X", "POST",
                        "--data-urlencode", f"{uf}={u}", "--data-urlencode", f"{pf}={p}", url], check=False,
                       capture_output=True, text=True)
    ck = {}
    for line in r.stdout.splitlines():
        if line.lower().startswith("set-cookie:"):
            kv = line.split(":", 1)[1].strip().split(";")[0]
            if "=" in kv:
                k, _, v = kv.partition("=")
                ck[k] = v
    if not ck:
        print("gagal: tanpa Set-Cookie"); sys.exit(1)
    h = ho(url); d = load(h)
    d["host"] = h
    d.setdefault("cookie", {}).update(ck)
    save(h, d)
    cookie = "; ".join(f"{k}={v}" for k, v in ck.items())
    authed = subprocess.run(["curl", "-sk", "-A", UA, "-H", f"Cookie: {cookie}",
                             "-o", "/dev/null", "-w", "%{size_download}", chk], check=False,
                            capture_output=True, text=True).stdout
    print(f"{h}: {len(ck)} cookie disimpan, anon={anon}B auth={authed}B")
    if anon == authed:
        print("!! ukuran sama, cek manual apakah benar masuk")

else:
    print("cfg|set|show|del|login")
