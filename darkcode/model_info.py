from __future__ import annotations

import os


def mask(value: str) -> str:
    if not value:
        return "(kosong)"
    if len(value) <= 12:
        return value[:4] + "..."
    return value[:6] + "..." + value[-4:]


def _origin(env_name: str, cfg_value: str) -> str:
    return "env" if os.environ.get(env_name) else ("config" if cfg_value else "default")


def describe(cfg) -> str:
    model = cfg.model
    return "\n".join([
        f"provider  : {model.provider} ({_origin('DARKCODE_PROVIDER', model.provider)})",
        f"model     : {model.name} ({_origin('DARKCODE_MODEL', model.name)})",
        f"base_url  : {model.base_url or '(default provider)'}",
        f"api_key   : {mask(model.api_key)} ({_origin('DARKCODE_API_KEY', model.api_key)})",
        f"sampling  : temperature={model.temperature} max_tokens={model.max_tokens}",
        f"perm      : {getattr(cfg, 'permissions', '?')}",
    ])


def runtime_line(cfg) -> str:
    return (f"Runtime aktif: provider={cfg.model.provider} "
            f"model={cfg.model.name} perm={getattr(cfg, 'permissions', '?')}. "
            "Kalau user tanya model, jawab dari runtime ini, jangan menebak.")
