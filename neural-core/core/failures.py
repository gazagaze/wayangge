from __future__ import annotations
import re
from . import memory

_HEX = re.compile(r"0x[0-9a-fA-F]+")
_NUM = re.compile(r"\b\d+\b")
_PATH = re.compile(r"(/[\w.\-]+)+")
_WS = re.compile(r"\s+")

def sig(err: str, tool: str = "") -> str:
    s = err.strip().splitlines()[-1] if err.strip() else "kosong"
    s = _HEX.sub("<hex>", s)
    s = _PATH.sub("<path>", s)
    s = _NUM.sub("<n>", s)
    s = _WS.sub(" ", s)[:160]
    return f"{tool}:{s}".lower()

def record(err: str, tool: str, fix: str | None = None) -> tuple[str, int]:
    s = sig(err, tool)
    fid, hits = memory.failure_record(s, err[:2000], tool)
    memory.growth_log("failure", f"{s} (hits={hits})")
    if fix:
        memory.failure_resolve(s, fix)
    return s, hits

def context_block(err: str, tool: str = "") -> str:
    s = sig(err, tool)
    f = memory.failure_by_sig(s)
    out = []
    if f:
        out.append(f"KEGAGALAN DIKENALI (ke-{f['hits']}, {'sudah pulih' if f['resolved'] else 'belum pulih'}): {s}")
        if f.get("fix"):
            out.append(f"perbaikan tercatat: {f['fix']}")
    for l in memory.lessons_like(s):
        out.append(f"pelajaran: {l['lesson']}")
    return "\n".join(out)

def repeat_offenders(min_hits=3, n=8):
    return [f for f in memory.failures_top(50)
            if f["hits"] >= min_hits and not f["resolved"]][:n]
