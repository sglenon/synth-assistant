from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .base import BaseOutput


class ConditionParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    solvent: str | None = None
    temperature: str | None = None
    reaction_time: str | None = None
    catalyst_or_acid: str | None = None
    base: str | None = None
    atmosphere: str | None = None
    workup: str | None = None
    purification: str | None = None
    starting_materials: list[str] = Field(default_factory=list)
    notes: str | None = None


class RecommendedCondition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rank: int = Field(ge=1)
    condition: ConditionParams
    reason: str
    supporting_synthesis_ids: list[str] = Field(default_factory=list)
    safety_or_feasibility_notes: list[str] = Field(default_factory=list)


class OptimizationRecommendationOutput(BaseOutput):
    output_type: Literal["optimization_recommendation"] = "optimization_recommendation"

    compound_name: str | None = None
    based_on_comparison_ids: list[str] = Field(default_factory=list)
    based_on_synthesis_ids: list[str] = Field(default_factory=list)
    recommended_next_conditions: list[RecommendedCondition] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    rejected_ideas: list[str] = Field(default_factory=list)
    source_pages: list[int] = Field(default_factory=list)
