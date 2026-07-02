"""Schema validation tests for synthesis, records, and base schemas."""
from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from chemxai_literature.database import LiteratureDatabase
from chemxai_literature.schemas.base import Evidence, SectionLabel
from chemxai_literature.schemas.paper import (
    PaperSummaryOutput,
    ParsedPaperOutput,
)
from chemxai_literature.schemas.records import CompoundRecord, LiteratureRecord
from chemxai_literature.schemas.synthesis import (
    InorganicBlock,
    InorganicSynthesis,
    MetalComplexBlock,
    MetalComplexSynthesis,
    OrganicSynthesis,
    Reagent,
    SynthesisExtractionBatch,
    SynthesisParameterOutput,
    build_synthesis_record,
)


# ---------------------------------------------------------------------------
# Evidence validation
# ---------------------------------------------------------------------------


class TestEvidenceSchema:
    def test_valid_evidence(self):
        ev = Evidence(
            page=1,
            section=SectionLabel.SYNTHESIS_PROCEDURE,
            quote="The mixture was refluxed in ethanol.",
        )
        assert ev.page == 1
        assert ev.section == SectionLabel.SYNTHESIS_PROCEDURE

    def test_quote_whitespace_normalised(self):
        ev = Evidence(page=1, quote="  hello   world  ")
        assert ev.quote == "hello world"

    def test_page_must_be_positive(self):
        with pytest.raises(ValidationError):
            Evidence(page=0, quote="text")

    def test_quote_must_not_be_empty(self):
        with pytest.raises(ValidationError):
            Evidence(page=1, quote="")

    def test_quote_max_length(self):
        with pytest.raises(ValidationError):
            Evidence(page=1, quote="x" * 901)

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            Evidence(page=1, quote="text", unknown_field="boom")


# ---------------------------------------------------------------------------
# SynthesisParameterOutput validation
# ---------------------------------------------------------------------------


class TestSynthesisParameterOutput:
    def test_minimal_valid_instance(self):
        s = SynthesisParameterOutput()
        assert s.output_type == "synthesis"
        assert s.compound_name is None
        assert s.evidence == []

    def test_legacy_output_type_is_normalized(self):
        s = SynthesisParameterOutput(output_type="synthesis_parameters")
        assert s.output_type == "synthesis"

    def test_source_pages_are_sorted_and_unique(self):
        s = SynthesisParameterOutput(source_pages=[5, 3, 3, 1])
        assert s.source_pages == [1, 3, 5]

    def test_source_pages_zero_filtered(self):
        s = SynthesisParameterOutput(source_pages=[0, 1, 2])
        assert s.source_pages == [1, 2]

    def test_yield_percent_bounds(self):
        with pytest.raises(ValidationError):
            SynthesisParameterOutput(yield_percent=-1.0)
        with pytest.raises(ValidationError):
            SynthesisParameterOutput(yield_percent=101.0)

    def test_confidence_score_bounds(self):
        with pytest.raises(ValidationError):
            SynthesisParameterOutput(confidence_score=-0.1)
        with pytest.raises(ValidationError):
            SynthesisParameterOutput(confidence_score=1.1)

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            SynthesisParameterOutput(unknown_key="oops")

    def test_mutable_defaults_are_isolated(self):
        """Regression: list defaults must not be shared between instances."""
        first = SynthesisParameterOutput()
        second = SynthesisParameterOutput()
        first.starting_materials.append(Reagent(name="2-aminophenol"))
        assert [reagent.name for reagent in first.starting_materials] == ["2-aminophenol"]
        assert second.starting_materials == []

    def test_json_round_trip(self, sample_synthesis):
        raw = sample_synthesis.model_dump_json()
        restored = SynthesisParameterOutput.model_validate_json(raw)
        assert restored.compound_name == sample_synthesis.compound_name
        assert restored.solvent == sample_synthesis.solvent
        assert restored.source_pages == sample_synthesis.source_pages
        assert len(restored.evidence) == len(sample_synthesis.evidence)

    def test_reagent_mmol_non_negative(self):
        with pytest.raises(ValidationError):
            Reagent(name="amine", mmol=-1.0)

    def test_synthesis_extraction_batch_empty_default(self):
        batch = SynthesisExtractionBatch()
        assert batch.syntheses == []

    def test_build_synthesis_record_returns_organic_variant(self):
        base = SynthesisParameterOutput(
            reaction_class="organic_two_precursor",
            organic={"precursor_a": "amine", "precursor_b": "aldehyde"},
        )
        record = build_synthesis_record(base)
        assert isinstance(record, OrganicSynthesis)

    def test_build_synthesis_record_returns_metal_complex_variant(self):
        base = SynthesisParameterOutput(
            reaction_class="metal_complex",
            metal_complex=MetalComplexBlock(metal_salt="Cu(NO3)2", metal_ion="Cu(II)"),
        )
        record = build_synthesis_record(base)
        assert isinstance(record, MetalComplexSynthesis)

    def test_build_synthesis_record_returns_inorganic_variant(self):
        base = SynthesisParameterOutput(
            reaction_class="inorganic",
            inorganic=InorganicBlock(method="sol-gel"),
        )
        record = build_synthesis_record(base)
        assert isinstance(record, InorganicSynthesis)

    def test_build_synthesis_record_returns_base_when_class_missing(self):
        base = SynthesisParameterOutput()
        record = build_synthesis_record(base)
        assert isinstance(record, SynthesisParameterOutput)
        assert not isinstance(
            record,
            (OrganicSynthesis, MetalComplexSynthesis, InorganicSynthesis),
        )


# ---------------------------------------------------------------------------
# LiteratureRecord validation
# ---------------------------------------------------------------------------


class TestLiteratureRecord:
    def test_requires_paper_and_summary(self):
        """LiteratureRecord needs paper and summary at minimum."""
        paper = ParsedPaperOutput(paper_id="p1", source_file="p.pdf")
        summary = PaperSummaryOutput(paper_id="p1", source_file="p.pdf")
        record = LiteratureRecord(paper=paper, summary=summary)
        assert record.compounds == []

    def test_json_round_trip(self, sample_literature_record):
        raw = sample_literature_record.model_dump_json()
        restored = LiteratureRecord.model_validate_json(raw)
        assert restored.paper.paper_id == sample_literature_record.paper.paper_id
        assert len(restored.compounds) == len(sample_literature_record.compounds)
        assert (
            restored.compounds[0].synthesis.compound_name
            == sample_literature_record.compounds[0].synthesis.compound_name
        )

    def test_compound_record_extra_forbidden(self):
        with pytest.raises(ValidationError):
            CompoundRecord(extra_oops="bad")


# ---------------------------------------------------------------------------
# Database round-trip for synthesis_conditions
# ---------------------------------------------------------------------------


class TestDatabaseRoundTrip:
    def test_synthesis_upsert_and_retrieve(self, tmp_path: Path, sample_synthesis):
        db = LiteratureDatabase(tmp_path / "test.sqlite")
        paper = ParsedPaperOutput(
            paper_id="paper_001",
            source_file="sample_paper.pdf",
        )
        summary = PaperSummaryOutput(
            paper_id="paper_001",
            source_file="sample_paper.pdf",
        )
        record = LiteratureRecord(
            paper=paper,
            summary=summary,
            compounds=[
                CompoundRecord(
                    paper_id="paper_001",
                    compound_name="L1",
                    synthesis=sample_synthesis,
                )
            ],
        )

        db.upsert_record(record)
        rows = db.list_syntheses()

        assert len(rows) == 1
        row = rows[0]
        assert row["compound_name"] == "L1"
        assert row["solvent"] == "ethanol"
        assert row["yield_percent"] == pytest.approx(78.5)
        assert row["paper_id"] == "paper_001"

    def test_synthesis_source_pages_preserved(self, tmp_path: Path, sample_synthesis):
        db = LiteratureDatabase(tmp_path / "pages.sqlite")
        paper = ParsedPaperOutput(paper_id="paper_001", source_file="p.pdf")
        summary = PaperSummaryOutput(paper_id="paper_001", source_file="p.pdf")
        record = LiteratureRecord(
            paper=paper,
            summary=summary,
            compounds=[
                CompoundRecord(
                    paper_id="paper_001",
                    compound_name="L1",
                    synthesis=sample_synthesis,
                )
            ],
        )
        db.upsert_record(record)
        rows = db.list_syntheses()
        assert rows[0]["source_pages"] == [3]

    def test_upsert_idempotent(self, tmp_path: Path, sample_synthesis):
        db = LiteratureDatabase(tmp_path / "idem.sqlite")
        paper = ParsedPaperOutput(paper_id="paper_001", source_file="p.pdf")
        summary = PaperSummaryOutput(paper_id="paper_001", source_file="p.pdf")
        record = LiteratureRecord(
            paper=paper,
            summary=summary,
            compounds=[
                CompoundRecord(
                    paper_id="paper_001",
                    compound_name="L1",
                    synthesis=sample_synthesis,
                )
            ],
        )
        db.upsert_record(record)
        db.upsert_record(record)  # second upsert must not duplicate
        rows = db.list_syntheses()
        assert len(rows) == 1

    def test_same_synthesis_id_from_different_papers_does_not_collide(self, tmp_path: Path):
        db = LiteratureDatabase(tmp_path / "collisions.sqlite")

        for paper_id, compound_name in (("paper_001", "L1"), ("paper_002", "L2")):
            synthesis = SynthesisParameterOutput(
                id="synthesis_1",
                paper_id=paper_id,
                source_file=f"{paper_id}.pdf",
                compound_name=compound_name,
                solvent="ethanol",
            )
            record = LiteratureRecord(
                paper=ParsedPaperOutput(paper_id=paper_id, source_file=f"{paper_id}.pdf"),
                summary=PaperSummaryOutput(paper_id=paper_id, source_file=f"{paper_id}.pdf"),
                compounds=[
                    CompoundRecord(
                        paper_id=paper_id,
                        compound_name=compound_name,
                        synthesis=synthesis,
                    )
                ],
            )
            db.upsert_record(record)

        rows = db.list_syntheses()
        assert len(rows) == 2
        assert {row["paper_id"] for row in rows} == {"paper_001", "paper_002"}
