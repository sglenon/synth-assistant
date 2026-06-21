---
name: extract-synthesis
description: Extract reported reagents, ratios, solvent, temperature, time, workup, purification, yield, and evidence.
---

# Goal

Extract reported reagents, ratios, solvent, temperature, time, workup, purification, yield, and evidence.

# Procedure

1. Select pages labeled synthesis or characterization.
2. Run the versioned synthesis prompt with `SynthesisExtractionBatch`.
3. Validate with Pydantic.
4. Confirm every populated record has evidence and source pages.
5. Do not calculate missing quantities in the extraction stage.

# Required checks

- Preserve one-based source pages.
- Never fill missing chemistry from general knowledge.
- Store raw model output and validated structured output separately.
- Mark scanned or text-poor pages for OCR rather than pretending they were parsed.
- Treat prompt files as versioned code; create a new version instead of editing accepted output silently.
