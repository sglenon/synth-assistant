"""Batch registry for tracking experimental synthesis batches."""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

from chemxai_literature.experiments.schemas import ExperimentalBatch

_CREATE_TABLE_SQL = """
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
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_batches_procedure
ON experimental_batches(procedure_id);
"""

_BATCH_CSV_FIELDS = [
    "batch_id",
    "procedure_id",
    "reagent_lots_json",
    "exact_masses_json",
    "solvent_volume_ml",
    "temperature_c",
    "reaction_time_hours",
    "observations",
    "isolated_mass_mg",
    "yield_percent",
    "powder_color",
    "ftir_filename",
    "deviations",
    "operator_notes",
    "created_at",
]


class BatchRegistry:
    """Registry for experimental synthesis batches backed by SQLite.

    Args:
        db_path: Path to SQLite database file. Created if not exists.
    """

    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self._init_db()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(_CREATE_TABLE_SQL)

    @staticmethod
    def _batch_to_row(batch: ExperimentalBatch) -> tuple:
        return (
            batch.batch_id,
            batch.procedure_id,
            json.dumps(batch.reagent_lots, ensure_ascii=False),
            json.dumps(batch.exact_masses, ensure_ascii=False),
            batch.solvent_volume_ml,
            batch.temperature_c,
            batch.reaction_time_hours,
            batch.observations,
            batch.isolated_mass_mg,
            batch.yield_percent,
            batch.powder_color,
            batch.ftir_filename,
            batch.deviations,
            batch.operator_notes,
            batch.created_at.isoformat(),
        )

    @staticmethod
    def _row_to_batch(row: sqlite3.Row) -> ExperimentalBatch:
        from datetime import datetime

        return ExperimentalBatch(
            batch_id=row["batch_id"],
            procedure_id=row["procedure_id"],
            reagent_lots=json.loads(row["reagent_lots_json"]),
            exact_masses=json.loads(row["exact_masses_json"]),
            solvent_volume_ml=row["solvent_volume_ml"],
            temperature_c=row["temperature_c"],
            reaction_time_hours=row["reaction_time_hours"],
            observations=row["observations"],
            isolated_mass_mg=row["isolated_mass_mg"],
            yield_percent=row["yield_percent"],
            powder_color=row["powder_color"],
            ftir_filename=row["ftir_filename"],
            deviations=row["deviations"],
            operator_notes=row["operator_notes"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def register_batch(self, batch: ExperimentalBatch) -> str:
        """Persist a batch record and return its batch_id.

        Args:
            batch: Validated ExperimentalBatch instance.

        Returns:
            The batch_id of the saved record.
        """
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO experimental_batches (
                    batch_id, procedure_id, reagent_lots_json, exact_masses_json,
                    solvent_volume_ml, temperature_c, reaction_time_hours,
                    observations, isolated_mass_mg, yield_percent, powder_color,
                    ftir_filename, deviations, operator_notes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(batch_id) DO UPDATE SET
                    procedure_id=excluded.procedure_id,
                    reagent_lots_json=excluded.reagent_lots_json,
                    exact_masses_json=excluded.exact_masses_json,
                    solvent_volume_ml=excluded.solvent_volume_ml,
                    temperature_c=excluded.temperature_c,
                    reaction_time_hours=excluded.reaction_time_hours,
                    observations=excluded.observations,
                    isolated_mass_mg=excluded.isolated_mass_mg,
                    yield_percent=excluded.yield_percent,
                    powder_color=excluded.powder_color,
                    ftir_filename=excluded.ftir_filename,
                    deviations=excluded.deviations,
                    operator_notes=excluded.operator_notes,
                    created_at=excluded.created_at
                """,
                self._batch_to_row(batch),
            )
        return batch.batch_id

    def get_batch(self, batch_id: str) -> ExperimentalBatch:
        """Retrieve a batch by ID.

        Args:
            batch_id: The batch identifier.

        Returns:
            ExperimentalBatch instance.

        Raises:
            KeyError: If batch_id not found.
        """
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM experimental_batches WHERE batch_id = ?",
                (batch_id,),
            ).fetchone()
        if row is None:
            raise KeyError(f"Batch '{batch_id}' not found")
        return self._row_to_batch(row)

    def list_batches(self, procedure_id: str | None = None) -> list[ExperimentalBatch]:
        """List all batches, optionally filtered by procedure_id.

        Args:
            procedure_id: Filter to this procedure; None returns all.

        Returns:
            List of ExperimentalBatch instances ordered by created_at.
        """
        with self._connect() as conn:
            if procedure_id is not None:
                rows = conn.execute(
                    "SELECT * FROM experimental_batches WHERE procedure_id = ? ORDER BY created_at",
                    (procedure_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM experimental_batches ORDER BY created_at"
                ).fetchall()
        return [self._row_to_batch(row) for row in rows]

    def export_to_csv(self, output_path: Path) -> None:
        """Export all batches to a CSV file.

        Args:
            output_path: Destination CSV path. Parent directories created as needed.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        batches = self.list_batches()
        with output_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=_BATCH_CSV_FIELDS)
            writer.writeheader()
            for batch in batches:
                writer.writerow(
                    {
                        "batch_id": batch.batch_id,
                        "procedure_id": batch.procedure_id,
                        "reagent_lots_json": json.dumps(batch.reagent_lots),
                        "exact_masses_json": json.dumps(batch.exact_masses),
                        "solvent_volume_ml": batch.solvent_volume_ml,
                        "temperature_c": batch.temperature_c,
                        "reaction_time_hours": batch.reaction_time_hours,
                        "observations": batch.observations,
                        "isolated_mass_mg": batch.isolated_mass_mg,
                        "yield_percent": batch.yield_percent,
                        "powder_color": batch.powder_color,
                        "ftir_filename": batch.ftir_filename,
                        "deviations": batch.deviations,
                        "operator_notes": batch.operator_notes,
                        "created_at": batch.created_at.isoformat(),
                    }
                )
