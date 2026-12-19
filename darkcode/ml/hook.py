"""Suntik policy bandit + fewshot hasil retrieval ke prompt."""
from __future__ import annotations

from darkcode.ml import core


def hint(tech: str = "", target: str = "", ctx: dict | None = None) -> str:
    r = core.rank(tech, 5, ctx=ctx)
    if not r: return ""
    s = "POLICY (urutan eksploit dari bandit, ikuti dari atas):\n" + " > ".join(r)
    few = core.retrieve(tech, target, ctx=ctx)
    if few: s += "\n\nDULU BERHASIL di konteks mirip:\n" + "\n".join(f"- {x}" for x in few)
    return s
