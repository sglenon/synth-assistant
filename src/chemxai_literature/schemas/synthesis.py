from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .base import BaseOutput, Evidence


class Reagent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    role: str | None = None
    amount: str | None = None
    mmol: float | None = Field(default=None, ge=0)
    equivalents: float | None = Field(default=None, ge=0)


class SynthesisParameterOutput(BaseOutput):
    output_type: Literal["synthesis_parameters"] = "synthesis_parameters"

    compound_name: str | None = None
    target_class: str | None = None
    reaction_type: str | None = None
    starting_materials: list[Reagent] = Field(default_factory=list)
    amine_component: str | None = None
    aldehyde_or_ketone_component: str | None = None
    solvent: str | None = None
    catalyst_or_acid: str | None = None
    base: str | None = None
    temperature: str | None = None
    reaction_time: str | None = None
    atmosphere: str | None = None
    imine_formation_condition: str | None = None
    water_removal_strategy: str | None = None
    workup: str | None = None
    purification: str | None = None
    recrystallization_solvent: str | None = None
    yield_percent: float | None = Field(default=None, ge=0, le=100)
    physical_description: str | None = None
    melting_point: str | None = None
    metal_screening: list[str] = Field(default_factory=list)
    binding_site_rationale: str | None = None
    colorimetric_response: str | None = None
    notes: str | None = None
    characterization_id: str | None = None
    rationale_id: str | None = None
    source_pages: list[int] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)

    @field_validator("source_pages")
    @classmethod
    def unique_sorted_pages(cls, value: list[int]) -> list[int]:
        return sorted({page for page in value if page >= 1})


class SynthesisExtractionBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    syntheses: list[SynthesisParameterOutput] = Field(default_factory=list)
