"""Klasifikasi bukti dari output tool. yield 0..3; verified hanya kalau ada bukti."""
from __future__ import annotations

import re

PROOF = (r"root:x:0", r"<\?xml", r"you have an error in your sql", r"sql syntax",
         r"access-control-allow-origin", r"\"access_token\"", r"eyJ[A-Za-z0-9_-]{10,}\.",
         r"index of /", r"\[core\]", r"ami-id", r"AKIA[0-9A-Z]{16}",
         r"BEGIN (RSA|OPENSSH|PRIVATE)", r"\"id\"\s*:\s*\d+", r"\"(order|invoice|transaction|merchant|buyer|customer)_?id\"\s*:", r"\"data\"\s*:\s*[\{\[]", r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", r"\"amount\"\s*:")
NEG = (r"tidak ditemukan", r"no result", r"not found", r"0 (match|hasil)")
ERR = (r"^ERROR", r"traceback \(most recent", r"command not found")
_P = [re.compile(p, re.IGNORECASE | re.MULTILINE) for p in PROOF]
_N = [re.compile(p, re.IGNORECASE) for p in NEG]
_E = [re.compile(p, re.IGNORECASE) for p in ERR]

def classify(tool: str, out: str, exit_code: int = 0) -> tuple[int, bool | None]:
    s = out or ""
    if exit_code == 124 or any(p.search(s[:200]) for p in _E):
        return 0, None
    if any(p.search(s) for p in _N) and len(s) < 400:
        return 0, None
    if any(p.search(s) for p in _P):
        return 3, True
    if re.search(r"\b(401|403)\b", s[:400]):
        return 1, None
    if re.search(r"\b(200|201)\b", s[:400]) and len(s) > 200:
        return 2, True
    if re.search(r"\b(200|201|30[1278])\b", s[:400]) or len(s) > 800:
        return 1, None
    return (1, None) if len(s) > 20 else (0, None)
