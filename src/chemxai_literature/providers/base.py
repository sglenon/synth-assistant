from __future__ import annotations

from pathlib import Path
from typing import Protocol, TypeVar

from pydantic import BaseModel

from chemxai_literature.schemas.paper import ParsedPaperOutput

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class PaperParser(Protocol):
    def parse(self, file_path: Path, paper_id: str) -> ParsedPaperOutput:
        ...


class ChatProvider(Protocol):
    async def extract(
        self,
        *,
        schema: type[SchemaT],
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
    ) -> tuple[SchemaT, str]:
        ...
