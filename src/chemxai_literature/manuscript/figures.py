"""Figure generation for manuscript publication.

All figure functions return matplotlib Figure objects.  Figures use a
consistent seaborn "husl" palette throughout.  Callers are responsible for
saving figures to disk; helper ``save_figure`` is provided for convenience.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

matplotlib.use("Agg")  # non-interactive backend for headless environments

# ---------------------------------------------------------------------------
# Shared style helpers
# ---------------------------------------------------------------------------

_PALETTE = "husl"
_DPI = 150
_FIGSIZE_DEFAULT = (8, 5)


def _apply_style() -> None:
    """Apply consistent seaborn style for all figures."""
    sns.set_theme(style="whitegrid", palette=_PALETTE, font_scale=1.1)


def save_figure(fig: plt.Figure, path: Path, dpi: int = _DPI) -> Path:
    """Save a matplotlib Figure to *path* as PNG.

    Parameters
    ----------
    fig:
        The Figure to save.
    path:
        Destination file path (will create parent directories).
    dpi:
        Output resolution.

    Returns
    -------
    Path
        The resolved path where the file was written.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return path.resolve()


# ---------------------------------------------------------------------------
# Figure 1 — Workflow diagram
# ---------------------------------------------------------------------------


def generate_figure_1_workflow() -> str:
    """Generate a text-based workflow diagram for the extraction pipeline.

    Returns a plain-text / ASCII representation of the pipeline workflow
    suitable for embedding in a Markdown document or rendering with GraphViz.
    The string is also valid DOT language for GraphViz rendering.

    Returns
    -------
    str
        GraphViz DOT language string representing the pipeline workflow.
    """
    dot = """\
digraph workflow {
    rankdir=LR;
    node [shape=box, style="rounded,filled", fillcolor="#f0f4ff", fontname="Helvetica"];
    edge [fontname="Helvetica", fontsize=10];

    A [label="PDF Papers\\n(Literature Corpus)"];
    B [label="PyMuPDF Parser\\n(Text Extraction)"];
    C [label="Section Classifier\\n(Label Segments)"];
    D [label="LLM Extraction\\n(Structured Output)"];
    E [label="Validation Sample\\n(Human Annotation)"];
    F [label="Metrics Computation\\n(Accuracy / Hallucination)"];
    G [label="Experimental Synthesis\\n(Extracted Conditions)"];
    H [label="FTIR Analysis\\n(Spectral Similarity)"];
    I [label="Manuscript\\n(This Document)"];

    A -> B -> C -> D;
    D -> E -> F;
    D -> G -> H;
    F -> I;
    H -> I;
}
"""
    return dot


# ---------------------------------------------------------------------------
# Figure 2 — Extraction example
# ---------------------------------------------------------------------------


def generate_figure_2_extraction_example(sample_record: dict[str, Any]) -> plt.Figure:
    """Render an extraction example showing the source quotation and extracted fields.

    Parameters
    ----------
    sample_record:
        Dictionary with keys:
        - ``compound``: compound name string
        - ``quote``: verbatim source text quotation
        - ``page``: page number in source PDF
        - ``extracted_fields``: dict mapping field name → extracted value

    Returns
    -------
    plt.Figure
        Matplotlib figure with a single text panel.
    """
    _apply_style()
    compound = sample_record.get("compound", "Compound")
    quote = sample_record.get("quote", "[source text not provided]")
    page = sample_record.get("page", "?")
    fields = sample_record.get("extracted_fields", {})

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.axis("off")

    # Build display text
    lines = [
        f"Compound: {compound}   |   Source page: {page}",
        "",
        "Source quotation:",
        f'  "{quote}"',
        "",
        "Extracted fields:",
    ]
    for k, v in fields.items():
        lines.append(f"  {k}: {v}")

    text = "\n".join(lines)
    ax.text(
        0.02,
        0.98,
        text,
        transform=ax.transAxes,
        fontsize=10,
        verticalalignment="top",
        fontfamily="monospace",
        bbox={"boxstyle": "round", "facecolor": "#f9f9f9", "alpha": 0.8},
    )
    ax.set_title("Figure 2 — Extraction Example", fontweight="bold", pad=12)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Figure 3 — Validation results
# ---------------------------------------------------------------------------


def generate_figure_3_validation_results(metrics: dict[str, Any]) -> plt.Figure:
    """Bar chart of accuracy, hallucination rate, and omission rate by field.

    Parameters
    ----------
    metrics:
        Dictionary with keys:
        - ``field_accuracy``: dict mapping field name → accuracy (0–1)
        - ``field_hallucination``: dict mapping field name → hallucination rate
        - ``field_omission``: dict mapping field name → omission rate

    Returns
    -------
    plt.Figure
        Grouped bar chart figure.
    """
    _apply_style()
    field_accuracy = metrics.get("field_accuracy", {})
    field_hallucination = metrics.get("field_hallucination", {})
    field_omission = metrics.get("field_omission", {})

    fields = sorted(
        set(field_accuracy) | set(field_hallucination) | set(field_omission)
    )
    if not fields:
        fields = ["solvent", "temperature", "time", "yield"]

    x = np.arange(len(fields))
    width = 0.25

    palette = sns.color_palette(_PALETTE, 3)
    acc_vals = [field_accuracy.get(f, 0.0) for f in fields]
    hal_vals = [field_hallucination.get(f, 0.0) for f in fields]
    omi_vals = [field_omission.get(f, 0.0) for f in fields]

    fig, ax = plt.subplots(figsize=_FIGSIZE_DEFAULT)
    ax.bar(x - width, acc_vals, width, label="Accuracy", color=palette[0])
    ax.bar(x, hal_vals, width, label="Hallucination rate", color=palette[1])
    ax.bar(x + width, omi_vals, width, label="Omission rate", color=palette[2])

    ax.set_xlabel("Field")
    ax.set_ylabel("Rate")
    ax.set_title("Figure 3 — Validation Results by Field", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(fields, rotation=25, ha="right")
    ax.set_ylim(0, 1.05)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(xmax=1))
    ax.legend(loc="upper right")
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Figure 4 — Condition matrix
# ---------------------------------------------------------------------------


def generate_figure_4_condition_matrix(procedures: pd.DataFrame) -> plt.Figure:
    """Heatmap / table of procedure parameters across extracted compounds.

    Parameters
    ----------
    procedures:
        DataFrame with columns including ``compound``, ``solvent``,
        ``temperature``, ``time``, ``yield_percent``, ``catalyst`` (optional).
        Each row is one extracted procedure.

    Returns
    -------
    plt.Figure
        Heatmap figure with procedure parameter annotations.
    """
    _apply_style()

    display_cols = [c for c in ["solvent", "temperature", "time", "yield_percent", "catalyst"] if c in procedures.columns]
    compound_col = "compound" if "compound" in procedures.columns else (procedures.columns[0] if len(procedures.columns) > 0 else None)

    if procedures.empty or not display_cols or compound_col is None:
        fig, ax = plt.subplots(figsize=_FIGSIZE_DEFAULT)
        ax.text(0.5, 0.5, "No procedure data available", ha="center", va="center", transform=ax.transAxes)
        ax.set_title("Figure 4 — Condition Matrix", fontweight="bold")
        return fig

    # Build a numeric heatmap from yield_percent when available; else encode as category codes
    if "yield_percent" in display_cols:
        heat_df = procedures.set_index(compound_col)[["yield_percent"]].fillna(0)
    else:
        heat_df = procedures.set_index(compound_col)[display_cols[:1]].apply(
            lambda col: col.astype("category").cat.codes
        )

    fig, ax = plt.subplots(figsize=(max(6, len(display_cols) * 1.5), max(4, len(procedures) * 0.5 + 1)))
    sns.heatmap(
        heat_df,
        ax=ax,
        annot=True,
        fmt=".0f",
        cmap="YlOrRd",
        linewidths=0.5,
        linecolor="white",
    )
    ax.set_title("Figure 4 — Condition Matrix (Yield %)", fontweight="bold")
    ax.set_xlabel("Parameter")
    ax.set_ylabel("Compound")
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Figure 5 — FTIR overlays
# ---------------------------------------------------------------------------


def generate_figure_5_ftir_overlays(
    reference: np.ndarray,
    samples: dict[str, np.ndarray],
) -> plt.Figure:
    """Overlay plot of reference FTIR spectrum plus best and worst sample spectra.

    Parameters
    ----------
    reference:
        2-column array ``(wavenumber, absorbance)`` for the reference spectrum.
    samples:
        Dict mapping sample ID to a 2-column array ``(wavenumber, absorbance)``.
        Best and worst matches are determined by cosine similarity to reference.

    Returns
    -------
    plt.Figure
        Line plot with reference and up to two sample spectra overlaid.
    """
    _apply_style()

    def _cosine(a: np.ndarray, b: np.ndarray) -> float:
        a_norm = np.linalg.norm(a)
        b_norm = np.linalg.norm(b)
        if a_norm == 0 or b_norm == 0:
            return 0.0
        return float(np.dot(a, b) / (a_norm * b_norm))

    ref_wn = reference[:, 0]
    ref_abs = reference[:, 1]

    scores: dict[str, float] = {}
    for sid, arr in samples.items():
        if arr.shape[1] < 2:
            continue
        scores[sid] = _cosine(ref_abs, arr[:, 1])

    palette = sns.color_palette(_PALETTE, 4)
    fig, ax = plt.subplots(figsize=(10, 5))

    ax.plot(ref_wn, ref_abs, color=palette[0], linewidth=2, label="Reference", zorder=3)

    if scores:
        best_id = max(scores, key=lambda k: scores[k])
        worst_id = min(scores, key=lambda k: scores[k])
        best_arr = samples[best_id]
        worst_arr = samples[worst_id]
        ax.plot(
            best_arr[:, 0],
            best_arr[:, 1],
            color=palette[1],
            linewidth=1.5,
            linestyle="--",
            label=f"Best ({best_id}, sim={scores[best_id]:.3f})",
        )
        if worst_id != best_id:
            ax.plot(
                worst_arr[:, 0],
                worst_arr[:, 1],
                color=palette[2],
                linewidth=1.5,
                linestyle=":",
                label=f"Worst ({worst_id}, sim={scores[worst_id]:.3f})",
            )

    ax.set_xlabel("Wavenumber (cm⁻¹)")
    ax.set_ylabel("Absorbance (a.u.)")
    ax.set_title("Figure 5 — FTIR Overlay: Reference vs. Samples", fontweight="bold")
    ax.invert_xaxis()
    ax.legend(loc="upper left")
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# Figure 6 — Similarity ranking
# ---------------------------------------------------------------------------


def generate_figure_6_similarity_ranking(results: pd.DataFrame) -> plt.Figure:
    """Horizontal bar chart of FTIR cosine similarity scores, ranked descending.

    Parameters
    ----------
    results:
        DataFrame with columns ``batch_id`` and ``similarity``.

    Returns
    -------
    plt.Figure
        Horizontal bar chart figure.
    """
    _apply_style()

    if results.empty or "similarity" not in results.columns:
        fig, ax = plt.subplots(figsize=_FIGSIZE_DEFAULT)
        ax.text(0.5, 0.5, "No similarity data available", ha="center", va="center", transform=ax.transAxes)
        ax.set_title("Figure 6 — FTIR Similarity Ranking", fontweight="bold")
        return fig

    id_col = "batch_id" if "batch_id" in results.columns else results.columns[0]
    df = results[[id_col, "similarity"]].sort_values("similarity", ascending=True).reset_index(drop=True)

    palette = sns.color_palette(_PALETTE, len(df))
    fig, ax = plt.subplots(figsize=(8, max(4, len(df) * 0.5 + 1)))
    bars = ax.barh(df[id_col].astype(str), df["similarity"], color=palette)

    for bar, val in zip(bars, df["similarity"]):
        ax.text(
            bar.get_width() + 0.005,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.3f}",
            va="center",
            fontsize=9,
        )

    ax.set_xlabel("Cosine Similarity")
    ax.set_ylabel("Batch ID")
    ax.set_title("Figure 6 — FTIR Similarity Ranking", fontweight="bold")
    ax.set_xlim(0, 1.1)
    fig.tight_layout()
    return fig
