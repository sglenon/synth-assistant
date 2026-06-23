"""Screening utilities: templates and records for manual paper inclusion review."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd
from pydantic import BaseModel, Field


class ScreeningRecord(BaseModel):
    """A single screening decision for one candidate paper."""

    paper_id: str = Field(description="Unique identifier derived from the PDF filename stem.")
    inclusion_decision: Literal["included", "excluded"] = Field(
        description="Final inclusion decision for this paper."
    )
    reason: str = Field(
        description="Concise reason for the inclusion or exclusion decision."
    )
    notes: str | None = Field(
        default=None,
        description="Optional free-text notes from the screener.",
    )


def create_screening_log(
    candidate_papers: list[Path],
    inclusion_criteria: dict[str, str],
) -> pd.DataFrame:
    """Build a screening log template for manual review of candidate papers.

    Creates a DataFrame with one row per candidate paper.  The
    ``inclusion_decision`` and ``reason`` columns are left blank for the
    screener to fill in.  The *inclusion_criteria* dict is serialised into a
    separate ``criteria_summary`` column for reference.

    Parameters
    ----------
    candidate_papers:
        List of paths to PDF files that are candidates for inclusion.
    inclusion_criteria:
        Mapping of criterion name to description, e.g.
        ``{"language": "Papers must be in English"}``.

    Returns
    -------
    pandas.DataFrame
        Columns: paper_id, source_file, inclusion_decision, reason, notes,
        criteria_summary.
    """
    criteria_text = "; ".join(f"{k}: {v}" for k, v in inclusion_criteria.items())

    rows: list[dict] = []
    for pdf in candidate_papers:
        rows.append(
            {
                "paper_id": pdf.stem,
                "source_file": pdf.name,
                "inclusion_decision": "",
                "reason": "",
                "notes": "",
                "criteria_summary": criteria_text,
            }
        )

    columns = [
        "paper_id",
        "source_file",
        "inclusion_decision",
        "reason",
        "notes",
        "criteria_summary",
    ]
    if rows:
        return pd.DataFrame(rows, columns=columns)
    return pd.DataFrame(columns=columns)
