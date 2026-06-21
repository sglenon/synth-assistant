from pathlib import Path

from chemxai_literature.database import LiteratureDatabase
from chemxai_literature.schemas.paper import PaperSummaryOutput, ParsedPaperOutput
from chemxai_literature.schemas.records import CompoundRecord, LiteratureRecord
from chemxai_literature.schemas.synthesis import SynthesisParameterOutput


def test_database_upsert_and_read(tmp_path: Path):
    database = LiteratureDatabase(tmp_path / "literature.sqlite")
    synthesis = SynthesisParameterOutput(
        paper_id="paper_001",
        source_file="paper.pdf",
        compound_name="L1",
        solvent="ethanol",
        source_pages=[4],
    )
    record = LiteratureRecord(
        paper=ParsedPaperOutput(
            paper_id="paper_001",
            source_file="paper.pdf",
        ),
        summary=PaperSummaryOutput(
            paper_id="paper_001",
            source_file="paper.pdf",
        ),
        compounds=[
            CompoundRecord(
                paper_id="paper_001",
                compound_name="L1",
                synthesis=synthesis,
            )
        ],
    )

    database.upsert_record(record)
    rows = database.list_syntheses()

    assert len(rows) == 1
    assert rows[0]["compound_name"] == "L1"
    assert rows[0]["solvent"] == "ethanol"
