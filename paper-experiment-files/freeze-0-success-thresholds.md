# Freeze 0: Success Thresholds and Primary Endpoints

**Status**: LOCKED — do not alter after Phase 1 begins  
**Date frozen**: 2026-06-24  
**Frozen by**: [Principal Investigator — sign before Phase 1 start]  
**Document version**: v1.0

---

## Purpose

This document defines numeric success criteria for the SynthAssist validation study. All thresholds are stated before any data collection begins. This ordering is mandatory: pre-registering thresholds prevents post-hoc bar adjustment and allows the manuscript to make credible claims about system performance.

If any threshold is not met, the manuscript must describe the shortfall plainly (see Section 7).

---

## 1. Hallucination Rate

| Parameter | Value |
|---|---|
| Threshold | **< 15%** of populated factual fields |
| Direction | Lower is better; must be strictly below 15% |

**Formula**:

```
Hallucination rate = unsupported populated fields / all populated fields
```

**Counts as hallucinated**: a field that does not appear in the source paper; is inferred without being labelled as inference; contradicts the source; is taken from another compound or a cited paper rather than the current experiment; invents a quantity, unit, catalyst, condition, or rationale; or cites evidence that does not support the field.

**Rationale**: A hallucination rate at or above 15% would undermine the core claim that SynthAssist provides evidence-grounded extractions. Below 15% is a pragmatic threshold for a first-generation LLM-based system: tight enough to demonstrate reliability, loose enough to remain achievable given known LLM tendencies to interpolate across sources.

---

## 2. Exact Field Accuracy — Critical Fields

| Parameter | Value |
|---|---|
| Threshold | **> 60%** exact match across critical fields |
| Scope | Reagents, quantities, solvent, temperature, time |
| Direction | Higher is better; must exceed 60% |

**Formula**:

```
Exact field accuracy = exactly correct fields / total evaluated fields
```

**Critical fields** (evaluated separately in the per-field breakdown):
- Starting materials / reagents
- Quantities (mass, volume, molar amounts)
- Solvent
- Temperature
- Reaction time

**Rationale**: These five field types are the operationally essential parameters a chemist needs to reproduce a synthesis. A 60% exact-match floor ensures the system is materially useful for procedure reconstruction. Partial matches may be reported alongside exact accuracy but do not satisfy this threshold.

---

## 3. Evidence-Support Rate

| Parameter | Value |
|---|---|
| Threshold | **> 70%** of populated factual fields have a valid supporting quotation |
| Direction | Higher is better; must exceed 70% |

**Formula**:

```
Evidence-support rate = fields with valid supporting evidence / populated factual fields
```

**Valid supporting evidence**: a direct quotation from the source paper (or a precise page/section reference) that unambiguously supports the extracted field value. A quotation that only loosely relates to the field does not count.

**Rationale**: SynthAssist's distinguishing design feature is evidence grounding — attaching source quotations to each extracted field. The 70% threshold confirms that this feature is actually functioning across most populated fields. Falling below 70% would indicate the evidence mechanism is too often bypassed or fabricated.

---

## 4. FTIR Cosine Similarity

| Parameter | Value |
|---|---|
| Threshold | **≥ 0.90** cosine similarity for at least one literature-derived condition |
| Comparator | Confirmed pure-crystal reference spectrum |
| Scope | At least one of the selected laboratory procedures must meet this threshold |
| Direction | Higher is better; at least one condition must reach 0.90 |

**Metric definition**:

```
Whole-spectrum cosine similarity between each powder's FTIR spectrum and the
confirmed pure-crystal reference, computed after standardized preprocessing
(baseline correction, normalization).
```

**Preprocessing must be defined and frozen before FTIR comparison runs** (see Freeze 5 in the plan).

**Rationale**: A cosine similarity of 0.90 corresponds to high spectroscopic similarity between the powder product and the reference compound. It is a pragmatic, non-trivial bar: below 0.90 indicates meaningful spectral divergence that warrants caution about chemical similarity. The threshold applies to at least one condition (not all) because the study tests whether SynthAssist can identify workable literature conditions, not whether every extracted condition succeeds in the laboratory.

**Important limitation**: FTIR similarity alone does not prove identical crystalline phase or compound identity. The manuscript claim is limited to chemical or spectroscopic similarity to the reference compound.

---

## 5. Inter-Rater Agreement (Cohen's Kappa)

| Parameter | Value |
|---|---|
| Threshold | **> 0.60** (substantial agreement) |
| Measure | Cohen's kappa on pre-adjudication labels |
| Coverage | At least 25–50% of audited subset reviewed independently |
| Direction | Higher is better; must exceed 0.60 |

**Computation rules**:
- Kappa is computed on **pre-adjudication labels** — the labels each reviewer assigned independently before any discussion.
- Pre-adjudication labels must be preserved in a separate file and never overwritten.
- Adjudication notes and resolved labels belong in a distinct column in the annotation spreadsheet.
- Fewer than approximately 12–15 papers reviewed independently makes kappa unstable; use the higher coverage end when the audited subset is fewer than 20 papers.

**Rationale**: A kappa above 0.60 (Landis and Koch: "substantial agreement") indicates that the annotation task is well-defined and reproducible across reviewers. Below 0.60 signals that the field-level definitions or rubric are ambiguous, which would compromise the validity of the accuracy and hallucination metrics.

---

## 6. Baseline Parameter Lock

The following parameters must be recorded and frozen before any evaluation run. They must not change between the baseline run and the SynthAssist evaluation run; any such change confounds the architecture comparison.

### Parameters to lock

| Parameter | Description | Where recorded |
|---|---|---|
| Model ID and version | Exact model identifier, e.g. `gpt-4o-2024-11-20` | `freeze-0-success-thresholds.md` (this file) and `prompts/version-registry.json` |
| Temperature | Sampling temperature, e.g. `temperature=0` | Same |
| Top-p / other sampling params | All non-default sampling parameters | Same |
| Random seed | Seed value if the API supports it; `null` if not supported (document explicitly) | Same |
| Prompt version | Version tag for every system-prompt and user-prompt template used | `prompts/version-registry.json` |

### Placeholder — fill in before Phase 1 begins

```
Baseline model ID:      ___________________________
Temperature:            ___________________________
Top-p:                  ___________________________
Seed:                   ___________________________  (or: not supported by API)
System-prompt version:  ___________________________
User-prompt version:    ___________________________
Registry file path:     prompts/version-registry.json
Locked by:              ___________________________
Lock date:              ___________________________
```

**Prompt version format**: use `<component>-v<MAJOR>.<MINOR>` (e.g., `extraction-system-v1.0`, `evidence-check-v1.0`). Increment MINOR for backward-compatible wording changes; increment MAJOR for structural or behavioral changes.

**Rationale**: Without an exact model ID, temperature, seed, and prompt snapshot, the comparison between baseline and SynthAssist is not reproducible. Any undocumented parameter change — including a model version update by the API provider — becomes a confound.

---

## 7. Decision Record: Threshold Shortfall Policy

> **If any result falls below the thresholds defined in Sections 1–5, the manuscript must describe this plainly and explain the shortfall, rather than quietly raising the bar or omitting the comparison.**

Specific obligations:

- Report the actual measured value alongside the pre-registered threshold in every relevant table and figure.
- Include a named subsection in the limitations section of the manuscript addressing each unmet threshold.
- Do not retroactively adjust a threshold after data collection has begun. If a threshold must be reconsidered, document the reason and the date in a separate amendment file (`freeze-0-amendment-<date>.md`), require principal investigator sign-off, and note the amendment in the manuscript methods section.
- Partial success is a valid and publishable result. A system that meets some thresholds but not others still contributes to the literature if the shortfall is explained honestly.

---

## 8. Acknowledgement

Before Phase 1 begins, all team members must acknowledge these thresholds:

| Name | Role | Signature / date |
|---|---|---|
| | Principal Investigator | |
| | Co-investigator / Annotator | |
| | Co-investigator / Annotator | |

---

## References

- Plan Overview Section 19 (Freeze 0, data freeze points): `/home/larslenon/projects/synth-assistant/paper-experiment-files/0-PLAN-OVERVIEW.md`
- Plan Overview Section 20 (Statistical and analytical plan): same file
- Implementation Plan Phase 0: `/home/larslenon/projects/synth-assistant/paper-experiment-files/1-IMPLEMENTATION-PLAN.md`
