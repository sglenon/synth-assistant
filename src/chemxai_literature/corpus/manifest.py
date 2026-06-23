"""Corpus manifest: models and utilities for tracking paper metadata."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import fitz
import pandas as pd
from pydantic import BaseModel, Field


class PaperMetadata(BaseModel):
    """Metadata for a single paper in the corpus."""

    paper_id: str = Field(description="Unique identifier derived from the PDF filename stem.")
    source_file: str = Field(description="Filename of the source PDF (not the full path).")
    title: str | None = Field(default=None, description="Paper title extracted from PDF metadata.")
    authors: str | None = Field(
        default=None, description="Authors extracted from PDF metadata (comma-separated string)."
    )
    year: int | None = Field(default=None, description="Publication year from PDF metadata.")
    doi: str | None = Field(default=None, description="DOI extracted from PDF metadata.")
    inclusion_status: Literal["included", "excluded", "pending"] = Field(
        default="pending",
        description="Whether the paper is included in the active corpus.",
    )
    inclusion_reason: str | None = Field(
        default=None, description="Reason for inclusion or exclusion decision."
    )


def _extract_pdf_metadata(pdf_path: Path) -> dict[str, str | int | None]:
    """Extract title, authors, year, and DOI from a PDF file's metadata block.

    Parameters
    ----------
    pdf_path:
        Absolute path to the PDF.

    Returns
    -------
    dict with keys title, authors, year, doi (all may be None).
    """
    meta: dict[str, str | int | None] = {
        "title": None,
        "authors": None,
        "year": None,
        "doi": None,
    }
    try:
        with fitz.open(pdf_path) as doc:
            raw = doc.metadata or {}
            if raw.get("title"):
                meta["title"] = str(raw["title"]).strip() or None
            if raw.get("author"):
                meta["authors"] = str(raw["author"]).strip() or None
            if raw.get("creationDate"):
                date_str = str(raw["creationDate"])
                # PDF date format: D:YYYYMMDDHHmmSS
                if date_str.startswith("D:") and len(date_str) >= 6:
                    try:
                        meta["year"] = int(date_str[2:6])
                    except ValueError:
                        pass
            if raw.get("subject") and "doi" in str(raw.get("subject", "")).lower():
                meta["doi"] = str(raw["subject"]).strip() or None
    except Exception:  # noqa: BLE001
        pass
    return meta


def create_corpus_manifest(papers_directory: Path) -> pd.DataFrame:
    """Scan a directory of PDFs and build a corpus manifest CSV.

    Iterates over all ``*.pdf`` files in *papers_directory*, extracts
    available PDF metadata, and returns a :class:`pandas.DataFrame` with one
    row per paper.  The caller is responsible for writing the DataFrame to disk
    (e.g. ``df.to_csv("manifest.csv", index=False)``).

    Parameters
    ----------
    papers_directory:
        Directory containing ``.pdf`` files to include in the corpus.

    Returns
    -------
    pandas.DataFrame
        Columns: paper_id, source_file, title, authors, year, doi,
        inclusion_status, inclusion_reason.

    Raises
    ------
    FileNotFoundError
        If *papers_directory* does not exist.
    """
    if not papers_directory.exists():
        raise FileNotFoundError(f"Papers directory not found: {papers_directory}")

    pdfs = sorted(papers_directory.glob("*.pdf"))
    rows: list[dict] = []
    for pdf in pdfs:
        paper_id = pdf.stem
        meta = _extract_pdf_metadata(pdf)
        rows.append(
            {
                "paper_id": paper_id,
                "source_file": pdf.name,
                "title": meta["title"],
                "authors": meta["authors"],
                "year": meta["year"],
                "doi": meta["doi"],
                "inclusion_status": "pending",
                "inclusion_reason": None,
            }
        )

    columns = [
        "paper_id",
        "source_file",
        "title",
        "authors",
        "year",
        "doi",
        "inclusion_status",
        "inclusion_reason",
    ]
    if rows:
        return pd.DataFrame(rows, columns=columns)
    return pd.DataFrame(columns=columns)


_REQUIRED_COLUMNS = {
    "paper_id",
    "source_file",
    "title",
    "authors",
    "year",
    "doi",
    "inclusion_status",
    "inclusion_reason",
}


def validate_manifest(manifest: pd.DataFrame, papers_directory: Path | None = None) -> bool:
    """Validate a corpus manifest DataFrame for integrity.

    Checks:
    - All required columns are present.
    - No duplicate ``paper_id`` values.
    - If *papers_directory* is provided, every ``source_file`` exists on disk.

    Parameters
    ----------
    manifest:
        DataFrame produced by :func:`create_corpus_manifest` or loaded from CSV.
    papers_directory:
        Optional directory to verify that each ``source_file`` exists.

    Returns
    -------
    bool
        ``True`` if the manifest passes all checks, ``False`` otherwise.
    """
    missing_cols = _REQUIRED_COLUMNS - set(manifest.columns)
    if missing_cols:
        return False

    if manifest["paper_id"].duplicated().any():
        return False

    if papers_directory is not None:
        for source_file in manifest["source_file"]:
            if not (papers_directory / source_file).exists():
                return False

    return True
