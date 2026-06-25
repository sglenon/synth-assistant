from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .base import BaseOutput, Evidence


class CharacterizationOutput(BaseOutput):
    output_type: Literal["characterization"] = "characterization"

    compound_name: str | None = None
    ftir: list[str] = Field(default_factory=list)
    nmr_1h: list[str] = Field(default_factory=list)
    nmr_13c: list[str] = Field(default_factory=list)
    ms: list[str] = Field(default_factory=list)
    elemental_analysis: list[str] = Field(default_factory=list)
    uv_vis: list[str] = Field(default_factory=list)
    fluorescence: list[str] = Field(default_factory=list)
    pxrd: list[str] = Field(default_factory=list)
    single_crystal_xrd: list[str] = Field(default_factory=list)
    tga_dsc: list[str] = Field(default_factory=list)
    sem_tem: list[str] = Field(default_factory=list)
    bet_surface_area: list[str] = Field(default_factory=list)
    magnetic_moment: list[str] = Field(default_factory=list)
    xps: list[str] = Field(default_factory=list)
    melting_point: str | None = None
    synthesis_id: str | None = None
    source_pages: list[int] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)

    @field_validator("source_pages")
    @classmethod
    def unique_sorted_pages(cls, value: list[int]) -> list[int]:
        return sorted({page for page in value if page >= 1})


class CharacterizationExtractionBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    characterizations: list[CharacterizationOutput] = Field(default_factory=list)
