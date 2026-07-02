# Multiclass Schema Completion Plan

Goal: finish the multiclass synthesis schema cleanly, remove legacy synthesis-only assumptions, and verify the pipeline still works from extraction through database/export.

## Phase 0: Baseline Check

1. Confirm current branch and worktree state:

   ```bash
   git status --short
   ```

2. Use the project test runner rather than bare `pytest` if `pytest` is not on `PATH`.

   ```bash
   uv run pytest tests/test_schema_validation.py tests/test_schemas.py tests/test_database.py tests/test_e2e_extraction.py -q
   ```

3. Record actual failures before editing. The existing handoff doc is partly stale, so treat the test run as the source of truth.

## Phase 1: Decide the Canonical Output Type

Current state: `SynthesisBase.output_type` still normalizes to `"synthesis_parameters"`, while some handoff notes describe `"synthesis"` as the new value.

Recommended decision: make `"synthesis"` canonical internally, while accepting old `"synthesis_parameters"` during validation for backward compatibility.

Work:

1. Update `src/chemxai_literature/schemas/synthesis.py` so `SynthesisBase.output_type` defaults to `"synthesis"`.
2. Change the validator to normalize `"synthesis_parameters"` to `"synthesis"`.
3. Update fixtures and tests that assert `"synthesis_parameters"`.
4. Check exporters and downstream consumers that use the old string.

Likely files:

- `src/chemxai_literature/schemas/synthesis.py`
- `tests/test_schema_validation.py`
- `tests/test_e2e_extraction.py`
- `tests/fixtures/e2e-output-sample.json`

## Phase 2: Re-home Sensing Fields

Current issue: `metal_screening`, `binding_site_rationale`, and `colorimetric_response` still live on `SynthesisBase`, even though they are rationale/sensing fields.

Recommended target: keep synthesis focused on preparation conditions and move sensing/rationale fields to `RationaleOutput`.

Work:

1. Add explicit fields to `src/chemxai_literature/schemas/rationale.py` if needed:

   ```python
   metal_screening: list[str] = Field(default_factory=list)
   binding_site_rationale: str | None = None
   colorimetric_response: str | None = None
   ```

2. Remove those fields from `SynthesisBase`.
3. Update synthesis extraction prompt instructions so they do not ask for sensing fields.
4. Update rationale extraction prompt instructions so those fields are extracted there.
5. Update tests that mutate `metal_screening` on synthesis to use a real synthesis list field such as `starting_materials` or `source_pages`.

Likely files:

- `src/chemxai_literature/schemas/synthesis.py`
- `src/chemxai_literature/schemas/rationale.py`
- `prompts/v1/extract_synthesis.md`
- `prompts/v1/extract_rationale.md`
- `tests/test_schema_validation.py`
- `tests/test_schemas.py`

## Phase 3: Database Contract Cleanup

Current state: database migration logic exists for new multiclass columns, but sensing fields are still written from synthesis.

Work:

1. Update `src/chemxai_literature/database.py` so sensing columns are populated from `compound.rationale`, not `compound.synthesis`.
2. Preserve existing database column names if they are already part of the stable SQLite schema:

   - `metal_tested_json`
   - `binding_site_rationale`
   - `colorimetric_response`

3. Keep multiclass synthesis columns sourced from synthesis:

   - `reaction_class`
   - `metal_salt`
   - `metal_ion`
   - `inorganic_method`
   - `calcination_temperature`

4. Add or update database tests for:

   - existing DB migration adds missing multiclass columns
   - metal complex writes `reaction_class`, `metal_salt`, and `metal_ion`
   - inorganic synthesis writes `inorganic_method` and `calcination_temperature`
   - rationale/sensing fields are written from rationale, not synthesis

Likely files:

- `src/chemxai_literature/database.py`
- `tests/test_database.py`
- `tests/conftest.py`

## Phase 4: Export and Annotation Alignment

Current issue: exporters and audit tools still reference sensing fields as synthesis fields.

Work:

1. Update `src/chemxai_literature/exporters/run_exporter.py` to source sensing/rationale fields from rationale records.
2. Update `src/chemxai_literature/annotation/audit_export.py` if it assumes those fields belong to synthesis.
3. Decide whether exported synthesis JSON/CSV should include rationale-derived sensing fields for backward compatibility.
4. If backward-compatible export fields are kept, make the mapping explicit in exporter code rather than putting the fields back on synthesis.

Likely files:

- `src/chemxai_literature/exporters/run_exporter.py`
- `src/chemxai_literature/annotation/audit_export.py`

## Phase 5: Typed Union Validation

Current issue: the typed union exists, but `build_synthesis_record()` returns `base` for missing or unknown `reaction_class`, despite the declared return type being `SynthesisRecord`.

Work:

1. Decide whether `reaction_class` should be required for all extracted synthesis records.
2. Recommended: keep `reaction_class | None` on the wire schema for LLM tolerance, but make `build_synthesis_record()` return `SynthesisRecord | SynthesisBase`.
3. Add tests for:

   - organic class builds `OrganicSynthesis`
   - metal complex class builds `MetalComplexSynthesis`
   - inorganic class builds `InorganicSynthesis`
   - missing `reaction_class` returns base or raises, depending on the chosen behavior
   - mismatched class/block combinations are handled intentionally

Likely files:

- `src/chemxai_literature/schemas/synthesis.py`
- `tests/test_schema_validation.py`

## Phase 6: Prompt and Context Review

Work:

1. Check that `prompts/v1/extract_synthesis.md` clearly says:

   - choose one `reaction_class`
   - fill only the matching class block
   - leave other class blocks null
   - do not place metal binding or sensing results in synthesis

2. Check classifier and context routing includes:

   - `COORDINATION_STUDY`
   - `INORGANIC_SYNTHESIS`
   - `CRYSTAL_STRUCTURE`
   - `SUPPORTING_INFORMATION`

3. Add prompt tests only if the repo already has prompt validation patterns.

Likely files:

- `prompts/v1/extract_synthesis.md`
- `prompts/v1/extract_rationale.md`
- `src/chemxai_literature/classifiers/section_classifier.py`
- `src/chemxai_literature/pipeline/context.py`

## Phase 7: Schema Size and Provider Validation

Work:

1. Generate the JSON schema for `SynthesisExtractionBatch`.
2. Measure schema size and approximate nesting depth.
3. Run the existing validation script:

   ```bash
   uv run python scripts/validate_structured_output.py
   ```

4. Submit one real structured-output call to OpenAI, if credentials are available.
5. Validate OpenRouter/Gemini only after OpenAI strict schema acceptance is confirmed.

Likely files:

- `scripts/validate_structured_output.py`
- `src/chemxai_literature/providers/openai_chat.py`
- `src/chemxai_literature/providers/google_gemini.py`
- `src/chemxai_literature/providers/factory.py`

## Phase 8: Full Verification

Run focused tests first:

```bash
uv run pytest tests/test_schema_validation.py tests/test_schemas.py tests/test_database.py -q
uv run pytest tests/test_e2e_extraction.py -q
```

Then run the full suite:

```bash
uv run pytest tests/ -q
```

Run static checks if configured:

```bash
uv run ruff check .
uv run mypy src
```

If `uv` is not the project runner in the active environment, use the equivalent runner configured in `pyproject.toml`.

## Definition of Done

The work is complete when:

1. `SynthesisBase` represents only synthesis/preparation data.
2. Sensing fields live in rationale or a rationale sub-schema.
3. Database writes multiclass synthesis columns correctly.
4. Database writes sensing/rationale fields from rationale records.
5. Tests no longer depend on removed synthesis fields.
6. `output_type` behavior is intentional and tested.
7. Structured-output schema is accepted by the target provider.
8. Focused and full test suites pass.
