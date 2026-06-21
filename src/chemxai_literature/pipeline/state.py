from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from chemxai_literature.schemas.characterization import CharacterizationExtractionBatch
from chemxai_literature.schemas.paper import PaperSummaryOutput, ParsedPaperOutput
from chemxai_literature.schemas.rationale import RationaleExtractionBatch
from chemxai_literature.schemas.records import LiteratureRecord
from chemxai_literature.schemas.synthesis import SynthesisExtractionBatch


class LiteratureState(TypedDict, total=False):
    run_id: str
    paper_id: str
    source_path: Path
    topic: str
    parsed_paper: ParsedPaperOutput
    syntheses: SynthesisExtractionBatch
    characterizations: CharacterizationExtractionBatch
    rationales: RationaleExtractionBatch
    summary: PaperSummaryOutput
    record: LiteratureRecord
    raw_llm_output: dict[str, str]
