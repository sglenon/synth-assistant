"""Tests for versioning.PromptRegistry and versioning.ModelConfig."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from chemxai_literature.versioning.model_config import ModelConfig, get_baseline_config
from chemxai_literature.versioning.prompt_registry import PromptRegistry, PromptVersion


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_NOW = datetime(2024, 11, 20, 0, 0, 0, tzinfo=timezone.utc)
_FROZEN_AT = datetime(2024, 12, 1, 0, 0, 0, tzinfo=timezone.utc)


def _make_version(
    version_id: str = "v1.0",
    name: str = "synthesis_extraction",
    frozen: bool = False,
) -> PromptVersion:
    return PromptVersion(
        version_id=version_id,
        name=name,
        prompt_text="Extract synthesis conditions from the paper.",
        model_id="gpt-4o-2024-11-20",
        temperature=0.0,
        created_at=_NOW,
        frozen_at=_FROZEN_AT if frozen else None,
    )


# ---------------------------------------------------------------------------
# PromptVersion
# ---------------------------------------------------------------------------


class TestPromptVersion:
    def test_is_frozen_false_when_no_frozen_at(self):
        pv = _make_version(frozen=False)
        assert pv.is_frozen is False

    def test_is_frozen_true_when_frozen_at_set(self):
        pv = _make_version(frozen=True)
        assert pv.is_frozen is True

    def test_temperature_valid_range(self):
        pv = _make_version()
        assert pv.temperature == 0.0

    def test_temperature_out_of_range_raises(self):
        with pytest.raises(ValidationError):
            PromptVersion(
                version_id="v1",
                name="x",
                prompt_text="p",
                model_id="gpt-4o",
                temperature=2.5,
                created_at=_NOW,
            )

    def test_top_p_out_of_range_raises(self):
        with pytest.raises(ValidationError):
            PromptVersion(
                version_id="v1",
                name="x",
                prompt_text="p",
                model_id="gpt-4o",
                top_p=1.1,
                created_at=_NOW,
            )

    def test_immutable_after_construction(self):
        pv = _make_version(frozen=True)
        with pytest.raises(Exception):
            pv.temperature = 1.0  # type: ignore[misc]

    def test_json_round_trip(self):
        pv = _make_version(frozen=True)
        data = pv.model_dump(mode="json")
        restored = PromptVersion(**data)
        assert restored.version_id == pv.version_id
        assert restored.is_frozen is True
        assert restored.temperature == pv.temperature


# ---------------------------------------------------------------------------
# PromptRegistry
# ---------------------------------------------------------------------------


class TestPromptRegistry:
    def _registry_with_versions(
        self, tmp_path: Path, versions: list[PromptVersion]
    ) -> PromptRegistry:
        registry_path = tmp_path / "prompt_registry.json"
        records = [v.model_dump(mode="json") for v in versions]
        registry_path.write_text(json.dumps(records, default=str), encoding="utf-8")
        return PromptRegistry(registry_path)

    def test_register_and_get(self, tmp_path: Path):
        registry_path = tmp_path / "empty_registry.json"
        registry_path.write_text("[]", encoding="utf-8")
        registry = PromptRegistry(registry_path)
        pv = _make_version("v1.0")
        registry.register(pv)
        assert registry.get("v1.0") == pv

    def test_register_duplicate_raises(self, tmp_path: Path):
        registry_path = tmp_path / "registry.json"
        registry_path.write_text("[]", encoding="utf-8")
        registry = PromptRegistry(registry_path)
        pv = _make_version("v1.0")
        registry.register(pv)
        with pytest.raises(ValueError, match="already registered"):
            registry.register(pv)

    def test_get_unknown_raises_key_error(self, tmp_path: Path):
        registry_path = tmp_path / "registry.json"
        registry_path.write_text("[]", encoding="utf-8")
        registry = PromptRegistry(registry_path)
        with pytest.raises(KeyError, match="Unknown prompt version"):
            registry.get("nonexistent")

    def test_latest_returns_most_recent(self, tmp_path: Path):
        v1 = PromptVersion(
            version_id="v1.0",
            name="extract",
            prompt_text="v1",
            model_id="gpt-4o",
            created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        )
        v2 = PromptVersion(
            version_id="v2.0",
            name="extract",
            prompt_text="v2",
            model_id="gpt-4o",
            created_at=datetime(2024, 6, 1, tzinfo=timezone.utc),
        )
        registry = self._registry_with_versions(tmp_path, [v1, v2])
        assert registry.latest("extract").version_id == "v2.0"

    def test_latest_unknown_name_raises(self, tmp_path: Path):
        registry_path = tmp_path / "registry.json"
        registry_path.write_text("[]", encoding="utf-8")
        registry = PromptRegistry(registry_path)
        with pytest.raises(KeyError, match="No prompt version registered"):
            registry.latest("missing_name")

    def test_len(self, tmp_path: Path):
        v1 = _make_version("v1.0")
        v2 = _make_version("v2.0")
        registry = self._registry_with_versions(tmp_path, [v1, v2])
        assert len(registry) == 2

    def test_all_versions_sorted_by_date(self, tmp_path: Path):
        v1 = PromptVersion(
            version_id="v1.0",
            name="extract",
            prompt_text="v1",
            model_id="gpt-4o",
            created_at=datetime(2024, 3, 1, tzinfo=timezone.utc),
        )
        v2 = PromptVersion(
            version_id="v2.0",
            name="extract",
            prompt_text="v2",
            model_id="gpt-4o",
            created_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        )
        registry = self._registry_with_versions(tmp_path, [v1, v2])
        ordered = registry.all_versions()
        assert ordered[0].version_id == "v2.0"
        assert ordered[1].version_id == "v1.0"

    def test_resolve_inline_text(self, tmp_path: Path):
        pv = PromptVersion(
            version_id="v1.0",
            name="extract",
            prompt_text="Hello, world.",
            model_id="gpt-4o",
            created_at=_NOW,
        )
        registry = self._registry_with_versions(tmp_path, [pv])
        assert registry.resolve_text(pv) == "Hello, world."

    def test_resolve_file_text(self, tmp_path: Path):
        prompt_file = tmp_path / "my_prompt.txt"
        prompt_file.write_text("File-based prompt.", encoding="utf-8")
        pv = PromptVersion(
            version_id="v1.0",
            name="extract",
            prompt_text="file:my_prompt.txt",
            model_id="gpt-4o",
            created_at=_NOW,
        )
        registry = self._registry_with_versions(tmp_path, [pv])
        assert registry.resolve_text(pv, root=tmp_path) == "File-based prompt."

    def test_save_and_reload(self, tmp_path: Path):
        registry_path = tmp_path / "registry.json"
        registry_path.write_text("[]", encoding="utf-8")
        registry = PromptRegistry(registry_path)
        pv = _make_version("v1.0", frozen=True)
        registry.register(pv)
        registry.save()

        reloaded = PromptRegistry(registry_path)
        assert len(reloaded) == 1
        assert reloaded.get("v1.0").is_frozen is True

    def test_nonexistent_registry_starts_empty(self, tmp_path: Path):
        registry_path = tmp_path / "does_not_exist.json"
        registry = PromptRegistry(registry_path)
        assert len(registry) == 0


# ---------------------------------------------------------------------------
# ModelConfig
# ---------------------------------------------------------------------------


class TestModelConfig:
    def test_valid_baseline_config(self):
        cfg = ModelConfig(
            model_id="gpt-4o-2024-11-20",
            temperature=0.0,
            seed=42,
            max_tokens=4096,
            frozen=True,
        )
        assert cfg.frozen is True
        assert cfg.temperature == 0.0
        assert cfg.seed == 42

    def test_require_frozen_passes_when_frozen(self):
        cfg = ModelConfig(model_id="gpt-4o", frozen=True)
        cfg.require_frozen()  # must not raise

    def test_require_frozen_raises_when_not_frozen(self):
        cfg = ModelConfig(model_id="gpt-4o", frozen=False)
        with pytest.raises(RuntimeError, match="not frozen"):
            cfg.require_frozen()

    def test_temperature_out_of_range(self):
        with pytest.raises(ValidationError):
            ModelConfig(model_id="gpt-4o", temperature=-0.1)
        with pytest.raises(ValidationError):
            ModelConfig(model_id="gpt-4o", temperature=2.1)

    def test_top_p_out_of_range(self):
        with pytest.raises(ValidationError):
            ModelConfig(model_id="gpt-4o", top_p=0.0)
        with pytest.raises(ValidationError):
            ModelConfig(model_id="gpt-4o", top_p=1.1)

    def test_seed_negative_raises(self):
        with pytest.raises(ValidationError):
            ModelConfig(model_id="gpt-4o", seed=-1)

    def test_max_tokens_zero_raises(self):
        with pytest.raises(ValidationError):
            ModelConfig(model_id="gpt-4o", max_tokens=0)

    def test_immutable_after_construction(self):
        cfg = ModelConfig(model_id="gpt-4o", frozen=True)
        with pytest.raises(Exception):
            cfg.temperature = 1.0  # type: ignore[misc]

    def test_to_api_kwargs_includes_seed(self):
        cfg = ModelConfig(
            model_id="gpt-4o-2024-11-20",
            temperature=0.0,
            seed=42,
            max_tokens=4096,
            frozen=True,
        )
        kwargs = cfg.to_api_kwargs()
        assert kwargs["model"] == "gpt-4o-2024-11-20"
        assert kwargs["temperature"] == 0.0
        assert kwargs["seed"] == 42
        assert kwargs["max_tokens"] == 4096

    def test_to_api_kwargs_omits_none_fields(self):
        cfg = ModelConfig(model_id="gpt-4o", temperature=0.0)
        kwargs = cfg.to_api_kwargs()
        assert "seed" not in kwargs
        assert "top_p" not in kwargs
        assert "max_tokens" not in kwargs

    def test_json_round_trip(self):
        cfg = ModelConfig(
            model_id="gpt-4o-2024-11-20",
            temperature=0.0,
            seed=42,
            frozen=True,
        )
        raw = cfg.model_dump_json()
        restored = ModelConfig.model_validate_json(raw)
        assert restored == cfg


# ---------------------------------------------------------------------------
# get_baseline_config
# ---------------------------------------------------------------------------


class TestGetBaselineConfig:
    def test_returns_frozen_config(self):
        cfg = get_baseline_config()
        assert cfg.frozen is True

    def test_baseline_parameters(self):
        cfg = get_baseline_config()
        assert cfg.model_id == "gpt-4o-2024-11-20"
        assert cfg.temperature == 0.0
        assert cfg.seed == 42
        assert cfg.max_tokens == 4096

    def test_singleton_identity(self):
        cfg1 = get_baseline_config()
        cfg2 = get_baseline_config()
        assert cfg1 is cfg2

    def test_baseline_immutable(self):
        cfg = get_baseline_config()
        with pytest.raises(Exception):
            cfg.temperature = 1.0  # type: ignore[misc]
