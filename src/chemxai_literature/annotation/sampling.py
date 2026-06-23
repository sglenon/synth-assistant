"""Reproducible stratified sampling for annotation validation sets."""

from __future__ import annotations

from pathlib import Path
from typing import List

import pandas as pd


def generate_validation_sample(
    corpus_manifest: pd.DataFrame,
    sample_size: float = 0.25,
    seed: int = 42,
    stratify_by: List[str] | None = None,
    output_path: Path | None = None,
) -> pd.DataFrame:
    """Select a reproducible random sample from a corpus manifest.

    Parameters
    ----------
    corpus_manifest:
        DataFrame with one row per paper.  Must contain at least a unique
        identifier column.
    sample_size:
        Fraction of the corpus to sample (0 < sample_size < 1).  The function
        also accepts values ≥ 1 and treats them as an absolute count.
    seed:
        Random seed for reproducibility.  Recorded in the ``_sample_seed``
        metadata column of the output.
    stratify_by:
        Optional list of column names to stratify on (e.g. ``["paper_type"]``).
        Each stratum is sampled proportionally so that the overall fraction
        is approximately ``sample_size``.
    output_path:
        If provided, the sampled DataFrame is written to this CSV path.
        Defaults to ``validation-sample.csv`` in the current working directory.

    Returns
    -------
    pd.DataFrame
        Sampled rows from ``corpus_manifest`` with an additional
        ``_sample_seed`` column.

    Raises
    ------
    ValueError
        If ``sample_size`` is out of range, required stratify columns are
        absent, or the corpus is empty.
    """
    if corpus_manifest.empty:
        raise ValueError("corpus_manifest is empty — nothing to sample.")

    n_total = len(corpus_manifest)

    # Resolve absolute count
    if sample_size >= 1:
        n_target = int(sample_size)
    elif 0 < sample_size < 1:
        n_target = max(1, round(n_total * sample_size))
    else:
        raise ValueError(f"sample_size must be > 0; got {sample_size}")

    n_target = min(n_target, n_total)

    if stratify_by:
        missing_cols = [c for c in stratify_by if c not in corpus_manifest.columns]
        if missing_cols:
            raise ValueError(
                f"stratify_by columns not found in corpus_manifest: {missing_cols}"
            )

        frames: list[pd.DataFrame] = []
        groups = corpus_manifest.groupby(stratify_by, group_keys=False)
        for _, group in groups:
            stratum_n = max(1, round(len(group) / n_total * n_target))
            stratum_n = min(stratum_n, len(group))
            frames.append(
                group.sample(n=stratum_n, random_state=seed, replace=False)
            )

        sampled = pd.concat(frames, ignore_index=True)

        # Trim or top-up to exactly n_target (stratified rounding may drift)
        if len(sampled) > n_target:
            sampled = sampled.sample(n=n_target, random_state=seed, replace=False)
        elif len(sampled) < n_target:
            remaining = corpus_manifest[~corpus_manifest.index.isin(sampled.index)]
            extra = remaining.sample(
                n=min(n_target - len(sampled), len(remaining)),
                random_state=seed,
                replace=False,
            )
            sampled = pd.concat([sampled, extra], ignore_index=True)
    else:
        sampled = corpus_manifest.sample(n=n_target, random_state=seed, replace=False)

    sampled = sampled.copy()
    sampled["_sample_seed"] = seed

    # Write output
    save_path = Path(output_path) if output_path else Path("validation-sample.csv")
    save_path.parent.mkdir(parents=True, exist_ok=True)
    sampled.to_csv(save_path, index=False)

    return sampled
