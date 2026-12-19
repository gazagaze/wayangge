from __future__ import annotations

from darkcode.llm.base import Provider

OPENAI_LIKE = {"openai", "compat", "local", "ollama", "openrouter", "groq",
               "deepseek", "together", "mistral", "xai", "vllm", "lmstudio"}

def provider_name(cfg) -> str:
    m = getattr(cfg, "model", None)
    return str(getattr(m, "provider", None) or getattr(cfg, "provider", None) or "openai").lower()

def build(cfg) -> Provider:
    name = provider_name(cfg)
    model = cfg.model
    if name == "fake":
        from darkcode.llm.fake import FakeProvider
        return FakeProvider(cfg)
    if name == "anthropic":
        from darkcode.llm.anthropic import AnthropicProvider
        return AnthropicProvider(model, getattr(cfg, "verify_tls", True))
    if name in OPENAI_LIKE:
        from darkcode.llm.openai_compat import OpenAICompatProvider
        return OpenAICompatProvider(model, getattr(cfg, "verify_tls", True))
    raise SystemExit(f"provider tidak dikenal: {name}")
