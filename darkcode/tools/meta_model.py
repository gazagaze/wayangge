from __future__ import annotations

from darkcode.model_info import describe
from darkcode.tools.base import get_ctx, tool


@tool("model_info", "Sebutkan provider, model, endpoint, dan izin yang sedang dipakai.",
      {"type": "object", "properties": {}}, category="meta", danger="safe")
async def model_info() -> str:
    cfg = getattr(get_ctx(), "cfg", None)
    if cfg is None:
        from darkcode.config import Config

        cfg = Config.load()
    return describe(cfg)
