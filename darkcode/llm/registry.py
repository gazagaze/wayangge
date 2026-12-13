from __future__ import annotations

from darkcode.llm.base import Provider

OPENAI_LIKE = {"openai", "openai_compat", "compat", "local", "ollama", "openrouter"}


def provider_name(cfg) -> str:
    model = getattr(cfg, "model", None)
    raw = getattr(model, "provider", None) or getattr(cfg, "provider", None) or "anthropic"
    return str(raw).lower()


def build(cfg) -> Provider:
    name = provider_name(cfg)
    if name == "fake":
        from darkcode.llm.fake import FakeProvider

        return FakeProvider(cfg)
    if name == "anthropic":
        from darkcode.llm.anthropic import AnthropicProvider

        return AnthropicProvider(cfg)
    if name in OPENAI_LIKE:
        try:
            from darkcode.llm.openai_compat import OpenAICompatProvider as cls
        except ImportError:
            from darkcode.llm.openai_compat import OpenAICompat as cls

        return cls(cfg)
    raise SystemExit(f"provider tidak dikenal: {name}")
