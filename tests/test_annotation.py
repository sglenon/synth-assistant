"""Tests for the annotation infrastructure package."""

from __future__ import annotations

import csv
import json
import math
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from chemxai_literature.annotation.schemas import (
    EvidenceReviewResult,
    FieldReviewResult,
    RationaleReviewResult,
    RecordAnnotation,
)
from chemxai_literature.annotation.audit_export import (
    export_records_to_csv,
    generate_reviewer_guidelines,
)
from chemxai_literature.annotation.audit_import import import_annotations_from_csv
from chemxai_literature.annotation.metrics import (
    calculate_field_accuracy,
    calculate_hallucination_rate,
    calculate_inter_rater_agreement,
    calculate_omission_rate,
    calculate_evidence_support_rate,
    generate_metrics_report,
)
from chemxai_literature.annotation.sampling import generate_validation_sample
from chemxai_literature.schemas.synthesis import SynthesisParameterOutput


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_record(
    record_id: str = "rec-001",
    field_reviews: list[FieldReviewResult] | None = None,
    evidence_reviews: list[EvidenceReviewResult] | None = None,
    rationale_reviews: list[RationaleReviewResult] | None = None,
) -> RecordAnnotation:
    return RecordAnnotation(
        record_id=record_id,
        paper_id="paper-1",
        anon_id="REC-001",
        field_reviews=field_reviews or [],
        evidence_reviews=evidence_reviews or [],
        rationale_reviews=rationale_reviews or [],
        reviewer_name="tester",
        review_date=date.today(),
        pre_adjudication=True,
    )


def _field_review(field: str, status: str, value: str = "test") -> FieldReviewResult:
    return FieldReviewResult(
        field_name=field,
        extracted_value=value,
        reviewed_status=status,  # type: ignore[arg-type]
        notes="",
    )


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------

class TestSchemas:
    def test_field_review_result_valid(self):
        fr = FieldReviewResult(
            field_name="solvent",
            extracted_value="ethanol",
            reviewed_status="Correct",
            notes="looks good",
        )
        assert fr.reviewed_status == "Correct"

    def test_field_review_result_invalid_status(self):
        with pytest.raises(Exception):
            FieldReviewResult(
                field_name="solvent",
                extracted_value="ethanol",
                reviewed_status="Wrong status value",  # type: ignore[arg-type]
                notes="",
            )

    def test_evidence_review_result(self):
        er = EvidenceReviewResult(
            quote_present=True,
            supports_extracted=True,
            page_correct=True,
            page_number=5,
            notes="",
        )
        assert er.page_number == 5

    def test_rationale_review_result(self):
        rr = RationaleReviewResult(
            explicitly_stated=True,
            reasonable_inference=False,
            unsupported=False,
            misattributed=False,
            notes="",
        )
        assert rr.explicitly_stated is True

    def test_record_annotation_construction(self):
        ann = _make_record(
            field_reviews=[_field_review("solvent", "Correct")],
        )
        assert ann.anon_id == "REC-001"
        assert len(ann.field_reviews) == 1


# ---------------------------------------------------------------------------
# Audit export tests
# ---------------------------------------------------------------------------

class TestAuditExport:
    def test_csv_structure(self, tmp_path: Path):
        rec = SynthesisParameterOutput(
            paper_id="paper-abc",
            compound_name="test compound",
            solvent="methanol",
        )
        out = tmp_path / "audit.csv"
        master_key = export_records_to_csv([rec], out)

        assert out.exists()
        key_file = out.with_suffix(".master_key.json")
        assert key_file.exists()

        with open(out, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)

        expected_columns = {
            "anon_id",
            "paper_id",
            "field_name",
            "extracted_value",
            "evidence_page",
            "evidence_quote",
            "reviewer_instruction",
        }
        assert expected_columns.issubset(set(reader.fieldnames or []))

        field_names = {r["field_name"] for r in rows}
        assert "solvent" in field_names
        assert "compound_name" in field_names

        anon_ids = {r["anon_id"] for r in rows}
        assert len(anon_ids) == 1
        (anon_id,) = anon_ids
        assert anon_id.startswith("REC-")

        assert master_key[anon_id] == rec.id

    def test_master_key_json_content(self, tmp_path: Path):
        rec = SynthesisParameterOutput(paper_id="p1")
        out = tmp_path / "audit.csv"
        master_key = export_records_to_csv([rec], out)

        with open(out.with_suffix(".master_key.json"), encoding="utf-8") as fh:
            on_disk = json.load(fh)

        assert on_disk == master_key

    def test_multiple_records_get_unique_anon_ids(self, tmp_path: Path):
        recs = [SynthesisParameterOutput(paper_id=f"p{i}") for i in range(3)]
        out = tmp_path / "audit.csv"
        master_key = export_records_to_csv(recs, out)

        assert len(master_key) == 3
        assert set(master_key.keys()) == {"REC-001", "REC-002", "REC-003"}

    def test_reuse_existing_anon_ids(self, tmp_path: Path):
        rec1 = SynthesisParameterOutput(paper_id="p1")
        out = tmp_path / "audit.csv"
        key1 = export_records_to_csv([rec1], out)

        rec2 = SynthesisParameterOutput(paper_id="p2")
        out2 = tmp_path / "audit2.csv"
        key2 = export_records_to_csv([rec2], out2, anon_master_key=key1)

        assert "REC-002" in key2
        assert key2["REC-001"] == rec1.id

    def test_reviewer_guidelines_returns_markdown(self):
        guidelines = generate_reviewer_guidelines()
        assert isinstance(guidelines, str)
        assert "## Status Definitions" in guidelines
        assert "Correct" in guidelines
        assert "Unsupported" in guidelines


# ---------------------------------------------------------------------------
# Audit import tests
# ---------------------------------------------------------------------------

class TestAuditImport:
    def _write_csv(self, tmp_path: Path, rows: list[dict]) -> Path:
        path = tmp_path / "reviewed.csv"
        if rows:
            fieldnames = list(rows[0].keys())
            with open(path, "w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
        return path

    def test_basic_import(self, tmp_path: Path):
        rows = [
            {
                "anon_id": "REC-001",
                "paper_id": "paper-1",
                "field_name": "solvent",
                "extracted_value": "ethanol",
                "reviewer_status": "Correct",
                "reviewer_notes": "",
                "reviewer_name": "alice",
                "review_date": "2025-01-01",
                "pre_adjudication": "true",
            }
        ]
        csv_path = self._write_csv(tmp_path, rows)
        master_key = {"REC-001": "original-rec-id"}
        annotations = import_annotations_from_csv(csv_path, master_key)

        assert len(annotations) == 1
        ann = annotations[0]
        assert ann.record_id == "original-rec-id"
        assert ann.anon_id == "REC-001"
        assert ann.reviewer_name == "alice"
        assert len(ann.field_reviews) == 1
        assert ann.field_reviews[0].reviewed_status == "Correct"

    def test_multiple_fields_same_record(self, tmp_path: Path):
        rows = [
            {
                "anon_id": "REC-001",
                "paper_id": "",
                "field_name": "solvent",
                "extracted_value": "ethanol",
                "reviewer_status": "Correct",
                "reviewer_notes": "",
                "reviewer_name": "bob",
                "review_date": "",
                "pre_adjudication": "true",
            },
            {
                "anon_id": "REC-001",
                "paper_id": "",
                "field_name": "temperature",
                "extracted_value": "80 C",
                "reviewer_status": "Partially correct",
                "reviewer_notes": "should be 80 °C",
                "reviewer_name": "bob",
                "review_date": "",
                "pre_adjudication": "true",
            },
        ]
        csv_path = self._write_csv(tmp_path, rows)
        annotations = import_annotations_from_csv(csv_path, {})

        assert len(annotations) == 1
        assert len(annotations[0].field_reviews) == 2

    def test_missing_required_column_raises(self, tmp_path: Path):
        rows = [
            {
                "anon_id": "REC-001",
                "field_name": "solvent",
                # missing extracted_value and reviewer_status
            }
        ]
        csv_path = self._write_csv(tmp_path, rows)
        with pytest.raises(ValueError, match="required column"):
            import_annotations_from_csv(csv_path, {})

    def test_invalid_status_raises(self, tmp_path: Path):
        rows = [
            {
                "anon_id": "REC-001",
                "paper_id": "",
                "field_name": "solvent",
                "extracted_value": "water",
                "reviewer_status": "BogusStatus",
                "reviewer_notes": "",
                "reviewer_name": "tester",
                "review_date": "",
                "pre_adjudication": "true",
            }
        ]
        csv_path = self._write_csv(tmp_path, rows)
        with pytest.raises(ValueError, match="unknown reviewer_status"):
            import_annotations_from_csv(csv_path, {})

    def test_file_not_found_raises(self, tmp_path: Path):
        with pytest.raises(FileNotFoundError):
            import_annotations_from_csv(tmp_path / "ghost.csv", {})

    def test_evidence_columns_parsed(self, tmp_path: Path):
        rows = [
            {
                "anon_id": "REC-001",
                "paper_id": "",
                "field_name": "solvent",
                "extracted_value": "ethanol",
                "reviewer_status": "Correct",
                "reviewer_notes": "",
                "quote_present": "true",
                "supports_extracted": "true",
                "page_correct": "false",
                "evidence_page": "3",
                "reviewer_name": "carol",
                "review_date": "2025-06-01",
                "pre_adjudication": "true",
            }
        ]
        csv_path = self._write_csv(tmp_path, rows)
        annotations = import_annotations_from_csv(csv_path, {})
        ann = annotations[0]
        assert len(ann.evidence_reviews) == 1
        er = ann.evidence_reviews[0]
        assert er.quote_present is True
        assert er.page_correct is False
        assert er.page_number == 3


# ---------------------------------------------------------------------------
# Metrics tests
# ---------------------------------------------------------------------------

class TestMetrics:
    def _make_annotations(
        self, statuses: list[str], field: str = "solvent"
    ) -> list[RecordAnnotation]:
        anns = []
        for i, status in enumerate(statuses):
            anns.append(
                _make_record(
                    record_id=f"rec-{i}",
                    field_reviews=[_field_review(field, status)],
                )
            )
        return anns

    # Field accuracy
    def test_field_accuracy_all_correct(self):
        anns = self._make_annotations(["Correct"] * 4)
        result = calculate_field_accuracy(anns)
        assert result["overall"]["accuracy"] == pytest.approx(1.0)

    def test_field_accuracy_mixed(self):
        anns = self._make_annotations(
            ["Correct", "Incorrect", "Not reported", "Missing"]
        )
        result = calculate_field_accuracy(anns)
        overall = result["overall"]
        # denominator = 4 - 1 (not_reported) = 3; correct = 1
        assert overall["accuracy"] == pytest.approx(1 / 3)

    def test_field_accuracy_all_not_reported(self):
        anns = self._make_annotations(["Not reported"] * 3)
        result = calculate_field_accuracy(anns)
        assert result["overall"]["accuracy"] == 0.0

    # Hallucination rate
    def test_hallucination_rate_zero(self):
        anns = self._make_annotations(["Correct", "Correct"])
        assert calculate_hallucination_rate(anns) == 0.0

    def test_hallucination_rate_formula(self):
        # 2 unsupported, 2 correct, 1 missing (excluded), 1 not_reported (excluded)
        anns = self._make_annotations(
            ["Unsupported", "Unsupported", "Correct", "Correct", "Missing", "Not reported"]
        )
        rate = calculate_hallucination_rate(anns)
        # populated = 4 (excluding Missing, Not reported)
        assert rate == pytest.approx(2 / 4)

    def test_hallucination_rate_empty(self):
        assert calculate_hallucination_rate([]) == 0.0

    # Omission rate
    def test_omission_rate_formula(self):
        # 1 missing, 3 reportable (not 'not_reported'), 1 not_reported excluded
        anns = self._make_annotations(
            ["Missing", "Correct", "Correct", "Not reported"]
        )
        rate = calculate_omission_rate(anns)
        assert rate == pytest.approx(1 / 3)

    def test_omission_rate_zero(self):
        anns = self._make_annotations(["Correct", "Correct"])
        assert calculate_omission_rate(anns) == 0.0

    # Evidence support rate
    def test_evidence_support_rate_with_evidence_reviews(self):
        er_yes = EvidenceReviewResult(
            quote_present=True, supports_extracted=True, page_correct=True
        )
        er_no = EvidenceReviewResult(
            quote_present=True, supports_extracted=False, page_correct=True
        )
        ann = _make_record(
            field_reviews=[_field_review("solvent", "Correct")],
            evidence_reviews=[er_yes, er_no],
        )
        rate = calculate_evidence_support_rate([ann])
        assert rate == pytest.approx(1 / 2)

    def test_evidence_support_rate_fallback_no_evidence(self):
        # Without evidence_reviews, falls back to correct-field proxy
        anns = self._make_annotations(["Correct", "Incorrect"])
        rate = calculate_evidence_support_rate(anns)
        assert 0.0 <= rate <= 1.0

    # Inter-rater agreement
    def test_perfect_agreement_kappa_one(self):
        statuses = ["Correct", "Incorrect", "Unsupported", "Missing", "Not reported"]
        primary = []
        secondary = []
        for i, s in enumerate(statuses):
            ann_p = RecordAnnotation(
                record_id=f"r{i}",
                paper_id=None,
                anon_id=f"REC-{i:03d}",
                field_reviews=[_field_review("solvent", s)],
                evidence_reviews=[],
                rationale_reviews=[],
                reviewer_name="r1",
                review_date=date.today(),
                pre_adjudication=True,
            )
            ann_s = RecordAnnotation(
                record_id=f"r{i}",
                paper_id=None,
                anon_id=f"REC-{i:03d}",
                field_reviews=[_field_review("solvent", s)],
                evidence_reviews=[],
                rationale_reviews=[],
                reviewer_name="r2",
                review_date=date.today(),
                pre_adjudication=True,
            )
            primary.append(ann_p)
            secondary.append(ann_s)

        result = calculate_inter_rater_agreement(primary, secondary)
        assert result["kappa"] == pytest.approx(1.0, abs=1e-6)
        assert result["raw_agreement"] == pytest.approx(1.0)

    def test_random_agreement_kappa_near_zero(self):
        """When raters assign randomly independent labels kappa ≈ 0."""
        import random
        rng = random.Random(999)
        cats = ["Correct", "Incorrect", "Unsupported", "Missing", "Not reported", "Ambiguous", "Partially correct"]
        n = 200

        primary = []
        secondary = []
        for i in range(n):
            s_p = rng.choice(cats)
            s_s = rng.choice(cats)
            ann_p = RecordAnnotation(
                record_id=f"r{i}",
                paper_id=None,
                anon_id=f"REC-{i:03d}",
                field_reviews=[_field_review("f", s_p)],
                evidence_reviews=[],
                rationale_reviews=[],
                reviewer_name="r1",
                review_date=date.today(),
                pre_adjudication=True,
            )
            ann_s = RecordAnnotation(
                record_id=f"r{i}",
                paper_id=None,
                anon_id=f"REC-{i:03d}",
                field_reviews=[_field_review("f", s_s)],
                evidence_reviews=[],
                rationale_reviews=[],
                reviewer_name="r2",
                review_date=date.today(),
                pre_adjudication=True,
            )
            primary.append(ann_p)
            secondary.append(ann_s)

        result = calculate_inter_rater_agreement(primary, secondary)
        assert result["kappa"] is not None
        assert math.isfinite(result["kappa"])
        assert abs(result["kappa"]) < 0.3  # near zero for random labels

    def test_no_matched_pairs(self):
        ann_p = RecordAnnotation(
            record_id="r1",
            paper_id=None,
            anon_id="REC-001",
            field_reviews=[_field_review("solvent", "Correct")],
            evidence_reviews=[],
            rationale_reviews=[],
            reviewer_name="r1",
            review_date=date.today(),
            pre_adjudication=True,
        )
        ann_s = RecordAnnotation(
            record_id="r2",
            paper_id=None,
            anon_id="REC-002",
            field_reviews=[_field_review("solvent", "Correct")],
            evidence_reviews=[],
            rationale_reviews=[],
            reviewer_name="r2",
            review_date=date.today(),
            pre_adjudication=True,
        )
        result = calculate_inter_rater_agreement([ann_p], [ann_s])
        assert result["kappa"] is None
        assert result["n_pairs"] == 0

    # generate_metrics_report
    def test_metrics_report_contains_expected_sections(self):
        anns = self._make_annotations(["Correct", "Incorrect", "Unsupported"])
        fa = calculate_field_accuracy(anns)
        hr = calculate_hallucination_rate(anns)
        omr = calculate_omission_rate(anns)
        esr = calculate_evidence_support_rate(anns)

        report = generate_metrics_report(
            {
                "field_accuracy": fa,
                "hallucination_rate": hr,
                "omission_rate": omr,
                "evidence_support_rate": esr,
            }
        )
        assert "## Field Accuracy" in report
        assert "## Hallucination Rate" in report
        assert "## Omission Rate" in report
        assert "## Evidence Support Rate" in report
        assert "chemxai_literature" in report


# ---------------------------------------------------------------------------
# Sampling tests
# ---------------------------------------------------------------------------

class TestSampling:
    def _corpus(self, n: int = 20, with_type: bool = False) -> pd.DataFrame:
        data = {"paper_id": [f"p{i:03d}" for i in range(n)]}
        if with_type:
            data["paper_type"] = (["experimental"] * (n // 2) + ["review"] * (n // 2))
        return pd.DataFrame(data)

    def test_basic_sample_size(self, tmp_path: Path):
        corpus = self._corpus(20)
        sampled = generate_validation_sample(
            corpus, sample_size=0.25, seed=42, output_path=tmp_path / "v.csv"
        )
        # 25% of 20 = 5
        assert len(sampled) == 5

    def test_reproducibility(self, tmp_path: Path):
        corpus = self._corpus(40)
        s1 = generate_validation_sample(
            corpus, sample_size=0.25, seed=42, output_path=tmp_path / "v1.csv"
        )
        s2 = generate_validation_sample(
            corpus, sample_size=0.25, seed=42, output_path=tmp_path / "v2.csv"
        )
        assert list(s1["paper_id"]) == list(s2["paper_id"])

    def test_different_seeds_differ(self, tmp_path: Path):
        corpus = self._corpus(40)
        s1 = generate_validation_sample(
            corpus, sample_size=0.5, seed=1, output_path=tmp_path / "v1.csv"
        )
        s2 = generate_validation_sample(
            corpus, sample_size=0.5, seed=2, output_path=tmp_path / "v2.csv"
        )
        assert list(s1["paper_id"]) != list(s2["paper_id"])

    def test_seed_recorded_in_output(self, tmp_path: Path):
        corpus = self._corpus(10)
        sampled = generate_validation_sample(
            corpus, sample_size=0.3, seed=77, output_path=tmp_path / "v.csv"
        )
        assert "_sample_seed" in sampled.columns
        assert sampled["_sample_seed"].iloc[0] == 77

    def test_output_csv_written(self, tmp_path: Path):
        corpus = self._corpus(10)
        out = tmp_path / "validation-sample.csv"
        generate_validation_sample(corpus, sample_size=0.3, seed=42, output_path=out)
        assert out.exists()
        df = pd.read_csv(out)
        assert "_sample_seed" in df.columns

    def test_stratified_sampling(self, tmp_path: Path):
        corpus = self._corpus(40, with_type=True)
        sampled = generate_validation_sample(
            corpus,
            sample_size=0.5,
            seed=42,
            stratify_by=["paper_type"],
            output_path=tmp_path / "v.csv",
        )
        # Both strata should appear
        assert set(sampled["paper_type"]) == {"experimental", "review"}

    def test_empty_corpus_raises(self, tmp_path: Path):
        with pytest.raises(ValueError, match="empty"):
            generate_validation_sample(
                pd.DataFrame(),
                output_path=tmp_path / "v.csv",
            )

    def test_missing_stratify_column_raises(self, tmp_path: Path):
        corpus = self._corpus(10)
        with pytest.raises(ValueError, match="stratify_by columns not found"):
            generate_validation_sample(
                corpus,
                stratify_by=["nonexistent_col"],
                output_path=tmp_path / "v.csv",
            )

    def test_absolute_count(self, tmp_path: Path):
        corpus = self._corpus(100)
        sampled = generate_validation_sample(
            corpus, sample_size=15, seed=42, output_path=tmp_path / "v.csv"
        )
        assert len(sampled) == 15
