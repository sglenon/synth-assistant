"""FTIR spectrum file loading utilities."""

from pathlib import Path
from typing import Tuple

import numpy as np


def load_spectrum(filepath: Path) -> Tuple[np.ndarray, np.ndarray]:
    """Load a single FTIR spectrum from a CSV or TXT file.

    Expects two columns: wavenumber and absorbance (or transmittance).
    Handles common delimiters (comma, tab, space, semicolon).
    Lines beginning with '#' are treated as comments and skipped.

    Args:
        filepath: Path to the spectrum file (.csv or .txt).

    Returns:
        Tuple of (wavenumbers, absorbance) as 1-D float64 arrays,
        both sorted in ascending wavenumber order.

    Raises:
        FileNotFoundError: If filepath does not exist.
        ValueError: If file cannot be parsed or has fewer than 2 columns.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"Spectrum file not found: {filepath}")

    wavenumbers: list[float] = []
    absorbance: list[float] = []

    with filepath.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # Try common delimiters
            for sep in (",", "\t", ";", " "):
                parts = [p.strip() for p in line.split(sep) if p.strip()]
                if len(parts) >= 2:
                    try:
                        wn = float(parts[0])
                        ab = float(parts[1])
                        wavenumbers.append(wn)
                        absorbance.append(ab)
                        break
                    except ValueError:
                        continue

    if len(wavenumbers) < 2:
        raise ValueError(
            f"Could not parse spectrum from {filepath}. "
            "Expected at least 2 data rows with numeric wavenumber and absorbance columns."
        )

    wn_arr = np.array(wavenumbers, dtype=np.float64)
    ab_arr = np.array(absorbance, dtype=np.float64)

    # Sort by wavenumber ascending
    order = np.argsort(wn_arr)
    return wn_arr[order], ab_arr[order]


def load_spectrum_batch(directory: Path) -> dict[str, Tuple[np.ndarray, np.ndarray]]:
    """Load all FTIR spectra found in a directory.

    Scans for files with extensions .csv and .txt (case-insensitive).
    Files that fail to parse are skipped with a warning printed to stderr.

    Args:
        directory: Path to the directory containing spectrum files.

    Returns:
        Dict mapping filename (stem only) to (wavenumbers, absorbance) tuples.

    Raises:
        NotADirectoryError: If directory path is not a valid directory.
    """
    import sys

    directory = Path(directory)
    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    spectra: dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    extensions = {".csv", ".txt"}

    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in extensions:
            continue
        try:
            wn, ab = load_spectrum(path)
            spectra[path.stem] = (wn, ab)
        except (ValueError, FileNotFoundError) as exc:
            print(f"Warning: skipping {path.name} — {exc}", file=sys.stderr)

    return spectra
