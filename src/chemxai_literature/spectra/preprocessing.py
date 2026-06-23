"""FTIR spectrum preprocessing: baseline correction, normalization, interpolation."""

from pathlib import Path
from typing import Tuple

import numpy as np
from scipy.interpolate import interp1d
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve

from chemxai_literature.spectra.ftir_loader import load_spectrum_batch


def _als_baseline(
    absorbance: np.ndarray,
    lam: float = 1e5,
    p: float = 0.01,
    max_iter: int = 10,
) -> np.ndarray:
    """Asymmetric Least Squares (ALS) baseline estimation.

    Args:
        absorbance: 1-D absorbance array.
        lam: Smoothness parameter (larger = smoother baseline).
        p: Asymmetry parameter (0 < p < 1; small p down-weights peaks).
        max_iter: Maximum iterations.

    Returns:
        Estimated baseline as 1-D array same length as absorbance.
    """
    n = len(absorbance)
    # Second-difference matrix
    D = diags([1, -2, 1], [0, 1, 2], shape=(n - 2, n), dtype=float)
    H = lam * D.T.dot(D)
    w = np.ones(n)
    baseline = absorbance.copy()
    for _ in range(max_iter):
        W = diags(w, 0, dtype=float)
        Z = (W + H).tocsc()
        baseline = spsolve(Z, w * absorbance)
        w = np.where(absorbance > baseline, p, 1 - p)
    return baseline


def baseline_correction(
    spectrum: np.ndarray,
    method: str = "als",
    poly_order: int = 5,
) -> np.ndarray:
    """Apply baseline correction to an absorbance spectrum.

    Args:
        spectrum: 1-D absorbance array.
        method: Correction method. ``"als"`` for Asymmetric Least Squares
            (robust against broad peaks), ``"polynomial"`` for polynomial fit
            subtraction.
        poly_order: Polynomial degree used when *method* is ``"polynomial"``.

    Returns:
        Baseline-corrected absorbance array (same shape as *spectrum*).

    Raises:
        ValueError: If an unknown *method* is supplied.
    """
    spectrum = np.asarray(spectrum, dtype=np.float64)
    if method == "als":
        baseline = _als_baseline(spectrum)
        return spectrum - baseline
    elif method == "polynomial":
        x = np.arange(len(spectrum), dtype=np.float64)
        coeffs = np.polyfit(x, spectrum, poly_order)
        baseline = np.polyval(coeffs, x)
        return spectrum - baseline
    else:
        raise ValueError(f"Unknown baseline correction method: '{method}'. Use 'als' or 'polynomial'.")


def normalize_spectrum(
    spectrum: np.ndarray,
    method: str = "minmax",
) -> np.ndarray:
    """Normalize an absorbance spectrum.

    Args:
        spectrum: 1-D absorbance array.
        method: Normalization method.
            ``"minmax"`` scales to [0, 1].
            ``"l2"`` scales to unit L2 norm.
            ``"area"`` scales so the area under the curve equals 1.

    Returns:
        Normalized absorbance array (same shape as *spectrum*).

    Raises:
        ValueError: If an unknown *method* is supplied, or if normalization
            factor is zero (degenerate spectrum).
    """
    spectrum = np.asarray(spectrum, dtype=np.float64)
    if method == "minmax":
        lo, hi = spectrum.min(), spectrum.max()
        span = hi - lo
        if span == 0.0:
            raise ValueError("Cannot min-max normalize a constant spectrum (max == min).")
        return (spectrum - lo) / span
    elif method == "l2":
        norm = np.linalg.norm(spectrum)
        if norm == 0.0:
            raise ValueError("Cannot L2-normalize a zero spectrum.")
        return spectrum / norm
    elif method == "area":
        area = np.trapz(np.abs(spectrum))
        if area == 0.0:
            raise ValueError("Cannot area-normalize a zero spectrum.")
        return spectrum / area
    else:
        raise ValueError(f"Unknown normalization method: '{method}'. Use 'minmax', 'l2', or 'area'.")


def interpolate_to_grid(
    wavenumbers: np.ndarray,
    absorbance: np.ndarray,
    grid: np.ndarray,
    fill_value: float = 0.0,
) -> np.ndarray:
    """Interpolate a spectrum onto a common wavenumber grid.

    Uses linear interpolation; points outside the measured range are filled with
    *fill_value* (default 0).

    Args:
        wavenumbers: 1-D array of measured wavenumber positions (cm⁻¹).
        absorbance: 1-D absorbance array matching *wavenumbers*.
        grid: Target wavenumber grid (1-D, must be sorted).
        fill_value: Fill value for extrapolated positions.

    Returns:
        Absorbance array resampled at *grid* positions (same length as *grid*).

    Raises:
        ValueError: If *wavenumbers* and *absorbance* lengths differ.
    """
    wavenumbers = np.asarray(wavenumbers, dtype=np.float64)
    absorbance = np.asarray(absorbance, dtype=np.float64)
    grid = np.asarray(grid, dtype=np.float64)

    if len(wavenumbers) != len(absorbance):
        raise ValueError(
            f"wavenumbers length ({len(wavenumbers)}) != absorbance length ({len(absorbance)})."
        )

    f = interp1d(wavenumbers, absorbance, kind="linear", bounds_error=False, fill_value=fill_value)
    return f(grid)


def preprocess_spectrum(
    wavenumbers: np.ndarray,
    absorbance: np.ndarray,
    config: dict,
) -> Tuple[np.ndarray, np.ndarray]:
    """Apply a full preprocessing pipeline to a single spectrum.

    Pipeline order: baseline correction → normalize → interpolate to grid.

    Config keys (all optional with defaults):
        - ``baseline_method`` (str): ``"als"`` (default) or ``"polynomial"``.
        - ``norm_method`` (str): ``"minmax"`` (default), ``"l2"``, or ``"area"``.
        - ``wavenumber_range`` (tuple[float, float]): Inclusive (min, max) range
            to keep before interpolation. Default: full range of *wavenumbers*.
        - ``grid_resolution`` (float): Step size in cm⁻¹ for the output grid.
            Default: 1.0.

    Args:
        wavenumbers: 1-D wavenumber array (cm⁻¹), sorted ascending.
        absorbance: 1-D absorbance array.
        config: Preprocessing configuration dict (see above).

    Returns:
        Tuple of (grid_wavenumbers, preprocessed_absorbance).
    """
    wavenumbers = np.asarray(wavenumbers, dtype=np.float64)
    absorbance = np.asarray(absorbance, dtype=np.float64)

    baseline_method: str = config.get("baseline_method", "als")
    norm_method: str = config.get("norm_method", "minmax")
    wn_range = config.get("wavenumber_range", None)
    grid_resolution: float = float(config.get("grid_resolution", 1.0))

    # 1. Clip to requested wavenumber range
    if wn_range is not None:
        lo, hi = float(wn_range[0]), float(wn_range[1])
        mask = (wavenumbers >= lo) & (wavenumbers <= hi)
        wavenumbers = wavenumbers[mask]
        absorbance = absorbance[mask]

    # 2. Baseline correction
    corrected = baseline_correction(absorbance, method=baseline_method)

    # 3. Normalize
    normalized = normalize_spectrum(corrected, method=norm_method)

    # 4. Build common grid and interpolate
    wn_min = wavenumbers[0] if wn_range is None else float(wn_range[0])
    wn_max = wavenumbers[-1] if wn_range is None else float(wn_range[1])
    # Align grid to multiples of grid_resolution starting from wn_min
    grid = np.arange(
        np.ceil(wn_min / grid_resolution) * grid_resolution,
        wn_max + grid_resolution * 0.5,
        grid_resolution,
    )
    resampled = interpolate_to_grid(wavenumbers, normalized, grid)

    return grid, resampled


def preprocess_all(
    directory: Path,
    output_directory: Path,
    config: dict,
) -> dict[str, Tuple[np.ndarray, np.ndarray]]:
    """Load, preprocess, and save all spectra in a directory.

    Saves each preprocessed spectrum as ``<output_directory>/<stem>_preprocessed.csv``
    with two columns: wavenumber, absorbance.

    Args:
        directory: Directory containing raw spectrum files.
        output_directory: Directory to write preprocessed spectra.
        config: Preprocessing config passed to :func:`preprocess_spectrum`.

    Returns:
        Dict mapping filename stem to (grid_wavenumbers, preprocessed_absorbance).
    """
    directory = Path(directory)
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)

    raw_spectra = load_spectrum_batch(directory)
    results: dict[str, Tuple[np.ndarray, np.ndarray]] = {}

    for name, (wn, ab) in raw_spectra.items():
        grid, preprocessed = preprocess_spectrum(wn, ab, config)
        out_path = output_directory / f"{name}_preprocessed.csv"
        data = np.column_stack([grid, preprocessed])
        np.savetxt(out_path, data, delimiter=",", header="wavenumber,absorbance", comments="")
        results[name] = (grid, preprocessed)

    return results
