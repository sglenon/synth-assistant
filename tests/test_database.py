import sqlite3
from pathlib import Path

from chemxai_literature.database import LiteratureDatabase
from chemxai_literature.schemas.base import ReactionClass
from chemxai_literature.schemas.paper import PaperSummaryOutput, ParsedPaperOutput
from chemxai_literature.schemas.rationale import RationaleOutput
from chemxai_literature.schemas.records import CompoundRecord, LiteratureRecord
from chemxai_literature.schemas.synthesis import (
    InorganicBlock,
    MetalComplexBlock,
    SynthesisParameterOutput,
)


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


def test_database_migrates_legacy_synthesis_columns(tmp_path: Path):
    db_path = tmp_path / "legacy.sqlite"
    with sqlite3.connect(db_path) as connection:
        connection.executescript(
            """
            CREATE TABLE papers (
                paper_id TEXT PRIMARY KEY,
                source_file TEXT NOT NULL,
                title TEXT,
                authors_json TEXT NOT NULL,
                year INTEGER,
                doi TEXT,
                parsed_json TEXT NOT NULL,
                summary_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE synthesis_conditions (
                id TEXT PRIMARY KEY,
                paper_id TEXT NOT NULL,
                source_file TEXT,
                compound_name TEXT,
                ligand_class TEXT,
                amine_component TEXT,
                aldehyde_component TEXT,
                solvent TEXT,
                temperature TEXT,
                reaction_time TEXT,
                acid_or_catalyst TEXT,
                base TEXT,
                atmosphere TEXT,
                molar_ratio_json TEXT,
                workup TEXT,
                purification TEXT,
                yield_percent REAL,
                color TEXT,
                melting_point TEXT,
                metal_tested_json TEXT,
                binding_site_rationale TEXT,
                colorimetric_response TEXT,
                rationale_summary TEXT,
                source_pages_json TEXT NOT NULL,
                confidence_score REAL,
                raw_json TEXT NOT NULL,
                FOREIGN KEY(paper_id) REFERENCES papers(paper_id)
            );
            """
        )

    LiteratureDatabase(db_path)

    with sqlite3.connect(db_path) as connection:
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(synthesis_conditions)")
        }

    assert "reaction_class" in columns
    assert "metal_salt" in columns
    assert "metal_ion" in columns
    assert "inorganic_method" in columns
    assert "calcination_temperature" in columns


def test_database_persists_multiclass_synthesis_columns(tmp_path: Path):
    database = LiteratureDatabase(tmp_path / "multiclass.sqlite")
    synthesis = SynthesisParameterOutput(
        paper_id="paper_001",
        source_file="paper.pdf",
        compound_name="CuL1",
        reaction_class=ReactionClass.METAL_COMPLEX,
        metal_complex=MetalComplexBlock(
            metal_salt="Cu(NO3)2",
            metal_ion="Cu(II)",
        ),
        solvent="methanol",
        source_pages=[4],
    )
    rationale = RationaleOutput(
        paper_id="paper_001",
        source_file="paper.pdf",
        compound_name="CuL1",
        metal_screening=["Cu(II)"],
        binding_site_rationale="N,O donor set favors chelation.",
        colorimetric_response="Solution turned green.",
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
                compound_name="CuL1",
                synthesis=synthesis,
                rationale=rationale,
            )
        ],
    )

    database.upsert_record(record)

    with sqlite3.connect(database.path) as connection:
        row = connection.execute(
            """
            SELECT reaction_class, metal_salt, metal_ion, metal_tested_json,
                   binding_site_rationale, colorimetric_response
            FROM synthesis_conditions
            """,
        ).fetchone()

    assert row[0] == "metal_complex"
    assert row[1] == "Cu(NO3)2"
    assert row[2] == "Cu(II)"
    assert row[3] == '["Cu(II)"]'
    assert row[4] == "N,O donor set favors chelation."
    assert row[5] == "Solution turned green."


def test_database_sources_sensing_columns_from_rationale(tmp_path: Path):
    database = LiteratureDatabase(tmp_path / "rationale.sqlite")
    synthesis = SynthesisParameterOutput(
        paper_id="paper_001",
        source_file="paper.pdf",
        compound_name="CuL1",
        reaction_class=ReactionClass.METAL_COMPLEX,
        metal_complex=MetalComplexBlock(metal_salt="Cu(NO3)2", metal_ion="Cu(II)"),
    )
    rationale = RationaleOutput(
        paper_id="paper_001",
        source_file="paper.pdf",
        compound_name="CuL1",
        metal_screening=["Ni(II)", "Cu(II)"],
        binding_site_rationale="Chelation is driven by the N,O donor pocket.",
        colorimetric_response="The solution changes from yellow to green.",
    )
    record = LiteratureRecord(
        paper=ParsedPaperOutput(paper_id="paper_001", source_file="paper.pdf"),
        summary=PaperSummaryOutput(paper_id="paper_001", source_file="paper.pdf"),
        compounds=[
            CompoundRecord(
                paper_id="paper_001",
                compound_name="CuL1",
                synthesis=synthesis,
                rationale=rationale,
            )
        ],
    )

    database.upsert_record(record)

    with sqlite3.connect(database.path) as connection:
        row = connection.execute(
            """
            SELECT metal_tested_json, binding_site_rationale, colorimetric_response
            FROM synthesis_conditions
            """,
        ).fetchone()

    assert row[0] == '["Ni(II)", "Cu(II)"]'
    assert row[1] == "Chelation is driven by the N,O donor pocket."
    assert row[2] == "The solution changes from yellow to green."


def test_database_persists_inorganic_columns(tmp_path: Path):
    database = LiteratureDatabase(tmp_path / "inorganic.sqlite")
    synthesis = SynthesisParameterOutput(
        paper_id="paper_001",
        source_file="paper.pdf",
        compound_name="ZnO",
        reaction_class=ReactionClass.INORGANIC,
        inorganic=InorganicBlock(
            method="sol-gel",
            calcination_temperature="500 C",
        ),
        source_pages=[6],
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
                compound_name="ZnO",
                synthesis=synthesis,
            )
        ],
    )

    database.upsert_record(record)

    with sqlite3.connect(database.path) as connection:
        row = connection.execute(
            "SELECT reaction_class, inorganic_method, calcination_temperature "
            "FROM synthesis_conditions",
        ).fetchone()

    assert row[0] == "inorganic"
    assert row[1] == "sol-gel"
    assert row[2] == "500 C"
