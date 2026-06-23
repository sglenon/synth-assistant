"""FTIR spectra analysis package for ChemXAI Literature."""

from chemxai_literature.spectra.ftir_loader import load_spectrum, load_spectrum_batch
from chemxai_literature.spectra.preprocessing import (
    baseline_correction,
    interpolate_to_grid,
    normalize_spectrum,
    preprocess_all,
    preprocess_spectrum,
)
from chemxai_literature.spectra.similarity import (
    compare_to_reference,
    cosine_similarity,
    mean_absolute_difference,
    pearson_correlation,
)
from chemxai_literature.spectra.peak_detection import (
    detect_peaks,
    identify_diagnostic_peaks,
)
from chemxai_literature.spectra.reporting import (
    generate_peak_analysis_table,
    generate_similarity_report,
    plot_spectra_overlay,
)

__all__ = [
    "load_spectrum",
    "load_spectrum_batch",
    "baseline_correction",
    "normalize_spectrum",
    "interpolate_to_grid",
    "preprocess_spectrum",
    "preprocess_all",
    "cosine_similarity",
    "pearson_correlation",
    "mean_absolute_difference",
    "compare_to_reference",
    "detect_peaks",
    "identify_diagnostic_peaks",
    "generate_similarity_report",
    "plot_spectra_overlay",
    "generate_peak_analysis_table",
]
