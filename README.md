# ChemXAI Literature Extractor

This repository is an original clean-room implementation. It reuses architectural ideas, not proprietary source code.

A runnable MVP for converting chemistry papers into evidence-grounded records for:

- synthesis parameters
- characterization data
- author rationale
- chemistry-aware paper summaries
- SQLite and CSV literature tables

The pipeline is intentionally fixed and inspectable:

```text
PDF
→ page-aware PyMuPDF parsing
→ deterministic multi-label section classification
→ synthesis extraction
→ characterization extraction
→ rationale extraction
→ chemistry-aware summary
→ record linking
→ JSON / CSV / Markdown / SQLite
```

## 1. Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Put the API key in `.env`.

## 2. Initialize folders

`input/` and `output/` are excluded from version control. You must create them locally before running the pipeline.

Run the init command:

```bash
chemxai-lit init
```

This creates:

```text
input/
├── papers/               ← drop your PDF files here
├── research-topic/
│   └── topic.md          ← describe your research topic
└── experimental-results/ ← place your experiment JSON files here

output/
├── runs/                 ← one subdirectory per run, never overwritten
└── latest/               ← symlink to the most recent successful run

data/
└── literature.sqlite     ← cumulative SQLite database (also gitignored)
```

> **Note:** `input/`, `output/`, and `data/` are listed in `.gitignore`.
> They are never committed. Recreate them with `chemxai-lit init` (or `make init`) on each new machine.

## 3. Add a topic

Edit `input/research-topic/topic.md`, for example:

```markdown
Synthesis of new aminoquinoline-derived Schiff bases for optical detection of Cu(II).
Prioritize condensation conditions, donor atoms, metal selectivity, UV-Vis response,
fluorescence response, Job's plots, and reported limitations.
```

## 4. Add PDFs and run

```bash
chemxai-lit extract \
  --input-dir input/papers \
  --topic-file input/research-topic/topic.md
```

Or:

```bash
make extract
```

## 5. Outputs

Each run is immutable:

```text
output/runs/<run_id>/
├── parsed-papers/
├── raw-llm-output/
├── raw-synthesis-parameters/
├── raw-characterization-data/
├── raw-rationale-output/
├── raw-research-output/
├── synthesis-database/
│   ├── synthesis_parameters.json
│   └── synthesis_parameters.csv
├── run_manifest.json
└── errors.json
```

`output/latest/` is refreshed after a successful folder run.

The SQLite database is stored at:

```text
data/literature.sqlite
```

## 6. Compare your experiment

Create a JSON file such as:

```json
{
  "compound_name": "S31",
  "target_class": "aminoquinoline Schiff base",
  "starting_materials": ["aminoquinoline derivative", "aldehyde derivative"],
  "solvent": "ethanol",
  "temperature": "reflux",
  "reaction_time": "4 h",
  "catalyst_or_acid": null,
  "workup": "cooled and filtered",
  "purification": "recrystallization",
  "yield_percent": null,
  "observations": ["orange solid", "poor solubility"]
}
```

Run:

```bash
chemxai-lit compare --experiment-json input/experimental-results/s31.json
```

## 7. Propose next experiments

Use a comparison JSON produced by the previous command:

```bash
chemxai-lit optimize --comparison-json output/comparisons/<file>.json
```

Recommendations are constrained to the supplied literature records. They are hypotheses for
human review, not autonomous laboratory instructions.

## 8. Test

```bash
pytest -q
```

No test calls an external model.

## Current MVP boundaries

- Text-layer PDFs only. Pages with too little text are marked `ocr_required=true`.
- Tables are preserved only when PyMuPDF's text layer exposes them.
- Figures and reaction schemes are not interpreted yet.
- Compound linking uses normalized reported names plus a safe one-to-one fallback.
- The SQLite database is the system of record; embeddings are not required for the MVP.
