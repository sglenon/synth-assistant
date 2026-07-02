from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path
from typing import Any

from chemxai_literature.schemas.records import CompoundRecord, LiteratureRecord


class RunExporter:
    SUBDIRS = (
        "parsed-papers",
        "raw-llm-output",
        "raw-synthesis-parameters",
        "raw-characterization-data",
        "raw-rationale-output",
        "raw-research-output",
        "synthesis-database",
    )

    def __init__(self, run_dir: Path):
        self.run_dir = run_dir
        self.run_dir.mkdir(parents=True, exist_ok=True)
        for subdir in self.SUBDIRS:
            (self.run_dir / subdir).mkdir(parents=True, exist_ok=True)

    def save_record(
        self,
        record: LiteratureRecord,
        raw_llm_output: dict[str, str],
    ) -> None:
        paper_id = record.paper.paper_id or record.paper.id

        self._write_json(
            self.run_dir / "parsed-papers" / f"{paper_id}.json",
            record.paper.model_dump(mode="json"),
        )

        syntheses = [
            compound.synthesis.model_dump(mode="json")
            for compound in record.compounds
            if compound.synthesis is not None
        ]
        characterizations = [
            compound.characterization.model_dump(mode="json")
            for compound in record.compounds
            if compound.characterization is not None
        ]
        rationales = [
            compound.rationale.model_dump(mode="json")
            for compound in record.compounds
            if compound.rationale is not None
        ]

        self._write_json(
            self.run_dir / "raw-synthesis-parameters" / f"{paper_id}.json",
            syntheses,
        )
        self._write_json(
            self.run_dir / "raw-characterization-data" / f"{paper_id}.json",
            characterizations,
        )
        self._write_json(
            self.run_dir / "raw-rationale-output" / f"{paper_id}.json",
            rationales,
        )
        self._write_json(
            self.run_dir / "raw-research-output" / f"{paper_id}_summary.json",
            record.summary.model_dump(mode="json"),
        )
        (self.run_dir / "raw-research-output" / f"{paper_id}_summary.md").write_text(
            self._summary_markdown(record),
            encoding="utf-8",
        )
        self._write_json(
            self.run_dir / "raw-llm-output" / f"{paper_id}.json",
            raw_llm_output,
        )

    def save_combined_syntheses(
        self,
        compounds: list[CompoundRecord],
    ) -> None:
        json_path = self.run_dir / "synthesis-database" / "synthesis_parameters.json"
        csv_path = self.run_dir / "synthesis-database" / "synthesis_parameters.csv"

        syntheses = [
            compound.synthesis
            for compound in compounds
            if compound.synthesis is not None
        ]

        self._write_json(
            json_path,
            [item.model_dump(mode="json") for item in syntheses],
        )

        rows = [self._flatten_synthesis(compound) for compound in compounds]
        if not rows:
            csv_path.write_text("", encoding="utf-8")
            return

        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def save_manifest(self, manifest: dict[str, Any]) -> None:
        self._write_json(self.run_dir / "run_manifest.json", manifest)

    def save_errors(self, errors: list[dict[str, Any]]) -> None:
        self._write_json(self.run_dir / "errors.json", errors)

    def refresh_latest(self, latest_dir: Path) -> None:
        if latest_dir.exists():
            shutil.rmtree(latest_dir)
        shutil.copytree(self.run_dir, latest_dir)

    @staticmethod
    def _write_json(path: Path, data: Any) -> None:
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @staticmethod
    def _flatten_synthesis(compound: CompoundRecord) -> dict[str, Any]:
        item = compound.synthesis
        rationale = compound.rationale
        if item is None:
            raise ValueError("Compound record must include synthesis data for export.")
        return {
            "id": item.id,
            "paper_id": item.paper_id,
            "source_file": item.source_file,
            "compound_name": item.compound_name,
            "ligand_class": item.target_class,
            "amine_component": item.amine_component,
            "aldehyde_component": item.aldehyde_or_ketone_component,
            "starting_materials": json.dumps(
                [reagent.model_dump(mode="json") for reagent in item.starting_materials],
                ensure_ascii=False,
            ),
            "solvent": item.solvent,
            "temperature": item.temperature,
            "time": item.reaction_time,
            "acid_or_catalyst": item.catalyst_or_acid,
            "base": item.base,
            "atmosphere": item.atmosphere,
            "workup": item.workup,
            "purification": item.purification,
            "yield_percent": item.yield_percent,
            "color": item.physical_description,
            "melting_point": item.melting_point,
            "metal_tested": json.dumps(
                rationale.metal_screening if rationale else [],
                ensure_ascii=False,
            ),
            "binding_site_rationale": (
                rationale.binding_site_rationale if rationale else None
            ),
            "colorimetric_response": (
                rationale.colorimetric_response if rationale else None
            ),
            "source_pages": json.dumps(item.source_pages),
            "confidence_score": item.confidence_score,
        }

    @staticmethod
    def _summary_markdown(record: LiteratureRecord) -> str:
        summary = record.summary

        def value(text: str | None) -> str:
            return text or "Not reported."

        lines = [
            f"# {summary.title or record.paper.source_file or 'Paper summary'}",
            "",
            f"- Paper ID: `{record.paper.paper_id}`",
            f"- Authors: {', '.join(summary.authors) if summary.authors else 'Not extracted'}",
            f"- Year: {summary.year or 'Not extracted'}",
            f"- DOI: {summary.doi or 'Not extracted'}",
            "",
            "## Compound or system",
            value(summary.compound_or_system),
            "",
            "## Synthesis route",
            value(summary.synthesis_route),
            "",
            "## Conditions used",
            value(summary.conditions_used),
            "",
            "## Characterization confirmation",
            value(summary.characterization_confirmation),
            "",
            "## Metal-sensing behavior",
            value(summary.metal_sensing_behavior),
            "",
            "## Author rationale",
            value(summary.author_rationale),
            "",
            "## Relevance to the research topic",
            value(summary.relevance_to_project),
            "",
            "## Things to try",
        ]
        lines.extend(f"- {item}" for item in summary.things_to_try)
        if not summary.things_to_try:
            lines.append("- None extracted.")

        lines.extend(["", "## Things to avoid"])
        lines.extend(f"- {item}" for item in summary.things_to_avoid)
        if not summary.things_to_avoid:
            lines.append("- None extracted.")

        lines.extend(
            [
                "",
                "## Source pages",
                ", ".join(str(page) for page in summary.source_pages) or "Not extracted.",
                "",
            ]
        )
        return "\n".join(lines)
