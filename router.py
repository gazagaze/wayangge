from __future__ import annotations
import time, datetime as dt
from .config import Model, Budget, load_models
from . import providers, memory

class Router:
    def __init__(self, models: dict[str, Model], budget: Budget):
        self.models, self.budget = models, budget
        self.fails: dict[str, tuple[int, float]] = {}
        self.spent = 0.0
        self.day = dt.date.today()

    # --- health ---
    def _healthy(self, key: str) -> bool:
        n, until = self.fails.get(key, (0, 0.0))
        return not (n >= 3 and time.time() < until)

    def _mark(self, key: str, ok: bool):
        if ok:
            self.fails[key] = (0, 0.0)
            return
        n, _ = self.fails.get(key, (0, 0.0))
        self.fails[key] = (n + 1, time.time() + 120)

    # --- ranking ---
    def rank(self, tags: set[str], min_ctx: int, exclude: set[str] | None = None) -> list[Model]:
        exclude = exclude or set()
        out = []
        for m in self.models.values():
            if m.key in exclude or m.ctx < min_ctx or not self._healthy(m.key):
                continue
            hit = len(m.tags & tags)
            if hit == 0 and "any" not in tags:
                continue
            health = memory.model_health(m.key)          # 0..1, default 0.5
            cost = (m.cost_in + m.cost_out) / 100.0      # penalti kecil
            out.append((hit * 2 + health - cost, m))
        out.sort(key=lambda x: x[0], reverse=True)
        return [m for _, m in out]

    def _check_budget(self, tokens: int, model: Model):
        if self.day != dt.date.today():
            self.spent, self.day = 0.0, dt.date.today()
        if self.spent >= self.budget.max_usd_per_day:
            raise RuntimeError("budget harian habis")
        est = (tokens / 1_000_000) * (model.cost_in + model.cost_out)
        if self.spent + est > self.budget.max_usd_per_day:
            raise RuntimeError("budget harian tidak cukup untuk panggilan ini")

    async def call(self, tags: set[str], messages: list[dict], *,
                   min_ctx: int = 0, max_tokens: int = 4096,
                   temperature: float = 0.4, exclude: set[str] | None = None) -> dict:
        approx = sum(len(m["content"]) for m in messages) // 4
        last = None
        for m in self.rank(tags, max(min_ctx, approx), exclude)[:4]:
            try:
                self._check_budget(approx + max_tokens, m)
                res = await providers.chat(m, messages, temperature=temperature,
                                           max_tokens=max_tokens)
                u = res.get("usage", {})
                used = u.get("prompt_tokens", 0) + u.get("completion_tokens", 0)
                self.spent += (used / 1_000_000) * (m.cost_in + m.cost_out)
                self._mark(m.key, True)
                memory.model_health_bump(m.key, +0.02)
                res["model"] = m.key
                return res
            except Exception as e:
                last = e
                self._mark(m.key, False)
                memory.model_health_bump(m.key, -0.05)
        raise RuntimeError(f"semua model gagal: {last}")