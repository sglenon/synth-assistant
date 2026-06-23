"""Pydantic models for annotation review results."""

from __future__ import annotations

from datetime import date
from typing import List, Literal

from pydantic import BaseModel, ConfigDict, Field


ReviewStatus = Literal[
    "Correct",
    "Partially correct",
    "Incorrect",
    "Unsupported",
    "Missing",
    "Not reported",
    "Ambiguous",
]


class FieldReviewResult(BaseModel):
    """Annotation result for a single extracted field."""

    model_config = ConfigDict(extra="forbid")

    field_name: str = Field(..., description="Name of the extracted field being reviewed")
    extracted_value: str | None = Field(
        default=None, description="The value extracted by the model"
    )
    reviewed_status: ReviewStatus = Field(
        ..., description="Reviewer's assessment of the extracted value"
    )
    notes: str = Field(default="", description="Reviewer notes or corrections")


class EvidenceReviewResult(BaseModel):
    """Annotation result for evidence quality of a single field."""

    model_config = ConfigDict(extra="forbid")

    quote_present: bool = Field(..., description="Whether a supporting quote was provided")
    supports_extracted: bool = Field(
        ..., description="Whether the quote actually supports the extracted value"
    )
    page_correct: bool = Field(
        ..., description="Whether the cited page number is correct"
    )
    page_number: int | None = Field(
        default=None, description="The page number cited for this evidence"
    )
    notes: str = Field(default="", description="Reviewer notes on evidence quality")


class RationaleReviewResult(BaseModel):
    """Annotation result for the reasoning/rationale quality."""

    model_config = ConfigDict(extra="forbid")

    explicitly_stated: bool = Field(
        ..., description="Rationale is explicitly stated in the source text"
    )
    reasonable_inference: bool = Field(
        ..., description="Rationale is a reasonable inference from context"
    )
    unsupported: bool = Field(
        ..., description="Rationale is not supported by the source"
    )
    misattributed: bool = Field(
        ..., description="Rationale is attributed to wrong source or section"
    )
    notes: str = Field(default="", description="Reviewer notes on rationale quality")


class RecordAnnotation(BaseModel):
    """Complete annotation for a single extracted record."""

    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(..., description="Original extraction record ID")
    paper_id: str | None = Field(default=None, description="Source paper identifier")
    anon_id: str = Field(..., description="Anonymized ID used during blind review")
    field_reviews: List[FieldReviewResult] = Field(
        default_factory=list, description="Per-field review results"
    )
    evidence_reviews: List[EvidenceReviewResult] = Field(
        default_factory=list, description="Per-evidence review results"
    )
    rationale_reviews: List[RationaleReviewResult] = Field(
        default_factory=list, description="Per-rationale review results"
    )
    reviewer_name: str = Field(..., description="Name or identifier of the reviewer")
    review_date: date = Field(..., description="Date the review was completed")
    pre_adjudication: bool = Field(
        default=True,
        description="True if this is a pre-adjudication annotation (before inter-rater reconciliation)",
    )
