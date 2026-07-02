from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .base import BaseOutput, Evidence


class RationaleEvidence(Evidence):
    claim: str


class RationaleOutput(BaseOutput):
    output_type: Literal["rationale"] = "rationale"

    compound_name: str | None = None
    ligand_design: str | None = None
    donor_atoms: list[str] = Field(default_factory=list)
    expected_binding_mode: str | None = None
    metal_screening: list[str] = Field(default_factory=list)
    binding_site_rationale: str | None = None
    colorimetric_response: str | None = None
    metal_selectivity_reason: str | None = None
    optical_response_reason: str | None = None
    synthetic_condition_reason: str | None = None
    limitations_or_failed_approaches: list[str] = Field(default_factory=list)
    synthesis_id: str | None = None
    evidence: list[RationaleEvidence] = Field(default_factory=list)
    source_pages: list[int] = Field(default_factory=list)

    @field_validator("source_pages")
    @classmethod
    def unique_sorted_pages(cls, value: list[int]) -> list[int]:
        return sorted({page for page in value if page >= 1})


class RationaleExtractionBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rationales: list[RationaleOutput] = Field(default_factory=list)
