"""FTIR peak detection and diagnostic region identification."""

from typing import List

import numpy as np
from scipy.signal import find_peaks


# Default diagnostic regions for imine synthesis products (cm⁻¹)
DEFAULT_DIAGNOSTIC_REGIONS: dict[str, tuple[float, float]] = {
    "imine": (1620.0, 1670.0),       # C=N stretch
    "carbonyl": (1680.0, 1750.0),    # C=O stretch (aldehyde/ketone)
    "amine": (3200.0, 3500.0),       # N-H stretch
    "aromatic": (1470.0, 1620.0),    # aromatic C=C stretch
}


def detect_peaks(
    spectrum: np.ndarray,
    wavenumbers: np.ndarray,
    prominence_threshold: float = 0.05,
    min_height: float = 0.0,
    distance: int = 5,
) -> List[tuple]:
    """Identify peaks in an FTIR spectrum using scipy.signal.find_peaks.

    Args:
        spectrum: 1-D absorbance array (normalized to [0, 1] recommended).
        wavenumbers: 1-D wavenumber array (cm⁻¹), same length as *spectrum*.
        prominence_threshold: Minimum peak prominence relative to surrounding
            baseline (passed as ``prominence`` to ``find_peaks``).
        min_height: Minimum absolute peak height (passed as ``height``).
        distance: Minimum distance in data points between successive peaks.

    Returns:
        List of ``(wavenumber, absorbance)`` tuples for detected peaks,
        sorted by wavenumber in ascending order.

    Raises:
        ValueError: If *spectrum* and *wavenumbers* have different lengths.
    """
    spectrum = np.asarray(spectrum, dtype=np.float64)
    wavenumbers = np.asarray(wavenumbers, dtype=np.float64)

    if len(spectrum) != len(wavenumbers):
        raise ValueError(
            f"spectrum length ({len(spectrum)}) != wavenumbers length ({len(wavenumbers)})."
        )

    indices, _ = find_peaks(
        spectrum,
        prominence=prominence_threshold,
        height=min_height,
        distance=distance,
    )

    peaks = [(float(wavenumbers[i]), float(spectrum[i])) for i in indices]
    peaks.sort(key=lambda x: x[0])
    return peaks


def identify_diagnostic_peaks(
    spectrum: np.ndarray,
    wavenumbers: np.ndarray,
    expected_ranges: dict,
    prominence_threshold: float = 0.05,
) -> dict:
    """Match detected peaks to expected diagnostic wavenumber regions.

    Args:
        spectrum: 1-D absorbance array.
        wavenumbers: 1-D wavenumber array (cm⁻¹), same length as *spectrum*.
        expected_ranges: Dict mapping region name to ``(low_wn, high_wn)`` tuple.
            Defaults to :data:`DEFAULT_DIAGNOSTIC_REGIONS` for missing keys.
            Pass a custom dict to override or extend the defaults.
        prominence_threshold: Passed through to :func:`detect_peaks`.

    Returns:
        Dict mapping region name to a result dict:
            - ``"wavenumber"`` (float | None): Detected peak wavenumber within the
              region (highest intensity if multiple; ``None`` if not found).
            - ``"intensity"`` (float | None): Absorbance at detected peak.
            - ``"match_status"`` (str): ``"found"`` or ``"not_found"``.
    """
    all_peaks = detect_peaks(spectrum, wavenumbers, prominence_threshold=prominence_threshold)

    # Merge expected_ranges with defaults (caller values take precedence)
    regions = {**DEFAULT_DIAGNOSTIC_REGIONS, **expected_ranges}

    results: dict = {}
    for region_name, (lo, hi) in regions.items():
        candidates = [(wn, ab) for wn, ab in all_peaks if lo <= wn <= hi]
        if candidates:
            # Pick highest-intensity peak in region
            best = max(candidates, key=lambda x: x[1])
            results[region_name] = {
                "wavenumber": best[0],
                "intensity": best[1],
                "match_status": "found",
            }
        else:
            results[region_name] = {
                "wavenumber": None,
                "intensity": None,
                "match_status": "not_found",
            }

    return results
