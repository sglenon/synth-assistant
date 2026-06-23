"""Tests for baseline model config integration with the extraction pipeline."""
from __future__ import annotations

from typing import Any

import pytest

from chemxai_literature.versioning.model_config import ModelConfig, get_baseline_config


class _RecordingChatProvider:
    """Captures the kwargs (model, temperature, seed) that would be sent to the API."""

    def __init__(self, default_return_factory) -> None:
        self._factory = default_return_factory
        self.calls: list[dict] = []

    async def extract(
        self,
        *,
        schema,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
    ) -> tuple[Any, str]:
        self.calls.append(
            {
                "schema": schema.__name__,
                "model": model,
                "system_prompt": system_prompt[:50],
            }
        )
        return self._factory(schema), '{"mocked": true}'


class TestBaselineConfigLoadAndUse:
    def test_baseline_can_be_loaded(self):
        cfg = get_baseline_config()
        assert isinstance(cfg, ModelConfig)
        assert cfg.frozen is True

    def test_baseline_require_frozen_does_not_raise(self):
        cfg = get_baseline_config()
        cfg.require_frozen()  # must not raise

    def test_baseline_api_kwargs(self):
        cfg = get_baseline_config()
        kwargs = cfg.to_api_kwargs()
        assert kwargs["model"] == "gpt-4o-2024-11-20"
        assert kwargs["temperature"] == 0.0
        assert kwargs["seed"] == 42
        assert kwargs["max_tokens"] == 4096

    def test_temperature_zero_passed_correctly(self):
        cfg = get_baseline_config()
        assert cfg.temperature == 0.0

    def test_seed_42_passed_correctly(self):
        cfg = get_baseline_config()
        assert cfg.seed == 42


class TestDeterministicMockedBehavior:
    """Verify that with a deterministic mock, same prompt → same output."""

    def test_same_prompt_same_output_with_mock(self, mock_chat_provider):
        """Mock always returns the same pre-built object for the same schema type.

        This mirrors what seed=42 + temperature=0.0 aims for in real runs.
        """
        from chemxai_literature.schemas.synthesis import SynthesisExtractionBatch

        import asyncio

        async def run_twice():
            result1, _ = await mock_chat_provider.extract(
                schema=SynthesisExtractionBatch,
                system_prompt="Extract synthesis conditions.",
                user_prompt="Paper text here.",
            )
            result2, _ = await mock_chat_provider.extract(
                schema=SynthesisExtractionBatch,
                system_prompt="Extract synthesis conditions.",
                user_prompt="Paper text here.",
            )
            return result1, result2

        r1, r2 = asyncio.get_event_loop().run_until_complete(run_twice())
        # Both should be the same pre-registered mock object
        assert r1 is r2 or r1.model_dump() == r2.model_dump()

    def test_mock_provider_records_model_parameter(self, mock_chat_provider):
        """Baseline model id should flow through to the LLM call argument."""
        from chemxai_literature.schemas.synthesis import SynthesisExtractionBatch

        import asyncio

        baseline = get_baseline_config()

        async def run():
            return await mock_chat_provider.extract(
                schema=SynthesisExtractionBatch,
                system_prompt="Extract.",
                user_prompt="Text.",
                model=baseline.model_id,
            )

        asyncio.get_event_loop().run_until_complete(run())
        last_call = mock_chat_provider.calls[-1]
        assert last_call["model"] == "gpt-4o-2024-11-20"

    def test_unfrozen_config_raises_on_require_frozen(self):
        cfg = ModelConfig(
            model_id="gpt-4o-2024-11-20",
            temperature=0.0,
            seed=42,
            frozen=False,
        )
        with pytest.raises(RuntimeError, match="not frozen"):
            cfg.require_frozen()
