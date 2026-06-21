from __future__ import annotations

import re

from chemxai_literature.schemas.characterization import CharacterizationOutput
from chemxai_literature.schemas.rationale import RationaleOutput
from chemxai_literature.schemas.records import CompoundRecord, LiteratureRecord
from chemxai_literature.schemas.synthesis import SynthesisParameterOutput


def normalize_compound_name(name: str | None) -> str:
    if not name:
        return ""
    return re.sub(r"[^a-z0-9]+", "", name.lower())


from typing import TypeVar

MatchT = TypeVar("MatchT")


def _find_single_match(
    synthesis: SynthesisParameterOutput,
    candidates: list[MatchT],
) -> MatchT | None:
    target = normalize_compound_name(synthesis.compound_name)
    exact = [
        candidate
        for candidate in candidates
        if normalize_compound_name(getattr(candidate, "compound_name", None)) == target
        and target
    ]
    if len(exact) == 1:
        return exact[0]
    if len(candidates) == 1:
        return candidates[0]
    return None


def assemble_record(
    *,
    paper,
    summary,
    syntheses: list[SynthesisParameterOutput],
    characterizations: list[CharacterizationOutput],
    rationales: list[RationaleOutput],
) -> LiteratureRecord:
    compound_records: list[CompoundRecord] = []

    for synthesis in syntheses:
        characterization = _find_single_match(synthesis, characterizations)
        rationale = _find_single_match(synthesis, rationales)

        if characterization:
            synthesis.characterization_id = characterization.id
            characterization.synthesis_id = synthesis.id
        if rationale:
            synthesis.rationale_id = rationale.id
            rationale.synthesis_id = synthesis.id

        compound_records.append(
            CompoundRecord(
                compound_name=synthesis.compound_name,
                paper_id=paper.paper_id,
                synthesis=synthesis,
                characterization=characterization,
                rationale=rationale,
            )
        )

    linked_characterization_ids = {
        record.characterization.id
        for record in compound_records
        if record.characterization is not None
    }
    linked_rationale_ids = {
        record.rationale.id
        for record in compound_records
        if record.rationale is not None
    }

    for characterization in characterizations:
        if characterization.id not in linked_characterization_ids:
            compound_records.append(
                CompoundRecord(
                    compound_name=characterization.compound_name,
                    paper_id=paper.paper_id,
                    characterization=characterization,
                )
            )

    for rationale in rationales:
        if rationale.id not in linked_rationale_ids:
            compound_records.append(
                CompoundRecord(
                    compound_name=rationale.compound_name,
                    paper_id=paper.paper_id,
                    rationale=rationale,
                )
            )

    summary.synthesis_ids = [item.id for item in syntheses]
    summary.characterization_ids = [item.id for item in characterizations]
    summary.rationale_ids = [item.id for item in rationales]

    paper.title = summary.title or paper.title
    paper.authors = summary.authors or paper.authors
    paper.year = summary.year or paper.year
    paper.doi = summary.doi or paper.doi

    return LiteratureRecord(
        paper=paper,
        summary=summary,
        compounds=compound_records,
    )
