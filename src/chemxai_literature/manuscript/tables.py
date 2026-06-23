"""Table generation for manuscript publication.

All functions return pandas DataFrames.  Callers are responsible for writing
tables to disk; helper ``save_table`` is provided for convenience.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def save_table(df: pd.DataFrame, path: Path) -> Path:
    """Save a DataFrame to *path* as a CSV file.

    Parameters
    ----------
    df:
        The DataFrame to save.
    path:
        Destination file path (parent directories created automatically).

    Returns
    -------
    Path
        The resolved path where the file was written.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path.resolve()


def generate_table_1_corpus_summary(manifest: pd.DataFrame) -> pd.DataFrame:
    """Summarise the literature corpus: paper count, procedure count, rationale availability.

    Parameters
    ----------
    manifest:
        DataFrame with one row per paper and columns:
        - ``paper_id``: unique paper identifier
        - ``procedure_count``: number of extracted procedures
        - ``has_rationale``: boolean, whether a design rationale was extracted

    Returns
    -------
    pd.DataFrame
        Summary table with columns ``Metric`` and ``Value``.
    """
    if manifest.empty:
        return pd.DataFrame({"Metric": [], "Value": []})

    n_papers = len(manifest)
    n_procedures = manifest["procedure_count"].sum() if "procedure_count" in manifest.columns else 0
    n_with_rationale = (
        manifest["has_rationale"].sum() if "has_rationale" in manifest.columns else 0
    )
    pct_rationale = (n_with_rationale / n_papers * 100) if n_papers > 0 else 0.0

    rows = [
        {"Metric": "Total papers ingested", "Value": n_papers},
        {"Metric": "Total extracted procedures", "Value": int(n_procedures)},
        {"Metric": "Papers with design rationale", "Value": int(n_with_rationale)},
        {"Metric": "Rationale availability (%)", "Value": f"{pct_rationale:.1f}"},
    ]
    return pd.DataFrame(rows)


def generate_table_2_extraction_validation(metrics: dict[str, Any]) -> pd.DataFrame:
    """Accuracy by field, with critical fields flagged separately.

    Parameters
    ----------
    metrics:
        Dictionary containing:
        - ``field_accuracy``: dict mapping field name → accuracy (0–1)
        - ``field_hallucination``: dict mapping field name → hallucination rate
        - ``field_omission``: dict mapping field name → omission rate
        - ``critical_fields``: list of field names considered critical

    Returns
    -------
    pd.DataFrame
        Table with columns: ``Field``, ``Accuracy``, ``Hallucination Rate``,
        ``Omission Rate``, ``Critical``.
    """
    field_accuracy = metrics.get("field_accuracy", {})
    field_hallucination = metrics.get("field_hallucination", {})
    field_omission = metrics.get("field_omission", {})
    critical_fields = set(metrics.get("critical_fields", []))

    fields = sorted(
        set(field_accuracy) | set(field_hallucination) | set(field_omission)
    )
    if not fields:
        return pd.DataFrame(
            columns=["Field", "Accuracy", "Hallucination Rate", "Omission Rate", "Critical"]
        )

    rows = []
    for f in fields:
        rows.append(
            {
                "Field": f,
                "Accuracy": f"{field_accuracy.get(f, 0.0):.1%}",
                "Hallucination Rate": f"{field_hallucination.get(f, 0.0):.1%}",
                "Omission Rate": f"{field_omission.get(f, 0.0):.1%}",
                "Critical": "Yes" if f in critical_fields else "No",
            }
        )
    return pd.DataFrame(rows)


def generate_table_3_error_taxonomy(error_analysis: dict[str, Any]) -> pd.DataFrame:
    """Error categories and their absolute and relative frequencies.

    Parameters
    ----------
    error_analysis:
        Dictionary with key ``categories``, whose value is a list of dicts each
        containing ``category``, ``description``, and ``count``.  Optionally
        includes ``total_errors`` for computing percentages.

    Returns
    -------
    pd.DataFrame
        Table with columns: ``Category``, ``Description``, ``Count``, ``Frequency (%)``.
    """
    categories = error_analysis.get("categories", [])
    if not categories:
        return pd.DataFrame(columns=["Category", "Description", "Count", "Frequency (%)"])

    total = error_analysis.get("total_errors") or sum(c.get("count", 0) for c in categories)
    rows = []
    for cat in categories:
        count = cat.get("count", 0)
        freq = (count / total * 100) if total > 0 else 0.0
        rows.append(
            {
                "Category": cat.get("category", ""),
                "Description": cat.get("description", ""),
                "Count": count,
                "Frequency (%)": f"{freq:.1f}",
            }
        )
    # Sort by count descending
    df = pd.DataFrame(rows).sort_values("Count", ascending=False).reset_index(drop=True)
    return df


def generate_table_4_tested_procedures(batches: pd.DataFrame) -> pd.DataFrame:
    """Publication-ready table of tested synthesis procedure parameters.

    Parameters
    ----------
    batches:
        DataFrame with columns (subset of): ``batch_id``, ``compound``,
        ``reagents``, ``solvent``, ``temperature``, ``time``, ``catalyst``.

    Returns
    -------
    pd.DataFrame
        Cleaned table with only the relevant parameter columns present.
    """
    desired_cols = ["batch_id", "compound", "reagents", "solvent", "temperature", "time", "catalyst"]
    present_cols = [c for c in desired_cols if c in batches.columns]

    if batches.empty or not present_cols:
        return pd.DataFrame(columns=desired_cols)

    df = batches[present_cols].copy()

    # Rename for publication
    rename_map = {
        "batch_id": "Batch ID",
        "compound": "Compound",
        "reagents": "Reagents",
        "solvent": "Solvent",
        "temperature": "Temperature",
        "time": "Time",
        "catalyst": "Catalyst",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
    df = df.fillna("—")
    return df.reset_index(drop=True)


def generate_table_5_experimental_outcomes(
    batches: pd.DataFrame,
    similarity_scores: dict[str, float],
) -> pd.DataFrame:
    """Experimental outcomes with FTIR similarity scores and interpretation.

    Parameters
    ----------
    batches:
        DataFrame with columns: ``batch_id``, ``appearance``, ``yield_percent``.
    similarity_scores:
        Dict mapping batch_id → cosine similarity score (0–1).

    Returns
    -------
    pd.DataFrame
        Table with columns: ``Batch ID``, ``Appearance``, ``Yield (%)``,
        ``FTIR Similarity``, ``Interpretation``.
    """
    if batches.empty:
        return pd.DataFrame(
            columns=["Batch ID", "Appearance", "Yield (%)", "FTIR Similarity", "Interpretation"]
        )

    id_col = "batch_id" if "batch_id" in batches.columns else batches.columns[0]
    rows = []
    for _, row in batches.iterrows():
        bid = row.get(id_col, "")
        sim = similarity_scores.get(str(bid), None)
        sim_str = f"{sim:.3f}" if sim is not None else "—"

        if sim is None:
            interpretation = "No FTIR data"
        elif sim >= 0.95:
            interpretation = "Excellent match"
        elif sim >= 0.85:
            interpretation = "Good match"
        elif sim >= 0.70:
            interpretation = "Moderate match"
        else:
            interpretation = "Poor match — review conditions"

        rows.append(
            {
                "Batch ID": bid,
                "Appearance": row.get("appearance", "—"),
                "Yield (%)": row.get("yield_percent", "—"),
                "FTIR Similarity": sim_str,
                "Interpretation": interpretation,
            }
        )

    return pd.DataFrame(rows)
