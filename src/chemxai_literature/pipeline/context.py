from __future__ import annotations

from collections.abc import Iterable

from chemxai_literature.schemas.base import SectionLabel
from chemxai_literature.schemas.paper import ParsedPaperOutput


BATCH_LABELS: dict[str, set[SectionLabel]] = {
    "synthesis": {
        SectionLabel.SYNTHESIS_PROCEDURE,
        SectionLabel.CHARACTERIZATION,
        SectionLabel.INORGANIC_SYNTHESIS,
        SectionLabel.COORDINATION_STUDY,
    },
    "characterization": {
        SectionLabel.CHARACTERIZATION,
        SectionLabel.SYNTHESIS_PROCEDURE,
        SectionLabel.PHOTOPHYSICAL_STUDY,
        SectionLabel.METAL_BINDING_STUDY,
        SectionLabel.CRYSTAL_STRUCTURE,
    },
    "rationale": {
        SectionLabel.ABSTRACT,
        SectionLabel.INTRODUCTION,
        SectionLabel.DISCUSSION_RATIONALE,
        SectionLabel.METAL_BINDING_STUDY,
        SectionLabel.PHOTOPHYSICAL_STUDY,
        SectionLabel.CONCLUSION,
    },
    "summary": {
        SectionLabel.METADATA,
        SectionLabel.ABSTRACT,
        SectionLabel.INTRODUCTION,
        SectionLabel.SYNTHESIS_PROCEDURE,
        SectionLabel.CHARACTERIZATION,
        SectionLabel.METAL_BINDING_STUDY,
        SectionLabel.PHOTOPHYSICAL_STUDY,
        SectionLabel.DISCUSSION_RATIONALE,
        SectionLabel.CONCLUSION,
    },
}


def build_context(
    paper: ParsedPaperOutput,
    *,
    batch_name: str,
    max_chars: int,
) -> str:
    wanted = BATCH_LABELS[batch_name]
    candidates = [
        segment
        for segment in paper.page_segments
        if SectionLabel.REFERENCES not in segment.labels
        and (wanted.intersection(segment.labels) or batch_name == "summary")
    ]

    if not candidates:
        candidates = [
            segment
            for segment in paper.page_segments
            if SectionLabel.REFERENCES not in segment.labels
        ]

    blocks: list[str] = []
    used = 0
    for segment in candidates:
        labels = ", ".join(label.value for label in segment.labels)
        block = (
            f"\n=== SOURCE PAGE {segment.page} | LABELS: {labels} ===\n"
            f"{segment.text.strip()}\n"
        )
        if used + len(block) > max_chars:
            remaining = max_chars - used
            if remaining > 500:
                blocks.append(block[:remaining])
            break
        blocks.append(block)
        used += len(block)

    return "".join(blocks).strip()


def pages_from_evidence(items: Iterable[object]) -> list[int]:
    pages: set[int] = set()
    for item in items:
        evidence = getattr(item, "evidence", [])
        for entry in evidence:
            page = getattr(entry, "page", None)
            if isinstance(page, int) and page >= 1:
                pages.add(page)
    return sorted(pages)
