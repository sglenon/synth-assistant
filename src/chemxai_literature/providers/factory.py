from __future__ import annotations

from chemxai_literature.config import Settings
from chemxai_literature.providers.base import ChatProvider
from chemxai_literature.providers.google_gemini import GoogleGeminiProvider
from chemxai_literature.providers.openai_chat import OpenAIChatProvider

_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def build_chat_provider(*, settings: Settings, default_model: str) -> ChatProvider:
    provider = settings.provider.strip().lower()
    if provider == "openai":
        return OpenAIChatProvider(
            api_key=settings.api_key,
            default_model=default_model,
            base_url=settings.base_url,
            structured_output_method="json_schema",
        )

    if provider == "openrouter":
        return OpenAIChatProvider(
            api_key=settings.api_key,
            default_model=default_model,
            base_url=settings.base_url or _OPENROUTER_BASE_URL,
            structured_output_method="function_calling",
        )

    if provider == "google":
        return GoogleGeminiProvider(
            api_key=settings.api_key,
            default_model=default_model,
            base_url=settings.base_url,
        )

    raise ValueError(
        f"Unsupported CHEMXAI_PROVIDER '{settings.provider}'. "
        "Expected 'openai', 'openrouter', or 'google'."
    )
