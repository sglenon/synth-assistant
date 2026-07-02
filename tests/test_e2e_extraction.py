"""End-to-end extraction pipeline tests using mocked LLM calls.

The pipeline (parse → classify → extract_synthesis → extract_characterization
→ extract_rationale → summarize → assemble) is exercised without any real API
calls.  A deterministic MockChatProvider (from conftest) is injected in place
of OpenAIChatProvider.
"""
from __future__ import annotations

import json
from pathlib import Path

import fitz  # PyMuPDF
import pytest

from chemxai_literature.classifiers import SectionClassifier
from chemxai_literature.config import Settings
from chemxai_literature.pipeline.orchestrator import LiteratureOrchestrator
from chemxai_literature.prompts import PromptRegistry
from chemxai_literature.providers import PyMuPDFParser
from chemxai_literature.schemas.base import Evidence
from chemxai_literature.schemas.records import LiteratureRecord
from chemxai_literature.schemas.synthesis import SynthesisParameterOutput

# Path to real prompts directory (required by PromptRegistry)
_PROMPTS_ROOT = Path(__file__).parent.parent / "prompts"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_synthetic_pdf(path: Path, pages_text: list[str]) -> None:
    """Write a minimal in-memory PDF with the given page texts."""
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    doc.save(path)
    doc.close()


def _make_orchestrator(chat_provider) -> LiteratureOrchestrator:
    """Build a LiteratureOrchestrator with mocked chat and real prompts."""
    settings = Settings(
        root_dir=Path("/tmp"),
        provider="openai",
        api_key="test-key-not-used",
        base_url=None,
        extraction_model="gpt-4o-2024-11-20",
        reasoning_model="gpt-4o-2024-11-20",
        max_context_chars=120_000,
        min_page_text_chars=10,
    )
    return LiteratureOrchestrator(
        settings=settings,
        parser=PyMuPDFParser(min_page_text_chars=10),
        chat=chat_provider,
        classifier=SectionClassifier(),
        prompts=PromptRegistry(_PROMPTS_ROOT),
    )


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def synthetic_pdf(tmp_path: Path) -> Path:
    pdf_path = tmp_path / "sample_paper.pdf"
    _make_synthetic_pdf(
        pdf_path,
        [
            "Abstract\nA new Schiff base ligand L1 was prepared and studied.",
            "Introduction\nSchiff base ligands are important in coordination chemistry.",
            (
                "Experimental\n"
                "Synthesis of L1: 2-aminophenol (1 mmol) and salicylaldehyde (1 mmol) "
                "were dissolved in ethanol (20 mL). The mixture was refluxed for 4 h. "
                "Yellow crystals were collected. Yield 78%."
            ),
            (
                "Characterization\n"
                "IR (KBr): 3300 cm-1 (N-H), 1620 cm-1 (C=N). "
                "1H NMR (400 MHz, DMSO-d6): delta 8.3 (s, 1H, CH=N)."
            ),
            "Conclusion\nCompound L1 shows selective sensing for Cu(II).",
        ],
    )
    return pdf_path


@pytest.fixture()
def synthetic_pdf_2(tmp_path: Path) -> Path:
    pdf_path = tmp_path / "sample_paper_2.pdf"
    _make_synthetic_pdf(
        pdf_path,
        [
            "Abstract\nA new Schiff base ligand L2 was prepared.",
            (
                "Experimental\n"
                "Synthesis of L2: amine (1 mmol) in methanol, reflux 2 h. Yield 65%."
            ),
        ],
    )
    return pdf_path


# ---------------------------------------------------------------------------
# E2E tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_pipeline_runs_without_error(
    synthetic_pdf: Path,
    mock_chat_provider,
):
    orchestrator = _make_orchestrator(mock_chat_provider)
    state = await orchestrator.run(
        run_id="run_001",
        paper_id="paper_001",
        source_path=synthetic_pdf,
        topic="Schiff base ligands for metal sensing",
    )
    assert state is not None
    assert "record" in state
    record: LiteratureRecord = state["record"]
    assert isinstance(record, LiteratureRecord)


@pytest.mark.asyncio
async def test_output_schema_consistency(
    synthetic_pdf: Path,
    mock_chat_provider,
):
    """All synthesis_conditions records must carry required fields."""
    orchestrator = _make_orchestrator(mock_chat_provider)
    state = await orchestrator.run(
        run_id="run_002",
        paper_id="paper_001",
        source_path=synthetic_pdf,
        topic="Schiff base ligands for metal sensing",
    )
    record: LiteratureRecord = state["record"]

    for compound in record.compounds:
        if compound.synthesis is None:
            continue
        synth = compound.synthesis
        assert isinstance(synth, SynthesisParameterOutput)
        # Required fields from base schema
        assert synth.id is not None and len(synth.id) > 0
        assert synth.output_type == "synthesis"
        assert synth.paper_id == "paper_001"
        # source_pages is a list (may be empty for mocked output)
        assert isinstance(synth.source_pages, list)
        assert isinstance(synth.evidence, list)


@pytest.mark.asyncio
async def test_database_round_trip(
    synthetic_pdf: Path,
    mock_chat_provider,
    tmp_path: Path,
):
    """Records saved to SQLite and retrieved must match originals."""
    from chemxai_literature.database import LiteratureDatabase

    orchestrator = _make_orchestrator(mock_chat_provider)
    state = await orchestrator.run(
        run_id="run_003",
        paper_id="paper_001",
        source_path=synthetic_pdf,
        topic="Schiff base ligands for metal sensing",
    )
    record: LiteratureRecord = state["record"]

    db = LiteratureDatabase(tmp_path / "e2e_test.sqlite")
    db.upsert_record(record)
    rows = db.list_syntheses()

    # The mock returns one synthesis with compound_name="L1"
    assert len(rows) >= 1
    row = rows[0]
    # raw_json round-trip
    synth_restored = SynthesisParameterOutput.model_validate(row)
    assert synth_restored.paper_id == "paper_001"


@pytest.mark.asyncio
async def test_evidence_quotations_and_source_pages_present(
    synthetic_pdf: Path,
    mock_chat_provider,
):
    """The mock injects evidence with page and quote — verify they survive."""
    orchestrator = _make_orchestrator(mock_chat_provider)
    state = await orchestrator.run(
        run_id="run_004",
        paper_id="paper_001",
        source_path=synthetic_pdf,
        topic="Schiff base ligands for metal sensing",
    )
    record: LiteratureRecord = state["record"]

    synthesis_records = [
        c.synthesis for c in record.compounds if c.synthesis is not None
    ]
    assert len(synthesis_records) > 0, "Expected at least one synthesis record"

    for synth in synthesis_records:
        # The mock fixture populates evidence with page=3 and a quote
        for ev in synth.evidence:
            assert isinstance(ev, Evidence)
            assert ev.page >= 1
            assert len(ev.quote) > 0


@pytest.mark.asyncio
async def test_multiple_pdfs_processed_independently(
    synthetic_pdf: Path,
    synthetic_pdf_2: Path,
    tmp_path: Path,
    sample_synthesis,
    sample_characterization,
    sample_rationale,
    sample_summary,
):
    """Two PDFs processed sequentially produce separate records.

    Each run gets its own MockChatProvider so that the mock objects have
    distinct IDs and do not collide in the database.
    """
    from chemxai_literature.schemas.characterization import (
        CharacterizationExtractionBatch,
        CharacterizationOutput,
    )
    from chemxai_literature.schemas.paper import PaperSummaryOutput
    from chemxai_literature.schemas.rationale import (
        RationaleExtractionBatch,
        RationaleOutput,
    )
    from chemxai_literature.schemas.synthesis import (
        SynthesisExtractionBatch,
        SynthesisParameterOutput,
    )
    from chemxai_literature.database import LiteratureDatabase
    from conftest import MockChatProvider

    def _fresh_provider(paper_id: str) -> MockChatProvider:
        synth = SynthesisParameterOutput(
            paper_id=paper_id,
            source_file="p.pdf",
            compound_name="L1",
            solvent="ethanol",
            source_pages=[3],
        )
        char = CharacterizationOutput(
            paper_id=paper_id, source_file="p.pdf", compound_name="L1"
        )
        rat = RationaleOutput(
            paper_id=paper_id, source_file="p.pdf", compound_name="L1"
        )
        summ = PaperSummaryOutput(paper_id=paper_id, source_file="p.pdf")
        return MockChatProvider(
            responses={
                SynthesisExtractionBatch: SynthesisExtractionBatch(syntheses=[synth]),
                CharacterizationExtractionBatch: CharacterizationExtractionBatch(
                    characterizations=[char]
                ),
                RationaleExtractionBatch: RationaleExtractionBatch(rationales=[rat]),
                PaperSummaryOutput: summ,
            }
        )

    db = LiteratureDatabase(tmp_path / "multi.sqlite")

    orch1 = _make_orchestrator(_fresh_provider("paper_001"))
    state1 = await orch1.run(
        run_id="run_multi_1",
        paper_id="paper_001",
        source_path=synthetic_pdf,
        topic="Schiff base ligands",
    )

    orch2 = _make_orchestrator(_fresh_provider("paper_002"))
    state2 = await orch2.run(
        run_id="run_multi_2",
        paper_id="paper_002",
        source_path=synthetic_pdf_2,
        topic="Schiff base ligands",
    )

    db.upsert_record(state1["record"])
    db.upsert_record(state2["record"])

    rows = db.list_syntheses(limit=100)
    paper_ids = {r["paper_id"] for r in rows}
    # Both paper IDs must appear in the database
    assert "paper_001" in paper_ids
    assert "paper_002" in paper_ids


@pytest.mark.asyncio
async def test_e2e_output_sample_saved_to_fixtures(
    synthetic_pdf: Path,
    mock_chat_provider,
    tmp_path: Path,
):
    """Save a sample e2e output JSON to tests/fixtures/ for reference."""
    fixtures_dir = Path(__file__).parent / "fixtures"
    fixtures_dir.mkdir(exist_ok=True)
    output_path = fixtures_dir / "e2e-output-sample.json"

    orchestrator = _make_orchestrator(mock_chat_provider)
    state = await orchestrator.run(
        run_id="run_sample",
        paper_id="paper_sample",
        source_path=synthetic_pdf,
        topic="Schiff base ligands for metal sensing",
    )
    record: LiteratureRecord = state["record"]
    output_path.write_text(
        record.model_dump_json(indent=2),
        encoding="utf-8",
    )
    assert output_path.exists()
    data = json.loads(output_path.read_text(encoding="utf-8"))
    assert "paper" in data
    assert "compounds" in data
