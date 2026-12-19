"""Direct mode: harness pilih & eksekusi tool tanpa menunggu LLM."""
from __future__ import annotations

from darkcode.ml import core as ml_core


def direct_step(tech: str, ctx: dict, available: list[str]) -> tuple[str, dict]:
    ranked = ml_core.rank(tech, 8, ctx=ctx) if tech else []
    tool = ranked[0] if ranked else (available[0] if available else "run_command")
    url = ctx.get("url", "") or ("https://" + ctx.get("target", ""))
    host = ctx.get("host", "") or ctx.get("target", "")
    params = {
        "url": url, "base": url, "host": host,
        "domain": host, "target": host, "value": host,
        "query": host, "name": host, "path": ".", "args": "",
        "tech": tech,
    }
    return tool, params
