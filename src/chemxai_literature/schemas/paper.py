from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .base import BaseOutput, SectionLabel


class PageSegment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1)
    text: str
    labels: list[SectionLabel] = Field(default_factory=list)
    ocr_required: bool = False


class ParsedPaperOutput(BaseOutput):
    output_type: Literal["parsed_paper"] = "parsed_paper"

    title: str | None = None
    authors: list[str] = Field(default_factory=list)
    year: int | None = Field(default=None, ge=1600, le=2200)
    doi: str | None = None
    page_segments: list[PageSegment] = Field(default_factory=list)


class PaperSummaryOutput(BaseOutput):
    output_type: Literal["paper_summary"] = "paper_summary"

    title: str | None = None
    authors: list[str] = Field(default_factory=list)
    year: int | None = None
    doi: str | None = None
    compound_or_system: str | None = None
    synthesis_route: str | None = None
    conditions_used: str | None = None
    characterization_confirmation: str | None = None
    metal_sensing_behavior: str | None = None
    author_rationale: str | None = None
    relevance_to_project: str | None = None
    things_to_try: list[str] = Field(default_factory=list)
    things_to_avoid: list[str] = Field(default_factory=list)
    synthesis_ids: list[str] = Field(default_factory=list)
    characterization_ids: list[str] = Field(default_factory=list)
    rationale_ids: list[str] = Field(default_factory=list)
    source_pages: list[int] = Field(default_factory=list)
