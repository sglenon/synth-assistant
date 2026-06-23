# Freeze 0 — Baseline LLM Parameters

**Status**: LOCKED  
**Frozen by**: Principal Investigator  
**Frozen date**: *(fill in before Phase 1 begins)*  
**Document version**: 1.0

---

## Purpose

This document records the exact LLM parameters used for all extraction runs in
the study.  The values below are immutable once the Freeze 0 gate is signed off.
Any deviation from these parameters requires a new freeze document and a
corresponding new version identifier in the prompt registry.

---

## Baseline Model

| Parameter | Value | Notes |
|-----------|-------|-------|
| **Model ID** | `gpt-4o-2024-11-20` | Dated snapshot — not a floating alias.  Ensures identical weights across runs even after OpenAI updates the default `gpt-4o` pointer. |
| **Temperature** | `0.0` | Fully deterministic; all probability mass on the top token. |
| **Seed** | `42` | Passed as the OpenAI `seed` parameter where supported.  Provides bit-for-bit reproducibility on compatible models. |
| **top_p** | `null` (API default) | Not overridden; the API default of 1.0 is appropriate at temperature 0. |
| **max_tokens** | `4096` | Hard cap on completion length; prevents runaway outputs. |

> **Why a dated snapshot?**  Floating aliases (e.g. `gpt-4o`) are silently
> re-pointed when OpenAI releases an improved checkpoint.  A dated snapshot
> guarantees that every run — from the first pilot to the final full-corpus
> extraction — calls exactly the same model weights.

---

## Prompt Version Locked for This Study

| Prompt Name | Version ID | Registry File |
|-------------|-----------|---------------|
| `synthesis_extraction` | `v1.0` | `src/chemxai_literature/versioning/` |
| `extract_characterization` | `v1.0` | `src/chemxai_literature/versioning/` |
| `extract_rationale` | `v1.0` | `src/chemxai_literature/versioning/` |
| `summarize_paper` | `v1.0` | `src/chemxai_literature/versioning/` |
| `compare_experiment` | `v1.0` | `src/chemxai_literature/versioning/` |
| `propose_next_experiments` | `v1.0` | `src/chemxai_literature/versioning/` |

Prompt texts are stored under `prompts/v1/` and recorded in
`prompts/manifest.json`.  The versioning registry (`PromptRegistry`) in
`src/chemxai_literature/versioning/prompt_registry.py` cross-references each
prompt with the model ID and sampling parameters above.

---

## Seed Availability Note

The OpenAI `seed` parameter is a *best-effort* reproducibility aid.  The API
documentation states that identical prompts with the same seed "should" produce
the same completion, but this is not guaranteed across API updates or when the
model is updated even within the same snapshot label.  Using a dated model
snapshot (`gpt-4o-2024-11-20`) plus `seed=42` is the strongest reproducibility
guarantee currently available through the OpenAI API.

---

## Code Reference

The frozen baseline is programmatically accessible via:

```python
from chemxai_literature.versioning import get_baseline_config

cfg = get_baseline_config()
cfg.require_frozen()          # raises RuntimeError if frozen=False
kwargs = cfg.to_api_kwargs()  # dict ready for OpenAI chat-completions call
```

Source: `src/chemxai_literature/versioning/model_config.py`

---

## Acknowledgement

By signing off this document, the principal investigator confirms that the
parameters above are final and will not change during the study without a new
freeze document.

| Role | Name | Date |
|------|------|------|
| Principal Investigator | | |
| Secondary Reviewer | | |
