from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .characterization import CharacterizationOutput
from .comparison import ExperimentComparisonOutput
from .optimization import OptimizationRecommendationOutput
from .paper import PaperSummaryOutput, ParsedPaperOutput
from .rationale import RationaleOutput
from .synthesis import SynthesisParameterOutput


class CompoundRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    compound_name: str | None = None
    paper_id: str | None = None
    synthesis: SynthesisParameterOutput | None = None
    characterization: CharacterizationOutput | None = None
    rationale: RationaleOutput | None = None
    comparison: ExperimentComparisonOutput | None = None
    optimization: OptimizationRecommendationOutput | None = None


class LiteratureRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paper: ParsedPaperOutput
    summary: PaperSummaryOutput
    compounds: list[CompoundRecord] = Field(default_factory=list)
