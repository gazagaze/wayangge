"""Klasifikasi bukti dari output tool. yield 0..3; verified hanya kalau ada bukti."""
from __future__ import annotations

import pathlib

import re

PROOF = (r"root:x:0", r"<\?xml", r"you have an error in your sql", r"sql syntax",
         r"access-control-allow-origin", r"\"access_token\"", r"eyJ[A-Za-z0-9_-]{10,}\.",
         r"index of /", r"\[core\]", r"ami-id", r"AKIA[0-9A-Z]{16}",
         r"BEGIN (RSA|OPENSSH|PRIVATE)", r"\"(order|invoice|transaction|merchant|buyer|customer)_?id\"\s*:", r"\"data\"\s*:\s*[\{\[]", r"\"items\"\s*:\s*\[", r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", r"\"amount\"\s*:", r"\"(email|phone|address|name)\"\s*:\s*\"")
NEG = (r"tidak ditemukan", r"no result", r"not found", r"0 (match|hasil)",
       r'"message"\s*:\s*"(missing|invalid|failed|error)',
       r'"error"\s*:\s*"')
ERR = (r"^ERROR", r"traceback \(most recent", r"command not found")
_P = [re.compile(p, re.IGNORECASE | re.MULTILINE) for p in PROOF]
_N = [re.compile(p, re.IGNORECASE) for p in NEG]
_E = [re.compile(p, re.IGNORECASE) for p in ERR]

def _classify_raw(tool: str, out: str, exit_code: int = 0) -> tuple[int, bool | None]:
    s = out or ""
    try:
        from darkcode.ml.trap import looks_like_trap
        if looks_like_trap(s, None, 200 if exit_code == 0 else None)[0]:
            return 0, None
    except Exception:
        pass
    if exit_code == 124 or any(p.search(s[:200]) for p in _E):
        return 0, None
    if any(p.search(s) for p in _N) and len(s) < 400:
        return 0, None
    # false positive: 200 tapi body sangat kecil dan mengandung "404"/"error" — bukan proof
    if len(s.strip()) < 30 and re.search(r"404|error|not found|tidak ditemukan", s, re.IGNORECASE):
        return 0, None
    if any(p.search(s) for p in _P):
        return 3, True
    if re.search(r"\b(401|403)\b", s[:400]):
        return 1, None
    if re.search(r"\b(200|201)\b", s[:400]) and len(s) > 200:
        return 2, True
    if re.search(r"<form|<input|name=|\?", s[:600]):
        return 2, None
    if re.search(r"\b(200|201|30[1278])\b", s[:400]) or len(s) > 800:
        return 1, None
    return (1, None) if len(s) > 20 else (0, None)


_ST = pathlib.Path("/tmp/wy/evlast.json")


def _same(tool: str, s: str) -> bool:
    import hashlib, json
    h = hashlib.sha1((str(tool) + "|" + (s or "")).encode("utf-8", "replace")).hexdigest()
    try:
        d = json.loads(_ST.read_text())
    except Exception:
        d = {}
    prev = d.get(str(tool))
    d[str(tool)] = h
    try:
        _ST.parent.mkdir(parents=True, exist_ok=True)
        _ST.write_text(json.dumps(d))
    except Exception:
        pass
    return prev == h


def classify(tool: str, out: str, exit_code: int = 0) -> tuple[int, bool | None]:
    r = _classify_raw(tool, out, exit_code)
    if r[0] <= 2 and _same(tool, out):
        return 0, r[1]
    return r
