"""Corpus management infrastructure for chemxai_literature.

Provides utilities for building, validating, and screening paper corpora.
"""

from __future__ import annotations

from chemxai_literature.corpus.manifest import (
    PaperMetadata,
    create_corpus_manifest,
    validate_manifest,
)
from chemxai_literature.corpus.parsing import validate_parsing
from chemxai_literature.corpus.screening import ScreeningRecord, create_screening_log

__all__ = [
    "PaperMetadata",
    "create_corpus_manifest",
    "validate_manifest",
    "ScreeningRecord",
    "create_screening_log",
    "validate_parsing",
]
