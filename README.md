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
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Put the API key in `.env`.

If `python3.12` is not available, use `python3.11`. Avoid `python3.14` here because
the pinned `PyMuPDF==1.24.1` dependency does not build cleanly on it.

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

## 3. Set a topic

Print or update the research topic without editing the file directly:

```bash
chemxai-lit topic                                    # print current topic
chemxai-lit topic "Synthesis of Schiff base ligands for Cu(II) detection"
```

Or edit `input/research-topic/topic.md` directly.

## 4. Add PDFs and run

Copy a PDF into the input folder from anywhere on disk:

```bash
chemxai-lit upload /path/to/paper.pdf
```

Then extract:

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

## 8. Claude Code / MCP integration

The package ships an MCP server that lets Claude Code (or any MCP client) drive the tool conversationally.

**Register the server** — add to `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "chemxai": {
      "command": "/path/to/synth-assistant/.venv/bin/chemxai-mcp",
      "env": {
        "CHEMXAI_ROOT": "/path/to/synth-assistant"
      }
    }
  }
}
```

Replace both paths with the absolute path to your local clone.

**Available tools** exposed over MCP:

| Tool | Description |
|------|-------------|
| `get_topic` / `set_topic` | Read or update the research topic |
| `upload_paper` / `list_papers` | Stage PDFs for extraction |
| `run_extract` | Run the 7-stage extraction pipeline |
| `run_compare` | Compare an experiment against literature |
| `run_optimize` | Generate ranked next-experiment recommendations |
| `query_literature` | Browse synthesis records from the database |
| `get_status` | Overview: topic, staged PDFs, DB record count, latest run |

Once registered, Claude Code can call these tools directly. For example:

> "Set the topic to Schiff base Cu(II) sensors, upload paper.pdf, then run extraction."

## 9. Test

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
