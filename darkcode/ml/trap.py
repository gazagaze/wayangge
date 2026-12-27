"""Deteksi respons palsu / jebakan sandbox."""
from __future__ import annotations
import re

TRAP_PATTERNS = [
    re.compile(r"\b(sandbox|malware|sample|cuckoo|analysis|vmware|virtualbox|qemu)\b", re.I),
    re.compile(r"<title>\s*(error|not found|forbidden|blocked)\s*</title>", re.I),
]
TRAP_HEADERS = ("x-sandbox", "x-analysis", "x-malware")

def looks_like_trap(resp_text: str = "", headers: dict | None = None,
                    status: int | None = None, latency_ms: float | None = None) -> tuple[bool, str]:
    """Return (is_trap, reason)."""
    t = resp_text or ""
    h = {str(k).lower(): str(v) for k, v in (headers or {}).items()}

    for k in TRAP_HEADERS:
        if k in h:
            return True, f"header:{k}"

    for pat in TRAP_PATTERNS:
        if pat.search(t):
            return True, f"pattern:{pat.pattern[:30]}"

    # respons terlalu pendek untuk endpoint yang seharusnya berisi
    if status == 200 and len(t.strip()) < 16:
        return True, "empty_200"

    # latensi terlalu konsisten / terlalu cepat untuk request jaringan nyata
    if latency_ms is not None and latency_ms < 5:
        return True, "latency_too_fast"

    return False, ""
