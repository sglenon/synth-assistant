from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    root_dir: Path
    openai_api_key: str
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
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            extraction_model=os.getenv("CHEMXAI_MODEL", "gpt-4.1-mini"),
            reasoning_model=os.getenv("CHEMXAI_REASONING_MODEL", "gpt-4.1"),
            max_context_chars=int(os.getenv("CHEMXAI_MAX_CONTEXT_CHARS", "120000")),
            min_page_text_chars=int(os.getenv("CHEMXAI_MIN_PAGE_TEXT_CHARS", "80")),
        )

    def require_api_key(self) -> None:
        if not self.openai_api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is missing. Copy .env.example to .env and set the key."
            )
