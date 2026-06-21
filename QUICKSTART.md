# Quickstart

## 1. Install

```bash
make setup
make init
```

`make setup` creates the virtual environment and installs dependencies.
`make init` creates the `input/`, `output/`, and `data/` folders. These are **gitignored** and must be created locally on every machine.

After `make init` you will have:

```text
input/
├── papers/                ← drop PDF files here
├── research-topic/
│   └── topic.md           ← edit this to describe your research area
└── experimental-results/  ← place experiment JSON files here (e.g. s31.json)

output/
├── runs/                  ← immutable per-run archives
└── latest/                ← refreshed after each successful run

data/
└── literature.sqlite      ← cumulative database across all runs
```

> Re-run `make init` (or `chemxai-lit init`) whenever you clone the repository on a new machine.

## 2. Configure

Add your OpenAI API key to `.env`:

```
OPENAI_API_KEY=sk-...
```

## 3. Add your papers

Drop PDF files into `input/papers/`.

Edit the research topic in `input/research-topic/topic.md` to match your area of interest.

## 4. Run

**Full pipeline in one command:**

```bash
make run
```

Or step by step:

```bash
make extract   # parse PDFs → extract synthesis/characterization/rationale
make compare   # compare your experiment against literature
make optimize  # suggest next experiments based on comparison
```

## 5. Find your outputs

| Path | Contents |
|------|----------|
| `output/latest/` | Results from the most recent run |
| `output/runs/<run_id>/` | Immutable per-run archives |
| `data/literature.sqlite` | SQLite database of all extracted records |

## Customizing inputs

Edit your experiment file before running `make compare`:

```
input/experimental-results/example_experiment.json
```

Key fields: `compound_name`, `starting_materials`, `solvent`, `temperature`, `reaction_time`, `workup`, `purification`, `observations`.

## Override defaults

```bash
make extract  PAPERS_DIR=input/my-batch
make compare  EXPERIMENT=input/experimental-results/s32.json
make optimize COMPARISON=output/comparisons/my_comparison.json
```

## Other commands

```bash
make test    # run test suite
make lint    # check code style
make clean   # remove venv and all generated outputs
make help    # list all targets
```
