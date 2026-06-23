"""Shared pytest fixtures for the chemxai_literature test suite."""
from __future__ import annotations

from typing import Any

import pytest

from chemxai_literature.schemas.base import Evidence, SectionLabel
from chemxai_literature.schemas.characterization import (
    CharacterizationExtractionBatch,
    CharacterizationOutput,
)
from chemxai_literature.schemas.paper import (
    PageSegment,
    PaperSummaryOutput,
    ParsedPaperOutput,
)
from chemxai_literature.schemas.rationale import (
    RationaleExtractionBatch,
    RationaleOutput,
)
from chemxai_literature.schemas.records import CompoundRecord, LiteratureRecord
from chemxai_literature.schemas.synthesis import (
    SynthesisExtractionBatch,
    SynthesisParameterOutput,
)


# ---------------------------------------------------------------------------
# Primitive fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def sample_evidence() -> Evidence:
    return Evidence(
        page=3,
        section=SectionLabel.SYNTHESIS_PROCEDURE,
        quote="The mixture was refluxed in ethanol for 4 h. Yield 78%.",
    )


@pytest.fixture()
def sample_synthesis(sample_evidence: Evidence) -> SynthesisParameterOutput:
    return SynthesisParameterOutput(
        paper_id="paper_001",
        source_file="sample_paper.pdf",
        compound_name="L1",
        solvent="ethanol",
        temperature="reflux",
        reaction_time="4 h",
        yield_percent=78.5,
        source_pages=[3],
        evidence=[sample_evidence],
    )


@pytest.fixture()
def sample_characterization() -> CharacterizationOutput:
    return CharacterizationOutput(
        paper_id="paper_001",
        source_file="sample_paper.pdf",
        compound_name="L1",
        ftir=["3300 cm-1 (N-H)", "1620 cm-1 (C=N)"],
        source_pages=[4],
        evidence=[
            Evidence(
                page=4,
                section=SectionLabel.CHARACTERIZATION,
                quote="IR (KBr): 3300 cm-1 (N-H), 1620 cm-1 (C=N).",
            )
        ],
    )


@pytest.fixture()
def sample_rationale() -> RationaleOutput:
    return RationaleOutput(
        paper_id="paper_001",
        source_file="sample_paper.pdf",
        compound_name="L1",
        ligand_design="Schiff base with N,O donor set",
        donor_atoms=["N", "O"],
        source_pages=[5],
    )


@pytest.fixture()
def sample_parsed_paper() -> ParsedPaperOutput:
    return ParsedPaperOutput(
        paper_id="paper_001",
        source_file="sample_paper.pdf",
        title="Synthesis of Schiff Base Ligands for Metal Sensing",
        authors=["Smith, J.", "Doe, A."],
        year=2023,
        doi="10.1000/test.001",
        page_segments=[
            PageSegment(
                page=1,
                text="Abstract\nA new Schiff base ligand L1 was prepared.",
                labels=[SectionLabel.ABSTRACT],
            ),
            PageSegment(
                page=3,
                text=(
                    "Experimental\n"
                    "The mixture was refluxed in ethanol for 4 h. Yield 78%."
                ),
                labels=[SectionLabel.SYNTHESIS_PROCEDURE],
            ),
            PageSegment(
                page=4,
                text="Characterization\nIR (KBr): 3300 cm-1 (N-H), 1620 cm-1 (C=N).",
                labels=[SectionLabel.CHARACTERIZATION],
            ),
        ],
    )


@pytest.fixture()
def sample_summary() -> PaperSummaryOutput:
    return PaperSummaryOutput(
        paper_id="paper_001",
        source_file="sample_paper.pdf",
        title="Synthesis of Schiff Base Ligands for Metal Sensing",
        authors=["Smith, J.", "Doe, A."],
        year=2023,
        doi="10.1000/test.001",
        compound_or_system="L1 Schiff base",
        synthesis_route="Condensation of amine and aldehyde in ethanol",
        source_pages=[3, 4, 5],
    )


@pytest.fixture()
def sample_literature_record(
    sample_parsed_paper: ParsedPaperOutput,
    sample_summary: PaperSummaryOutput,
    sample_synthesis: SynthesisParameterOutput,
    sample_characterization: CharacterizationOutput,
    sample_rationale: RationaleOutput,
) -> LiteratureRecord:
    return LiteratureRecord(
        paper=sample_parsed_paper,
        summary=sample_summary,
        compounds=[
            CompoundRecord(
                compound_name="L1",
                paper_id="paper_001",
                synthesis=sample_synthesis,
                characterization=sample_characterization,
                rationale=sample_rationale,
            )
        ],
    )


# ---------------------------------------------------------------------------
# Mock LLM provider
# ---------------------------------------------------------------------------


class MockChatProvider:
    """Deterministic mock of OpenAIChatProvider — no real API calls."""

    def __init__(self, responses: dict[type, Any] | None = None) -> None:
        """
        Parameters
        ----------
        responses:
            Mapping from schema type to the object that should be returned.
            If a type is not in the mapping, an empty instance is constructed.
        """
        self._responses = responses or {}
        self.calls: list[dict] = []

    async def extract(
        self,
        *,
        schema,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
    ) -> tuple[Any, str]:
        self.calls.append(
            {
                "schema": schema,
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "model": model,
            }
        )
        if schema in self._responses:
            return self._responses[schema], '{"mocked": true}'
        return schema(), '{"mocked": true}'


@pytest.fixture()
def mock_chat_provider(
    sample_synthesis: SynthesisParameterOutput,
    sample_characterization: CharacterizationOutput,
    sample_rationale: RationaleOutput,
    sample_summary: PaperSummaryOutput,
) -> MockChatProvider:
    return MockChatProvider(
        responses={
            SynthesisExtractionBatch: SynthesisExtractionBatch(
                syntheses=[sample_synthesis]
            ),
            CharacterizationExtractionBatch: CharacterizationExtractionBatch(
                characterizations=[sample_characterization]
            ),
            RationaleExtractionBatch: RationaleExtractionBatch(
                rationales=[sample_rationale]
            ),
            PaperSummaryOutput: sample_summary,
        }
    )
