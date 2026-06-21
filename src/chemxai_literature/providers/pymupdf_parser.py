from __future__ import annotations

from pathlib import Path

import fitz

from chemxai_literature.schemas.paper import PageSegment, ParsedPaperOutput


class PyMuPDFParser:
    """Read text-layer PDFs while preserving one-based page numbers."""

    def __init__(self, min_page_text_chars: int = 80):
        self.min_page_text_chars = min_page_text_chars

    def parse(self, file_path: Path, paper_id: str) -> ParsedPaperOutput:
        if file_path.suffix.lower() != ".pdf":
            raise ValueError(f"Expected a PDF file, got: {file_path}")
        if not file_path.exists():
            raise FileNotFoundError(file_path)

        pages: list[PageSegment] = []
        with fitz.open(file_path) as document:
            if document.page_count == 0:
                raise ValueError(f"PDF has no pages: {file_path}")

            for page_index in range(document.page_count):
                page = document.load_page(page_index)
                blocks = page.get_text("blocks", sort=True)
                text_parts = [
                    str(block[4]).strip()
                    for block in blocks
                    if len(block) >= 5 and str(block[4]).strip()
                ]
                text = "\n".join(text_parts)
                pages.append(
                    PageSegment(
                        page=page_index + 1,
                        text=text,
                        ocr_required=len(text.strip()) < self.min_page_text_chars,
                    )
                )

        return ParsedPaperOutput(
            paper_id=paper_id,
            source_file=file_path.name,
            page_segments=pages,
        )
