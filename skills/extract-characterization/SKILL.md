---
name: extract-characterization
description: Extract compound-linked spectroscopy, analytical data, diffraction data, and melting points.
---

# Goal

Extract compound-linked spectroscopy, analytical data, diffraction data, and melting points.

# Procedure

1. Select characterization, synthesis, photophysical, and binding-study pages.
2. Run the versioned characterization prompt.
3. Preserve reported assignments rather than reassigning peaks.
4. Link records to syntheses by normalized compound label.
5. Flag ambiguous links for human review.

# Required checks

- Preserve one-based source pages.
- Never fill missing chemistry from general knowledge.
- Store raw model output and validated structured output separately.
- Mark scanned or text-poor pages for OCR rather than pretending they were parsed.
- Treat prompt files as versioned code; create a new version instead of editing accepted output silently.
