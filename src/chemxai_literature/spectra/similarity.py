"""Spectral similarity metrics for FTIR comparison."""

from typing import Union

import numpy as np


def cosine_similarity(spectrum1: np.ndarray, spectrum2: np.ndarray) -> float:
    """Calculate cosine similarity between two spectra.

    Both spectra must be on the same wavenumber grid (same length).
    Returns 1.0 for identical spectra and 0.0 for orthogonal spectra.

    Args:
        spectrum1: 1-D absorbance array (reference or sample A).
        spectrum2: 1-D absorbance array (sample B).

    Returns:
        Cosine similarity in [0, 1] (clipped from [-1, 1] to avoid negative
        values caused by noise in near-orthogonal spectra).

    Raises:
        ValueError: If arrays have different lengths or either has zero norm.
    """
    s1 = np.asarray(spectrum1, dtype=np.float64)
    s2 = np.asarray(spectrum2, dtype=np.float64)
    if s1.shape != s2.shape:
        raise ValueError(
            f"Spectrum shapes differ: {s1.shape} vs {s2.shape}. "
            "Interpolate both to a common grid first."
        )
    n1 = np.linalg.norm(s1)
    n2 = np.linalg.norm(s2)
    if n1 == 0.0 or n2 == 0.0:
        raise ValueError("Cannot compute cosine similarity: one or both spectra have zero norm.")
    raw = float(np.dot(s1, s2) / (n1 * n2))
    # Clip to [0, 1] — FTIR absorbance is non-negative so negative cosine is noise
    return float(np.clip(raw, 0.0, 1.0))


def pearson_correlation(spectrum1: np.ndarray, spectrum2: np.ndarray) -> float:
    """Calculate Pearson correlation coefficient between two spectra.

    Args:
        spectrum1: 1-D absorbance array.
        spectrum2: 1-D absorbance array (same length as *spectrum1*).

    Returns:
        Pearson r in [-1, 1].

    Raises:
        ValueError: If arrays have different lengths or either is constant.
    """
    s1 = np.asarray(spectrum1, dtype=np.float64)
    s2 = np.asarray(spectrum2, dtype=np.float64)
    if s1.shape != s2.shape:
        raise ValueError(f"Spectrum shapes differ: {s1.shape} vs {s2.shape}.")
    if s1.std() == 0.0 or s2.std() == 0.0:
        raise ValueError("Cannot compute Pearson correlation: one or both spectra are constant.")
    corr_matrix = np.corrcoef(s1, s2)
    return float(corr_matrix[0, 1])


def mean_absolute_difference(spectrum1: np.ndarray, spectrum2: np.ndarray) -> float:
    """Calculate mean absolute difference (MAD) between two spectra.

    Lower values indicate higher similarity.

    Args:
        spectrum1: 1-D absorbance array.
        spectrum2: 1-D absorbance array (same length as *spectrum1*).

    Returns:
        Mean absolute difference (non-negative float).

    Raises:
        ValueError: If arrays have different lengths.
    """
    s1 = np.asarray(spectrum1, dtype=np.float64)
    s2 = np.asarray(spectrum2, dtype=np.float64)
    if s1.shape != s2.shape:
        raise ValueError(f"Spectrum shapes differ: {s1.shape} vs {s2.shape}.")
    return float(np.mean(np.abs(s1 - s2)))


def _interpret_cosine(score: float) -> str:
    """Return a text interpretation for a cosine similarity score."""
    if score >= 0.95:
        return "Very high similarity — likely same compound or close structural analogue."
    elif score >= 0.85:
        return "High similarity — probable match with minor structural differences."
    elif score >= 0.70:
        return "Moderate similarity — shared functional groups, significant differences present."
    elif score >= 0.50:
        return "Low similarity — some shared features, likely different compound class."
    else:
        return "Very low similarity — spectra are largely dissimilar."


def compare_to_reference(
    reference: np.ndarray,
    samples: dict[str, np.ndarray],
) -> dict[str, dict]:
    """Compare multiple sample spectra against a single reference spectrum.

    All spectra must already be on the same wavenumber grid (same length).

    Args:
        reference: 1-D absorbance array of the reference spectrum.
        samples: Dict mapping sample identifier to 1-D absorbance array.

    Returns:
        Dict mapping sample identifier to a result dict with keys:
            - ``"cosine"`` (float): Cosine similarity [0, 1].
            - ``"pearson"`` (float | None): Pearson correlation, or None if
              computation fails (e.g. constant spectrum).
            - ``"mad"`` (float): Mean absolute difference.
            - ``"interpretation"`` (str): Text description of the cosine score.
    """
    ref = np.asarray(reference, dtype=np.float64)
    results: dict[str, dict] = {}

    for sample_id, spectrum in samples.items():
        sp = np.asarray(spectrum, dtype=np.float64)
        cos = cosine_similarity(ref, sp)

        try:
            pear: Union[float, None] = pearson_correlation(ref, sp)
        except ValueError:
            pear = None

        mad = mean_absolute_difference(ref, sp)
        interp = _interpret_cosine(cos)

        results[sample_id] = {
            "cosine": cos,
            "pearson": pear,
            "mad": mad,
            "interpretation": interp,
        }

    return results
