from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _flag(name: str, default: str = "1") -> bool:
    return os.getenv(name, default).strip().lower() not in ("0", "false", "no", "off")


@dataclass
class Config:
    provider: str = field(default_factory=lambda: os.getenv("DARKCODE_PROVIDER", "anthropic"))
    api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    base_url: str = field(default_factory=lambda: os.getenv("DARKCODE_BASE_URL", ""))
    model: str = field(default_factory=lambda: os.getenv("DARKCODE_MODEL", "claude-sonnet-4-20250514"))
    verify_tls: bool = field(default_factory=lambda: _flag("DARKCODE_VERIFY_TLS"))
    max_tokens: int = field(default_factory=lambda: int(os.getenv("DARKCODE_MAX_TOKENS", "4096")))
    max_turns: int = field(default_factory=lambda: int(os.getenv("DARKCODE_MAX_TURNS", "12")))


def load() -> Config:
    cfg = Config()
    if not cfg.api_key:
        raise SystemExit("ANTHROPIC_API_KEY belum diset. Copy .env.example ke .env dulu.")
    return cfg
