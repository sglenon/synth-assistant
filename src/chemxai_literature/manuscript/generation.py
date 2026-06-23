"""Manuscript section generation from frozen experimental data.

All functions return plain Markdown strings suitable for inclusion in the
final manuscript document.
"""

from __future__ import annotations

from typing import Any


def generate_methods(config: dict[str, Any]) -> str:
    """Generate the Methods section from frozen infrastructure metadata.

    Builds a complete Methods section covering versioning, baseline
    parameters, human-validation protocol, and FTIR preprocessing.

    Parameters
    ----------
    config:
        Dictionary containing infrastructure metadata keys:
        - ``code_version``: software version tag
        - ``model_name``: LLM model identifier
        - ``model_version``: LLM model version string
        - ``prompt_version``: prompt registry version
        - ``baseline_temperature``: extraction temperature parameter
        - ``baseline_max_tokens``: maximum token budget
        - ``validation_sample_size``: number of records annotated
        - ``validation_fields``: list of fields reviewed by human annotators
        - ``ftir_preprocessing``: dict with keys ``smoothing``, ``baseline_correction``,
          ``normalization_range``, ``similarity_metric``

    Returns
    -------
    str
        Markdown-formatted Methods section.
    """
    code_version = config.get("code_version", "N/A")
    model_name = config.get("model_name", "N/A")
    model_version = config.get("model_version", "N/A")
    prompt_version = config.get("prompt_version", "N/A")
    baseline_temperature = config.get("baseline_temperature", 0.0)
    baseline_max_tokens = config.get("baseline_max_tokens", 4096)
    validation_sample_size = config.get("validation_sample_size", "N/A")
    validation_fields = config.get("validation_fields", [])
    ftir = config.get("ftir_preprocessing", {})
    ftir_smoothing = ftir.get("smoothing", "Savitzky-Golay (window=11, poly=3)")
    ftir_baseline = ftir.get("baseline_correction", "asymmetric least squares")
    ftir_norm_range = ftir.get("normalization_range", "400–4000 cm⁻¹")
    ftir_similarity = ftir.get("similarity_metric", "cosine similarity")

    validation_fields_str = (
        ", ".join(validation_fields) if validation_fields else "solvent, temperature, time, yield"
    )

    return f"""\
## Methods

### Literature Extraction Pipeline

Synthesis procedures were extracted from peer-reviewed publications using a
large language model (LLM)-based pipeline. All extraction runs were performed
with a frozen software stack (code version: `{code_version}`) to ensure
reproducibility. The LLM backbone was **{model_name}** (version `{model_version}`)
accessed via the OpenAI API. Prompt templates were versioned using an internal
prompt registry (version `{prompt_version}`).

Baseline extraction parameters were fixed prior to data collection:
temperature = {baseline_temperature}, maximum output tokens = {baseline_max_tokens}.
No parameter sweeps were performed after corpus ingestion began.

### Human Validation Protocol

A stratified random sample of {validation_sample_size} extraction records was
selected for manual annotation. Each record was reviewed by a domain-expert
chemist who assessed the following fields: {validation_fields_str}.
Reviewers classified each extracted value as correct, incorrect, or
not-assessable (insufficient evidence in source text). Inter-rater agreement
was measured using Cohen's kappa on a 10% double-annotated subset.

### FTIR Preprocessing

Raw FTIR spectra were preprocessed using the following fixed pipeline:
1. **Smoothing**: {ftir_smoothing}
2. **Baseline correction**: {ftir_baseline}
3. **Spectral range**: {ftir_norm_range} (consistent with literature standards)
4. **Similarity metric**: {ftir_similarity} computed over the full preprocessed range

Preprocessing parameters were frozen before experimental spectra were
collected and were not adjusted post-hoc.
"""


def generate_results(
    metrics: dict[str, Any],
    ftir_results: dict[str, Any],
    experimental_batches: list[dict[str, Any]],
) -> str:
    """Generate the Results section from frozen metrics and batch records.

    Parameters
    ----------
    metrics:
        Validation metrics dict containing:
        - ``accuracy``: overall field accuracy (0–1)
        - ``hallucination_rate``: fraction of hallucinated values
        - ``omission_rate``: fraction of omitted values
        - ``field_accuracy``: dict mapping field name → accuracy
        - ``sample_size``: total records reviewed
    ftir_results:
        FTIR analysis results containing:
        - ``best_match``: identifier of highest-similarity sample
        - ``worst_match``: identifier of lowest-similarity sample
        - ``mean_similarity``: mean cosine similarity across all samples
        - ``scores``: dict mapping sample ID → similarity score
    experimental_batches:
        List of batch record dicts, each with keys ``batch_id``, ``compound``,
        ``yield_percent``, ``appearance``.

    Returns
    -------
    str
        Markdown-formatted Results section.
    """
    accuracy = metrics.get("accuracy", 0.0)
    hallucination_rate = metrics.get("hallucination_rate", 0.0)
    omission_rate = metrics.get("omission_rate", 0.0)
    sample_size = metrics.get("sample_size", 0)
    field_accuracy = metrics.get("field_accuracy", {})

    best_match = ftir_results.get("best_match", "N/A")
    worst_match = ftir_results.get("worst_match", "N/A")
    mean_similarity = ftir_results.get("mean_similarity", 0.0)

    n_batches = len(experimental_batches)
    batch_ids = [b.get("batch_id", "?") for b in experimental_batches]
    batch_list = ", ".join(batch_ids) if batch_ids else "none"

    field_rows = ""
    for field, acc in field_accuracy.items():
        field_rows += f"| {field} | {acc:.1%} |\n"

    return f"""\
## Results

### Extraction Validation

Manual review of {sample_size} stratified records yielded an overall field
accuracy of **{accuracy:.1%}**. The hallucination rate (extraction of values
absent from the source text) was {hallucination_rate:.1%}, and the omission
rate (failure to extract an available value) was {omission_rate:.1%}.

Per-field accuracy is summarised below (see also Table 2):

| Field | Accuracy |
|-------|----------|
{field_rows}

### Experimental Synthesis

A total of {n_batches} synthesis batches ({batch_list}) were conducted
following conditions extracted by the pipeline. Experimental outcomes are
reported in Table 5.

### FTIR Spectral Analysis

FTIR spectra were collected for all experimental batches and compared against
a reference spectrum using cosine similarity. The mean similarity across all
batches was **{mean_similarity:.3f}**. The closest match to the reference was
**{best_match}** and the least similar was **{worst_match}** (see Figure 5 and
Figure 6).
"""


def generate_discussion(
    extraction_results: dict[str, Any],
    experimental_results: dict[str, Any],
) -> str:
    """Generate a Discussion section template with chemist interpretation placeholders.

    Parameters
    ----------
    extraction_results:
        Summary dict from the extraction validation step, containing keys
        ``accuracy``, ``common_error_types``, ``critical_field_accuracy``.
    experimental_results:
        Summary dict from the experimental phase, containing keys
        ``successful_batches``, ``failed_batches``, ``best_yield``,
        ``interpretation_notes``.

    Returns
    -------
    str
        Markdown-formatted Discussion section with placeholder annotations.
    """
    accuracy = extraction_results.get("accuracy", 0.0)
    common_errors = extraction_results.get("common_error_types", [])
    critical_accuracy = extraction_results.get("critical_field_accuracy", 0.0)
    successful_batches = experimental_results.get("successful_batches", 0)
    failed_batches = experimental_results.get("failed_batches", 0)
    best_yield = experimental_results.get("best_yield", "N/A")
    interpretation_notes = experimental_results.get("interpretation_notes", "")

    error_list = "\n".join(f"- {e}" for e in common_errors) if common_errors else "- [TODO: list common error types]"

    return f"""\
## Discussion

### Pipeline Performance

The LLM-based extraction pipeline achieved {accuracy:.1%} overall accuracy
across the reviewed sample. Critical synthesis fields (solvent, temperature,
reaction time) attained {critical_accuracy:.1%} accuracy, indicating that the
pipeline reliably captures the parameters most consequential for experimental
replication.

The most frequently observed error categories were:

{error_list}

[TODO: chemist interpretation — discuss implications of error patterns for
downstream experimental reliability]

### Experimental Validation

Of {successful_batches + failed_batches} synthesis batches attempted,
{successful_batches} yielded product as assessed by TLC and FTIR.
The highest yield observed was {best_yield}%.

{interpretation_notes if interpretation_notes else "[TODO: chemist interpretation — discuss reaction outcomes, yield variability, and structural confirmation by FTIR]"}

### FTIR as a Validation Metric

Cosine similarity of FTIR spectra provides an objective, instrument-independent
measure of structural fidelity relative to literature-reported reference spectra.

[TODO: chemist interpretation — comment on the adequacy of cosine similarity
for this compound class, and highlight any spectral features that distinguish
successful from unsuccessful batches]

### Limitations and Future Work

[TODO: discuss scope limitations — corpus size, compound class specificity,
reliance on single annotator for most records, FTIR as a partial characterisation]
"""


def generate_abstract(keywords: list[str]) -> str:
    """Generate an Abstract template pulling from Methods and Results content.

    Parameters
    ----------
    keywords:
        List of keyword strings to include in the keywords line.

    Returns
    -------
    str
        Markdown-formatted Abstract section with placeholder annotations.
    """
    keywords_str = "; ".join(keywords) if keywords else "[TODO: keywords]"

    return f"""\
## Abstract

[TODO: complete abstract — suggested structure below]

**Background**: Automated extraction of synthesis procedures from chemical
literature promises to accelerate experimental replication but requires
rigorous validation against human expert judgement.

**Methods**: We developed an LLM-based pipeline for structured extraction of
synthesis parameters from peer-reviewed publications. Extraction accuracy was
evaluated by expert annotation of a stratified random sample. Extracted
conditions were tested experimentally and products characterised by FTIR
spectroscopy.

**Results**: [TODO: insert key accuracy, yield, and FTIR similarity figures
from the Results section]

**Conclusions**: [TODO: state principal conclusion — does the pipeline support
reliable experimental replication?]

**Keywords**: {keywords_str}
"""
