"""Cegah perintah identik berulang. Setelah 2x, tool naik kelas."""
from __future__ import annotations

import collections

_SEEN: collections.Counter[str] = collections.Counter()
CAP = 2

CHAIN = {
    "curl": "wy_browse", "http_fingerprint": "wy_browse", "header_audit": "wy_browse",
    "wafw00f": "wy_evade", "wy_waf": "wy_evade", "wy_evade": "wy_pathmut",
    "wy_browse": "katana", "katana": "hakrawler", "hakrawler": "wy_xp",
    "dnsx": "subfinder", "httpx": "wy_recon",
}


def hit(tool: str) -> bool:
    _SEEN[tool] += 1
    return _SEEN[tool] > CAP


def escalate(tool: str) -> str:
    return CHAIN.get(tool, "wy_xp")


def reset() -> None:
    _SEEN.clear()


def stats() -> dict[str, int]:
    return dict(_SEEN)
