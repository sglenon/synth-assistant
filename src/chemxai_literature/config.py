from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    root_dir: Path
    provider: str
    api_key: str
    base_url: str | None
    extraction_model: str
    reasoning_model: str
    max_context_chars: int
    min_page_text_chars: int

    @classmethod
    def from_env(cls, root_dir: Path | None = None) -> "Settings":
        resolved_root = (root_dir or Path.cwd()).resolve()
        load_dotenv(resolved_root / ".env")

        return cls(
            root_dir=resolved_root,
            provider=os.getenv("CHEMXAI_PROVIDER", "openai"),
            api_key=os.getenv("CHEMXAI_API_KEY") or os.getenv("OPENAI_API_KEY", ""),
            base_url=os.getenv("CHEMXAI_BASE_URL"),
            extraction_model=os.getenv("CHEMXAI_MODEL", "gpt-4.1-mini"),
            reasoning_model=os.getenv("CHEMXAI_REASONING_MODEL", "gpt-4.1"),
            max_context_chars=int(os.getenv("CHEMXAI_MAX_CONTEXT_CHARS", "120000")),
            min_page_text_chars=int(os.getenv("CHEMXAI_MIN_PAGE_TEXT_CHARS", "80")),
        )

    def require_api_key(self) -> None:
        if not self.api_key:
            raise RuntimeError(
                "API key is missing. Copy .env.example to .env and set "
                "CHEMXAI_API_KEY or OPENAI_API_KEY."
            )
