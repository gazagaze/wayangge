"""Loader plugin: file .py di ~/.darkcode/plugins dan ./.darkcode/plugins.

Plugin mendaftarkan tool lewat decorator tool biasa. Loader mencatat tool
milik plugin agar bisa di-unload bersih.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from darkcode.config import HOME
from darkcode.tools import base as tbase


class PluginError(Exception):
    pass


class Loaded:
    def __init__(self, name: str, path: Path, tools: list[str]) -> None:
        self.name = name
        self.path = path
        self.tools = tools


_LOADED: dict[str, Loaded] = {}


def dirs(root: Path) -> list[Path]:
    return [HOME / "plugins", root / ".darkcode" / "plugins"]


def discover(root: Path) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for d in dirs(root):
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.py")):
            if f.name.startswith("_"):
                continue
            found[f.stem] = f
    return found


def load_file(path: Path) -> Loaded:
    name = path.stem
    if name in _LOADED:
        return _LOADED[name]
    before = set(tbase.REGISTRY)
    spec = importlib.util.spec_from_file_location(f"darkcode_plugin_{name}", path)
    if not spec or not spec.loader:
        raise PluginError(f"tidak bisa memuat {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise PluginError(f"{name}: {type(exc).__name__}: {exc}") from exc
    added = sorted(set(tbase.REGISTRY) - before)
    if not added:
        raise PluginError(f"{name}: tidak ada tool yang didaftarkan")
    meta = getattr(module, "PLUGIN", {})
    if meta.get("requires") and not _deps_ok(meta["requires"]):
        unload(name, added)
        raise PluginError(f"{name}: dependency kurang: {meta['requires']}")
    loaded = Loaded(name, path, added)
    _LOADED[name] = loaded
    return loaded


def _deps_ok(modules: list[str]) -> bool:
    import importlib.util as iu
    return all(iu.find_spec(m) for m in modules)


def unload(name: str, tools: list[str] | None = None) -> None:
    entry = _LOADED.pop(name, None)
    for tool_name in tools if tools is not None else (entry.tools if entry else []):
        tbase.REGISTRY.pop(tool_name, None)


def load_all(root: Path, allow: list[str] | None = None,
             enabled: bool = True) -> tuple[list[Loaded], list[str]]:
    if not enabled:
        return [], []
    ok: list[Loaded] = []
    errors: list[str] = []
    for name, path in discover(root).items():
        if allow and name not in allow:
            continue
        try:
            ok.append(load_file(path))
        except PluginError as exc:
            errors.append(str(exc))
    return ok, errors


def loaded() -> list[Loaded]:
    return list(_LOADED.values())