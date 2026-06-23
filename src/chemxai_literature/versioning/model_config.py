"""Baseline model configuration specification for reproducible experiments.

:class:`ModelConfig` captures every sampling parameter that could affect LLM
output.  When ``frozen=True`` the record is considered locked for publication
and must not be modified.

The module also exposes :func:`get_baseline_config` which returns the single
frozen baseline used throughout this study.
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, field_validator

# ---------------------------------------------------------------------------
# Baseline constant — update *only* before the study begins (Freeze 0).
# ---------------------------------------------------------------------------

_STUDY_BASELINE_MODEL_ID = "gpt-4o-2024-11-20"
"""Exact OpenAI snapshot pinned for the study.

Using a dated snapshot (not a floating alias like ``gpt-4o``) ensures the same
weights are called for every extraction run, even after OpenAI updates the
default pointer.
"""

_STUDY_BASELINE_TEMPERATURE = 0.0
"""Deterministic temperature — all probability mass on the highest-likelihood
token.  Required for reproducible extraction results."""

_STUDY_BASELINE_SEED: Optional[int] = 42
"""OpenAI ``seed`` parameter.  When the API respects it, identical prompts
produce bit-for-bit identical completions.  ``None`` means rely on
temperature=0 alone (some model families ignore ``seed``)."""

_STUDY_BASELINE_TOP_P: Optional[float] = None
"""Nucleus sampling fraction.  ``None`` defers to the API default (1.0),
which is appropriate when ``temperature=0``."""

_STUDY_BASELINE_MAX_TOKENS: Optional[int] = 4096
"""Hard cap on completion length.  Prevents unexpectedly long outputs from
inflating costs or truncating downstream parsing."""


class ModelConfig(BaseModel, frozen=True):
    """Immutable specification of model and sampling parameters.

    All fields are validated at construction time.  Because the class is
    ``frozen=True`` in Pydantic v2, instances are hash-able and cannot be
    mutated after creation — enforcing the "lock before study" contract.
    """

    model_id: str
    """Exact model identifier, e.g. ``'gpt-4o-2024-11-20'``."""

    temperature: float = 0.0
    """Sampling temperature in ``[0.0, 2.0]``.  Use 0.0 for deterministic output."""

    seed: Optional[int] = None
    """Random seed passed to the API.  Support depends on the model family."""

    top_p: Optional[float] = None
    """Nucleus sampling probability in ``(0.0, 1.0]``.  ``None`` = API default."""

    max_tokens: Optional[int] = None
    """Maximum completion tokens.  ``None`` = API default (model max)."""

    frozen: bool = False
    """True when this configuration has been locked for the study.

    Code that submits API requests should refuse to use an unfrozen config in
    a study run — it enforces the "no accidental drift" requirement.
    """

    # ------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------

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

    @field_validator("max_tokens")
    @classmethod
    def _max_tokens_positive(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v <= 0:
            raise ValueError(f"max_tokens must be a positive integer, got {v}")
        return v

    @field_validator("seed")
    @classmethod
    def _seed_non_negative(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v < 0:
            raise ValueError(f"seed must be non-negative, got {v}")
        return v

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def require_frozen(self) -> None:
        """Raise :exc:`RuntimeError` when this config is not frozen.

        Call this at the entry-point of any study run to prevent accidental
        use of an unlocked (potentially drifting) config.
        """
        if not self.frozen:
            raise RuntimeError(
                f"ModelConfig for '{self.model_id}' is not frozen. "
                "Set frozen=True before using this config in a study run."
            )

    def to_api_kwargs(self) -> dict:
        """Return a dict suitable for passing as ``**kwargs`` to the OpenAI
        chat-completions API (omits ``None`` values and internal fields)."""
        kwargs: dict = {"model": self.model_id, "temperature": self.temperature}
        if self.seed is not None:
            kwargs["seed"] = self.seed
        if self.top_p is not None:
            kwargs["top_p"] = self.top_p
        if self.max_tokens is not None:
            kwargs["max_tokens"] = self.max_tokens
        return kwargs


# ---------------------------------------------------------------------------
# Study baseline (singleton, frozen)
# ---------------------------------------------------------------------------

_BASELINE: Optional[ModelConfig] = None


def get_baseline_config() -> ModelConfig:
    """Return the single frozen baseline :class:`ModelConfig` for this study.

    The instance is constructed once (lazy singleton) and is safe to call
    from any module without worrying about construction cost.

    The returned object is frozen (``frozen=True``) and immutable.
    """
    global _BASELINE  # noqa: PLW0603
    if _BASELINE is None:
        _BASELINE = ModelConfig(
            model_id=_STUDY_BASELINE_MODEL_ID,
            temperature=_STUDY_BASELINE_TEMPERATURE,
            seed=_STUDY_BASELINE_SEED,
            top_p=_STUDY_BASELINE_TOP_P,
            max_tokens=_STUDY_BASELINE_MAX_TOKENS,
            frozen=True,
        )
    return _BASELINE
