"""Tests for experiments package: procedure ranking and batch registry."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

import pytest

from chemxai_literature.experiments.batch_registry import BatchRegistry
from chemxai_literature.experiments.procedure_ranking import (
    DEFAULT_WEIGHTS,
    rank_procedures,
    score_procedure,
)
from chemxai_literature.experiments.schemas import (
    ExperimentalBatch,
    FTIRMetadata,
    ProcedureRankingResult,
    SynthesisProcedure,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_procedure(
    procedure_id: str = "PROC-001",
    *,
    amine: str = "ethylenediamine",
    aldehyde: str = "salicylaldehyde",
    reagents: list[str] | None = None,
    solvent: str = "ethanol",
    completeness_score: float = 0.9,
    extracted_text: str = "Schiff base condensation reflux imine formation",
) -> SynthesisProcedure:
    return SynthesisProcedure(
        procedure_id=procedure_id,
        paper_id="PAPER-001",
        extracted_compound_name="L1",
        amine=amine,
        aldehyde=aldehyde,
        reagents=reagents or ["triethylamine", "ethanol"],
        solvent=solvent,
        temperature="reflux",
        reaction_time="4h",
        yield_percent=72.5,
        completeness_score=completeness_score,
        extracted_text=extracted_text,
    )


def _make_batch(batch_id: str = "BATCH-001", procedure_id: str = "PROC-001") -> ExperimentalBatch:
    return ExperimentalBatch(
        batch_id=batch_id,
        procedure_id=procedure_id,
        reagent_lots={"salicylaldehyde": "LOT-2024-A", "ethanol": "LOT-2024-B"},
        exact_masses={"salicylaldehyde": 122.4, "amine": 60.1},
        solvent_volume_ml=20.0,
        temperature_c=78.0,
        reaction_time_hours=4.0,
        observations="Yellow precipitate formed after 2h",
        isolated_mass_mg=185.3,
        yield_percent=68.2,
        powder_color="yellow",
        ftir_filename="batch001_atr.csv",
        deviations="Temperature maintained at 75 °C instead of 78 °C",
        operator_notes="Good yield, clean product",
        created_at=datetime(2024, 6, 1, 10, 0, 0),
    )


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------


class TestSchemas:
    def test_synthesis_procedure_instantiation(self):
        proc = _make_procedure()
        assert proc.procedure_id == "PROC-001"
        assert proc.completeness_score == 0.9
        assert isinstance(proc.reagents, list)

    def test_synthesis_procedure_json_roundtrip(self):
        proc = _make_procedure()
        data = proc.model_dump_json()
        recovered = SynthesisProcedure.model_validate_json(data)
        assert recovered.procedure_id == proc.procedure_id
        assert recovered.completeness_score == proc.completeness_score

    def test_procedure_ranking_result_instantiation(self):
        result = ProcedureRankingResult(
            procedure_id="PROC-001",
            ranking_score=0.85,
            rank=1,
            criteria_scores={"completeness": 0.9},
        )
        assert result.rank == 1
        assert result.chemist_approved is False

    def test_experimental_batch_instantiation(self):
        batch = _make_batch()
        assert batch.batch_id == "BATCH-001"
        assert batch.powder_color == "yellow"
        assert isinstance(batch.created_at, datetime)

    def test_experimental_batch_json_roundtrip(self):
        batch = _make_batch()
        data = batch.model_dump_json()
        recovered = ExperimentalBatch.model_validate_json(data)
        assert recovered.batch_id == batch.batch_id
        assert recovered.yield_percent == batch.yield_percent

    def test_ftir_metadata_instantiation(self):
        meta = FTIRMetadata(
            spectrum_filename="spectrum.csv",
            batch_id="BATCH-001",
            instrument_model="Bruker ALPHA II",
            mode="ATR",
            spectral_range_cm=(400.0, 4000.0),
            resolution_cm=4.0,
            num_scans=32,
            operator="LN",
        )
        assert meta.mode == "ATR"
        assert meta.spectral_range_cm == (400.0, 4000.0)

    def test_ftir_metadata_json_roundtrip(self):
        meta = FTIRMetadata(
            spectrum_filename="spectrum.csv",
            batch_id="BATCH-001",
            mode="transmission",
        )
        data = meta.model_dump_json()
        recovered = FTIRMetadata.model_validate_json(data)
        assert recovered.mode == "transmission"

    def test_completeness_score_bounds(self):
        with pytest.raises(Exception):
            SynthesisProcedure(
                procedure_id="X",
                paper_id="P",
                extracted_compound_name="L1",
                completeness_score=1.5,  # invalid: > 1.0
            )


# ---------------------------------------------------------------------------
# Procedure ranking tests
# ---------------------------------------------------------------------------


class TestScoreProcedure:
    def test_high_similarity_gives_high_score(self):
        proc = _make_procedure(
            amine="ethylenediamine",
            aldehyde="salicylaldehyde",
            reagents=["triethylamine", "ethanol"],
            solvent="ethanol",
            completeness_score=0.95,
            extracted_text="Schiff base condensation reflux imine",
        )
        score = score_procedure(proc)
        assert score > 0.6, f"Expected high score, got {score}"

    def test_incomplete_procedure_gives_lower_score(self):
        good_proc = _make_procedure(completeness_score=0.95)
        poor_proc = _make_procedure(
            procedure_id="PROC-POOR",
            amine="",
            aldehyde="",
            reagents=[],
            solvent="",
            completeness_score=0.1,
            extracted_text="",
        )
        good_score = score_procedure(good_proc)
        poor_score = score_procedure(poor_proc)
        assert good_score > poor_score

    def test_score_in_range(self):
        proc = _make_procedure()
        score = score_procedure(proc)
        assert 0.0 <= score <= 1.0

    def test_score_is_deterministic(self):
        proc = _make_procedure()
        score_a = score_procedure(proc)
        score_b = score_procedure(proc)
        assert score_a == score_b

    def test_custom_weights(self):
        proc = _make_procedure(completeness_score=1.0)
        # Weight everything on completeness
        weights = {
            "structural_similarity": 0.0,
            "reaction_type_similarity": 0.0,
            "completeness": 1.0,
            "reagent_availability": 0.0,
            "solvent_relevance": 0.0,
        }
        score = score_procedure(proc, criteria_weights=weights)
        assert abs(score - 1.0) < 1e-6

    def test_default_weights_sum_to_one(self):
        total = sum(DEFAULT_WEIGHTS.values())
        assert abs(total - 1.0) < 1e-9


class TestRankProcedures:
    def test_returns_sorted_results(self):
        procs = [
            _make_procedure("PROC-LOW", completeness_score=0.1, solvent="chloroform"),
            _make_procedure("PROC-HIGH", completeness_score=0.95, solvent="ethanol"),
            _make_procedure("PROC-MID", completeness_score=0.5, solvent="methanol"),
        ]
        results = rank_procedures(procs, top_n=3)
        assert results[0].ranking_score >= results[1].ranking_score >= results[2].ranking_score

    def test_rank_values_correct(self):
        procs = [_make_procedure(f"PROC-{i:03d}") for i in range(5)]
        results = rank_procedures(procs, top_n=5)
        ranks = [r.rank for r in results]
        assert ranks == sorted(ranks)

    def test_top_n_limits_results(self):
        procs = [_make_procedure(f"PROC-{i:03d}") for i in range(10)]
        results = rank_procedures(procs, top_n=3)
        assert len(results) <= 3

    def test_returns_procedure_ranking_result_type(self):
        procs = [_make_procedure()]
        results = rank_procedures(procs)
        assert all(isinstance(r, ProcedureRankingResult) for r in results)

    def test_criteria_scores_present(self):
        procs = [_make_procedure()]
        results = rank_procedures(procs, top_n=1)
        assert len(results) == 1
        assert "completeness" in results[0].criteria_scores
        assert "structural_similarity" in results[0].criteria_scores

    def test_empty_list(self):
        results = rank_procedures([])
        assert results == []

    def test_single_procedure_rank_one(self):
        results = rank_procedures([_make_procedure()])
        assert results[0].rank == 1

    def test_saves_csv(self, tmp_path: Path):
        procs = [_make_procedure("PROC-A"), _make_procedure("PROC-B")]
        csv_path = tmp_path / "rankings.csv"
        rank_procedures(procs, top_n=2, output_csv=csv_path)
        assert csv_path.exists()
        with csv_path.open() as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)
        assert len(rows) == 2

    def test_deterministic_on_equal_scores(self):
        """Procedures with equal scores should always produce the same rank order."""
        procs = [
            SynthesisProcedure(
                procedure_id=pid,
                paper_id="P",
                extracted_compound_name="L1",
                completeness_score=0.5,
            )
            for pid in ("PROC-C", "PROC-A", "PROC-B")
        ]
        results_1 = rank_procedures(procs)
        results_2 = rank_procedures(procs)
        ids_1 = [r.procedure_id for r in results_1]
        ids_2 = [r.procedure_id for r in results_2]
        assert ids_1 == ids_2


# ---------------------------------------------------------------------------
# BatchRegistry tests
# ---------------------------------------------------------------------------


class TestBatchRegistry:
    def test_register_and_get_roundtrip(self, tmp_path: Path):
        registry = BatchRegistry(tmp_path / "batches.sqlite")
        batch = _make_batch()
        returned_id = registry.register_batch(batch)
        assert returned_id == "BATCH-001"

        retrieved = registry.get_batch("BATCH-001")
        assert retrieved.batch_id == batch.batch_id
        assert retrieved.procedure_id == batch.procedure_id
        assert retrieved.yield_percent == batch.yield_percent
        assert retrieved.powder_color == batch.powder_color
        assert retrieved.reagent_lots == batch.reagent_lots
        assert retrieved.exact_masses == batch.exact_masses

    def test_get_missing_raises_key_error(self, tmp_path: Path):
        registry = BatchRegistry(tmp_path / "batches.sqlite")
        with pytest.raises(KeyError):
            registry.get_batch("NONEXISTENT")

    def test_list_batches_all(self, tmp_path: Path):
        registry = BatchRegistry(tmp_path / "batches.sqlite")
        registry.register_batch(_make_batch("BATCH-001", "PROC-001"))
        registry.register_batch(_make_batch("BATCH-002", "PROC-002"))
        registry.register_batch(_make_batch("BATCH-003", "PROC-001"))
        all_batches = registry.list_batches()
        assert len(all_batches) == 3

    def test_list_batches_filtered(self, tmp_path: Path):
        registry = BatchRegistry(tmp_path / "batches.sqlite")
        registry.register_batch(_make_batch("BATCH-001", "PROC-001"))
        registry.register_batch(_make_batch("BATCH-002", "PROC-002"))
        registry.register_batch(_make_batch("BATCH-003", "PROC-001"))

        proc1_batches = registry.list_batches(procedure_id="PROC-001")
        assert len(proc1_batches) == 2
        assert all(b.procedure_id == "PROC-001" for b in proc1_batches)

    def test_list_batches_empty(self, tmp_path: Path):
        registry = BatchRegistry(tmp_path / "batches.sqlite")
        assert registry.list_batches() == []

    def test_register_idempotent_upsert(self, tmp_path: Path):
        registry = BatchRegistry(tmp_path / "batches.sqlite")
        batch = _make_batch()
        registry.register_batch(batch)

        # Upsert with updated notes
        updated = batch.model_copy(update={"operator_notes": "Updated notes"})
        registry.register_batch(updated)

        retrieved = registry.get_batch("BATCH-001")
        assert retrieved.operator_notes == "Updated notes"
        assert len(registry.list_batches()) == 1

    def test_export_to_csv(self, tmp_path: Path):
        registry = BatchRegistry(tmp_path / "batches.sqlite")
        b1 = _make_batch("BATCH-001", "PROC-001")
        b2 = _make_batch("BATCH-002", "PROC-002")
        registry.register_batch(b1)
        registry.register_batch(b2)

        csv_path = tmp_path / "export" / "batches.csv"
        registry.export_to_csv(csv_path)

        assert csv_path.exists()
        with csv_path.open() as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)

        assert len(rows) == 2
        batch_ids = {row["batch_id"] for row in rows}
        assert batch_ids == {"BATCH-001", "BATCH-002"}

    def test_export_csv_matches_database(self, tmp_path: Path):
        """CSV export content should match what the database returns."""
        registry = BatchRegistry(tmp_path / "batches.sqlite")
        batch = _make_batch()
        registry.register_batch(batch)

        csv_path = tmp_path / "batches.csv"
        registry.export_to_csv(csv_path)

        db_batches = registry.list_batches()
        with csv_path.open() as fh:
            reader = csv.DictReader(fh)
            csv_rows = list(reader)

        assert len(csv_rows) == len(db_batches)
        for db_batch, row in zip(db_batches, csv_rows):
            assert row["batch_id"] == db_batch.batch_id
            assert row["procedure_id"] == db_batch.procedure_id
            assert float(row["yield_percent"]) == db_batch.yield_percent
            assert json.loads(row["reagent_lots_json"]) == db_batch.reagent_lots

    def test_datetime_roundtrip(self, tmp_path: Path):
        registry = BatchRegistry(tmp_path / "batches.sqlite")
        dt = datetime(2024, 3, 15, 9, 30, 0)
        batch = ExperimentalBatch(
            batch_id="BATCH-DT",
            procedure_id="PROC-001",
            created_at=dt,
        )
        registry.register_batch(batch)
        retrieved = registry.get_batch("BATCH-DT")
        assert retrieved.created_at == dt
