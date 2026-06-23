# SynthAssist Paper-Creation Implementation Plan

## Overview

Convert the existing SynthAssist extraction system into a validated scientific study by implementing infrastructure for human validation of extracted records, experimental batch tracking, FTIR spectrum management, and metrics calculation. The plan spans 7 main phases (Phase 1–7) plus Phase 0 (success-criteria freeze), with decision gates enforcing order dependencies. The approach prioritizes building the backbone infrastructure (Phase 1), piloting annotation (Phase 3), and stabilizing the reference FTIR early (Phase 5) before full-scale commitment.

---

## Scope & Boundaries

### In Scope

- Infrastructure for human annotation, validation, and metric calculation
- New schemas for validated extraction, experimental batches, FTIR metadata, and comparison results
- Workflows for annotation export/import, pilot annotation, random sampling, procedure ranking, batch registration, FTIR preprocessing, and similarity comparison
- CLI commands to support each phase (corpus freeze, audit export, metric generation, etc.)
- Tests for all new components, with mocked LLM calls
- Documentation of success thresholds (Freeze 0), decision gates, and ground-truth definitions
- Code versioning and reproducibility infrastructure

### Out of Scope

- Actually collecting and annotating papers (Phase 2–3 execution)
- Running laboratory syntheses (Phase 5 execution)
- Writing the final manuscript (Phase 7 execution)
- Selecting specific papers or procedures (human decision)
- Collecting FTIR spectra (experimental work outside code)
- Detailed error analysis categorization (reported but not automated)

---

## Dependencies & Prerequisites

| Dependency                                    | Status                       | Notes                                                            |
| --------------------------------------------- | ---------------------------- | ---------------------------------------------------------------- |
| Existing extraction pipeline + database       | Exists                       | Core pipeline functional; schemas mostly in place                |
| Schema for validated extraction               | Needs work                   | Extend synthesis_conditions schema for human-validation fields   |
| Annotation export/import workflows            | Needs work                   | New workflows for generating audit-friendly formats              |
| Metrics calculation                           | Needs work                   | Calculate accuracy, hallucination, omission, evidence support    |
| CLI commands for phase gates                  | Needs work                   | Commands to freeze corpus, export audit, generate sample         |
| Test infrastructure                           | Exists (basic)               | Expand for new modules; use fixtures for sample data             |
| Baseline extraction pipeline                  | Partial                      | Currently uses standard pipeline; needs locked parameters        |
| Batch registry schema + workflows             | Needs work                   | Track synthesis conditions, reagent sources, yields              |
| FTIR data schema + loader                     | Needs work                   | Parse raw spectrum files, store metadata                         |
| FTIR preprocessing + similarity calculation   | Needs work                   | Baseline correction, normalization, cosine similarity            |
| Procedure-ranking workflow                    | Needs work                   | Rank literature procedures by relevance to target reaction       |
| Documentation (reviewer guidelines, ground-truth definitions) | Partial | Freeze 0 thresholds defined in plan; need reviewer-facing docs  |

---

## Phase Breakdown

### Phase 0: Freeze 0 — Success Thresholds & Primary Endpoints

**Goal**: Lock numeric success criteria before any data collection begins, preventing post-hoc threshold adjustment.

**Deliverables**:
- `paper-experiment-files/freeze-0-success-thresholds.md` — document defining:
  - Hallucination rate target: <15% of populated factual fields
  - Exact field accuracy: >60% on critical fields (reagents, quantities, solvent, temperature, time)
  - Evidence-support rate: >70% of populated factual fields have valid supporting quotation
  - FTIR cosine similarity: ≥0.90 for at least one literature-derived condition vs. reference
  - Inter-rater kappa: >0.60 (substantial agreement)
  - Baseline parameter lock (model ID, temperature, seed, prompt version)
- Decision record: if results fall below thresholds, manuscript must explain shortfall plainly

**Files to Create/Modify**:
- Create: `paper-experiment-files/freeze-0-success-thresholds.md`
- Modify: None (documentation-only phase)

**Validation**:
- [ ] Success thresholds documented and approved by principal investigator
- [ ] Baseline LLM parameters recorded in freeze document (model ID, temperature, seed, prompt version)
- [ ] All team members acknowledge thresholds before Phase 1 begins

**Estimated Effort**: Small (1–2 hours; mostly copying from refined plan)

**Decision Gate**: Must complete before Phase 1 begins.

---

### Phase 1: Repository Stabilization & Study Prerequisites

**Goal**: Ensure the extraction pipeline runs end-to-end cleanly, version prompts/models explicitly, resolve packaging issues, obtain ethics/safety/budget approvals, and establish a realistic timeline.

**Key Tasks**:
1. **End-to-end validation** — run extraction pipeline on 2–3 test PDFs, verify output schema consistency
2. **Prompt versioning** — create `prompts/version-registry.json` recording each prompt version, model ID, temperature, and freeze point
3. **Model & parameter locking** — document baseline model configuration (OpenAI model ID, temperature, seed if supported)
4. **Database schema audit** — verify `synthesis_conditions` table matches extraction schema; add columns for human validation if missing
5. **Test expansion** — add tests for JSON schema validation, database round-trips, prompt registry, baseline execution
6. **Ethics/IRB** — determine whether IRB submission required (document determination in writing)
7. **Reagent sourcing** — confirm availability and approximate cost for candidate synthesis reagents; identify fallback suppliers
8. **Lab safety sign-off** — conduct hazard review; obtain supervisor approval for planned syntheses
9. **Timeline** — write phase-level milestones with 4–9 month realistic schedule

**Deliverables**:
- `src/chemxai_literature/versioning/prompt_registry.py` — immutable prompt version tracking
- `src/chemxai_literature/versioning/model_config.py` — baseline model/parameter specification
- `paper-experiment-files/freeze-1-baseline-parameters.md` — locked baseline configuration document
- `paper-experiment-files/ethics-determination.md` — IRB determination (required/not required with reasoning)
- `paper-experiment-files/reagent-sourcing.csv` — reagent names, availability, cost, suppliers
- `paper-experiment-files/safety-sign-off.md` — hazard review, PPE, disposal procedures, supervisor signature
- `paper-experiment-files/project-timeline.md` — phase milestones and realistic effort estimates
- Expanded test suite covering new versioning, schema validation, end-to-end execution
- Updated CLI with `--prompt-version`, `--model-version` flags for traceability

**Files to Create/Modify**:
- Create: `src/chemxai_literature/versioning/` directory + `__init__.py`, `prompt_registry.py`, `model_config.py`
- Create: `paper-experiment-files/` subdocs (ethics, safety, timeline, reagent sourcing)
- Modify: `src/chemxai_literature/database.py` — add columns for validation fields if missing
- Modify: `tests/` — add end-to-end tests, schema validation tests
- Modify: `src/chemxai_literature/cli.py` — add version-reporting commands

**Validation**:
- [ ] Extraction pipeline runs end-to-end on 2–3 test PDFs without errors
- [ ] Prompt and model versions are recorded and immutable during phase
- [ ] Database schema matches extraction output schema
- [ ] All new tests pass
- [ ] IRB/ethics, safety, reagent, and timeline documentation signed off

**Estimated Effort**: Medium (40–60 hours; mostly infrastructure + documentation)

**Decision Gate**: Must complete cleanly before corpus assembly (Freeze 1). Do not begin collecting papers until packaging, ethics, safety, and budget are resolved.

---

### Phase 2: Literature Corpus Assembly

**Goal**: Curate and freeze a 15–30 paper corpus aligned with inclusion/exclusion criteria, creating a manifest for reproducibility.

**Key Tasks**:
1. **Literature search** — use selection criteria (S5 of plan) to find papers
2. **Screening table** — document each paper: included/excluded, reason
3. **Corpus manifest** — record paper ID, source file, title, authors, year, DOI, rationale
4. **PDF storage** — store papers in `input/papers/` directory
5. **Parsing validation** — run each PDF through parser, flag any that fail or produce <min page-text chars

**Deliverables**:
- `paper-experiment-files/corpus/papers-manifest.csv` — all included papers with metadata
- `paper-experiment-files/corpus/screening-log.csv` — inclusion/exclusion decisions and rationale for all considered papers
- `input/papers/` directory with all PDFs
- `paper-experiment-files/corpus/parser-validation-report.md` — parse success/failure log

**Files to Create/Modify**:
- Create: `paper-experiment-files/corpus/` subdirectory + CSVs
- Modify: None (CLI may assist, but phase is primarily data curation)

**Validation**:
- [ ] 15–30 papers selected per inclusion/exclusion criteria
- [ ] All papers successfully parse (or documented failures have mitigation)
- [ ] Corpus manifest and screening log frozen and committed

**Estimated Effort**: Medium (30–50 hours; primarily manual literature search and PDF collection)

**Decision Gate**: Must complete before human validation begins (Freeze 1 locks corpus). Corpus cannot change during Phase 3.

---

### Phase 3: Human Validation with Pilot

**Goal**: Conduct a structured audit of a random subset of extracted records, measure accuracy, hallucination, and evidence quality, and assess inter-rater agreement.

#### 3a. Pilot Annotation (1–2 papers)
- **Goal**: Calibrate reviewer effort, refine ground-truth definitions, identify ambiguous fields
- **Key Tasks**:
  1. Select 1–2 representative papers (cover simple + complex cases)
  2. Export records to annotation format (see 3b)
  3. Primary reviewer annotates with time tracking
  4. Debrief: record time per paper, flag unclear fields, refine definitions
  5. Estimate full-annotation load: `total_time = (min/paper) × (audited_papers)`
  6. **Decision gate**: if load exceeds capacity, narrow field set or hire second annotator before main annotation

- **Deliverables**:
  - `paper-experiment-files/benchmark/pilot-annotation-log.md` — minutes per paper, field ambiguities, ground-truth refinements
  - Updated ground-truth definitions (S8 of plan) if needed

- **Estimated Effort**: Small (4–8 hours including debrief)

#### 3b. Random Sample Generation (Freeze 3)
- **Goal**: Pre-register audit sample to prevent cherry-picking
- **Key Tasks**:
  1. Use fixed random seed to select 20–30% of corpus
  2. If corpus has heterogeneous paper types, use stratified sampling (simple vs. complex, table-heavy, rationale-heavy, etc.)
  3. Record seed and sample in version-controlled file

- **Deliverables**:
  - `paper-experiment-files/benchmark/validation-sample.csv` — sampled paper IDs
  - `paper-experiment-files/benchmark/sampling-script.py` — reproducible sampling with seed
  - `paper-experiment-files/freeze-3-validation-sample.md` — seed and rationale

- **Estimated Effort**: Small (2–4 hours)

#### 3c. Annotation Export & Reviewer Setup
- **Goal**: Generate audit-friendly format and establish blinding
- **Key Tasks**:
  1. New workflow: export extraction records to annotation spreadsheet or web form
  2. Each field labeled for review: Correct / Partially correct / Incorrect / Unsupported / Missing / Not reported / Ambiguous
  3. Evidence section: quotation present? supports extracted value? page correct?
  4. Rationale section: explicitly stated? reasonable inference? unsupported? misattributed?
  5. **Blinding**: strip system labels (SynthAssist vs. baseline); create master key mapping anonymized IDs to source system
  6. Distribute blinded records to primary and secondary reviewers

- **Deliverables**:
  - `src/chemxai_literature/annotation/audit_export.py` — workflow exporting records to audit format
  - `paper-experiment-files/benchmark/reviewer-guidelines.md` — instructions, definitions, examples, how to mark each field
  - `paper-experiment-files/benchmark/master-key.json` (private) — maps anonymized record IDs to system source
  - Audit spreadsheet/files distributed to reviewers (stored separately, not in repo if contains reviewer notes)

- **Files to Create/Modify**:
  - Create: `src/chemxai_literature/annotation/` directory + `__init__.py`, `audit_export.py`, `audit_import.py` (below)
  - Create: `paper-experiment-files/benchmark/reviewer-guidelines.md`
  - Modify: CLI to support `export-audit` command

- **Estimated Effort**: Medium (20–30 hours; includes guideline writing)

#### 3d. Annotation Execution
- **Goal**: Collect human judgments on audit sample
- **Key Tasks**:
  1. Primary reviewer completes annotations on all audited papers
  2. Secondary reviewer (25–50% of audited subset, ≥5 papers for kappa stability, ideally ~12–15 if subset is small) independently annotates
  3. Both reviewers preserve pre-adjudication labels (never overwrite)
  4. For disagreement: reviewers discuss, record adjudication notes, preserve originals

- **Deliverables**:
  - Completed annotation files with pre-adjudication labels intact
  - Adjudication log for discrepancies

- **Estimated Effort**: Large (depends on corpus size; 40–80 hours total for reviewers)

#### 3e. Metrics Calculation & Analysis
- **Goal**: Compute accuracy, hallucination, omission, evidence support, and inter-rater agreement
- **Key Tasks**:
  1. New workflow: import annotations, calculate per-field and overall metrics
  2. Compute metrics:
     - Exact field accuracy = (correct) / (applicable fields)
     - Hallucination rate = (unsupported populated) / (all populated)
     - Omission rate = (missed reported) / (all reportable ground-truth)
     - Evidence-support rate = (fields with valid evidence) / (populated factual)
     - Evidence-page accuracy = (correct page) / (evidence quotations)
  3. Inter-rater agreement: Cohen's kappa on pre-adjudication labels (report with 95% CI)
  4. Error taxonomy: categorize failures into compound confusion, page errors, invented conditions, etc. (S25)
  5. Baseline comparison: run same papers through baseline (locked model/params), calculate same metrics

- **Deliverables**:
  - `src/chemxai_literature/annotation/audit_import.py` — import human annotations
  - `src/chemxai_literature/annotation/metrics.py` — calculate accuracy, hallucination, omission, agreement
  - `paper-experiment-files/benchmark/extraction-metrics.json` — all metrics in structured form
  - `paper-experiment-files/benchmark/metrics-report.md` — human-readable report with tables and interpretations
  - `paper-experiment-files/benchmark/error-taxonomy.csv` — categorized extraction failures
  - `paper-experiment-files/benchmark/baseline-comparison.md` — baseline metrics vs. SynthAssist

- **Files to Create/Modify**:
  - Create: `src/chemxai_literature/annotation/audit_import.py`, `metrics.py`
  - Modify: CLI to support `import-audit`, `calculate-metrics` commands
  - Modify: tests to validate metric calculations on fixture data

- **Validation**:
  - [ ] Primary reviewer completes all audited papers
  - [ ] Secondary reviewer completes 25–50% independently
  - [ ] Pre-adjudication labels preserved
  - [ ] Cohen's kappa computed with 95% CI
  - [ ] Hallucination rate calculated and compared to Freeze 0 threshold
  - [ ] Evidence-support rate and accuracy metrics recorded
  - [ ] Error taxonomy documented
  - [ ] Baseline metrics available for comparison

- **Estimated Effort**: Medium (30–40 hours including metric development and analysis)

**Overall Phase 3 Validation**:
- [ ] Hallucination rate < 15% (or documented shortfall with explanation)
- [ ] Exact field accuracy > 60% on critical fields
- [ ] Evidence-support rate > 70%
- [ ] Inter-rater kappa > 0.60 with acceptable CI
- [ ] Important error types documented and interpreted

**Overall Phase 3 Estimated Effort**: Large (100–150 hours cumulative including pilot, setup, annotation, metrics)

**Decision Gate**: Must complete before procedure selection (Phase 4). If metrics fall short of Freeze 0 thresholds, decide whether to (a) iterate on extraction prompts and re-audit, or (b) document shortfall and proceed with caveat.

---

### Phase 4: Procedure Ranking & Selection

**Goal**: Rank literature-extracted synthesis procedures by relevance to target reaction, select 4–8 for laboratory testing, obtain chemist approval.

**Key Tasks**:
1. **Ranking criteria** (Freeze 4) — define selection rules before scoring:
   - Structural similarity of starting materials
   - Reaction-type similarity (amine–aldehyde condensation)
   - Solvent, temperature, catalyst relevance
   - Completeness and confidence of extraction
   - Available reagents and equipment
2. **Scoring workflow** — new workflow to rank procedures by criteria
3. **Chemist review** — trained chemist evaluates top-ranked procedures:
   - Chemical feasibility and safety
   - Reagent availability
   - Interpretation of ambiguities
   - Scaling calculations if needed
4. **Original vs. adapted** — document original extracted method and final lab-adapted method separately; justify any adaptations

**Deliverables**:
- `paper-experiment-files/freeze-4-procedure-selection-criteria.md` — ranking rules (locked before selection)
- `src/chemxai_literature/experiments/procedure_ranking.py` — workflow to rank procedures
- `paper-experiment-files/experiments/procedures/ranking-results.csv` — all procedures with scores
- `paper-experiment-files/experiments/procedures/selected-procedures.csv` — final 4–8 selected (4 columns: extracted method, adapted method, rationale, chemist approval)
- `paper-experiment-files/experiments/procedures/procedure-adaptation-log.md` — documents any scale reductions, solvent adjustments, equipment substitutions

**Files to Create/Modify**:
- Create: `src/chemxai_literature/experiments/` directory + `__init__.py`, `procedure_ranking.py`
- Create: `paper-experiment-files/experiments/procedures/` directory
- Modify: CLI to support `rank-procedures` command

**Validation**:
- [ ] Ranking criteria frozen in Freeze 4 before any scoring
- [ ] 4–8 procedures selected and ranked
- [ ] Chemist approval documented for each selected procedure
- [ ] Original and adapted methods clearly separated
- [ ] Any deviations from literature method documented

**Estimated Effort**: Medium (20–30 hours including criteria definition, chemist consultation)

**Decision Gate**: Must complete before laboratory synthesis (Phase 5). Chemist must approve selected procedures as feasible and safe.

---

### Phase 5: Laboratory Experiments & FTIR Collection

**Goal**: Execute selected procedures, collect powder products, measure FTIR spectra under standardized conditions, preserve all outcomes (successful and unsuccessful).

**Key Tasks**:
1. **Reference FTIR** — establish pure-crystal FTIR reference:
   - Measure ≥3 replicates or independent subsamples
   - Use standardized FTIR method (ATR or transmission, instrument, scans, background, sample prep)
   - Confirm within-replicate consistency; report agreement
   - Store raw, processed, peak list, metadata

2. **Batch registry** — create SQLite or CSV schema for synthesis batches:
   - Fields: batch ID, procedure source, reagent lots, exact masses, calculated mmol, solvent, temperature, time, observations, workup, drying, isolated mass, yield, powder color, FTIR filename, deviations, operator notes

3. **Original successful condition** — repeat researcher's original condition ≥2 batches if possible

4. **Literature-derived synthesis** — execute selected 4–8 procedures:
   - Keep non-investigated factors consistent (scale, reagent source, vessel type, equipment, workup, drying, FTIR sample prep)
   - Record detailed observations during reaction, crystallization, workup
   - If replicate runs possible, do duplicates; if not, state as proof-of-concept

5. **FTIR measurement** — measure all powders + starting materials under identical conditions:
   - Instrument, mode (ATR/transmission), range, resolution, scans, background, prep method, pressure
   - Store: raw spectrum (CSV/TXT), processed spectrum, detected peak list, metadata (batch ID, date, operator)

6. **Data preservation** — retain all outcomes, including failures, oils, amorphous products:
   - Do not discard failed experiments
   - Observations and characterization are scientifically valuable

**Deliverables**:
- `src/chemxai_literature/experiments/batch_registry.py` — schema + CLI to register and query batches
- `src/chemxai_literature/experiments/schemas.py` — Pydantic models for batch record, FTIR metadata
- `paper-experiment-files/experiments/batches/batch-registry.csv` or `.sqlite` — all synthesis records
- `paper-experiment-files/spectra/raw/` — raw FTIR spectrum files (one per batch)
- `paper-experiment-files/spectra/metadata.csv` — FTIR collection metadata (instrument, parameters, date, operator)
- `paper-experiment-files/experiments/observations.md` — narrative observations from each synthesis

**Files to Create/Modify**:
- Create: `src/chemxai_literature/experiments/batch_registry.py`, `schemas.py`
- Create: `paper-experiment-files/experiments/batches/`, `spectra/` directories
- Modify: CLI to support `register-batch`, `log-spectrum` commands
- Modify: Tests to validate batch schema round-trips

**Validation**:
- [ ] Pure-crystal FTIR reference ≥3 replicates with documented within-replicate agreement
- [ ] Original successful condition repeated ≥1 time (2+ preferred)
- [ ] All 4–8 selected procedures executed at least once
- [ ] All powders collected and FTIR measured under standardized conditions
- [ ] Batch records complete for every synthesis
- [ ] All outcomes preserved (successful, partial, failed)
- [ ] FTIR spectra and metadata stored with full traceability

**Estimated Effort**: Large (60–100 hours; experimental work is time-consuming and schedule-dependent on equipment access)

**Decision Gate**: Must establish stable reference FTIR (≥3 replicates with acceptable within-replicate agreement) before comparing any literature-derived condition. If reference drifts, experimental arm collapses.

---

### Phase 6: FTIR Analysis & Spectrum Comparison

**Goal**: Preprocess spectra, calculate primary similarity metric (cosine similarity), inspect diagnostic peaks, rank outcomes, and generate final comparison report.

**Key Tasks**:
1. **FTIR preprocessing pipeline** (Freeze 5 locks this before analysis):
   - Define: common spectral range, baseline correction method, optional smoothing, normalization, interpolation grid
   - Apply consistently to all spectra (reference + starting materials + all powders)
   - Document each preprocessing step for reproducibility

2. **Diagnostic peak analysis**:
   - Identify expected diagnostic bands from confirmed crystal (imine region, carbonyl, amine, aromatic, etc.)
   - For each powder: record matched peaks, shifts, missing peaks, unexpected peaks
   - Chemist reviews and assigns interpretation

3. **Whole-spectrum similarity**:
   - Calculate cosine similarity between each powder and pure-crystal reference
   - Calculate secondary metrics (Pearson correlation, spectral angle, MAD) as supporting evidence
   - Do NOT choose metric after seeing results; primary metric must be frozen in Freeze 5

4. **Ranking and interpretation**:
   - Rank all powders by primary similarity metric
   - Categorize each outcome: High / Moderate / Low / Inconclusive FTIR similarity
   - Calculate mean and SD if replicates available

5. **Report generation** — automated report with tables, overlay figures, similarity scores, error ranges

**Deliverables**:
- `src/chemxai_literature/spectra/` directory:
  - `ftir_loader.py` — parse raw spectrum files
  - `preprocessing.py` — baseline correction, normalization, interpolation
  - `peak_detection.py` — identify diagnostic peaks
  - `similarity.py` — cosine similarity and supporting metrics
  - `reporting.py` — generate figures and tables
- `paper-experiment-files/freeze-5-ftir-analysis-plan.md` — locked preprocessing steps and primary metric
- `paper-experiment-files/spectra/processed/` — all preprocessed spectra
- `paper-experiment-files/spectra/peak-lists/` — detected peaks for each spectrum
- `paper-experiment-files/spectra/comparisons/similarity-scores.csv` — batch ID, powder similarity to reference, ranking, interpretation
- `paper-experiment-files/spectra/comparisons/diagnostic-peak-analysis.csv` — batch ID, matched peaks, shifts, missing peaks, chemist interpretation
- `paper-experiment-files/analysis/ftir-results.md` — narrative report with overlay figures, success/failure breakdown

**Files to Create/Modify**:
- Create: `src/chemxai_literature/spectra/` package
- Create: `paper-experiment-files/spectra/processed/`, `peak-lists/`, `comparisons/` directories
- Modify: CLI to support `preprocess-spectra`, `calculate-similarity`, `generate-ftir-report` commands
- Modify: Tests to validate similarity metrics on fixture data (identical spectra → 1.0, orthogonal spectra → 0.0)

**Validation**:
- [ ] All spectra preprocessed consistently
- [ ] Primary similarity metric frozen in Freeze 5
- [ ] Cosine similarity calculated for all powders vs. reference
- [ ] Diagnostic peaks identified and interpreted by chemist
- [ ] At least one literature-derived condition achieved cosine >0.90 (or documented shortfall)
- [ ] Outcomes ranked and categorized
- [ ] Report generated with figures and tables

**Estimated Effort**: Medium (30–40 hours; mostly algorithm development and figure generation)

**Decision Gate**: Freeze 5 locks preprocessing and primary metric before this phase. Cannot change metric based on results.

---

### Phase 7: Manuscript Preparation

**Goal**: Generate publication-ready manuscript with figures, tables, and supplementary material, all traceable to frozen outputs.

**Key Tasks**:
1. **Methods section first** — write from frozen infrastructure:
   - System architecture
   - Literature selection (corpus manifest)
   - Extraction schemas and prompts (versioned)
   - Evidence grounding
   - Human-validation protocol (Freeze 0, Freeze 3)
   - Ground-truth definitions
   - Baseline specification (locked parameters)
   - Procedure ranking criteria (Freeze 4)
   - Laboratory synthesis methods (from batch records)
   - FTIR collection and preprocessing (Freeze 5)

2. **Results section** — generate from frozen scripts:
   - Literature-corpus characteristics (paper count, procedure count)
   - Extraction validation metrics (accuracy, hallucination, omission, evidence support)
   - Reviewer agreement (kappa with CI)
   - Baseline comparison
   - Selected procedures
   - Experimental observations (from batch records)
   - FTIR similarity results (from similarity-scores.csv)
   - Diagnostic-peak analysis
   - Failed/inconclusive experiments retained and reported

3. **Figures**:
   - Figure 1: Overall workflow
   - Figure 2: Evidence-grounded extraction example (text + extracted fields + quotation + page)
   - Figure 3: Extraction validation (field-level accuracy, hallucination, omission)
   - Figure 4: Experimental-condition matrix (reagents, ratio, solvent, temp, time across tested procedures)
   - Figure 5: FTIR overlays (reference, original condition, best match, worst match, starting materials)
   - Figure 6: FTIR similarity ranking (cosine scores for all conditions)

4. **Tables**:
   - Table 1: Literature-corpus summary (counts by metadata)
   - Table 2: Extraction-validation results (accuracy by field)
   - Table 3: Error taxonomy (error categories and frequencies)
   - Table 4: Tested synthesis conditions (detailed parameters from batch records)
   - Table 5: Experimental outcomes (batch ID, appearance, yield, FTIR similarity, interpretation)

5. **Discussion & Conclusion**:
   - Interpret validation results: was extraction reliable? common hallucinations?
   - Interpret experimental results: did extracted methods transfer? FTIR similarities/differences?
   - State limitations frankly: FTIR-only validation, small procedure count, single-run conditions where applicable
   - Future work: pXRD, larger datasets, automated prompt refinement

6. **Reproducibility**:
   - Link to code release (git tag)
   - Prompt versions and model IDs
   - Annotations and evaluation scripts (frozen outputs)
   - Experimental metadata and batch records
   - Raw and processed FTIR files
   - Manuscript generation script that reconstructs all tables/figures from frozen data

**Deliverables**:
- `paper-experiment-files/manuscript/manuscript.md` — full manuscript in Markdown
- `paper-experiment-files/manuscript/figures/` — 6 figures (PNG or PDF)
- `paper-experiment-files/manuscript/tables/` — 5 tables (generated from frozen data via scripts, not manual)
- `paper-experiment-files/manuscript/supplementary-information.md` — extended methods, error analysis, additional metrics
- `reproducibility/generate-manuscript.py` — script that re-generates all manuscript tables and figures from frozen outputs
- `reproducibility/release-manifest.json` — code release tag, data files, script versions, reproducibility checklist
- Optional: `reproducibility/environment.yml` or `requirements-freeze.txt` — exact dependency versions

**Files to Create/Modify**:
- Create: `paper-experiment-files/manuscript/` directory and subdirectories
- Create: `reproducibility/generate-manuscript.py`, `release-manifest.json`
- Create: `paper-experiment-files/analysis/` — centralized directory for all metrics, figures, tables
- Modify: CLI or create standalone script to generate tables/figures from frozen data

**Validation**:
- [ ] Manuscript written in Methods-first order
- [ ] All quantitative results generated from frozen scripts, not hardcoded
- [ ] All figures and tables traceable to source data files
- [ ] Limitations and caveats stated frankly
- [ ] Code release tagged and reproducibility checklist completed
- [ ] No cherry-picked results; all outcomes (successful and failed) reported

**Estimated Effort**: Large (40–60 hours; writing, figure generation, manuscript assembly)

**Decision Gate**: Can only begin after Phase 6 complete and all outputs frozen. Cannot modify data or thresholds during this phase.

---

## Risk Assessment

| Risk                                           | Likelihood | Impact | Mitigation                                                                                                                 |
| ---------------------------------------------- | ---------- | ------ | -------------------------------------------------------------------------------------------------------------------------- |
| Annotation effort exceeds capacity             | Medium     | High   | Phase 3a pilot (1–2 papers) measures effort; if too high, narrow field set or hire 2nd annotator BEFORE main annotation     |
| Hallucination rate exceeds 15% threshold       | Medium     | High   | If Phase 3 metrics < Freeze 0 targets, iterate on extraction prompts, re-audit subset, OR document shortfall frankly        |
| Reference FTIR drifts between measurement sessions | Medium   | High   | Phase 5: measure reference at start/end of each session; include internal standard; build replicate schedule; report consistency |
| Reagent unavailability delays Phase 5          | Low        | Medium | Phase 1: source all reagents with suppliers + fallbacks; replace unavailable procedures with next-ranked alternative         |
| Inter-rater kappa unstable (small sample)      | Low        | Medium | Phase 3: ensure ≥5 papers double-reviewed (ideally 12–15 if audited subset small); report CI on kappa; interpret conservatively |
| Baseline specification ambiguous               | Low        | Medium | Freeze 0: lock model ID, temperature, seed, prompt version immutably; baseline runs before SynthAssist runs                 |
| Annotation interpretation drift (primary vs. secondary reviewer) | Medium | Medium | Reviewer guidelines with examples; pilot debrief; preserve pre-adjudication labels; compute kappa on originals, not post-adjudication |
| Literature extraction output schema inconsistency | Low        | High   | Phase 1: validate end-to-end; add schema versioning; tests for round-trip database consistency                               |
| Incomplete batch records delay Phase 6         | Low        | Medium | Phase 5: structured batch template (required fields enforced); checklist before FTIR measurement                             |
| Cherry-picking metrics or thresholds           | Medium     | High   | Freeze points (0, 1, 3, 4, 5) lock criteria before data collection; document all thresholds in advance; no post-hoc adjustment |

---

## Open Questions

- **IRB scope**: Do you need formal IRB approval for human annotation of extracted data? (Phase 1 determines this)
- **Annotation platform**: Spreadsheet (CSV), web form, or specialized annotation tool? (Phase 3c)
- **FTIR instrument details**: ATR or transmission? Which instrument? Sampling method? (Phase 1 establishes standards)
- **Baseline approach**: Single baseline (plain LLM) or two baselines (plain + structured output)? (Freeze 0 specifies)
- **Procedure count**: Firm at 4–8, or flexible based on reagent availability? (Phase 4 decides)
- **Manuscript target**: Which journal/conference? (Phase 7 decides based on final experimental depth)
- **Replicate synthesis**: Is one run per procedure acceptable (proof-of-concept) or must all be duplicated? (Phase 1 timeline decides based on capacity)

---

## Recommended Next Steps

1. **Approve Phase 0** — Finalize Freeze 0 success thresholds and baseline parameters, circulate for sign-off.
2. **Begin Phase 1** — Start with Phase 1a (end-to-end validation) and Phase 1b (prompt versioning) in parallel; obtain IRB/safety/budget approvals concurrently.
3. **Gate Phase 2** — Only begin corpus assembly once Phase 1 is complete and all prerequisites (ethics, safety, timeline, budget) are resolved.
4. **Plan Phase 3 pilot** — Schedule Phase 3a (pilot annotation of 1–2 papers) immediately after Phase 1 to calibrate effort before committing to full corpus annotation.
5. **Track decision gates** — Mark Freeze 1 (corpus), Freeze 2 (prompts), Freeze 3 (sample), Freeze 4 (ranking criteria), Freeze 5 (FTIR pipeline) in project timeline; enforce no backtracking.

---

## Phase Dependencies

```
Phase 0 (Freeze 0: success thresholds)
    ↓
Phase 1 (Repository stabilization + prerequisites)
    ↓
Phase 2 (Literature corpus assembly) → Freeze 1
    ↓
Phase 3 (Human validation) → Freeze 3
    ├─ Phase 3a (pilot annotation)
    ├─ Phase 3b (random sample generation)
    ├─ Phase 3c (annotation export/setup)
    ├─ Phase 3d (annotation execution)
    └─ Phase 3e (metrics calculation)
    ↓
Phase 4 (Procedure ranking) → Freeze 4
    ↓
Phase 5 (Laboratory experiments)
    ├─ Reference FTIR (must stabilize first)
    └─ Literature-derived synthesis
    ↓
Phase 6 (FTIR analysis) → Freeze 5
    ↓
Phase 7 (Manuscript)
```

---

**Status: Ready for implementation. Next step: Begin Phase 0 (Freeze 0 document) and Phase 1 (repository stabilization).**
