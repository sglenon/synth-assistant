---
name: parse-paper
description: Convert a chemistry PDF into page-aware text and deterministic section labels.
---

# Goal

Convert a chemistry PDF into page-aware text and deterministic section labels.

# Procedure

1. Run the PyMuPDF parser.
2. Verify page count and inspect pages marked `ocr_required`.
3. Run deterministic multi-label section classification.
4. Save the parsed paper JSON before any LLM extraction.
5. Stop at this layer when source text is missing or corrupted.

# Required checks

- Preserve one-based source pages.
- Never fill missing chemistry from general knowledge.
- Store raw model output and validated structured output separately.
- Mark scanned or text-poor pages for OCR rather than pretending they were parsed.
- Treat prompt files as versioned code; create a new version instead of editing accepted output silently.
