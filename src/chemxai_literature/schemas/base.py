from __future__ import annotations

import enum
from datetime import datetime, timezone
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ReactionClass(str, enum.Enum):
    ORGANIC_TWO_PRECURSOR = "organic_two_precursor"
    METAL_COMPLEX = "metal_complex"
    INORGANIC = "inorganic"


class SectionLabel(StrEnum):
    METADATA = "metadata"
    ABSTRACT = "abstract"
    INTRODUCTION = "introduction"
    SYNTHESIS_PROCEDURE = "synthesis_procedure"
    CHARACTERIZATION = "characterization"
    BIOLOGICAL_TESTING = "biological_testing"
    METAL_BINDING_STUDY = "metal_binding_study"
    PHOTOPHYSICAL_STUDY = "photophysical_study"
    COMPUTATIONAL_METHOD = "computational_method"
    DISCUSSION_RATIONALE = "discussion_rationale"
    CONCLUSION = "conclusion"
    REFERENCES = "references"
    UNKNOWN = "unknown"
    COORDINATION_STUDY = "coordination_study"
    CRYSTAL_STRUCTURE = "crystal_structure"
    INORGANIC_SYNTHESIS = "inorganic_synthesis"
    SUPPORTING_INFORMATION = "supporting_information"


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1)
    section: SectionLabel | None = None
    quote: str = Field(min_length=1, max_length=900)

    @field_validator("quote")
    @classmethod
    def clean_quote(cls, value: str) -> str:
        return " ".join(value.split())


class BaseOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(default_factory=lambda: str(uuid4()))
    output_type: str
    paper_id: str | None = None
    source_file: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    confidence_score: float | None = Field(default=None, ge=0, le=1)
