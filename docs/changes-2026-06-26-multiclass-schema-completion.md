# Changes — 2026-06-26

## Multiclass Schema Completion

### Decisions

- `SynthesisBase.output_type` is now canonically `synthesis`.
- The schema still accepts legacy `synthesis_parameters` on input and normalizes it to `synthesis`.
- Sensing and binding-result fields belong to rationale, not synthesis.
- Backward-compatible exports keep the existing sensing columns, but they are now populated from `CompoundRecord.rationale` explicitly instead of being stored on synthesis records.
- `build_synthesis_record()` remains tolerant of incomplete LLM output by returning `SynthesisBase` when `reaction_class` is missing, while returning typed variants for recognized classes.

### Code Changes

- Moved `metal_screening`, `binding_site_rationale`, and `colorimetric_response` from [synthesis.py](/Users/Lars/Desktop/repos/synth-assistant/src/chemxai_literature/schemas/synthesis.py) to [rationale.py](/Users/Lars/Desktop/repos/synth-assistant/src/chemxai_literature/schemas/rationale.py).
- Updated [database.py](/Users/Lars/Desktop/repos/synth-assistant/src/chemxai_literature/database.py) so SQLite sensing columns are sourced from rationale records while multiclass synthesis columns still come from synthesis blocks.
- Updated [run_exporter.py](/Users/Lars/Desktop/repos/synth-assistant/src/chemxai_literature/exporters/run_exporter.py) so combined CSV exports preserve legacy sensing fields via explicit rationale mapping.
- Updated [audit_export.py](/Users/Lars/Desktop/repos/synth-assistant/src/chemxai_literature/annotation/audit_export.py) to avoid assuming rationale-owned fields live on synthesis records.
- Updated [extract_synthesis.md](/Users/Lars/Desktop/repos/synth-assistant/prompts/v1/extract_synthesis.md) and [extract_rationale.md](/Users/Lars/Desktop/repos/synth-assistant/prompts/v1/extract_rationale.md) to reflect the new field ownership.
- Updated fixture and regression tests to assert the canonical output type and to use real synthesis-owned list fields for mutable-default checks.

### Verification Notes

- In this environment, `uv run pytest ...` fails because `pytest` is not installed as a standalone console script.
- Verification should use `uv run python -m pytest ...`.
- I did not attempt the provider schema-size validation or live structured-output call from Phase 7 because this turn was scoped to implementing the local schema, persistence, export, and test alignment work.
