from __future__ import annotations

import inspect
import json
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from darkcode.util.text import truncate

CTX: ContextVar[Any] = ContextVar("darkcode_ctx", default=None)
BUDGET: ContextVar[Any] = ContextVar("darkcode_budget", default=None)

LITE = {
    "read_file", "write_file", "edit_file", "list_dir", "grep", "run_command",
    "python", "web_search", "fetch_url", "todo_write", "external_status",
    "port_scan", "header_audit", "rpc_scan", "dns_lookup", "sqlmap_scan", "http_fingerprint",
    "run_process",
}

META = {"tool_search", "tool_call", "tools_catalog", "selftest"}
CORE = LITE | META
FILTER: set[str] | None = CORE
ORDER: list[str] = []


def set_order(names: list[str]) -> None:
    global ORDER
    ORDER = list(names or [])


def set_filter(names: set[str] | None) -> None:
    global FILTER
    FILTER = names


@dataclass
class ToolSpec:
    name: str
    description: str
    schema: dict
    func: Callable[..., Awaitable[Any]]
    danger: str = "safe"
    category: str = "misc"


REGISTRY: dict[str, ToolSpec] = {}


def get_ctx() -> Any:
    return CTX.get()


class Registry:
    def __init__(self) -> None:
        self._tools = REGISTRY

    def register(self, name, description, schema=None, danger="safe", category="misc"):
        def deco(func):
            self._tools[name] = ToolSpec(
                name, description,
                schema or {"type": "object", "properties": {}},
                func, danger, category)
            return func
        return deco

    def get(self, name):
        return self._tools.get(name)

    @property
    def tools(self):
        """Semua tool (dict keys) — untuk kompatibilitas."""
        return self._tools.keys() if isinstance(self._tools, dict) else self._tools

    def __contains__(self, n):
        return n in self._tools

    def __len__(self):
        return len(self._tools)

    def names(self):
        return sorted(self._tools)

    def categories(self):
        c: dict[str, list[str]] = {}
        for s in self._tools.values():
            c.setdefault(s.category, []).append(s.name)
        return c

    def specs(self) -> list[dict]:
        allow = None if FILTER is None else (set(FILTER) | CORE)
        items = [t for t in self._tools.values() if allow is None or t.name in allow]
        if ORDER:
            items.sort(key=lambda t: ORDER.index(t.name) if t.name in ORDER else 999)
        return [
            {"name": t.name, "description": t.description, "input_schema": t.schema}
            for t in items
        ]

    def all_specs(self) -> list[dict]:
        return [
            {"name": t.name, "description": t.description, "input_schema": t.schema}
            for t in self._tools.values()
        ]

    async def call(self, name, args, max_chars=20000):
        s = self._tools.get(name)
        if s is None:
            return f"ERROR: unknown tool {name!r}"

        return await _invoke(s, args, max_chars)


registry = Registry()


def tool(name, description, schema=None, danger="safe", category="misc", **_x):
    return registry.register(name, description, schema, danger=danger, category=category)


_SEEN: dict[str, int] = {}
_ARG_ERR: dict[str, int] = {}
_DEDUP_CACHE: dict[str, str] = {}
_DEDUP_CAP = 2
_DEDUP_SKIP = {"run_background"}


def _dkey(name: str, args: dict) -> str:
    return name + "|" + json.dumps(args, sort_keys=True, default=str)


def reset_dedup() -> None:
    _SEEN.clear()


async def _invoke(spec: ToolSpec, args: dict, max_chars: int) -> str:
    ctx = CTX.get()
    if ctx is not None and not await ctx.guard(spec.danger, spec.category):
        return f"ERROR: {spec.name} diblokir (perm={ctx.perm})"

    if spec.name not in _DEDUP_SKIP:
        k = _dkey(spec.name, args)
        n = _SEEN.get(k, 0) + 1
        _SEEN[k] = n
        if n > _DEDUP_CAP:
            cached = _DEDUP_CACHE.get(k)
            if cached is not None:
                return f"(panggilan identik ke-{n}: {spec.name} — skip, hasil dari cache)\n{cached[:2000]}"
            return (f"(panggilan identik ke-{n}: {spec.name} {args}\n"
                    f"  hasilnya sudah ada di atas — JANGAN ulangi, ubah argumen atau lanjut)")

    budget = BUDGET.get()
    if budget is not None:
        reason = budget.reserve_tool_call()
        if reason:
            return f"ERROR: budget habis: {reason}"

    # validasi required args — cegah error "missing argument"
    required = spec.schema.get("required") or []
    missing = [k for k in required if k not in args or args[k] is None]
    if missing:
        _ARG_ERR[spec.name] = _ARG_ERR.get(spec.name, 0) + 1
        n_err = _ARG_ERR[spec.name]
        if n_err >= 3:
            return (f"ERROR: {spec.name} dipanggil {n_err}x tanpa argumen wajib {missing} — "
                    f"tool di-skip. Panggil dengan argumen lengkap atau tool lain.")
        return (f"ERROR: argumen salah untuk {spec.name}: missing {missing}\n"
                f"  wajib: {', '.join(required) or '-'}\n"
                f"  diterima: {', '.join(sorted(args)) or '(kosong)'}")

    try:
        r = spec.func(**args)
        if inspect.isawaitable(r):
            r = await r
    except TypeError as e:
        need = ", ".join(spec.schema.get("required") or []) or "-"
        got = ", ".join(sorted(args)) or "(kosong)"
        return (f"ERROR: argumen salah untuk {spec.name}: {e}\n"
                f"  wajib: {need}\n  diterima: {got}")
    except Exception as e:
        return f"ERROR: {type(e).__name__}: {e}"
    # simpan hasil ke cache dedup — untuk panggilan identik berikutnya
    if spec.name not in _DEDUP_SKIP:
        k = _dkey(spec.name, args)
        _DEDUP_CACHE[k] = truncate(r, 8000)
        # batasi ukuran cache — hapus entri lama jika > 200
        if len(_DEDUP_CACHE) > 200:
            for _old_k in list(_DEDUP_CACHE)[:50]:
                _DEDUP_CACHE.pop(_old_k, None)
    return truncate(r, max_chars)


async def execute(name, args, max_chars=20000):
    s = REGISTRY.get(name)
    if s is None:
        return f"ERROR: unknown tool {name!r}"
    return await _invoke(s, args, max_chars)
