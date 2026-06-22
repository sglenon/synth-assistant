from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .base import BaseOutput


class ExperimentalConditionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    compound_name: str | None = None
    target_class: str | None = None
    starting_materials: list[str] = Field(default_factory=list)
    solvent: str | None = None
    temperature: str | None = None
    reaction_time: str | None = None
    catalyst_or_acid: str | None = None
    base: str | None = None
    atmosphere: str | None = None
    workup: str | None = None
    purification: str | None = None
    yield_percent: float | None = Field(default=None, ge=0, le=100)
    observations: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class ClosestLiteratureEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    synthesis_id: str | None = None
    source_file: str | None = None
    compound_name: str | None = None
    solvent: str | None = None
    temperature: str | None = None
    reaction_time: str | None = None
    catalyst_or_acid: str | None = None
    base: str | None = None
    yield_percent: float | None = Field(default=None, ge=0, le=100)
    similarity_reason: str | None = None


class ExperimentComparisonOutput(BaseOutput):
    output_type: Literal["experiment_comparison"] = "experiment_comparison"

    compound_name: str | None = None
    literature_synthesis_ids: list[str] = Field(default_factory=list)
    your_conditions: ExperimentalConditionInput | None = None
    closest_literature: list[ClosestLiteratureEntry] = Field(default_factory=list)
    is_literature_consistent: bool | None = None
    agreements: list[str] = Field(default_factory=list)
    differences: list[str] = Field(default_factory=list)
    likely_issues: list[str] = Field(default_factory=list)
    interpretation: str | None = None
    uncertainties: list[str] = Field(default_factory=list)
    source_pages: list[int] = Field(default_factory=list)
