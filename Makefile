PYTHON ?= python3

.PHONY: setup init extract test lint

setup:
	$(PYTHON) -m venv .venv
	. .venv/bin/activate && pip install -e ".[dev]"

init:
	. .venv/bin/activate && chemxai-lit init

extract:
	. .venv/bin/activate && chemxai-lit extract \
		--input-dir input/papers \
		--topic-file input/research-topic/topic.md

test:
	. .venv/bin/activate && pytest -q

lint:
	. .venv/bin/activate && ruff check src tests
