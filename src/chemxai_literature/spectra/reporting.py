"""FTIR analysis reporting: markdown reports, spectral overlays, and peak tables."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Non-interactive backend — safe in headless/CI environments
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Fixed color palette for reproducible overlays
_PALETTE = [
    "#1f77b4",  # blue — reference
    "#d62728",  # red
    "#2ca02c",  # green
    "#ff7f0e",  # orange
    "#9467bd",  # purple
    "#8c564b",  # brown
    "#e377c2",  # pink
    "#7f7f7f",  # grey
    "#bcbd22",  # yellow-green
    "#17becf",  # teal
]


def generate_similarity_report(
    comparisons: dict[str, dict],
    output_path: Path,
) -> str:
    """Generate a Markdown similarity report for a batch of spectra.

    The report contains:
    - A ranked table (rank, batch_id, cosine similarity, Pearson r, MAD,
      interpretation).
    - A brief interpretation section.

    Args:
        comparisons: Dict returned by :func:`~similarity.compare_to_reference`,
            mapping sample_id to ``{"cosine", "pearson", "mad", "interpretation"}``.
        output_path: File path where the Markdown report will be written
            (parent directories are created if needed).

    Returns:
        The full Markdown string that was written to *output_path*.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Sort by cosine similarity descending
    ranked = sorted(comparisons.items(), key=lambda kv: kv[1]["cosine"], reverse=True)

    lines: list[str] = []
    lines.append("# FTIR Similarity Report\n")
    lines.append(
        "Cosine similarity is the primary metric. "
        "Pearson r and MAD are provided as supporting metrics.\n"
    )

    # Ranking table
    lines.append("## Similarity Rankings\n")
    lines.append("| Rank | Batch ID | Cosine Similarity | Pearson r | MAD | Interpretation |")
    lines.append("|------|----------|-------------------|-----------|-----|----------------|")

    for rank, (sample_id, metrics) in enumerate(ranked, start=1):
        cosine = f"{metrics['cosine']:.4f}"
        pearson = f"{metrics['pearson']:.4f}" if metrics.get("pearson") is not None else "N/A"
        mad = f"{metrics['mad']:.4f}"
        interp = metrics.get("interpretation", "")
        lines.append(f"| {rank} | {sample_id} | {cosine} | {pearson} | {mad} | {interp} |")

    lines.append("")
    lines.append("## Interpretation Notes\n")
    lines.append(
        "- **Cosine ≥ 0.95**: Very high similarity — likely same compound or close analogue.\n"
        "- **0.85 ≤ Cosine < 0.95**: High similarity — probable match with minor differences.\n"
        "- **0.70 ≤ Cosine < 0.85**: Moderate similarity — shared functional groups.\n"
        "- **0.50 ≤ Cosine < 0.70**: Low similarity — some shared features.\n"
        "- **Cosine < 0.50**: Very low similarity — largely dissimilar spectra.\n"
    )

    markdown = "\n".join(lines)
    output_path.write_text(markdown, encoding="utf-8")
    return markdown


def plot_spectra_overlay(
    reference: np.ndarray,
    samples: dict[str, np.ndarray],
    wavenumbers: np.ndarray,
    output_path: Path,
    dpi: int = 150,
    figsize: tuple = (10, 5),
) -> None:
    """Generate and save a spectral overlay plot (reference + all samples).

    Uses a fixed color palette for reproducibility. No random elements.

    Args:
        reference: 1-D absorbance array for the reference spectrum.
        samples: Dict mapping sample label to 1-D absorbance array.
            All arrays must match the length of *wavenumbers*.
        wavenumbers: 1-D wavenumber grid (cm⁻¹).
        output_path: Path for the output PNG file.
        dpi: PNG resolution (dots per inch).
        figsize: Matplotlib figure size ``(width, height)`` in inches.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=figsize)

    # Reference spectrum — always first color (blue), thick line
    ax.plot(wavenumbers, reference, color=_PALETTE[0], linewidth=2.0, label="Reference", zorder=3)

    for idx, (label, spectrum) in enumerate(samples.items()):
        color = _PALETTE[(idx + 1) % len(_PALETTE)]
        ax.plot(wavenumbers, spectrum, color=color, linewidth=1.2, label=label, zorder=2)

    ax.invert_xaxis()  # FTIR convention: high wavenumber on left
    ax.set_xlabel("Wavenumber (cm⁻¹)", fontsize=11)
    ax.set_ylabel("Absorbance (normalized)", fontsize=11)
    ax.set_title("FTIR Spectra Overlay", fontsize=13)
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)
    ax.grid(True, linestyle="--", linewidth=0.4, alpha=0.6)

    fig.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def generate_peak_analysis_table(
    peak_analyses: dict,
    output_path: Path,
) -> pd.DataFrame:
    """Generate a peak analysis summary table and save it as CSV.

    Args:
        peak_analyses: Dict mapping batch_id to a peak analysis result dict
            as returned by :func:`~peak_detection.identify_diagnostic_peaks`.
            Each inner dict maps region name to
            ``{"wavenumber", "intensity", "match_status"}``.
        output_path: Path for the output CSV file.

    Returns:
        DataFrame with columns:
        ``batch_id``, ``region``, ``expected_range``,
        ``detected_wavenumber``, ``detected_intensity``,
        ``match_status``, ``notes``.
    """
    from chemxai_literature.spectra.peak_detection import DEFAULT_DIAGNOSTIC_REGIONS

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    for batch_id, region_results in peak_analyses.items():
        for region_name, result in region_results.items():
            lo, hi = DEFAULT_DIAGNOSTIC_REGIONS.get(region_name, (None, None))
            expected_range = f"{lo}–{hi}" if lo is not None else "custom"
            notes = ""
            if result["match_status"] == "not_found":
                notes = f"No peak detected in {expected_range} cm⁻¹ region."
            rows.append(
                {
                    "batch_id": batch_id,
                    "region": region_name,
                    "expected_range": expected_range,
                    "detected_wavenumber": result.get("wavenumber"),
                    "detected_intensity": result.get("intensity"),
                    "match_status": result["match_status"],
                    "notes": notes,
                }
            )

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)
    return df
