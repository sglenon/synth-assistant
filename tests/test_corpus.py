"""Tests for the corpus management infrastructure."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from chemxai_literature.corpus.manifest import (
    PaperMetadata,
    create_corpus_manifest,
    validate_manifest,
)
from chemxai_literature.corpus.parsing import generate_validation_report, validate_parsing
from chemxai_literature.corpus.screening import ScreeningRecord, create_screening_log


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_fake_pdf(path: Path) -> None:
    """Write a minimal valid-looking PDF so PyMuPDF can open it."""
    # A real but tiny 1-page PDF with one text object.
    pdf_bytes = (
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R"
        b"/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
        b"4 0 obj<</Length 44>>\nstream\nBT /F1 12 Tf 100 700 Td"
        b"(Hello World Test Text) Tj ET\nendstream\nendobj\n"
        b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n"
        b"xref\n0 6\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"0000000274 00000 n \n"
        b"0000000370 00000 n \n"
        b"trailer<</Size 6/Root 1 0 R>>\n"
        b"startxref\n448\n%%EOF\n"
    )
    path.write_bytes(pdf_bytes)


# ---------------------------------------------------------------------------
# PaperMetadata model
# ---------------------------------------------------------------------------


class TestPaperMetadata:
    def test_defaults(self) -> None:
        meta = PaperMetadata(paper_id="p001", source_file="p001.pdf")
        assert meta.inclusion_status == "pending"
        assert meta.title is None
        assert meta.doi is None

    def test_full_fields(self) -> None:
        meta = PaperMetadata(
            paper_id="p001",
            source_file="p001.pdf",
            title="A Study",
            authors="Smith, J.",
            year=2023,
            doi="10.1000/test",
            inclusion_status="included",
            inclusion_reason="Meets all criteria",
        )
        assert meta.inclusion_status == "included"
        assert meta.year == 2023

    def test_invalid_inclusion_status(self) -> None:
        with pytest.raises(Exception):
            PaperMetadata(paper_id="p1", source_file="p1.pdf", inclusion_status="maybe")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# create_corpus_manifest
# ---------------------------------------------------------------------------


class TestCreateCorpusManifest:
    def test_empty_directory(self, tmp_path: Path) -> None:
        papers_dir = tmp_path / "papers"
        papers_dir.mkdir()
        df = create_corpus_manifest(papers_dir)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0
        assert "paper_id" in df.columns

    def test_nonexistent_directory(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            create_corpus_manifest(tmp_path / "missing")

    def test_scans_pdfs(self, tmp_path: Path) -> None:
        papers_dir = tmp_path / "papers"
        papers_dir.mkdir()
        _make_fake_pdf(papers_dir / "paper_a.pdf")
        _make_fake_pdf(papers_dir / "paper_b.pdf")
        (papers_dir / "notes.txt").write_text("not a pdf")

        df = create_corpus_manifest(papers_dir)
        assert len(df) == 2
        assert set(df["paper_id"]) == {"paper_a", "paper_b"}
        assert all(df["inclusion_status"] == "pending")

    def test_required_columns(self, tmp_path: Path) -> None:
        papers_dir = tmp_path / "papers"
        papers_dir.mkdir()
        _make_fake_pdf(papers_dir / "p1.pdf")
        df = create_corpus_manifest(papers_dir)
        expected_cols = {
            "paper_id",
            "source_file",
            "title",
            "authors",
            "year",
            "doi",
            "inclusion_status",
            "inclusion_reason",
        }
        assert expected_cols.issubset(set(df.columns))


# ---------------------------------------------------------------------------
# validate_manifest
# ---------------------------------------------------------------------------


class TestValidateManifest:
    def _base_df(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "paper_id": "p1",
                    "source_file": "p1.pdf",
                    "title": None,
                    "authors": None,
                    "year": None,
                    "doi": None,
                    "inclusion_status": "pending",
                    "inclusion_reason": None,
                }
            ]
        )

    def test_valid_manifest(self) -> None:
        assert validate_manifest(self._base_df()) is True

    def test_missing_column(self) -> None:
        df = self._base_df().drop(columns=["doi"])
        assert validate_manifest(df) is False

    def test_duplicate_paper_id(self) -> None:
        df = pd.concat([self._base_df(), self._base_df()], ignore_index=True)
        assert validate_manifest(df) is False

    def test_missing_file_on_disk(self, tmp_path: Path) -> None:
        df = self._base_df()
        assert validate_manifest(df, papers_directory=tmp_path) is False

    def test_file_exists_on_disk(self, tmp_path: Path) -> None:
        _make_fake_pdf(tmp_path / "p1.pdf")
        df = self._base_df()
        assert validate_manifest(df, papers_directory=tmp_path) is True


# ---------------------------------------------------------------------------
# ScreeningRecord model
# ---------------------------------------------------------------------------


class TestScreeningRecord:
    def test_valid_record(self) -> None:
        rec = ScreeningRecord(
            paper_id="p1",
            inclusion_decision="included",
            reason="Meets language and topic criteria",
        )
        assert rec.notes is None

    def test_invalid_decision(self) -> None:
        with pytest.raises(Exception):
            ScreeningRecord(paper_id="p1", inclusion_decision="maybe", reason="unsure")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# create_screening_log
# ---------------------------------------------------------------------------


class TestCreateScreeningLog:
    def test_empty_list(self) -> None:
        df = create_screening_log([], inclusion_criteria={})
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0

    def test_creates_rows_for_each_paper(self, tmp_path: Path) -> None:
        pdfs = [tmp_path / "a.pdf", tmp_path / "b.pdf"]
        df = create_screening_log(pdfs, inclusion_criteria={"lang": "English"})
        assert len(df) == 2
        assert list(df["paper_id"]) == ["a", "b"]

    def test_decision_columns_blank(self, tmp_path: Path) -> None:
        pdfs = [tmp_path / "a.pdf"]
        df = create_screening_log(pdfs, inclusion_criteria={})
        assert df.loc[0, "inclusion_decision"] == ""
        assert df.loc[0, "reason"] == ""

    def test_criteria_captured(self, tmp_path: Path) -> None:
        pdfs = [tmp_path / "a.pdf"]
        criteria = {"topic": "chemistry", "lang": "English"}
        df = create_screening_log(pdfs, inclusion_criteria=criteria)
        summary = df.loc[0, "criteria_summary"]
        assert "chemistry" in summary
        assert "English" in summary

    def test_required_columns(self, tmp_path: Path) -> None:
        pdfs = [tmp_path / "a.pdf"]
        df = create_screening_log(pdfs, inclusion_criteria={})
        expected = {"paper_id", "source_file", "inclusion_decision", "reason", "notes", "criteria_summary"}
        assert expected.issubset(set(df.columns))


# ---------------------------------------------------------------------------
# validate_parsing
# ---------------------------------------------------------------------------


class TestValidateParsing:
    def test_nonexistent_directory(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            validate_parsing(tmp_path / "missing")

    def test_empty_directory(self, tmp_path: Path) -> None:
        results = validate_parsing(tmp_path)
        assert results == {}

    def test_successful_parse(self, tmp_path: Path) -> None:
        """A real (minimal) PDF should parse without errors."""
        _make_fake_pdf(tmp_path / "good.pdf")
        results = validate_parsing(tmp_path, min_chars=1)
        assert "good" in results
        status, chars, err = results["good"]
        assert status in ("ok", "low_text")
        assert err is None

    def test_error_on_corrupt_file(self, tmp_path: Path) -> None:
        corrupt = tmp_path / "bad.pdf"
        corrupt.write_bytes(b"not a real pdf content at all")
        results = validate_parsing(tmp_path, min_chars=1)
        assert "bad" in results
        status, chars, err = results["bad"]
        assert status == "error"
        assert chars == 0
        assert err is not None

    def test_low_text_classification(self, tmp_path: Path) -> None:
        _make_fake_pdf(tmp_path / "sparse.pdf")
        # Use a very high min_chars threshold so the parsed text is "low"
        results = validate_parsing(tmp_path, min_chars=100_000)
        assert "sparse" in results
        status, _, _ = results["sparse"]
        assert status == "low_text"


# ---------------------------------------------------------------------------
# generate_validation_report
# ---------------------------------------------------------------------------


class TestGenerateValidationReport:
    def test_report_contains_totals(self) -> None:
        results = {
            "ok_paper": ("ok", 500, None),
            "low_paper": ("low_text", 50, None),
            "bad_paper": ("error", 0, "Something went wrong"),
        }
        report = generate_validation_report(results)
        assert "Total papers: 3" in report
        assert "OK" in report
        assert "Low text" in report
        assert "Errors" in report
        assert "Something went wrong" in report

    def test_empty_results(self) -> None:
        report = generate_validation_report({})
        assert "Total papers: 0" in report
