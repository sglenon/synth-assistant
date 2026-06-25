# Handoff: Multi-Class Synthesis Schema

Branch: `feat/multi-class-synthesis-schema`
Date: 2026-06-25

## What was done

The synthesis schema was generalized from Schiff-base-specific fields to a three-class model covering organic two-precursor reactions, metal complexes, and inorganic synthesis.

### Architecture: two-layer schema

**Wire schema (what the LLM fills):** `SynthesisBase` — a flat base with three optional nullable class blocks. The model sets `reaction_class` per compound and fills only the matching block, leaving the other two `null`.

**Typed layer (downstream code):** A Pydantic discriminated union (`SynthesisRecord`) built by `build_synthesis_record()` after parsing. Downstream code gets clean typed subclasses; invalid class/block combos are unrepresentable.

```
SynthesisRecord = Union[OrganicSynthesis, MetalComplexSynthesis, InorganicSynthesis]
                  discriminated by reaction_class
```

### Files changed

| File | What changed |
|------|-------------|
| `schemas/base.py` | Added `ReactionClass` StrEnum; added 4 new `SectionLabel` members |
| `schemas/synthesis.py` | Full refactor: `SynthesisBase` + 3 blocks + typed union + `build_synthesis_record()` adapter; `SynthesisParameterOutput` kept as alias |
| `schemas/characterization.py` | Added 5 new fields: `tga_dsc`, `sem_tem`, `bet_surface_area`, `magnetic_moment`, `xps` |
| `schemas/__init__.py` | Exported all new types |
| `classifiers/section_classifier.py` | Added `_RULES` entries for 4 new `SectionLabel` values |
| `pipeline/context.py` | Added `INORGANIC_SYNTHESIS`, `COORDINATION_STUDY` to synthesis batch; `CRYSTAL_STRUCTURE` to characterization batch |
| `pipeline/linking.py` | Minor: moved import ordering fix |
| `database.py` | Remapped removed fields (`amine_component` → `organic.precursor_a`, `catalyst_or_acid` → `catalyst_or_additive`, sensing fields → `None`). Added `_synthesis_db_id()` to prevent ID collisions across papers |
| `manuscript/orchestrator.py` | Fixed `_load_dataframe` None-check that caused a pandas FutureWarning |
| `prompts/v1/extract_synthesis.md` | Added reaction class instructions with block-fill rules |
| `pyproject.toml` | Added `mcp>=1.0` dependency + `chemxai-mcp` entry point |
| `tests/test_schema_validation.py` | Added cross-paper ID collision test |
| `tests/test_manuscript.py` | Added manifest CSV round-trip test |
| `tests/fixtures/e2e-output-sample.json` | Updated to `output_type: "synthesis"` and new field names |

### New `SectionLabel` values (additive — persisted in DB)

- `COORDINATION_STUDY` — complex formation/synthesis
- `CRYSTAL_STRUCTURE` — SC-XRD / crystallographic refinement sections
- `INORGANIC_SYNTHESIS` — sol-gel, hydrothermal, ceramic procedures
- `SUPPORTING_INFORMATION` — SI / supplementary sections

### Sensing fields removed from synthesis

`metal_screening`, `binding_site_rationale`, `colorimetric_response` were removed from `SynthesisBase`. They are sensing/rationale fields, not synthesis-of-compound fields. They are currently hardcoded to `None`/`[]` in `database.py` pending a proper home in `RationaleOutput`.

---

## What is NOT done (pending work)

### 1. Four failing tests

Run `pytest tests/ -q` to see current state. Four tests fail:

| Test | Root cause | Fix needed |
|------|-----------|-----------|
| `test_schema_validation.py::TestSynthesisParameterOutput::test_minimal_valid_instance` | Asserts `output_type == "synthesis_parameters"` — now `"synthesis"` | Update assertion |
| `test_schema_validation.py::TestSynthesisParameterOutput::test_mutable_defaults_are_isolated` | Accesses `metal_screening` field (removed) | Replace with `starting_materials` or `source_pages` |
| `tests/test_schemas.py::test_mutable_defaults_are_isolated` | Same `metal_screening` issue | Same fix |
| `tests/test_e2e_extraction.py::test_output_schema_consistency` | Asserts `output_type == "synthesis_parameters"` | Update assertion |

### 2. DB migration for existing databases

`database.py` was updated to write new field names into existing columns, but there is **no `ALTER TABLE ADD COLUMN` migration** for the new columns (`reaction_class`, `metal_salt`, `metal_ion`, `inorganic_method`, `calcination_temperature`).

Any existing database on disk will not have these columns. Need to add a `_migrate_tables()` helper that runs `PRAGMA table_info(synthesis_records)` and issues `ALTER TABLE synthesis_records ADD COLUMN` for any missing column. Call it from `__init__` after `_create_tables`.

SQLite does not support `ADD COLUMN IF NOT EXISTS` — guard with a try/except or a column-name check.

### 3. Sensing fields not yet re-homed in RationaleOutput

`metal_screening`, `binding_site_rationale`, `colorimetric_response` are currently mapped to `None`/`[]` in `database.py`. They should be added to `RationaleOutput` (or a `MetalBindingStudy` sub-schema) and extracted from rationale sections. Currently not breaking anything because they're only used in `database.py` write path.

### 4. Schema size validation not done

The generated strict JSON schema for `SynthesisExtractionBatch` (with three optional blocks) has not been validated against OpenAI's size/nesting limits. Should be verified with a one-shot request using `gpt-4.1-mini` before declaring Goal 1 (model-agnostic) complete. If schema fails, fallback: conditional-routing to class-specific prompts while keeping the same wire schema.

### 5. Model-agnostic (Goal 1) not started

The OpenRouter / Gemini integration was designed but not implemented. See `docs/handoff-multi-class-synthesis.md` plan section below.

---

## Plan: remaining work

### Phase 1 — Fix failing tests (small, unblock CI)

1. Edit `tests/test_schema_validation.py`:
   - `test_minimal_valid_instance`: change `assert ... == "synthesis_parameters"` → `"synthesis"`
   - `test_mutable_defaults_are_isolated`: replace `metal_screening` access with `starting_materials`
2. Edit `tests/test_schemas.py` (if exists): same `metal_screening` fix
3. Edit `tests/test_e2e_extraction.py`: change `output_type` assertion to `"synthesis"`

All straightforward — no design decisions needed.

### Phase 2 — DB migration

File: `src/chemxai_literature/database.py`

Add after `_create_tables`:

```python
_NEW_COLUMNS = [
    ("reaction_class", "TEXT"),
    ("metal_salt", "TEXT"),
    ("metal_ion", "TEXT"),
    ("inorganic_method", "TEXT"),
    ("calcination_temperature", "TEXT"),
]

@staticmethod
def _migrate_tables(conn: sqlite3.Connection) -> None:
    existing = {row[1] for row in conn.execute("PRAGMA table_info(synthesis_records)")}
    for col_name, col_type in LiteratureDatabase._NEW_COLUMNS:
        if col_name not in existing:
            conn.execute(f"ALTER TABLE synthesis_records ADD COLUMN {col_name} {col_type}")
    conn.commit()
```

Call `_migrate_tables(conn)` immediately after `_create_tables(conn)` in `__init__`.

Also update `_upsert_synthesis` to write `reaction_class` (and optionally `metal_salt`, `metal_ion`, `inorganic_method`) from the new schema into the new columns.

### Phase 3 — Sensing fields in RationaleOutput

Check `schemas/rationale.py`. If `metal_selectivity_reason` and `optical_response_reason` are already there, no schema change needed — just ensure `database.py` reads them from the rationale record rather than the synthesis record. If not present, add:

```python
metal_screening: list[str] = Field(default_factory=list)
binding_site_rationale: str | None = None
colorimetric_response: str | None = None
```

Update `database.py` column writes to source from `rationale` not `synthesis`.

### Phase 4 — Model-agnostic (OpenRouter)

Files: `src/chemxai_literature/config.py`, `src/chemxai_literature/providers/openai_chat.py`, new `src/chemxai_literature/providers/factory.py`, and 4 workflow call sites.

Changes:
1. `config.py`: add `provider: str` (default `"openai"`), generalize `api_key` (keep `OPENAI_API_KEY` as fallback), add `base_url: str | None = None`
2. `providers/openai_chat.py`: accept optional `base_url`, pass to `ChatOpenAI`
3. `providers/factory.py`: `build_chat_provider(settings) -> ChatProvider` — switch on `settings.provider`; for `"openrouter"` set `base_url = "https://openrouter.ai/api/v1"`
4. Replace `OpenAIChatProvider(...)` in `workflows/extract_literature.py:55`, `workflows/compare_experiments.py:33`, `workflows/optimize_conditions.py:31`, and `mcp_server.py` with `build_chat_provider(settings)`
5. Validate: run one extraction with `CHEMXAI_PROVIDER=openrouter`, `CHEMXAI_API_KEY=<key>`, `CHEMXAI_MODEL=google/gemini-2.0-flash` — confirm structured output round-trips correctly. If `json_schema` strict mode fails, fall back to `method="function_calling"` for non-OpenAI providers.

### Phase 5 — Schema size validation

After Phase 4, run:

```python
from chemxai_literature.schemas import SynthesisExtractionBatch
import json
schema = SynthesisExtractionBatch.model_json_schema()
print(json.dumps(schema, indent=2))
# Count total properties and nesting depth
```

Submit a real one-shot extraction call to OpenAI to confirm the schema is accepted. OpenAI strict mode rejects schemas above ~32KB or with nesting depth >5. The three nullable blocks add moderate depth — likely fine, but must verify.
