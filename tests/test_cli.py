from __future__ import annotations

from darkcode.cli import _config


def test_api_key_dari_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    cfg = _config(provider="openai")
    assert cfg.model.api_key == "sk-test"


def test_api_key_anthropic(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "ant-test")
    cfg = _config(provider="anthropic")
    assert cfg.model.api_key == "ant-test"


def test_api_key_eksplisit_menang(monkeypatch):
    monkeypatch.setenv("DARKCODE_API_KEY", "generic")
    cfg = _config(provider="openai")
    assert cfg.model.api_key == "generic"


def test_provider_dan_permissions_dari_env(monkeypatch):
    monkeypatch.setenv("DARKCODE_PROVIDER", "fake")
    monkeypatch.setenv("DARKCODE_PERMISSIONS", "auto")
    cfg = _config()
    assert cfg.model.provider == "fake"
    assert cfg.permissions == "auto"
