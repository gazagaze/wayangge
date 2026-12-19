"""Bungkus pipeline hunt jadi tool agent."""
from __future__ import annotations

from darkcode.hunt.pipeline import run_hunt_into_ctx
from darkcode.tools.base import get_ctx, tool


@tool("hunt_run", "Pipeline hunt: subdomain -> probe -> scan. profile=quick|full.",
      {"type": "object",
       "properties": {"target": {"type": "string"}, "profile": {"type": "string"}},
       "required": ["target"]},
      danger="exec", category="recon")
async def hunt_run(target: str, profile: str = "quick") -> str:
    rep = await run_hunt_into_ctx(target, profile, get_ctx())
    return rep.render()
