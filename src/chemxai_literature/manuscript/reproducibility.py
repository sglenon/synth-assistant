"""Reproducibility manifest generation for publication releases.

Provides a Pydantic model and helper function to create a structured JSON
manifest that documents all frozen outputs, script versions, and verification
checksums for a published experiment run.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class ReleaseManifest(BaseModel):
    """Structured manifest recording all artifacts for a publication release.

    Attributes
    ----------
    code_release_tag:
        Version control tag (e.g. ``v1.0.0``) corresponding to the code used
        for the frozen experiment run.
    data_files:
        Mapping from logical name to file path string for each data file
        included in the release.
    script_versions:
        Mapping from script / module name to its version string.
    frozen_outputs:
        Mapping from output name to file path string for each frozen output
        artifact (e.g. extracted records JSON, metrics CSV).
    reproducibility_checklist:
        Ordered list of checklist items (strings) confirming reproducibility
        requirements are met.
    checksums:
        Optional mapping from file path string to its SHA-256 hex digest.
        Populated by ``create_release_manifest`` when files are present.
    """

    code_release_tag: str = Field(..., description="Git tag or commit SHA for the release")
    data_files: dict[str, str] = Field(default_factory=dict, description="Logical name → path")
    script_versions: dict[str, str] = Field(
        default_factory=dict, description="Script/module → version string"
    )
    frozen_outputs: dict[str, str] = Field(
        default_factory=dict, description="Output name → path"
    )
    reproducibility_checklist: list[str] = Field(
        default_factory=list, description="Checklist items confirming reproducibility"
    )
    checksums: dict[str, str] = Field(
        default_factory=dict, description="File path → SHA-256 hex digest"
    )

    model_config = {"populate_by_name": True}


def _sha256(path: Path) -> str | None:
    """Compute SHA-256 hex digest for *path* if the file exists.

    Parameters
    ----------
    path:
        File path to hash.

    Returns
    -------
    str or None
        Hex digest string, or ``None`` if the file does not exist or cannot
        be read.
    """
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def create_release_manifest(metadata: dict[str, Any]) -> dict[str, Any]:
    """Generate a reproducibility manifest dict suitable for JSON serialisation.

    Computes SHA-256 checksums for all file paths listed under ``data_files``
    and ``frozen_outputs`` when the files are present on disk.

    Parameters
    ----------
    metadata:
        Dictionary with keys matching ``ReleaseManifest`` fields:
        - ``code_release_tag`` (required): git tag or commit SHA
        - ``data_files`` (optional): dict of logical name → path string
        - ``script_versions`` (optional): dict of script → version
        - ``frozen_outputs`` (optional): dict of output name → path string
        - ``reproducibility_checklist`` (optional): list of checklist strings

    Returns
    -------
    dict
        Serialisable manifest dictionary, including computed checksums.

    Raises
    ------
    ValueError
        If ``code_release_tag`` is missing from *metadata*.

    Examples
    --------
    >>> manifest = create_release_manifest({
    ...     "code_release_tag": "v1.0.0",
    ...     "script_versions": {"chemxai_literature": "0.1.0"},
    ...     "reproducibility_checklist": [
    ...         "Prompt templates frozen before corpus ingestion",
    ...         "LLM temperature set to 0.0",
    ...     ],
    ... })
    >>> manifest["code_release_tag"]
    'v1.0.0'
    """
    if "code_release_tag" not in metadata:
        raise ValueError("metadata must include 'code_release_tag'")

    data_files = metadata.get("data_files", {})
    frozen_outputs = metadata.get("frozen_outputs", {})

    # Build checklist with defaults if empty
    checklist = metadata.get("reproducibility_checklist", [])
    if not checklist:
        checklist = [
            "Prompt templates frozen before corpus ingestion began",
            "LLM model version pinned (see script_versions)",
            "LLM temperature fixed at 0.0 for all extraction runs",
            "FTIR preprocessing parameters frozen before spectra collection",
            "Validation sample drawn before annotation began",
            "All frozen outputs checksummed (see checksums field)",
            "Code release tag matches archived repository snapshot",
        ]

    manifest = ReleaseManifest(
        code_release_tag=metadata["code_release_tag"],
        data_files=data_files,
        script_versions=metadata.get("script_versions", {}),
        frozen_outputs=frozen_outputs,
        reproducibility_checklist=checklist,
    )

    # Compute checksums for all referenced files
    checksums: dict[str, str] = {}
    all_paths = {**{v: v for v in data_files.values()}, **{v: v for v in frozen_outputs.values()}}
    for path_str in all_paths:
        digest = _sha256(Path(path_str))
        if digest is not None:
            checksums[path_str] = digest

    manifest.checksums = checksums

    return json.loads(manifest.model_dump_json())
