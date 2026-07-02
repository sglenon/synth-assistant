from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from chemxai_literature.schemas.records import LiteratureRecord
from chemxai_literature.schemas.rationale import RationaleOutput
from chemxai_literature.schemas.synthesis import SynthesisParameterOutput


class LiteratureDatabase:
    _SYNTHESIS_CONDITION_COLUMNS: tuple[tuple[str, str], ...] = (
        ("reaction_class", "TEXT"),
        ("metal_salt", "TEXT"),
        ("metal_ion", "TEXT"),
        ("inorganic_method", "TEXT"),
        ("calcination_temperature", "TEXT"),
    )

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._create_tables()
        self._migrate_tables()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _create_tables(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS papers (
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

                CREATE TABLE IF NOT EXISTS synthesis_conditions (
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
                    reaction_class TEXT,
                    metal_salt TEXT,
                    metal_ion TEXT,
                    inorganic_method TEXT,
                    calcination_temperature TEXT,
                    raw_json TEXT NOT NULL,
                    FOREIGN KEY(paper_id) REFERENCES papers(paper_id)
                );

                CREATE INDEX IF NOT EXISTS idx_synthesis_paper
                ON synthesis_conditions(paper_id);

                CREATE INDEX IF NOT EXISTS idx_synthesis_compound
                ON synthesis_conditions(compound_name);

                CREATE TABLE IF NOT EXISTS experimental_batches (
                    batch_id TEXT PRIMARY KEY,
                    procedure_id TEXT NOT NULL,
                    reagent_lots_json TEXT NOT NULL DEFAULT '{}',
                    exact_masses_json TEXT NOT NULL DEFAULT '{}',
                    solvent_volume_ml REAL NOT NULL DEFAULT 0.0,
                    temperature_c REAL NOT NULL DEFAULT 0.0,
                    reaction_time_hours REAL NOT NULL DEFAULT 0.0,
                    observations TEXT NOT NULL DEFAULT '',
                    isolated_mass_mg REAL NOT NULL DEFAULT 0.0,
                    yield_percent REAL,
                    powder_color TEXT NOT NULL DEFAULT '',
                    ftir_filename TEXT NOT NULL DEFAULT '',
                    deviations TEXT NOT NULL DEFAULT '',
                    operator_notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(procedure_id) REFERENCES synthesis_conditions(id)
                );

                CREATE INDEX IF NOT EXISTS idx_batches_procedure
                ON experimental_batches(procedure_id);
                """
            )

    def _migrate_tables(self) -> None:
        with self._connect() as connection:
            existing = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(synthesis_conditions)")
            }
            for column_name, column_type in self._SYNTHESIS_CONDITION_COLUMNS:
                if column_name in existing:
                    continue
                connection.execute(
                    f"ALTER TABLE synthesis_conditions ADD COLUMN {column_name} {column_type}"
                )

    def upsert_record(self, record: LiteratureRecord) -> None:
        paper = record.paper
        summary = record.summary
        paper_id = paper.paper_id or paper.id

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO papers (
                    paper_id, source_file, title, authors_json, year, doi,
                    parsed_json, summary_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(paper_id) DO UPDATE SET
                    source_file=excluded.source_file,
                    title=excluded.title,
                    authors_json=excluded.authors_json,
                    year=excluded.year,
                    doi=excluded.doi,
                    parsed_json=excluded.parsed_json,
                    summary_json=excluded.summary_json,
                    updated_at=excluded.updated_at
                """,
                (
                    paper_id,
                    paper.source_file or "",
                    paper.title,
                    json.dumps(paper.authors, ensure_ascii=False),
                    paper.year,
                    paper.doi,
                    paper.model_dump_json(),
                    summary.model_dump_json(),
                    summary.created_at.isoformat(),
                ),
            )

            for compound in record.compounds:
                if compound.synthesis is None:
                    continue
                self._upsert_synthesis(
                    connection,
                    compound.synthesis,
                    rationale=compound.rationale,
                    rationale_summary=(
                        compound.rationale.synthetic_condition_reason
                        if compound.rationale
                        else None
                    ),
                )

    @staticmethod
    def _synthesis_db_id(synthesis: SynthesisParameterOutput) -> str:
        paper_id = synthesis.paper_id or ""
        return f"{paper_id}:{synthesis.id}" if paper_id else synthesis.id

    @staticmethod
    def _upsert_synthesis(
        connection: sqlite3.Connection,
        synthesis: SynthesisParameterOutput,
        *,
        rationale: RationaleOutput | None,
        rationale_summary: str | None,
    ) -> None:
        molar_ratio = [
            {
                "name": reagent.name,
                "mmol": reagent.mmol,
                "equivalents": reagent.equivalents,
            }
            for reagent in synthesis.starting_materials
        ]
        connection.execute(
            """
            INSERT INTO synthesis_conditions (
                id, paper_id, source_file, compound_name, ligand_class,
                amine_component, aldehyde_component, solvent, temperature,
                reaction_time, acid_or_catalyst, base, atmosphere,
                molar_ratio_json, workup, purification, yield_percent, color,
                melting_point, metal_tested_json, binding_site_rationale,
                colorimetric_response, rationale_summary, source_pages_json,
                confidence_score, reaction_class, metal_salt, metal_ion,
                inorganic_method, calcination_temperature, raw_json
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            ON CONFLICT(id) DO UPDATE SET
                paper_id=excluded.paper_id,
                source_file=excluded.source_file,
                compound_name=excluded.compound_name,
                ligand_class=excluded.ligand_class,
                amine_component=excluded.amine_component,
                aldehyde_component=excluded.aldehyde_component,
                solvent=excluded.solvent,
                temperature=excluded.temperature,
                reaction_time=excluded.reaction_time,
                acid_or_catalyst=excluded.acid_or_catalyst,
                base=excluded.base,
                atmosphere=excluded.atmosphere,
                molar_ratio_json=excluded.molar_ratio_json,
                workup=excluded.workup,
                purification=excluded.purification,
                yield_percent=excluded.yield_percent,
                color=excluded.color,
                melting_point=excluded.melting_point,
                metal_tested_json=excluded.metal_tested_json,
                binding_site_rationale=excluded.binding_site_rationale,
                colorimetric_response=excluded.colorimetric_response,
                raw_json=excluded.raw_json,
                rationale_summary=excluded.rationale_summary,
                source_pages_json=excluded.source_pages_json,
                confidence_score=excluded.confidence_score,
                reaction_class=excluded.reaction_class,
                metal_salt=excluded.metal_salt,
                metal_ion=excluded.metal_ion,
                inorganic_method=excluded.inorganic_method,
                calcination_temperature=excluded.calcination_temperature
            """,
            (
                LiteratureDatabase._synthesis_db_id(synthesis),
                synthesis.paper_id or "",
                synthesis.source_file,
                synthesis.compound_name,
                synthesis.target_class,
                synthesis.organic.precursor_a if synthesis.organic else None,
                synthesis.organic.precursor_b if synthesis.organic else None,
                synthesis.solvent,
                synthesis.temperature,
                synthesis.reaction_time,
                synthesis.catalyst_or_additive,
                synthesis.base,
                synthesis.atmosphere,
                json.dumps(molar_ratio, ensure_ascii=False),
                synthesis.workup,
                synthesis.purification,
                synthesis.yield_percent,
                synthesis.physical_description,
                synthesis.melting_point,
                json.dumps(
                    rationale.metal_screening if rationale else [],
                    ensure_ascii=False,
                ),
                rationale.binding_site_rationale if rationale else None,
                rationale.colorimetric_response if rationale else None,
                rationale_summary,
                json.dumps(synthesis.source_pages),
                synthesis.confidence_score,
                synthesis.reaction_type,
                synthesis.metal_complex.metal_salt if synthesis.metal_complex else None,
                synthesis.metal_complex.metal_ion if synthesis.metal_complex else None,
                synthesis.inorganic.method if synthesis.inorganic else None,
                (
                    synthesis.inorganic.calcination_temperature
                    if synthesis.inorganic
                    else None
                ),
                synthesis.model_dump_json(),
            ),
        )

    def list_syntheses(self, limit: int = 50) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT raw_json
                FROM synthesis_conditions
                ORDER BY rowid DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [json.loads(row["raw_json"]) for row in rows]
