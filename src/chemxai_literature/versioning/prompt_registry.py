"""Immutable registry of prompt versions for reproducible experiments.

Each PromptVersion captures the exact prompt text (or path), model, and
sampling parameters used at a given point in the study. Once frozen_at is
set the record is considered locked and must not be modified.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, field_validator


class PromptVersion(BaseModel, frozen=True):
    """Immutable descriptor for a single versioned prompt."""

    version_id: str
    """Unique identifier such as ``'v1.0'``."""

    name: str
    """Logical name for the prompt, e.g. ``'synthesis_extraction'``."""

    prompt_text: str
    """Full prompt text or a relative path to the prompt file (prefixed with
    ``'file:'``).  When a path is stored the caller resolves it via
    :meth:`PromptRegistry.resolve_text`."""

    model_id: str
    """Exact OpenAI model snapshot, e.g. ``'gpt-4o-2024-11-20'``."""

    temperature: float = 0.0
    """Sampling temperature.  Default 0.0 for deterministic output."""

    top_p: Optional[float] = None
    """Nucleus sampling probability.  ``None`` means use API default."""

    created_at: datetime
    """When this version was first registered."""

    frozen_at: Optional[datetime] = None
    """When this version was frozen for the study.  ``None`` means still mutable."""

    @field_validator("temperature")
    @classmethod
    def _temperature_range(cls, v: float) -> float:
        if not 0.0 <= v <= 2.0:
            raise ValueError(f"temperature must be in [0.0, 2.0], got {v}")
        return v

    @field_validator("top_p")
    @classmethod
    def _top_p_range(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and not 0.0 < v <= 1.0:
            raise ValueError(f"top_p must be in (0.0, 1.0], got {v}")
        return v

    @property
    def is_frozen(self) -> bool:
        """Return True when the version has been locked for publication."""
        return self.frozen_at is not None


class PromptRegistry:
    """Load and query :class:`PromptVersion` records from a JSON file.

    The registry file is a JSON array of serialised :class:`PromptVersion`
    objects.  The registry is read-only after construction; call
    :meth:`save` only to persist a freshly built registry.

    Example registry file::

        [
          {
            "version_id": "v1.0",
            "name": "synthesis_extraction",
            "prompt_text": "file:prompts/v1/extract_synthesis.md",
            "model_id": "gpt-4o-2024-11-20",
            "temperature": 0.0,
            "created_at": "2024-11-20T00:00:00",
            "frozen_at": "2024-12-01T00:00:00"
          }
        ]
    """

    def __init__(self, registry_path: Path) -> None:
        self._path = registry_path
        self._versions: dict[str, PromptVersion] = {}
        if registry_path.exists():
            self._load()

    # ------------------------------------------------------------------
    # Loading / saving
    # ------------------------------------------------------------------

    def _load(self) -> None:
        raw: list[dict] = json.loads(self._path.read_text(encoding="utf-8"))
        for record in raw:
            pv = PromptVersion(**record)
            self._versions[pv.version_id] = pv

    def save(self) -> None:
        """Persist all registered versions to :attr:`_path`."""
        records = [v.model_dump(mode="json") for v in self._versions.values()]
        self._path.write_text(json.dumps(records, indent=2, default=str), encoding="utf-8")

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    def get(self, version_id: str) -> PromptVersion:
        """Return the version matching *version_id*.

        Raises :exc:`KeyError` when the id is not found.
        """
        try:
            return self._versions[version_id]
        except KeyError as exc:
            raise KeyError(f"Unknown prompt version: {version_id!r}") from exc

    def get_by_name(self, name: str) -> list[PromptVersion]:
        """Return all versions whose :attr:`~PromptVersion.name` matches *name*."""
        return [v for v in self._versions.values() if v.name == name]

    def latest(self, name: str) -> PromptVersion:
        """Return the most recently *created* version for *name*.

        Raises :exc:`KeyError` when no version with that name exists.
        """
        candidates = self.get_by_name(name)
        if not candidates:
            raise KeyError(f"No prompt version registered for name: {name!r}")
        return max(candidates, key=lambda v: v.created_at)

    def all_versions(self) -> list[PromptVersion]:
        """Return all registered versions sorted by creation date."""
        return sorted(self._versions.values(), key=lambda v: v.created_at)

    # ------------------------------------------------------------------
    # Mutation (registration only — versions are themselves immutable)
    # ------------------------------------------------------------------

    def register(self, version: PromptVersion) -> None:
        """Add *version* to the registry.

        Raises :exc:`ValueError` when *version_id* already exists.
        """
        if version.version_id in self._versions:
            raise ValueError(
                f"Prompt version {version.version_id!r} already registered. "
                "Create a new version_id instead of overwriting."
            )
        self._versions[version.version_id] = version

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def resolve_text(self, version: PromptVersion, root: Path | None = None) -> str:
        """Return the prompt text for *version*.

        If :attr:`~PromptVersion.prompt_text` starts with ``'file:'`` the
        remainder is treated as a path relative to *root* (defaults to the
        registry file's parent directory).
        """
        if version.prompt_text.startswith("file:"):
            rel = version.prompt_text[5:]
            base = root or self._path.parent
            return (base / rel).read_text(encoding="utf-8")
        return version.prompt_text

    def __len__(self) -> int:
        return len(self._versions)

    def __repr__(self) -> str:
        return f"PromptRegistry(path={self._path!r}, versions={len(self)})"
