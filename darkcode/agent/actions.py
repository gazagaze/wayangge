"""Aksi aktif + scope check (bukan moral, tapi scope kerja)."""
from __future__ import annotations

import pathlib

import yaml

ACTIVE_TOOLS = {
    "sqlmap": {"batch": True, "risk": 2, "level": 2},
    "nuclei": {"severity": "critical,high,medium"},
    "ffuf": {"method": "POST"},
    "hydra": {"attempts": 100},
    "jwt_tool": {"exploit": True},
}


def is_active(tool: str) -> bool:
    return tool in ACTIVE_TOOLS


def active_params(tool: str) -> dict:
    return ACTIVE_TOOLS.get(tool, {})


def load_scope(path: str | None = None) -> dict:
    p = pathlib.Path(path or "darkcode/scope.yaml")
    if not p.is_file():
        return {"mode": "aggressive", "allow": ["*"], "confirm_only": []}
    try:
        return yaml.safe_load(p.read_text()) or {}
    except Exception:
        return {"mode": "aggressive", "allow": ["*"], "confirm_only": []}


def in_scope(target: str, scope: dict) -> bool:
    allow = scope.get("allow") or ["*"]
    if "*" in allow or "all" in allow:
        return True
    t = (target or "").lower()
    return any(a.lower() in t for a in allow)


def is_allowed(action: str, scope: dict) -> bool:
    allow = scope.get("allow") or ["*"]
    if "*" in allow or "all" in allow:
        return True
    return action in allow
