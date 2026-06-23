"""Manuscript generation infrastructure for chemxai-literature.

Provides functions and classes to generate publication-ready manuscript
sections, figures, tables, and reproducibility manifests from frozen
experimental data.
"""

from __future__ import annotations

from chemxai_literature.manuscript.generation import (
    generate_abstract,
    generate_discussion,
    generate_methods,
    generate_results,
)
from chemxai_literature.manuscript.orchestrator import ManuscriptGenerator
from chemxai_literature.manuscript.reproducibility import (
    ReleaseManifest,
    create_release_manifest,
)

__all__ = [
    "generate_abstract",
    "generate_discussion",
    "generate_methods",
    "generate_results",
    "ManuscriptGenerator",
    "ReleaseManifest",
    "create_release_manifest",
]
