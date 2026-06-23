# SynthAssist Paper-Creation Plan

## 1. Project objective

Convert SynthAssist from a working literature-extraction repository into a validated scientific study.

The study will test whether SynthAssist can:

1. Accurately extract experimental synthesis procedures and author-stated rationale from a supplied review of related literature.
2. Avoid hallucinating reagents, conditions, rationales, quotations, or source pages.
3. Identify literature-derived synthesis conditions that can be executed in the laboratory.
4. Produce powder products whose FTIR spectra are similar to the FTIR spectrum of the researcher’s confirmed pure crystal.

The study does not claim that FTIR alone proves an identical crystalline phase. The experimental claim must remain limited to chemical or spectroscopic similarity to the reference compound.

---

# 2. Primary research questions

## RQ1: Extraction reliability

Can SynthAssist accurately extract synthesis methods and author-stated rationale from chemistry papers while preserving valid source evidence?

## RQ2: Hallucination control

What proportion of extracted fields are unsupported, contradicted, or incorrectly attributed to the source paper?

## RQ3: Experimental usefulness

Can literature-derived synthesis conditions extracted by SynthAssist produce powder products whose FTIR spectra are consistent with the confirmed pure-crystal reference?

---

# 3. Proposed paper claim

Use a restrained claim:

> SynthAssist provides an evidence-grounded workflow for extracting synthesis procedures and rationale from chemistry literature, with human validation of extraction reliability and experimental evaluation of literature-derived conditions using FTIR similarity to a confirmed reference compound.

Do not claim that:

* the system autonomously synthesizes compounds;
* the system proves product identity from FTIR alone;
* the system reproduces the same crystalline phase;
* the extracted conditions are guaranteed to work;
* the LLM has eliminated hallucinations;
* the system optimizes synthesis without experimental verification.

---

# 4. Final study workflow

```text
Relevant chemistry papers
→ PDF parsing
→ synthesis-method extraction
→ rationale extraction
→ evidence quotations and source pages
→ human validation of a random subset
→ hallucination and accuracy analysis
→ ranking or selection of literature-derived procedures
→ laboratory synthesis
→ collection of powder FTIR spectra
→ comparison against pure-crystal FTIR
→ scientific interpretation
→ manuscript
```

---

# 5. Scope of the literature dataset

## Target literature

Prioritize papers related to:

* aminoquinoline-derived ligands;
* chromone-derived ligands;
* Schiff-base condensation;
* Cu(II)-responsive ligands;
* structurally related imines;
* related synthesis, purification, and recrystallization procedures.

## Recommended dataset size

Use approximately:

* 15–30 papers for the first complete study;
* more papers may be added if extraction remains manageable.

The paper does not require a massive general-purpose chemistry benchmark. It requires a focused collection that is directly relevant to the target compound and experimental question.

## Inclusion criteria

Include papers that provide at least one of the following:

* a complete experimental procedure;
* a related ligand synthesis;
* a related amine–aldehyde condensation;
* useful purification or recrystallization conditions;
* explicit rationale for reagent, solvent, catalyst, or reaction-condition selection.

## Exclusion criteria

Exclude papers when:

* the full experimental procedure is unavailable;
* only an abstract is available;
* the paper discusses the chemistry without performing the synthesis;
* the PDF is unreadable and no reliable OCR version can be produced;
* the procedure depends on inaccessible supplementary information;
* the chemistry is too distant from the target reaction.

Create a screening table recording why each paper was included or excluded.

---

# 6. Information SynthAssist must extract

For each synthesis record, extract:

## Compound information

* compound name or label;
* target compound class;
* reaction type;
* amine component;
* aldehyde or ketone component.

## Reaction inputs

* reagent names;
* reported amounts;
* mmol;
* equivalents or molar ratio;
* solvent;
* solvent volume;
* catalyst or acid;
* base;
* additives.

## Reaction conditions

* temperature;
* reaction time;
* atmosphere;
* vessel type, when reported;
* stirring, reflux, standing, or other treatment;
* water-removal strategy;
* reactant addition order.

## Isolation and crystallization

* cooling procedure;
* precipitation procedure;
* filtration;
* washing;
* workup;
* purification;
* recrystallization solvent;
* evaporation conditions;
* drying conditions.

## Outcomes

* yield;
* physical appearance;
* color;
* melting point;
* reported FTIR data.

## Rationale

Extract only explanations explicitly stated by the authors:

* why a scaffold was selected;
* why a solvent was used;
* why a catalyst or acid was used;
* why a condition was selected;
* proposed donor atoms;
* expected binding behavior;
* metal-selectivity explanation;
* stated limitations or failed procedures.

Do not allow the model to turn its own chemical reasoning into an author claim.

## Evidence

Every extracted factual record must include:

* source-paper identifier;
* one-based page number;
* short supporting quotation;
* extraction prompt version;
* model identifier;
* run identifier.

---

# 7. Human-validation study

Human validation remains mandatory even though only a random subset will be audited.

## Sampling

Select a predefined random sample of approximately 20–30% of the included papers.

Use a fixed random seed and save:

* the complete paper list;
* the selected validation subset;
* the randomization script;
* the seed.

The sample should not be manually chosen after looking at the outputs.

If the literature collection contains substantially different paper types, use stratified random sampling so that the audited subset includes:

* simple single-compound procedures;
* papers with multiple compounds;
* general procedures;
* table-heavy papers;
* papers with explicit rationale;
* papers with limited rationale.

## Human reviewers

Use at least one chemistry-trained reviewer for all audited papers.

Preferably:

* one primary reviewer validates the complete random subset;
* a second reviewer independently validates at least part of that subset.

The second review must cover at least 25–50% of the audited subset. "At least five papers" is insufficient when the audited subset is small; fewer than roughly 12–15 papers reviewed independently makes Cohen's kappa unstable. Use the higher coverage end when the audited subset is fewer than 20 papers.

**Blinding requirement.** Strip system-identity labels from annotation records before distributing them to reviewers. Reviewers must not know whether a record was produced by SynthAssist or a baseline. Prepare a separate master key that maps anonymized record IDs back to their source system. Apply blinding to both the primary reviewer's initial annotation and the second reviewer's independent annotation. Unblind only during final analysis.

Compute Cohen's kappa on pre-adjudication labels — the labels each reviewer assigned before any discussion. Preserve these original labels in a separate file and never overwrite them. Adjudication notes and resolved labels belong in a distinct column.

Resolve disagreements through discussion and preserve the original pre-adjudication reviewer labels.

## Annotation-effort planning

Before distributing the full annotation workload, conduct a pilot annotation of 1–2 papers to:

* measure actual minutes per paper under real annotation conditions;
* identify fields that are consistently unclear, missing, or require lookup time;
* refine the ground-truth definitions in Section 8 if ambiguities emerge.

Estimate total annotation load using:

```text
total time = (minutes per paper) × (number of papers in audited subset)
```

Include time for the second-reviewer overlap and adjudication. If the projected load exceeds what a single reviewer can sustain without quality degradation, either narrow the field set or plan for a second annotator before the main annotation begins. Do not make this decision after the annotation has started.

## Annotation form

For every extracted field, reviewers should mark:

* Correct
* Partially correct
* Incorrect
* Unsupported or hallucinated
* Missing from extraction
* Not reported in the paper
* Ambiguous

For every evidence quotation, reviewers should mark:

* quote exists on the stated page;
* quote supports the extracted value;
* quote only partially supports the value;
* quote does not support the value;
* page number is incorrect;
* quotation belongs to a cited work or background example rather than the current experiment.

For rationale, reviewers should mark:

* explicitly stated by the authors;
* reasonable inference but not explicitly stated;
* unsupported;
* incorrectly attributed.

---

# 8. Ground-truth definitions

## Correct extraction

An extraction is correct when its meaning matches the source paper and its evidence points to the correct text.

Minor formatting differences may be normalized:

* `EtOH` and `ethanol`;
* `4 h` and `4 hours`;
* `80 °C` and `80°C`.

## Partial extraction

An extraction is partial when it captures the main meaning but omits or alters an important component.

Example:

* paper reports “ethanol, reflux, 4 hours”;
* model extracts “ethanol for 4 hours” but misses reflux.

## Hallucination

Count an extracted field as hallucinated when it:

* does not appear in the source;
* is inferred without being labelled as inference;
* contradicts the source;
* is taken from another compound;
* is taken from a cited paper rather than the current experiment;
* invents a quantity, unit, catalyst, condition, or rationale;
* cites evidence that does not support the field.

## Omission

An omission occurs when a required or evaluated field is clearly reported in the paper but the system leaves it empty or fails to create the corresponding record.

---

# 9. Literature-extraction metrics

Calculate at minimum:

## Field-level accuracy

For each field:

* number correct;
* number partially correct;
* number incorrect;
* number hallucinated;
* number omitted;
* total applicable fields.

Report results for important fields separately:

* starting materials;
* quantities;
* ratios;
* solvent;
* temperature;
* time;
* catalyst or acid;
* workup;
* purification;
* recrystallization;
* yield;
* FTIR;
* rationale.

## Overall metrics

Report:

* exact field accuracy;
* relaxed accuracy including partial matches;
* hallucination rate;
* omission rate;
* evidence-page accuracy;
* evidence-support rate;
* compound-record accuracy;
* rationale-support rate.

Suggested formulas:

```text
Hallucination rate =
unsupported populated fields / all populated fields

Omission rate =
missed reported fields / all reportable ground-truth fields

Evidence-support rate =
fields with valid supporting evidence / populated factual fields
```

## Reviewer agreement

For independently reviewed records, report reviewer agreement.

Possible methods:

* raw percentage agreement;
* Cohen’s kappa for categorical decisions.

---

# 10. Baseline comparison

Include at least one simpler baseline.

## Minimum baseline

Run the same papers through a plain whole-document or large-context LLM prompt without:

* section classification;
* evidence validation;
* separated extraction stages.

**Baseline specification must be locked before any evaluation run.** Record and freeze:

* model ID and version (e.g. `gpt-4o-2024-11-20`);
* temperature and sampling parameters (e.g. `temperature=0`, `top_p=1`);
* random seed, where the API supports it;
* system-prompt text and user-prompt template.

These parameters must not change between the baseline run and the SynthAssist evaluation run. The comparison is architecture vs. prompt engineering — any difference in model version, temperature, or prompt structure confounds the result.

Compare this baseline with SynthAssist using:

* field accuracy;
* hallucination rate;
* omission rate;
* evidence-support rate;
* processing cost;
* processing time.

The purpose is to show whether the SynthAssist architecture adds value beyond asking an LLM to summarize a paper.

If resources allow, add a second baseline using structured output but without evidence requirements.

---

# 11. Procedure-selection stage

After extraction and human audit, select a manageable number of literature-derived synthesis procedures for laboratory testing.

## Recommended number

Select approximately 4–8 procedures or condition sets.

The exact number depends on:

* reagent availability;
* laboratory time;
* cost;
* safety;
* degree of difference between procedures.

## Selection criteria

Rank procedures using:

* structural similarity of starting materials;
* reaction-type similarity;
* relevance to aminoquinoline–chromone condensation;
* stoichiometric similarity;
* solvent relevance;
* temperature and time;
* catalyst or acid;
* purification method;
* crystallization method;
* available reagents and equipment;
* completeness and confidence of the extracted procedure.

## Human approval

The system may rank procedures, but a trained chemist must approve:

* chemical feasibility;
* safety;
* reagent availability;
* interpretation of ambiguous procedures;
* any required scaling calculations.

Save the original extracted method and the final laboratory-adapted method separately.

Any adaptation must be documented.

Examples:

* scale reduction;
* solvent-volume adjustment;
* equipment substitution;
* altered vessel size;
* unavailable catalyst replacement.

Adapted conditions should not be represented as exact reproductions of the literature procedure.

---

# 12. Experimental design

## Experimental groups

Include:

### Reference condition

The researcher’s original successful condition that produced the confirmed pure crystal.

### Literature-derived conditions

Approximately 4–8 selected synthesis conditions.

### Starting-material references

Collect FTIR spectra for the relevant starting materials when available.

These help identify incomplete reaction or residual reagents.

### Optional blank or failed-condition reference

Include a previously failed or clearly unsuitable synthesis product if available. This provides a useful negative comparison.

## Replicates

Recommended minimum:

* pure-crystal FTIR reference: at least three repeat measurements or independently prepared subsamples;
* original successful synthesis: preferably two or more batches;
* literature-derived conditions: preferably duplicate experiments where resources allow.

If only one experimental run per condition is possible, state this clearly as a proof-of-concept limitation.

## Standardization

Keep non-investigated factors as consistent as possible:

* reaction scale;
* reagent source and purity;
* vessel type;
* heating equipment;
* mixing method;
* workup equipment;
* drying procedure;
* FTIR sample preparation;
* storage time before FTIR measurement.

Record all deviations.

## Batch record

Create a structured record for every synthesis:

* batch ID;
* procedure source;
* synthesis-record ID;
* reagent lot or source;
* exact masses and volumes;
* calculated mmol;
* molar ratio;
* solvent;
* temperature;
* reaction time;
* observations over time;
* precipitation or crystallization behavior;
* workup;
* purification;
* drying;
* isolated mass;
* yield, when calculable;
* powder color and appearance;
* FTIR filename;
* deviations;
* operator notes.

---

# 13. FTIR data collection

Use the same FTIR method for:

* pure-crystal reference;
* starting materials;
* original-condition powders;
* literature-derived-condition powders.

Standardize and report:

* instrument model;
* ATR or transmission mode;
* spectral range;
* resolution;
* number of scans;
* background collection;
* sample preparation;
* pressure or contact procedure where relevant;
* preprocessing applied.

Do not compare spectra collected under substantially different processing pipelines without documenting the differences.

Store:

* raw exported spectrum;
* processed spectrum;
* detected peak list;
* metadata;
* batch ID.

---

# 14. FTIR comparison

Use two complementary approaches.

## Diagnostic-peak comparison

Compare important bands such as:

* expected imine-region band;
* chromone carbonyl-region band;
* amine-related bands;
* aldehyde-related bands;
* aromatic-region bands;
* other bands identified from the confirmed crystal.

For each sample, record:

* matched diagnostic peaks;
* peak shifts;
* missing expected peaks;
* unexpected strong peaks;
* possible residual starting-material peaks.

The final assignments must be reviewed by a chemist.

## Whole-spectrum comparison

Preprocess all spectra consistently using a documented pipeline, such as:

1. common spectral range;
2. baseline correction;
3. optional smoothing;
4. normalization;
5. interpolation onto a shared wavenumber grid.

Calculate one or more similarity metrics:

* cosine similarity;
* Pearson correlation;
* spectral angle;
* mean absolute spectral difference.

Do not choose the final metric after seeing which method gives the most favorable results. Define the primary metric before final analysis.

## Suggested primary endpoint

Use:

> Whole-spectrum cosine similarity between each powder and the confirmed pure-crystal reference after standardized preprocessing.

Use diagnostic-peak agreement as a supporting chemical interpretation.

---

# 15. Experimental outcome categories

Classify each powder conservatively.

## High FTIR similarity

* strong whole-spectrum similarity;
* expected diagnostic bands present;
* no major starting-material bands;
* no major unexplained features.

## Moderate FTIR similarity

* most diagnostic bands present;
* moderate spectral differences;
* possible impurity or incomplete reaction.

## Low FTIR similarity

* important bands missing;
* strong starting-material bands remain;
* poor whole-spectrum similarity.

## Inconclusive

* poor signal;
* sample contamination;
* insufficient material;
* inconsistent replicate spectra.

Do not call a powder “the same crystal phase” based only on FTIR.

Use language such as:

* spectroscopically consistent with the reference;
* high FTIR similarity;
* probable formation of the target compound;
* requires further structural confirmation.

---

# 16. Role of pXRD

pXRD is not required for the simplified primary study.

It may be included as:

* confirmatory analysis for the best-matching powder;
* supporting evidence for the pure-crystal reference;
* future work.

If pXRD is not performed on all samples, do not frame the study as crystal-phase reproduction.

---

# 17. Required repository additions

Implement the following components.

## Annotation and audit

```text
benchmark/
├── papers_manifest.csv
├── validation_sample.csv
├── annotations/
├── reviewer_guidelines.md
├── disagreements.csv
└── metrics/
```

## New schemas

Create schemas for:

* human-validated extraction;
* field-level review result;
* evidence-review result;
* experimental batch;
* FTIR spectrum metadata;
* FTIR comparison result;
* procedure-ranking result.

## New workflows

Add workflows for:

1. generating the random validation sample;
2. exporting extracted records into an annotation-friendly format;
3. importing human annotations;
4. calculating extraction metrics;
5. ranking candidate procedures;
6. registering experimental batches;
7. importing FTIR files;
8. preprocessing spectra;
9. comparing spectra with the reference;
10. generating manuscript-ready tables.

## Suggested package structure

```text
src/chemxai_literature/
├── annotation/
│   ├── sampling.py
│   ├── audit_export.py
│   ├── audit_import.py
│   └── metrics.py
├── experiments/
│   ├── batch_registry.py
│   ├── procedure_ranking.py
│   └── schemas.py
├── spectra/
│   ├── ftir_loader.py
│   ├── preprocessing.py
│   ├── peak_detection.py
│   ├── similarity.py
│   └── reporting.py
└── evaluation/
    ├── extraction_evaluation.py
    ├── baseline_evaluation.py
    └── experiment_evaluation.py
```

---

# 18. Software validation requirements

Add tests for:

* random sampling reproducibility;
* annotation import and export;
* calculation of accuracy and hallucination metrics;
* evidence quote verification;
* incorrect page detection;
* ambiguous compound linking;
* baseline execution;
* procedure ranking;
* batch-record validation;
* FTIR file loading;
* preprocessing consistency;
* identical-spectrum similarity;
* clearly different-spectrum behavior;
* missing or malformed spectra;
* report generation.

Mock all external LLM calls in automated tests.

Save exact model and prompt versions for every experimental run.

---

# 19. Data freeze points

Use formal freeze points.

## Freeze 0: Success thresholds and primary endpoints

Define numeric targets before Phase 1 begins. Do not leave these undefined.

Suggested minimum thresholds (adjust to dataset characteristics, but set them before data collection):

* hallucination rate: below 15% of populated factual fields;
* exact field accuracy: above 60% across critical fields (reagents, quantities, solvent, temperature, time);
* evidence-support rate: above 70% of populated factual fields have a valid supporting quotation;
* FTIR cosine similarity for at least one literature-derived condition: above 0.90 relative to the confirmed pure-crystal reference;
* inter-rater kappa on pre-adjudication labels: above 0.60 (substantial agreement).

State these thresholds in a freeze record before the corpus is assembled. If results fall below these thresholds, the manuscript must describe this plainly and explain the shortfall rather than quietly raising the bar.

## Freeze 1: Literature corpus

After screening, freeze the included paper list.

## Freeze 2: Extraction prompts

After development testing, freeze the prompt version before evaluating the random human-validation subset.

## Freeze 3: Validation sample

Generate the random sample once using a saved seed.

## Freeze 4: Procedure-selection criteria

Define ranking rules before selecting laboratory procedures.

## Freeze 5: FTIR analysis pipeline

Define preprocessing and the primary similarity metric before comparing all final samples.

These freezes reduce accidental cherry-picking.

---

# 20. Statistical and analytical plan

## Extraction analysis

Report:

* counts and percentages;
* field-level accuracy;
* hallucination rate;
* omission rate;
* evidence accuracy;
* reviewer agreement;
* comparison with the baseline.

## Experimental analysis

For each condition, report:

* isolated product amount;
* yield when available;
* observations;
* FTIR similarity score;
* diagnostic-peak agreement;
* rank relative to other conditions;
* difference from the reference condition.

If replicate experiments are available, report:

* mean similarity;
* standard deviation or range;
* consistency between replicates.

Avoid inferential statistics when the number of experimental batches is too small. Present the work honestly as a proof-of-concept if necessary.

---

# 21. Success criteria

The project may proceed to manuscript drafting when all of the following are complete:

## Software

* extraction pipeline runs end to end;
* outputs include evidence quotations and pages;
* repository tests pass;
* prompts and models are versioned;
* baseline pipeline is available.

## Human validation

* random validation subset is generated;
* annotations are completed;
* hallucination rate is calculated;
* evidence accuracy is calculated;
* important error types are documented;
* reviewer agreement is available for the double-reviewed subset.

## Experimental work

* pure-crystal FTIR reference is established;
* original successful condition is documented;
* selected literature-derived conditions are performed;
* powder FTIR spectra are collected consistently;
* comparison metrics are calculated;
* results are chemically interpreted;
* unsuccessful and inconclusive experiments are retained.

## Reproducibility

* code release is tagged;
* manuscript results can be regenerated from scripts;
* raw and processed FTIR data are preserved;
* experimental batch records are complete;
* exclusions and deviations are documented.

---

# 22. Expected manuscript structure

## Title

Possible working title:

**SynthAssist: Evidence-Grounded Extraction of Synthesis Procedures with Experimental Validation Using FTIR Similarity**

Alternative:

**From Literature to Laboratory: Human-Validated LLM Extraction of Synthesis Conditions and FTIR-Based Experimental Evaluation**

## Abstract

Cover:

* problem;
* SynthAssist workflow;
* human validation;
* hallucination analysis;
* laboratory synthesis;
* FTIR comparison;
* main findings;
* limitations.

## 1. Introduction

Explain:

* difficulty of extracting experimental conditions from chemistry literature;
* risks of LLM hallucination;
* importance of evidence-grounded extraction;
* gap between information extraction and laboratory usefulness;
* study objectives.

## 2. Methods

Include:

* system architecture;
* literature selection;
* extraction schemas;
* evidence grounding;
* random human-validation protocol;
* ground-truth definitions;
* baseline;
* procedure ranking;
* laboratory synthesis;
* FTIR collection;
* FTIR preprocessing;
* similarity metrics;
* analysis plan.

## 3. Results

Include:

* literature-corpus characteristics;
* extraction accuracy;
* hallucination and omission rates;
* evidence accuracy;
* reviewer agreement;
* baseline comparison;
* selected procedures;
* experimental observations;
* FTIR similarity results;
* diagnostic-peak analysis;
* failed or inconclusive experiments.

## 4. Discussion

Discuss:

* whether extraction was reliable;
* common hallucination types;
* usefulness of evidence quotations;
* whether extracted methods transferred successfully to the laboratory;
* interpretation of FTIR similarities and differences;
* limitations of FTIR-only validation;
* limitations of the dataset and number of experiments;
* future use of pXRD and additional characterization.

## 5. Conclusion

State only what the data support.

## Data and software availability

Include:

* repository release;
* prompt versions;
* model information;
* annotations;
* evaluation scripts;
* experimental metadata;
* raw and processed FTIR files where permitted.

---

# 23. Figures

Prepare the following figures.

## Figure 1: Overall workflow

```text
Literature
→ SynthAssist extraction
→ human validation
→ procedure selection
→ synthesis
→ FTIR
→ reference comparison
```

## Figure 2: Evidence-grounded extraction example

Show:

* paper text;
* extracted fields;
* page number;
* supporting quotation.

## Figure 3: Extraction-validation results

Show field-level accuracy, hallucination, omission, and evidence accuracy.

## Figure 4: Experimental-condition matrix

Show the major differences among tested procedures.

## Figure 5: FTIR overlays

Show:

* pure-crystal reference;
* original-condition powder;
* best literature-derived powder;
* low-similarity powder;
* relevant starting materials.

## Figure 6: FTIR similarity ranking

Plot similarity score for every experimental condition.

---

# 24. Tables

## Table 1: Literature-corpus summary

Include paper count, procedure count, compound count, and rationale availability.

## Table 2: Extraction-validation results

Include accuracy and hallucination by field.

## Table 3: Error taxonomy

Include:

* invented condition;
* wrong compound;
* incorrect page;
* unsupported rationale;
* missed field;
* general-procedure confusion;
* table-parsing error.

## Table 4: Tested synthesis conditions

Include:

* procedure source;
* reagents;
* ratio;
* solvent;
* temperature;
* time;
* catalyst;
* workup;
* purification;
* deviations.

## Table 5: Experimental outcomes

Include:

* batch ID;
* appearance;
* isolated mass;
* yield;
* FTIR similarity;
* diagnostic matches;
* interpretation.

---

# 25. Error analysis

Do not report only aggregate metrics.

Categorize extraction errors into:

* compound-label confusion;
* wrong procedure attribution;
* general procedure merged with compound-specific procedure;
* table-reading failure;
* missing unit;
* incorrect numerical value;
* invented catalyst or solvent;
* author rationale confused with model inference;
* incorrect supporting quotation;
* incorrect page;
* information copied from references;
* missed procedure.

Categorize experimental failure into:

* no reaction;
* incomplete reaction;
* oil or amorphous product;
* insufficient powder;
* residual starting material;
* purification failure;
* poor FTIR quality;
* possible alternate product;
* unexplained outcome.

---

# 26. Work phases

## Phase 1: Repository stabilization and study prerequisites

* fix packaging and MCP issues;
* add missing tests;
* validate end-to-end execution;
* add evidence-verification logic;
* add explicit schema and pipeline versions;
* **IRB or ethics review**: determine whether an IRB submission is required. Even in a teaching lab, document the determination in writing. If review is not required, record the reason. If it is required, obtain approval before collecting human-subject annotation data;
* **reagent sourcing and cost estimate**: confirm availability and approximate cost of reagents for all candidate procedures before committing to the experimental matrix;
* **lab-safety sign-off**: conduct a documented hazard review for all planned syntheses. Record any special handling requirements, PPE, or waste-disposal procedures. Obtain supervisor sign-off before proceeding to Phase 5;
* **time estimate**: Phase 1 through manuscript submission realistically requires 4–9 months depending on annotation workload, equipment access, and reagent lead times. Build a written timeline with phase-level milestones before starting Phase 2.

## Phase 2: Literature corpus

* define search and selection criteria;
* collect papers;
* create corpus manifest;
* extract all papers;
* resolve parsing failures.

## Phase 3: Human validation

* write reviewer guidelines;
* generate random validation sample;
* conduct annotation;
* adjudicate disagreements;
* calculate metrics;
* perform error analysis.

## Phase 4: Procedure ranking

* define selection rules;
* rank relevant methods;
* obtain chemist approval;
* freeze the selected experimental matrix.

## Phase 5: Laboratory experiments

* establish the pure-crystal FTIR reference;
* repeat the original condition;
* execute literature-derived procedures;
* preserve all outcomes;
* collect FTIR under standardized conditions.

## Phase 6: FTIR analysis

* preprocess spectra;
* calculate primary similarity metric;
* inspect diagnostic peaks;
* rank outcomes;
* perform sensitivity checks.

## Phase 7: Manuscript

* generate figures and tables;
* write Methods first;
* write Results from frozen outputs;
* complete Discussion and limitations;
* release code and data;
* select journal based on the final experimental depth.

## Phase priority gates

Phase dependencies that must be satisfied cleanly before advancing:

* **Phase 1 must complete cleanly before the corpus freeze (Freeze 1).** Do not begin assembling the literature corpus until packaging, end-to-end execution, ethics documentation, reagent sourcing, and lab-safety sign-off are all resolved. A partially functional repository invalidates downstream reproducibility.
* **Phase 3 must include the pilot annotation (1–2 papers) before full annotation begins.** Use the pilot to calibrate reviewer effort, confirm ground-truth definitions, and identify field ambiguities. Full annotation without a pilot risks inconsistent labels and wasted reviewer time.
* **Phase 5 reference FTIR must be stable (at least 3 replicates with acceptable within-replicate agreement) before any literature-derived powder is compared against it.** An unstable or poorly characterized reference invalidates all similarity scores.

---

# 27. Agent operating rules

The implementation agent must:

1. Preserve the simplified project scope.
2. Prioritize validation over new agent features.
3. Never alter frozen prompts or analysis rules without creating a new version.
4. Never discard failed extraction or failed experiments.
5. Keep raw and processed data separate.
6. Ensure all reported manuscript values are generated from scripts.
7. Label human corrections explicitly.
8. Prevent human-corrected records from being confused with original LLM output.
9. Treat rationale extraction more strictly than ordinary condition extraction.
10. Never claim product identity or phase identity from FTIR alone.
11. Maintain traceability from every manuscript result to its source paper, annotation, batch, or spectrum.
12. Produce a progress checklist for each work phase.

---

# 28. Final deliverables

The completed project should contain:

```text
paper-project/
├── corpus/
│   ├── manifest.csv
│   └── screening_log.csv
├── benchmark/
│   ├── validation_sample.csv
│   ├── annotations/
│   ├── reviewer_guidelines.md
│   └── metrics/
├── experiments/
│   ├── procedures/
│   ├── batches/
│   ├── observations/
│   └── results.csv
├── spectra/
│   ├── raw/
│   ├── processed/
│   ├── peak_lists/
│   └── comparisons/
├── analysis/
│   ├── extraction_metrics/
│   ├── baseline_results/
│   ├── ftir_results/
│   └── figures/
├── manuscript/
│   ├── manuscript.md
│   ├── figures/
│   ├── tables/
│   └── supplementary_information.md
└── reproducibility/
    ├── environment.yml or lockfile
    ├── run_all.sh
    └── release_manifest.json
```

The final publication package must demonstrate both:

1. that SynthAssist extracts chemistry information with a measured and disclosed hallucination rate; and
2. that at least some extracted literature procedures were tested experimentally and evaluated against a confirmed pure-crystal FTIR reference.

---

# 29. Risk mitigation

## Annotation burnout

**Risk:** the annotation form has too many fields, or the audited subset is too large for one reviewer to sustain quality.

**Mitigation:**
* use the pilot annotation (Section 7) to measure actual effort per paper before committing to the full load;
* if projected time exceeds what one reviewer can sustain, either narrow the evaluated field set to the most critical fields (reagents, quantities, solvent, temperature, yield, evidence) or recruit a second annotator before the main annotation begins;
* do not reduce the audited sample size after annotation has started — this invalidates the pre-registered coverage.

## Reference FTIR drift

**Risk:** the pure-crystal FTIR reference shifts between measurement sessions, making cross-session comparisons unreliable.

**Mitigation:**
* collect all reference measurements in the same session where possible;
* if spread across sessions, include an internal consistency standard or re-measure one previously measured sample to flag instrument drift;
* build a scheduled replicate plan: measure the pure-crystal reference at least at the start of each measurement session and at the end of the experimental campaign;
* report within-replicate agreement alongside the final similarity scores.

## Reagent unavailability

**Risk:** a reagent required for a selected literature procedure is unavailable or has an unacceptable lead time.

**Mitigation:**
* complete the reagent-sourcing check during Phase 1 (before committing to any procedure in the experimental matrix);
* identify one acceptable substitute reagent or supplier for each critical reagent at the sourcing stage;
* if a reagent cannot be sourced in time, replace the affected procedure with the next-ranked alternative from Phase 4 rather than delaying the experimental campaign;
* document any substitution and its rationale in the batch record.
