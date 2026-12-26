"""Konfigurasi: defaults < ~/.darkcode/config.toml < ./.darkcode/config.toml < env."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

HOME = Path(os.environ.get("DARKCODE_HOME", Path.home() / ".darkcode"))
PROJECT_DIR = Path(".darkcode")


@dataclass
class ModelConfig:
    provider: str = "openai"
    name: str = "gpt-4o-mini"
    base_url: str = ""
    api_key: str = ""
    temperature: float = 0.2
    max_tokens: int = 8192
    timeout: float = 300.0


@dataclass
class AgentConfig:
    max_steps: int = 300
    subagent_steps: int = 60
    context_budget: int = 160_000   # karakter, bukan token
    auto_compact: bool = True
    stream: bool = True


@dataclass
class Config:
    target: str = ""
    model: ModelConfig = field(default_factory=ModelConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    permissions: str = "auto"
    mode: str = "hack"        # ask | auto | readonly
    root: Path = field(default_factory=Path.cwd)
    verify_tls: bool = True

    def __post_init__(self) -> None:
        if not self.permissions:
            self.permissions = (
                os.environ.get("DARKCODE_PERMISSIONS")
                or os.environ.get("DARKCODE_PERM")
                or "ask"
            )

    @classmethod
    def load(cls) -> Config:
        cfg = cls()
        for path in (HOME / "config.toml", PROJECT_DIR / "config.toml"):
            if path.is_file():
                cfg._merge(tomllib.loads(path.read_text()))
        cfg._env()
        return cfg

    def _merge(self, data: dict) -> None:
        for key, value in (data.get("model") or {}).items():
            if hasattr(self.model, key):
                setattr(self.model, key, value)
        for key, value in (data.get("agent") or {}).items():
            if hasattr(self.agent, key):
                setattr(self.agent, key, value)
        for key in ("permissions", "verify_tls"):
            if key in data:
                setattr(self, key, data[key])

    def _env(self) -> None:
        m = {
            "DARKCODE_PROVIDER": ("model", "provider", str),
            "DARKCODE_MODEL": ("model", "name", str),
            "DARKCODE_BASE_URL": ("model", "base_url", str),
            "DARKCODE_API_KEY": ("model", "api_key", str),
            "DARKCODE_TIMEOUT": ("model", "timeout", float),
        "DARKCODE_TIMEOUT": ("model", "timeout", float),
            "DARKCODE_PERMISSIONS": ("permissions", None, str),
            "DARKCODE_PERM": ("permissions", None, str),
        }
        for env, (section, attr, cast) in m.items():
            raw = os.environ.get(env)
            if raw is None:
                continue
            if attr is None:
                setattr(self, section, cast(raw))
            else:
                setattr(getattr(self, section), attr, cast(raw))

    def resolve_model(self) -> None:
        """Isi base_url/api_key default sesuai provider."""
        if self.model.base_url:
            return
        if self.model.provider == "anthropic":
            self.model.base_url = "https://api.anthropic.com/v1"
            self.model.api_key = self.model.api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        elif self.model.provider == "ollama":
            self.model.base_url = "http://localhost:11434/v1"
        else:
            self.model.base_url = "https://api.openai.com/v1"
            self.model.api_key = self.model.api_key or os.environ.get("OPENAI_API_KEY", "")
            