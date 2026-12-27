"""Soft-vote ensemble: Thompson + LinUCB + prior. Add-on, tidak replace."""
from __future__ import annotations

import random

from darkcode.ml import core, policy


def ensemble_rank(tech: str = "", k: int = 5, ctx: dict | None = None,
                  seed: int = 7, rows: dict | None = None) -> list[str]:
    """Gabung 3 sumber ranking -> Reciprocal Rank Fusion -> top-k."""
    rng = random.Random(seed)
    rows = rows if rows is not None else (
        core._rows_for(tech) if hasattr(core, "_rows_for") else {}
    )
    sources: list[list[str]] = []

    try:
        sources.append(core.rank(tech, max(k * 3, 15), ctx=ctx, seed=seed))
    except Exception:
        pass

    if rows:
        try:
            import pathlib as _pl
            if (_pl.Path.home()/".wayangge"/"linucb.npz").exists():
                sources.append(policy.rank_linucb(rows, max(k * 3, 15),
                                                 tech=tech, ctx=ctx, rng=rng))
        except Exception:
            pass

    try:
        sources.append(core.rank_prior(tech, max(k * 3, 15), ctx=ctx))
    except Exception:
        pass

    if not sources:
        return []

    fusion: dict[str, float] = {}
    for ranked in sources:
        for i, tool in enumerate(ranked):
            fusion[tool] = fusion.get(tool, 0.0) + 1.0 / (60.0 + i + 1)

    ordered = sorted(fusion.items(), key=lambda kv: (-kv[1], kv[0]))
    return [t for t, _ in ordered[:k]]


def attach(owner) -> "EnsembleHandle":
    return EnsembleHandle(owner)


class EnsembleHandle:
    def __init__(self, owner):
        self.owner = owner

    def rank(self, tech: str = "", k: int = 5, ctx: dict | None = None,
             seed: int = 7) -> list[str]:
        return ensemble_rank(tech=tech, k=k, ctx=ctx, seed=seed)
