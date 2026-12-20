"""Suntik policy bandit + fewshot hasil retrieval ke prompt."""
from __future__ import annotations

from darkcode.ml import core


def hint(tech: str = "", target: str = "", ctx: dict | None = None) -> str:
    try:
        from darkcode.ml.policy import rank_linucb
        from darkcode.ml import core as _c
        rows = _c._rows_for(tech) if hasattr(_c, "_rows_for") else {}
        if rows and ctx:
            r = rank_linucb(rows, 5, tech=tech, ctx=ctx)
        else:
            r = core.rank(tech, 5, ctx=ctx)
    except Exception:
        r = core.rank(tech, 5, ctx=ctx)
    if not r: return ""
    s = "POLICY (urutan eksploit dari bandit, ikuti dari atas):\n" + " > ".join(r)
    few = core.retrieve(tech, target, ctx=ctx)
    if few: s += "\n\nDULU BERHASIL di konteks mirip:\n" + "\n".join(f"- {x}" for x in few)
    return s
