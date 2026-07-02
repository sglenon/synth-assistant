from __future__ import annotations

from pathlib import Path

import pytest

from chemxai_literature.config import Settings
from chemxai_literature.providers.factory import build_chat_provider
from chemxai_literature.providers.google_gemini import GoogleGeminiProvider
from chemxai_literature.providers.openai_chat import OpenAIChatProvider


def _settings(**overrides) -> Settings:
    data = {
        "root_dir": Path("/tmp"),
        "provider": "openai",
        "api_key": "test-key",
        "base_url": None,
        "extraction_model": "gpt-4.1-mini",
        "reasoning_model": "gpt-4.1",
        "max_context_chars": 120_000,
        "min_page_text_chars": 80,
    }
    data.update(overrides)
    return Settings(**data)


def test_build_chat_provider_openai_defaults():
    provider = build_chat_provider(
        settings=_settings(provider="openai"),
        default_model="gpt-4.1-mini",
    )

    assert isinstance(provider, OpenAIChatProvider)
    assert provider.base_url is None
    assert provider.structured_output_method == "json_schema"
    assert provider.default_model == "gpt-4.1-mini"


def test_build_chat_provider_openrouter_defaults():
    provider = build_chat_provider(
        settings=_settings(provider="openrouter"),
        default_model="google/gemini-2.0-flash",
    )

    assert isinstance(provider, OpenAIChatProvider)
    assert provider.base_url == "https://openrouter.ai/api/v1"
    assert provider.structured_output_method == "function_calling"
    assert provider.default_model == "google/gemini-2.0-flash"


def test_build_chat_provider_respects_explicit_base_url():
    provider = build_chat_provider(
        settings=_settings(provider="openrouter", base_url="https://example.test/v1"),
        default_model="google/gemini-2.0-flash",
    )

    assert isinstance(provider, OpenAIChatProvider)
    assert provider.base_url == "https://example.test/v1"


def test_build_chat_provider_google_defaults():
    provider = build_chat_provider(
        settings=_settings(provider="google"),
        default_model="google/gemini-2.0-flash",
    )

    assert isinstance(provider, GoogleGeminiProvider)
    assert provider.base_url == "https://generativelanguage.googleapis.com/v1beta"
    assert provider.default_model == "google/gemini-2.0-flash"


def test_google_provider_normalizes_openrouter_model_prefix():
    assert GoogleGeminiProvider._normalize_model("google/gemini-2.0-flash") == (
        "gemini-2.0-flash"
    )


def test_build_chat_provider_rejects_unknown_provider():
    with pytest.raises(ValueError, match="Unsupported CHEMXAI_PROVIDER"):
        build_chat_provider(
            settings=_settings(provider="anthropic"),
            default_model="claude-sonnet",
        )
