---
name: propose-next-experiments
description: Rank evidence-backed next experiments from validated comparisons and laboratory constraints.
---

# Goal

Rank evidence-backed next experiments from validated comparisons and laboratory constraints.

# Procedure

1. Use only validated synthesis records and comparison output.
2. Prefer one-variable or two-variable changes.
3. Require supporting synthesis IDs.
4. Record uncertainties and rejected unsupported ideas.
5. Require chemist review and ordinary laboratory risk assessment before execution.

# Required checks

- Preserve one-based source pages.
- Never fill missing chemistry from general knowledge.
- Store raw model output and validated structured output separately.
- Mark scanned or text-poor pages for OCR rather than pretending they were parsed.
- Treat prompt files as versioned code; create a new version instead of editing accepted output silently.
