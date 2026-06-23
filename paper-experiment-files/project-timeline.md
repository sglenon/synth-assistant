# Project Timeline

**Project**: SynthAssist — Automated Extraction of Synthesis Conditions from Chemistry Literature  
**Prepared**: 2026-06-24  
**Overall duration estimate**: 4–9 months from Phase 1 start to manuscript submission

> **Note**: Actual schedule depends on equipment access (FTIR instrument availability), reagent lead times, and reviewer scheduling. The range reflects a best-case scenario (well-resourced lab, one dedicated annotator, fast reagent delivery) vs. a realistic-worst-case scenario (part-time work, equipment contention, reviewer delays). Use this document as a planning baseline, not a commitment.

---

## Phase Summary

| Phase | Description | Estimated Effort | Dependency |
|---|---|---|---|
| 0 | Freeze 0 — success thresholds | 1–2 hours | None |
| 1 | Repository stabilization & study prerequisites | 40–60 hours | Phase 0 complete |
| 2 | Literature corpus assembly | 30–50 hours | Phase 1 complete (Freeze 1) |
| 3 | Human validation with pilot | 100–150 hours | Phase 2 complete; corpus frozen |
| 4 | Procedure ranking | 20–30 hours | Phase 3 complete |
| 5 | Lab experiments (synthesis + FTIR) | 60–100 hours | Phase 4 complete; reagents on hand |
| 6 | FTIR analysis and similarity scoring | 30–40 hours | Phase 5 reference FTIR stable |
| 7 | Manuscript writing and submission | 40–60 hours | Phases 5 and 6 complete |

**Total estimated effort**: 321–492 hours across all phases (excluding Phase 0).

---

## Phase-Level Milestones

### Phase 0: Freeze 0 — Success Thresholds (1–2 hours)

**Goal**: Lock numeric success criteria before any data collection.

Milestones:
- [ ] Success thresholds documented and signed off by PI
- [ ] Baseline LLM parameters recorded (model ID, temperature, seed, prompt version)
- [ ] All team members acknowledge thresholds in writing

**Calendar estimate**: 1 day. Must complete before Phase 1.

---

### Phase 1: Repository Stabilization & Study Prerequisites (40–60 hours)

**Goal**: Pipeline runs cleanly end-to-end; ethics, safety, reagent, and timeline docs finalized.

Milestones:
- [ ] End-to-end extraction pipeline validated on 2–3 test PDFs
- [ ] Prompt and model versions locked (prompt registry and model config files)
- [ ] Database schema audited; validation columns added
- [ ] Test suite expanded and passing
- [ ] Ethics determination documented (this repo) and institutional acknowledgment obtained
- [ ] Reagent-sourcing table complete; fallback suppliers confirmed
- [ ] Lab safety sign-off signed by supervisor
- [ ] Project timeline written and acknowledged
- [ ] Freeze 1 baseline parameters document signed

**Calendar estimate**: 2–6 weeks depending on schedule density.  
**Buffer**: Allow extra week if institutional IRB acknowledgment process is slow.

**Critical gate**: Do not begin corpus assembly (Phase 2) until all Phase 1 items are checked off.

---

### Phase 2: Literature Corpus Assembly (30–50 hours)

**Goal**: Curate and freeze a 15–30 paper corpus; verify all PDFs parse cleanly.

Milestones:
- [ ] Literature search complete; screening log recorded
- [ ] 15–30 papers selected per inclusion/exclusion criteria
- [ ] All PDFs stored in `input/papers/`
- [ ] Corpus manifest CSV committed to version control
- [ ] Parser validation report: all papers parse successfully (or failures documented with mitigation)
- [ ] Corpus frozen (Freeze 2)

**Calendar estimate**: 2–5 weeks (largely driven by availability of papers and PDF parsing effort).  
**Buffer**: Allow extra week if access to paywalled journals requires interlibrary loan.

---

### Phase 3: Human Validation with Pilot (100–150 hours)

**Goal**: Validate extraction quality on a random sample; measure accuracy, hallucination, and inter-rater agreement.

Milestones:
- [ ] 3a. Pilot annotation complete (1–2 papers; time-per-paper recorded; field definitions refined)
- [ ] 3b. Random sample generated with fixed seed; frozen in version control (Freeze 3)
- [ ] 3c. Annotation spreadsheet/export generated; reviewer instructions finalized
- [ ] 3d. Primary annotation complete for all sampled records
- [ ] 3e. Inter-rater check complete (second annotator on ≥10% of records; kappa calculated)
- [ ] 3f. Accuracy, hallucination, omission, and evidence-support metrics calculated
- [ ] Decision gate passed: all metrics meet Freeze 0 thresholds, or shortfall documented with explanation

**Calendar estimate**: 6–14 weeks. This is the most human-intensive phase.  
**Buffer**: If annotation load exceeds single-annotator capacity after pilot (Step 3a), recruit second annotator before main annotation. Budget at least 2 extra weeks if second annotator requires onboarding.  
**Reviewer scheduling is the most common delay in this phase.** Set explicit deadlines and check in weekly.

---

### Phase 4: Procedure Ranking (20–30 hours)

**Goal**: Score and rank extracted literature procedures for experimental viability; select 4–8 procedures for lab work.

Milestones:
- [ ] Ranking criteria applied (procedure completeness, reagent availability, relevance to target reaction, feasibility)
- [ ] Top 4–8 procedures selected and documented
- [ ] Reagent availability confirmed for all selected procedures (cross-check against reagent-sourcing table)
- [ ] Any unavailable reagents: substitute procedure identified before proceeding
- [ ] Procedure-selection rationale documented in `paper-experiment-files/experiments/`

**Calendar estimate**: 1–2 weeks.  
**Dependency**: Cannot begin until Phase 3 is complete and validated extraction results are available.

---

### Phase 5: Laboratory Experiments (60–100 hours)

**Goal**: Execute 4–8 synthesis batches per selected procedures; collect FTIR spectra for all products.

Milestones:
- [ ] All reagents received and confirmed (check lot numbers against reagent-sourcing table)
- [ ] Reference synthesis (one known-good procedure) completed and FTIR collected
- [ ] Reference FTIR confirmed stable (spectrum reproducible; no anomalous bands)
- [ ] Experimental matrix executed: all 4–8 procedures synthesized at least once
- [ ] All batch records completed (batch ID, reagent lots, masses, yield, FTIR filename, deviations)
- [ ] Product purity assessed (FTIR, TLC, or NMR as available)
- [ ] FTIR spectra archived and filenames recorded in batch registry

**Calendar estimate**: 6–16 weeks. This is the critical-path phase; actual duration depends on equipment scheduling.  
**Buffer**: Build in 2–4 weeks for equipment downtime (instrument servicing, contention with other users), failed batches, and repeat runs. Reagent delays (see lead times in reagent-sourcing.csv) can add 1–3 weeks if not pre-ordered.  
**Important**: The reference FTIR must be finalized and declared stable before beginning similarity comparison in Phase 6. Do not start Phase 6 analysis on spectra that may still change.

**Dependency**: Phase 5 cannot begin until Phase 4 is complete and procedure selection is final. Starting Phase 5 before procedures are selected wastes reagents and lab time.

---

### Phase 6: FTIR Analysis and Similarity Scoring (30–40 hours)

**Goal**: Preprocess all spectra; compute cosine similarity between experimental batches and reference; determine which literature-derived conditions best match the reference.

Milestones:
- [ ] All spectra preprocessed (baseline correction, normalization, region selection)
- [ ] Cosine similarity computed for all experimental batches vs. reference spectrum
- [ ] Similarity scores recorded in results table
- [ ] At least one procedure meets the ≥0.90 cosine similarity threshold (or shortfall documented)
- [ ] Similarity analysis code committed and reproducible (fixed preprocessing parameters)
- [ ] Figures generated: similarity heatmap, representative spectra overlay

**Calendar estimate**: 2–4 weeks after Phase 5 reference FTIR is stable.  
**Dependency**: Phase 6 cannot begin until the reference FTIR (Phase 5) is stable and archived.

---

### Phase 7: Manuscript Writing and Submission (40–60 hours)

**Goal**: Write and submit the paper to a target venue.

Milestones:
- [ ] Outline and section assignments agreed
- [ ] Methods section drafted (extraction pipeline, annotation protocol, experimental procedures, FTIR analysis)
- [ ] Results section drafted (accuracy/hallucination metrics, procedure ranking, FTIR similarity results)
- [ ] Discussion and conclusion drafted
- [ ] All figures and tables finalized
- [ ] Internal review by co-authors complete
- [ ] Manuscript submitted to target journal or conference

**Calendar estimate**: 4–10 weeks depending on co-author availability and revision cycles.  
**Buffer**: Allow 2–3 extra weeks for reviewer scheduling (internal review) and formatting for the target venue.

---

## Dependency Chain

```
Phase 0 --> Phase 1 --> Phase 2 --> Phase 3 --> Phase 4 --> Phase 5 --> Phase 6 --> Phase 7
                                                                  ^
                                          (reagents must be on hand before Phase 5 starts)
```

- Phase 5 is the **critical path**: it is the longest phase and has hard external dependencies (equipment access, reagent lead times).
- Phase 5 reference FTIR must be **stable and archived** before Phase 6 similarity scoring begins. Running Phase 6 against a preliminary or unstable reference wastes analysis effort.
- Phase 3 annotation is the second-longest phase and the most likely to experience scheduling delays. Identify annotators before Phase 2 ends.

---

## Built-In Buffer Summary

| Risk | Buffer built into estimate |
|---|---|
| Reagent delays (1–3 week lead times) | Order all reagents at start of Phase 4; do not wait until Phase 5 start |
| Equipment downtime (FTIR, fume hood, instrument servicing) | 2–4 weeks buffer in Phase 5 calendar |
| Reviewer scheduling (annotation delays) | 2 weeks buffer in Phase 3 calendar; weekly check-ins recommended |
| Failed synthesis batches (low yield, impure product) | Plan for 1–2 repeat runs per procedure in Phase 5 effort estimate |
| Internal manuscript review delays | 2–3 weeks buffer in Phase 7 calendar |
| Institutional IRB acknowledgment | 1 week buffer in Phase 1 calendar |

---

## Total Calendar Range

| Scenario | Estimated wall-clock time |
|---|---|
| Best case (dedicated researcher, fast equipment access, no major delays) | 4–5 months |
| Realistic base case | 6–7 months |
| Realistic worst case (part-time, equipment contention, annotation delays) | 8–9 months |

Update this document at the end of each phase with actual duration vs. estimate, and propagate any slippage forward into the remaining phase estimates.
