from __future__ import annotations

from pathlib import Path

from chemxai_literature.config import Settings


def test_settings_from_env_uses_chemxai_api_key(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("CHEMXAI_PROVIDER", "openrouter")
    monkeypatch.setenv("CHEMXAI_API_KEY", "chemxai-key")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    monkeypatch.setenv("CHEMXAI_BASE_URL", "https://openrouter.ai/api/v1")

    settings = Settings.from_env(tmp_path)

    assert settings.provider == "openrouter"
    assert settings.api_key == "chemxai-key"
    assert settings.base_url == "https://openrouter.ai/api/v1"


def test_settings_from_env_falls_back_to_openai_api_key(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("CHEMXAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    settings = Settings.from_env(tmp_path)

    assert settings.provider == "openai"
    assert settings.api_key == "openai-key"
