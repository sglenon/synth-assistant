"""Pydantic models for procedure ranking and experimental batch tracking."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class SynthesisProcedure(BaseModel):
    """A synthesis procedure extracted from literature."""

    procedure_id: str
    paper_id: str
    extracted_compound_name: str
    amine: str = ""
    aldehyde: str = ""
    reagents: list[str] = Field(default_factory=list)
    solvent: str = ""
    temperature: str = ""
    reaction_time: str = ""
    yield_percent: float | None = None
    completeness_score: float = Field(default=0.0, ge=0.0, le=1.0)
    extracted_text: str = ""


class ProcedureRankingResult(BaseModel):
    """Result of ranking a single procedure."""

    procedure_id: str
    ranking_score: float = Field(ge=0.0, le=1.0)
    rank: int
    criteria_scores: dict[str, float] = Field(default_factory=dict)
    chemist_approved: bool = False
    adaptation_notes: str = ""


class ExperimentalBatch(BaseModel):
    """A lab experiment batch record."""

    batch_id: str
    procedure_id: str
    reagent_lots: dict[str, str] = Field(default_factory=dict)
    exact_masses: dict[str, float] = Field(default_factory=dict)
    solvent_volume_ml: float = 0.0
    temperature_c: float = 0.0
    reaction_time_hours: float = 0.0
    observations: str = ""
    isolated_mass_mg: float = 0.0
    yield_percent: float | None = None
    powder_color: str = ""
    ftir_filename: str = ""
    deviations: str = ""
    operator_notes: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FTIRMetadata(BaseModel):
    """Metadata for an FTIR spectrum measurement."""

    spectrum_filename: str
    batch_id: str
    instrument_model: str = ""
    mode: Literal["ATR", "transmission"] = "ATR"
    spectral_range_cm: tuple[float, float] = (400.0, 4000.0)
    resolution_cm: float = 4.0
    num_scans: int = 32
    sample_prep_method: str = ""
    measurement_date: datetime = Field(default_factory=datetime.utcnow)
    operator: str = ""
