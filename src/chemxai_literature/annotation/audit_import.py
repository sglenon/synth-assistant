"""Import completed annotation CSVs back into RecordAnnotation objects."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from typing import List

from chemxai_literature.annotation.schemas import (
    EvidenceReviewResult,
    FieldReviewResult,
    RationaleReviewResult,
    RecordAnnotation,
    ReviewStatus,
)

_VALID_STATUSES: set[str] = {
    "Correct",
    "Partially correct",
    "Incorrect",
    "Unsupported",
    "Missing",
    "Not reported",
    "Ambiguous",
}

_REQUIRED_COLUMNS = {"anon_id", "field_name", "extracted_value", "reviewer_status"}


def _parse_bool(value: str) -> bool:
    """Parse a truthy string into a bool."""
    return value.strip().lower() in {"true", "yes", "1", "x", "✓"}


def _validate_status(raw: str, row_num: int, field: str) -> ReviewStatus:
    """Validate and return a ReviewStatus; raise ValueError on unknown value."""
    cleaned = raw.strip()
    if cleaned not in _VALID_STATUSES:
        raise ValueError(
            f"Row {row_num}: unknown reviewer_status '{cleaned}' for field '{field}'. "
            f"Valid values: {sorted(_VALID_STATUSES)}"
        )
    return cleaned  # type: ignore[return-value]


def import_annotations_from_csv(
    csv_path: Path,
    master_key: dict,
) -> List[RecordAnnotation]:
    """Parse a reviewer-completed CSV and return structured ``RecordAnnotation`` objects.

    The CSV must contain at minimum: ``anon_id``, ``field_name``,
    ``extracted_value``, and ``reviewer_status``.  Optional columns:

    - ``reviewer_notes`` — free-text notes per field
    - ``evidence_page`` — page number cited
    - ``evidence_quote`` — quote from the paper
    - ``quote_present``, ``supports_extracted``, ``page_correct`` — evidence flags
    - ``explicitly_stated``, ``reasonable_inference``, ``unsupported``,
      ``misattributed`` — rationale flags
    - ``reviewer_name`` — reviewer identifier (default "unknown")
    - ``review_date`` — ISO date string (default today)
    - ``pre_adjudication`` — boolean flag (default "true")

    Parameters
    ----------
    csv_path:
        Path to the annotated CSV file.
    master_key:
        Mapping of ``anon_id → original_record_id`` (from audit export).

    Returns
    -------
    List[RecordAnnotation]
        One ``RecordAnnotation`` per unique ``anon_id`` found in the CSV.

    Raises
    ------
    ValueError
        If required columns are missing or a reviewer_status is unrecognised.
    FileNotFoundError
        If ``csv_path`` does not exist.
    """
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"Annotation CSV not found: {csv_path}")

    with csv_path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fieldnames = set(reader.fieldnames or [])

        missing = _REQUIRED_COLUMNS - fieldnames
        if missing:
            raise ValueError(
                f"CSV missing required column(s): {sorted(missing)}. "
                f"Found: {sorted(fieldnames)}"
            )

        rows = list(reader)

    # Group rows by anon_id
    by_anon: dict[str, list[dict]] = {}
    for row in rows:
        by_anon.setdefault(row["anon_id"].strip(), []).append(row)

    annotations: List[RecordAnnotation] = []

    for anon_id, group in by_anon.items():
        record_id = master_key.get(anon_id, anon_id)

        # Extract record-level metadata from first row
        first = group[0]
        reviewer_name = first.get("reviewer_name", "unknown").strip() or "unknown"
        review_date_raw = first.get("review_date", "").strip()
        try:
            review_date = date.fromisoformat(review_date_raw) if review_date_raw else date.today()
        except ValueError:
            review_date = date.today()

        pre_adj_raw = first.get("pre_adjudication", "true")
        pre_adjudication = _parse_bool(pre_adj_raw) if pre_adj_raw else True

        paper_id = first.get("paper_id", "").strip() or None

        field_reviews: list[FieldReviewResult] = []
        evidence_reviews: list[EvidenceReviewResult] = []
        rationale_reviews: list[RationaleReviewResult] = []

        for row_num, row in enumerate(group, start=2):
            field_name = row["field_name"].strip()
            extracted_value = row.get("extracted_value", "").strip() or None
            status = _validate_status(row["reviewer_status"], row_num, field_name)
            notes = row.get("reviewer_notes", "").strip()

            field_reviews.append(
                FieldReviewResult(
                    field_name=field_name,
                    extracted_value=extracted_value,
                    reviewed_status=status,
                    notes=notes,
                )
            )

            # Evidence review (optional columns)
            has_evidence_cols = any(
                c in fieldnames
                for c in ("quote_present", "supports_extracted", "page_correct")
            )
            if has_evidence_cols:
                page_raw = row.get("evidence_page", "").strip()
                evidence_reviews.append(
                    EvidenceReviewResult(
                        quote_present=_parse_bool(row.get("quote_present", "false")),
                        supports_extracted=_parse_bool(
                            row.get("supports_extracted", "false")
                        ),
                        page_correct=_parse_bool(row.get("page_correct", "false")),
                        page_number=int(page_raw) if page_raw.isdigit() else None,
                        notes=row.get("evidence_notes", "").strip(),
                    )
                )

            # Rationale review (optional columns)
            has_rationale_cols = any(
                c in fieldnames
                for c in ("explicitly_stated", "reasonable_inference")
            )
            if has_rationale_cols:
                rationale_reviews.append(
                    RationaleReviewResult(
                        explicitly_stated=_parse_bool(
                            row.get("explicitly_stated", "false")
                        ),
                        reasonable_inference=_parse_bool(
                            row.get("reasonable_inference", "false")
                        ),
                        unsupported=_parse_bool(row.get("unsupported", "false")),
                        misattributed=_parse_bool(row.get("misattributed", "false")),
                        notes=row.get("rationale_notes", "").strip(),
                    )
                )

        annotations.append(
            RecordAnnotation(
                record_id=record_id,
                paper_id=paper_id,
                anon_id=anon_id,
                field_reviews=field_reviews,
                evidence_reviews=evidence_reviews,
                rationale_reviews=rationale_reviews,
                reviewer_name=reviewer_name,
                review_date=review_date,
                pre_adjudication=pre_adjudication,
            )
        )

    return annotations
