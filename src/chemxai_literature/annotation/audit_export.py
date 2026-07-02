"""Export extraction records to audit-ready CSV format for human annotation."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

from chemxai_literature.schemas.records import CompoundRecord
from chemxai_literature.schemas.synthesis import SynthesisParameterOutput


# Fields exported per record row
_SYNTHESIS_FIELDS = [
    "compound_name",
    "target_class",
    "reaction_type",
    "solvent",
    "catalyst_or_acid",
    "base",
    "temperature",
    "reaction_time",
    "atmosphere",
    "imine_formation_condition",
    "water_removal_strategy",
    "workup",
    "purification",
    "recrystallization_solvent",
    "yield_percent",
    "physical_description",
    "melting_point",
    "binding_site_rationale",
    "colorimetric_response",
    "notes",
]


def _make_anon_id(index: int) -> str:
    """Return zero-padded anonymized record ID, e.g. REC-001."""
    return f"REC-{index:03d}"


def export_records_to_csv(
    records: List[SynthesisParameterOutput | CompoundRecord],
    output_path: Path,
    anon_master_key: dict | None = None,
) -> dict:
    """Export extraction records to a flat CSV suitable for human annotation.

    Each row represents one field of one record.  A companion master-key JSON
    mapping ``anon_id → original record_id`` is written next to the CSV.

    Parameters
    ----------
    records:
        Extraction records to export.
    output_path:
        Destination ``*.csv`` path.  Parent directory is created if absent.
    anon_master_key:
        Existing ``anon_id → record_id`` mapping.  When supplied the function
        reuses existing IDs (useful for exporting a second system with the
        same anonymization).  New entries are appended as needed.

    Returns
    -------
    dict
        Master-key mapping ``anon_id → record_id``.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    master_key: dict = dict(anon_master_key) if anon_master_key else {}

    # Build reverse map to reuse existing anon IDs
    record_to_anon: dict = {v: k for k, v in master_key.items()}

    # Assign new anon IDs for records not yet in master key
    next_index = len(master_key) + 1
    for record in records:
        synthesis = (
            record.synthesis
            if isinstance(record, CompoundRecord)
            else record
        )
        if synthesis is None:
            continue
        if synthesis.id not in record_to_anon:
            anon_id = _make_anon_id(next_index)
            master_key[anon_id] = synthesis.id
            record_to_anon[synthesis.id] = anon_id
            next_index += 1

    csv_columns = [
        "anon_id",
        "paper_id",
        "field_name",
        "extracted_value",
        "evidence_page",
        "evidence_quote",
        "reviewer_instruction",
    ]

    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=csv_columns)
        writer.writeheader()

        for record in records:
            synthesis = (
                record.synthesis
                if isinstance(record, CompoundRecord)
                else record
            )
            rationale = record.rationale if isinstance(record, CompoundRecord) else None
            if synthesis is None:
                continue
            anon_id = record_to_anon[synthesis.id]

            # Build evidence lookup keyed by field name (best-effort)
            evidence_by_field: dict[str, tuple[int | None, str]] = {}
            for ev in synthesis.evidence:
                # Evidence is not field-keyed in the schema; attach to all fields
                # using the first evidence entry as a representative citation.
                if "_page" not in evidence_by_field:
                    evidence_by_field["_page"] = ev.page
                    evidence_by_field["_quote"] = ev.quote  # type: ignore[assignment]

            default_page = evidence_by_field.get("_page")
            default_quote = evidence_by_field.get("_quote", "")

            for field_name in _SYNTHESIS_FIELDS:
                if field_name == "binding_site_rationale":
                    raw_value = rationale.binding_site_rationale if rationale else None
                elif field_name == "colorimetric_response":
                    raw_value = rationale.colorimetric_response if rationale else None
                else:
                    raw_value = getattr(synthesis, field_name, None)
                extracted_value = "" if raw_value is None else str(raw_value)

                instruction = (
                    "Mark as: Correct | Partially correct | Incorrect | "
                    "Unsupported | Missing | Not reported | Ambiguous"
                )

                writer.writerow(
                    {
                        "anon_id": anon_id,
                        "paper_id": synthesis.paper_id or "",
                        "field_name": field_name,
                        "extracted_value": extracted_value,
                        "evidence_page": default_page or "",
                        "evidence_quote": default_quote,
                        "reviewer_instruction": instruction,
                    }
                )

    # Write companion master-key JSON
    key_path = output_path.with_suffix(".master_key.json")
    with key_path.open("w", encoding="utf-8") as fh:
        json.dump(master_key, fh, indent=2)

    return master_key


def generate_reviewer_guidelines() -> str:
    """Return Markdown reviewer guidelines for field annotation.

    Returns
    -------
    str
        Multi-line Markdown string with field definitions and annotation instructions.
    """
    return """\
# Reviewer Guidelines for Synthesis Record Annotation

## Purpose
These guidelines describe how to assess AI-extracted synthesis parameters
against the source scientific publication.

---

## Status Definitions

| Status | When to use |
|--------|-------------|
| **Correct** | The extracted value matches the source exactly (or is an acceptable paraphrase). |
| **Partially correct** | The extracted value is mostly right but missing detail, or slightly wrong (e.g., wrong unit, truncated range). |
| **Incorrect** | The extracted value is factually wrong compared to the source. |
| **Unsupported** | A value was extracted but no supporting evidence exists in the paper. |
| **Missing** | The field is blank/null in the extraction but a value IS present in the paper. |
| **Not reported** | The paper genuinely does not report this field; blank extraction is correct. |
| **Ambiguous** | You cannot determine correctness without additional context. |

---

## Field Definitions

### compound_name
The IUPAC name or common name of the synthesized compound.
- Example: *N,N-bis(2-pyridylmethyl)amine*

### target_class
The compound class or family (e.g., Schiff base, macrocycle, MOF).

### reaction_type
The named reaction or transformation type (e.g., condensation, Suzuki coupling).

### solvent
Reaction solvent(s), including volume if stated.
- Example: *ethanol (20 mL)*

### catalyst_or_acid
Catalyst, Lewis acid, or protic acid used.
- Example: *p-TsOH (cat.)*

### base
Base added to the reaction.
- Example: *Et₃N (2 eq)*

### temperature
Reaction temperature in °C or K, or descriptive (e.g., reflux, room temperature).

### reaction_time
Duration of the reaction.
- Example: *12 h*, *overnight*

### atmosphere
Reaction atmosphere (e.g., N₂, Ar, air, vacuum).

### imine_formation_condition
Specific conditions used to drive imine/Schiff base formation.

### water_removal_strategy
Method used to remove water by-product (e.g., molecular sieves, Dean-Stark).

### workup
Post-reaction workup procedure (e.g., wash, extraction, filtration).

### purification
Purification technique (e.g., column chromatography, recrystallization).

### recrystallization_solvent
Solvent system used for recrystallization.
- Example: *ethanol/water*

### yield_percent
Isolated yield as a percentage (numeric value only; the column header carries the unit).

### physical_description
Color, morphology, or physical state of the product.
- Example: *yellow crystalline powder*

### melting_point
Melting point range in °C.
- Example: *148–151 °C*

### binding_site_rationale
Author's stated rationale for metal-binding or recognition site.

### colorimetric_response
Observed colorimetric change upon analyte binding.

### notes
Any additional notes extracted from the synthesis section.

---

## How to Annotate

1. Open the CSV in Excel or Google Sheets.
2. For each row, locate the cited `evidence_page` and `evidence_quote` in the PDF.
3. Compare the source text to `extracted_value`.
4. Enter your status in the **reviewer_status** column (add it if absent).
5. Enter any corrections or comments in the **reviewer_notes** column.
6. Save and return the completed file.

---

## Tips

- Use **Ctrl+F** in your PDF viewer to find the quoted text quickly.
- If the quote is absent or wrong, check nearby pages before marking *Unsupported*.
- When in doubt, note the relevant page and sentence in **reviewer_notes**.
"""
