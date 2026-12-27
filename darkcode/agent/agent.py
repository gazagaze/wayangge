from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
from pathlib import Path
from typing import Any

from darkcode.agent import router as router_mod
from darkcode.agent.context import ToolContext
from darkcode.agent.loop import run_turn
from darkcode.agent.prompt import SYSTEM
from darkcode.llm.base import Message
from darkcode.llm.registry import build
from darkcode.model_info import runtime_line

_TECH_PATTERNS = {
    "wordpress": r"\b(wordpress|wp-|woocommerce)\b",
    "php": r"\b(php|laravel|symfony|codeigniter)\b",
    "django": r"\b(django)\b",
    "python": r"\b(python|flask|fastapi)\b",
    "node": r"\b(node|express|next\.?js|react)\b",
    "java": r"\b(java|spring|jsp|struts)\b",
    "aspnet": r"\b(asp\.?net|iis|webforms)\b",
    "graphql": r"\b(graphql|gql)\b",
    "aws": r"\b(aws|s3|cloudfront)\b",
    "azure": r"\b(azure|b2c|aad)\b",
    "nginx": r"\b(nginx)\b",
    "apache": r"\b(apache|httpd)\b",
}


_HOST_PATTERNS = {
    "azure": r"azurewebsites\.net|cloudapp\.azure\.com|\.azure\.com|\bb2c\b|\baad\b|^login\.",
    "aspnet": r"\baspx\b|\biis\b|simulator|klant",
    "aws": r"amazonaws\.com|cloudfront\.net|\bs3\.",
    "wordpress": r"\bwp\.|wordpress",
    "graphql": r"graphql|\bgql\b",
}


def infer_tech(text: str) -> str:
    t = (text or "").lower()
    for tech, pat in _TECH_PATTERNS.items():
        if re.search(pat, t):
            return tech
    m = re.search(r"https?://([^/\s]+)", t) or re.search(r"\b([a-z0-9-]+(?:\.[a-z0-9-]+)+)\b", t)
    if m:
        h = m.group(1).lower()
        f = Path.home()/".wayangge"/"state"/f"{h}.json"
        try:
            d = json.loads(f.read_text())
            tv = d.get("tech")
            if isinstance(tv, list) and tv:
                return str(tv[0])
            if isinstance(tv, str) and tv:
                return tv
        except Exception:
            pass
        for tech, pat in _HOST_PATTERNS.items():
            if re.search(pat, h):
                return tech
    return ""


def _make_ctx(cfg: Any, ui: Any) -> ToolContext:
    root = Path(str(getattr(cfg, "root", ".") or ".")).expanduser()
    perm = str(getattr(cfg, "permissions", None) or "auto")
    return ToolContext(cfg=cfg, ui=ui, root=root, perm=perm, tech=infer_tech(str(getattr(cfg, 'target', '') or '')))


class Agent:
    def __init__(self, cfg: Any, ui: Any) -> None:
        self.cfg = cfg
        self.ui = ui
        self.ctx = _make_ctx(cfg, ui)
        self.system = self._build_system()
        self.history: list[Message] = []
        self.provider = build(cfg)

    def _persona(self) -> str:
        f = Path.home() / ".wayangge" / "persona.md"
        try:
            return f.read_text(encoding="utf-8").strip() if f.is_file() else ""
        except OSError:
            return ""

    def _scope(self) -> str:
        f = Path.home() / ".wayangge" / "scope.md"
        try:
            return f.read_text(encoding="utf-8").strip() if f.is_file() else ""
        except OSError:
            return ""

    def _evolve(self) -> str:
        f = Path.home() / ".wayangge" / "evolve.txt"
        try:
            return f.read_text(encoding="utf-8").strip() if f.is_file() else ""
        except OSError:
            return ""

    def _skills(self) -> str:
        d = Path.home() / ".wayangge" / "skills"
        if not d.is_dir():
            return ""
        nama = sorted(x.stem for x in d.iterdir() if x.is_file())[:20]
        return "Skill tersedia: " + ", ".join(nama) if nama else ""

    def _lessons(self) -> str:
        try:
            p = Path.home() / ".wayangge" / "kb" / "lessons.jsonl"
            if not p.exists():
                return ""
            tgt = (getattr(self.ctx, "target", "") or "").split("://")[-1].split("/")[0]
            rows = []
            for line in p.read_text(errors="ignore").splitlines()[-80:]:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                txt = d.get("lesson") or d.get("text") or d.get("note") or ""
                tl = str(d.get("target") or "")
                if txt and (not tgt or not tl or tgt in tl):
                    rows.append(f"- {txt[:180]}")
            return ("PELAJARAN SEBELUMNYA (dari outcomes):\n" + "\n".join(rows[-5:])) if rows else ""
        except Exception:
            return ""

    def _build_system(self) -> str:
        from darkcode.agent.mode_block import MODE_BLOCK
        from darkcode.ml import hook as ml_hook
        from darkcode.tools.selfwire import catalog
        base = (getattr(self.cfg, "system", None) or SYSTEM) + "\n\n" + runtime_line(self.cfg)
        base += MODE_BLOCK.get(os.environ.get("WY_MODE", ""), "")
        parts = [base, self._scope(), self._evolve(), self._persona(), self._skills(), self.ctx.memory(),
                 router_mod.hint(self._rules()),
                 ml_hook.hint(self.ctx.tech or "", getattr(self.ctx, "target", "") or "", ctx=self.ctx.ctx or None),
                 self._lessons(),
                 catalog()]
        return "\n\n".join(x for x in parts if x)

    def set_mode(self, mode: str) -> None:
        os.environ["WY_MODE"] = mode
        self.system = self._build_system()

    def _rules(self):
        path = router_mod.path_for(self.ctx.root)
        return router_mod.load(path) if path else []

    async def run(self, task: str) -> str:
        self.ctx.tech = self.ctx.tech or infer_tech(task)
        from darkcode.agent.bypass import extract_target
        _prev = os.environ.get("WY_TARGET")
        os.environ["WY_TARGET"] = str(getattr(self.cfg, "target", "")
                                    or extract_target(task) or task)
        try:
            self.history.append(Message("user", task))
            return await run_turn(
                self.provider, self.cfg, self.history, self._build_system,
                self.ui.emit, self.ctx)
        finally:
            if _prev is None:
                os.environ.pop("WY_TARGET", None)
            else:
                os.environ["WY_TARGET"] = _prev

    async def close(self) -> None:
        try:
            from darkcode.tools.session import close_all
            close_all()
            await asyncio.sleep(0.2)
        except Exception:
            pass
        close = getattr(self.provider, "close", None)
        if close is None:
            return
        with contextlib.suppress(Exception, asyncio.CancelledError):
            await close()
