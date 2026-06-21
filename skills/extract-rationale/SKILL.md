---
name: extract-rationale
description: Extract only author-supported ligand, condition, binding, selectivity, and optical rationale.
---

# Goal

Extract only author-supported ligand, condition, binding, selectivity, and optical rationale.

# Procedure

1. Select abstract, introduction, discussion, sensing, and conclusion pages.
2. Require one evidence quote per rationale claim.
3. Keep author claims separate from model inference.
4. Return null when the paper states a choice but not a reason.
5. Preserve hedging and uncertainty.

# Required checks

- Preserve one-based source pages.
- Never fill missing chemistry from general knowledge.
- Store raw model output and validated structured output separately.
- Mark scanned or text-poor pages for OCR rather than pretending they were parsed.
- Treat prompt files as versioned code; create a new version instead of editing accepted output silently.
