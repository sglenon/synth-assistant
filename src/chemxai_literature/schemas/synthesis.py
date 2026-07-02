from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .base import BaseOutput, Evidence, ReactionClass


class Reagent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    role: str | None = None
    amount: str | None = None
    mmol: float | None = Field(default=None, ge=0)
    equivalents: float | None = Field(default=None, ge=0)


class OrganicTwoPrecursorBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    precursor_a: str | None = None
    precursor_a_role: str | None = None
    precursor_b: str | None = None
    precursor_b_role: str | None = None
    condensation_type: str | None = None
    water_removal_strategy: str | None = None
    acid_or_catalyst: str | None = None
    reflux_condition: str | None = None
    recrystallization_solvent: str | None = None


class MetalComplexBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ligand: str | None = None
    metal_salt: str | None = None
    metal_ion: str | None = None
    metal_to_ligand_ratio: str | None = None
    counterion: str | None = None
    coordination_geometry: str | None = None
    denticity_or_donor_atoms: list[str] = Field(default_factory=list)
    complex_color: str | None = None


class InorganicBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    method: str | None = None
    precursors: list[str] = Field(default_factory=list)
    calcination_temperature: str | None = None
    calcination_time: str | None = None
    ph_or_mineralizer: str | None = None
    aging_or_gelation_time: str | None = None
    autoclave_fill_or_pressure: str | None = None
    annealing_atmosphere: str | None = None
    crystalline_phase: str | None = None


class SynthesisBase(BaseOutput):
    output_type: Literal["synthesis"] = "synthesis"

    reaction_class: ReactionClass | None = None
    compound_name: str | None = None
    target_class: str | None = None
    starting_materials: list[Reagent] = Field(default_factory=list)
    solvent: str | None = None
    solvent_volume: str | None = None
    catalyst_or_additive: str | None = None
    base: str | None = None
    atmosphere: str | None = None
    temperature: str | None = None
    reaction_time: str | None = None
    stoichiometry_note: str | None = None
    workup: str | None = None
    purification: str | None = None
    yield_percent: float | None = Field(default=None, ge=0, le=100)
    physical_description: str | None = None
    melting_point: str | None = None
    notes: str | None = None
    organic: OrganicTwoPrecursorBlock | None = None
    metal_complex: MetalComplexBlock | None = None
    inorganic: InorganicBlock | None = None
    characterization_id: str | None = None
    rationale_id: str | None = None
    source_pages: list[int] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)

    @field_validator("source_pages")
    @classmethod
    def unique_sorted_pages(cls, value: list[int]) -> list[int]:
        return sorted({page for page in value if page >= 1})

    @field_validator("output_type", mode="before")
    @classmethod
    def normalize_output_type(cls, value: str) -> str:
        if value in (None, "", "synthesis_parameters"):
            return "synthesis"
        return value

    @property
    def reaction_type(self) -> str | None:
        return self.reaction_class.value if self.reaction_class else None

    @property
    def amine_component(self) -> str | None:
        return self.organic.precursor_a if self.organic else None

    @property
    def aldehyde_or_ketone_component(self) -> str | None:
        return self.organic.precursor_b if self.organic else None

    @property
    def catalyst_or_acid(self) -> str | None:
        if self.organic and self.organic.acid_or_catalyst:
            return self.organic.acid_or_catalyst
        return self.catalyst_or_additive

    @property
    def imine_formation_condition(self) -> str | None:
        return self.organic.condensation_type if self.organic else None

    @property
    def recrystallization_solvent(self) -> str | None:
        return self.organic.recrystallization_solvent if self.organic else None


class OrganicSynthesis(SynthesisBase):
    reaction_class: Literal[ReactionClass.ORGANIC_TWO_PRECURSOR]  # type: ignore[assignment]


class MetalComplexSynthesis(SynthesisBase):
    reaction_class: Literal[ReactionClass.METAL_COMPLEX]  # type: ignore[assignment]


class InorganicSynthesis(SynthesisBase):
    reaction_class: Literal[ReactionClass.INORGANIC]  # type: ignore[assignment]


SynthesisRecord = Annotated[
    Union[OrganicSynthesis, MetalComplexSynthesis, InorganicSynthesis],
    Field(discriminator="reaction_class"),
]


def build_synthesis_record(base: SynthesisBase) -> SynthesisRecord | SynthesisBase:
    """Convert wire schema output to typed discriminated-union record."""
    data = base.model_dump()
    rc = base.reaction_class
    if rc == ReactionClass.ORGANIC_TWO_PRECURSOR:
        return OrganicSynthesis.model_validate(data)
    elif rc == ReactionClass.METAL_COMPLEX:
        return MetalComplexSynthesis.model_validate(data)
    if rc == ReactionClass.INORGANIC:
        return InorganicSynthesis.model_validate(data)
    return base  # type: ignore[return-value]


class SynthesisExtractionBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    syntheses: list[SynthesisBase] = Field(default_factory=list)


# Backward-compat alias — keep so existing imports don't break
SynthesisParameterOutput = SynthesisBase
