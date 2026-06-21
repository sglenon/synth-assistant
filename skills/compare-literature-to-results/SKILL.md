---
name: compare-literature-to-results
description: Compare one laboratory result with validated literature records and identify grounded differences.
---

# Goal

Compare one laboratory result with validated literature records and identify grounded differences.

# Procedure

1. Validate the experimental JSON.
2. Retrieve recent validated synthesis records from SQLite.
3. Compare matching fields without silently normalizing incompatible units.
4. Label possible causes as hypotheses.
5. Save IDs and pages of the supporting literature.

# Required checks

- Preserve one-based source pages.
- Never fill missing chemistry from general knowledge.
- Store raw model output and validated structured output separately.
- Mark scanned or text-poor pages for OCR rather than pretending they were parsed.
- Treat prompt files as versioned code; create a new version instead of editing accepted output silently.
