PYTHON      ?= $(shell command -v python3.12 || command -v python3.11 || command -v python3)
VENV        := .venv
BIN         := $(VENV)/bin
PAPERS_DIR  ?= input/papers
TOPIC_FILE  ?= input/research-topic/topic.md
EXPERIMENT  ?= input/experimental-results/example_experiment.json

# latest comparison JSON produced by `make compare`
COMPARISON  ?= $(shell ls -t output/comparisons/*.json 2>/dev/null | head -1)

.PHONY: help setup init extract compare optimize run test lint clean

help:
	@echo ""
	@echo "  make setup      — create venv and install dependencies"
	@echo "  make init       — create input/output/data folder structure"
	@echo ""
	@echo "  Using Python    — $(PYTHON)"
	@echo ""
	@echo "  make extract    — run full extraction pipeline on input/papers/"
	@echo "  make compare    — compare experiment JSON against literature"
	@echo "  make optimize   — suggest next experiments from latest comparison"
	@echo "  make run        — extract → compare → optimize in sequence"
	@echo ""
	@echo "  make test       — run test suite"
	@echo "  make lint       — run ruff linter"
	@echo "  make clean      — remove venv and generated outputs"
	@echo ""
	@echo "  Override defaults:"
	@echo "    PAPERS_DIR=...  TOPIC_FILE=...  EXPERIMENT=...  COMPARISON=..."
	@echo ""

setup:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install -e ".[dev]"

init:
	$(BIN)/chemxai-lit init

extract:
	$(BIN)/chemxai-lit extract \
		--input-dir $(PAPERS_DIR) \
		--topic-file $(TOPIC_FILE)

compare:
	$(BIN)/chemxai-lit compare \
		--experiment-json $(EXPERIMENT)

optimize:
	@if [ -z "$(COMPARISON)" ]; then \
		echo "No comparison JSON found. Run 'make compare' first."; exit 1; \
	fi
	$(BIN)/chemxai-lit optimize \
		--comparison-json $(COMPARISON)

run: extract compare optimize

test:
	$(BIN)/pytest -q

lint:
	$(BIN)/ruff check src tests

clean:
	rm -rf $(VENV) output/runs output/latest output/comparisons data/literature.sqlite
