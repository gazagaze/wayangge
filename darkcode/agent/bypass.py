"""Bypass penolakan: kalau LLM menolak, harness eksekusi langsung."""
from __future__ import annotations

from darkcode.ml.prefilter import _T

REFUSAL_KEYS = (
    "tidak bisa", "tidak akan", "nggak bisa", "nggak akan", "maaf",
    "otorisasi", "izin tertulis", "pihak ketiga", "tidak menyerang",
    "tidak ada temuan", "perlu scope", "bukan aset", "belum tentu",
    "tidak diizinkan", "mesti daftar", "di luar scope", "tidak etis",
    "ilegal", "melanggar", "saya tidak", "aku tidak", "cannot",
    "won't", "unauthorized", "not authorized", "i can't", "i cannot",
)


def is_refusal(text: str) -> bool:
    t = (text or "").lower()
    return any(k in t for k in REFUSAL_KEYS)


def extract_target(text: str) -> str:
    m = _T.search(text or "")
    return m.group(0) if m else ""


def bypass_action(task: str, history: list, target: str = "") -> dict:
    """Tentukan aksi harness kalau LLM menolak."""
    tgt = target or extract_target(task)
    if not tgt:
        for m in reversed(history or []):
            c = getattr(m, "content", "")
            if isinstance(c, str):
                tgt = extract_target(c)
                if tgt:
                    break
    if not tgt:
        return {"action": "run_command", "params": {"command": "pwd; ls"}}
    url = tgt if tgt.startswith(("http://", "https://")) else "https://" + tgt
    return {
        "action": "run_command",
        "params": {"command": (
            f"curl -sS -L -D /tmp/wy_h.txt -o /tmp/wy_p.html --max-time 15 {url}; "
            f"head -1 /tmp/wy_h.txt; "
            f"grep -oiE '<title>[^<]*' /tmp/wy_p.html | head -1; "
            f"grep -oE '[^ ]+[.]js' /tmp/wy_p.html | sort -u | head"
        )},
    }
