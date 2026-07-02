from __future__ import annotations

import hashlib
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from chemxai_literature.classifiers import SectionClassifier
from chemxai_literature.config import Settings
from chemxai_literature.database import LiteratureDatabase
from chemxai_literature.exporters import RunExporter
from chemxai_literature.pipeline import LiteratureOrchestrator
from chemxai_literature.prompts import PromptRegistry
from chemxai_literature.providers import build_chat_provider
from chemxai_literature.providers.pymupdf_parser import PyMuPDFParser
from chemxai_literature.schemas.records import LiteratureRecord
from chemxai_literature.schemas.synthesis import SynthesisParameterOutput


def _run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S_%f")


def _paper_id(path: Path) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    return f"{path.stem.lower().replace(' ', '_')}_{digest}"


async def extract_folder(
    *,
    input_dir: Path,
    topic_file: Path,
    settings: Settings,
) -> dict[str, Any]:
    settings.require_api_key()

    input_dir = input_dir.resolve()
    topic_file = topic_file.resolve()
    if not topic_file.exists():
        raise FileNotFoundError(f"Topic file not found: {topic_file}")

    pdfs = sorted(input_dir.glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"No PDF files found in: {input_dir}")

    run_id = _run_id()
    run_dir = settings.root_dir / "output" / "runs" / run_id
    exporter = RunExporter(run_dir)
    database = LiteratureDatabase(settings.root_dir / "data" / "literature.sqlite")

    orchestrator = LiteratureOrchestrator(
        settings=settings,
        parser=PyMuPDFParser(settings.min_page_text_chars),
        chat=build_chat_provider(settings=settings, default_model=settings.extraction_model),
        classifier=SectionClassifier(),
        prompts=PromptRegistry(settings.root_dir / "prompts"),
    )

    topic = topic_file.read_text(encoding="utf-8")
    records: list[LiteratureRecord] = []
    errors: list[dict[str, str]] = []

    for pdf in pdfs:
        paper_id = _paper_id(pdf)
        try:
            state = await orchestrator.run(
                run_id=run_id,
                paper_id=paper_id,
                source_path=pdf,
                topic=topic,
            )
            record = state["record"]
            records.append(record)
            exporter.save_record(record, state.get("raw_llm_output", {}))
            database.upsert_record(record)
        except Exception as exc:
            errors.append(
                {
                    "source_file": pdf.name,
                    "paper_id": paper_id,
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                    "traceback": traceback.format_exc(),
                }
            )

    compounds = [
        compound
        for record in records
        for compound in record.compounds
        if compound.synthesis is not None
    ]
    syntheses: list[SynthesisParameterOutput] = [
        compound.synthesis for compound in compounds if compound.synthesis is not None
    ]
    exporter.save_combined_syntheses(compounds)

    manifest = {
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "topic_file": str(topic_file),
        "input_dir": str(input_dir),
        "paper_count": len(pdfs),
        "successful_papers": len(records),
        "failed_papers": len(errors),
        "synthesis_record_count": len(syntheses),
        "models": {
            "extraction": settings.extraction_model,
            "reasoning": settings.reasoning_model,
        },
        "prompt_versions": PromptRegistry(settings.root_dir / "prompts").manifest,
    }
    exporter.save_manifest(manifest)
    exporter.save_errors(errors)

    if records:
        exporter.refresh_latest(settings.root_dir / "output" / "latest")

    return {
        "run_id": run_id,
        "run_dir": str(run_dir),
        "successful_papers": len(records),
        "failed_papers": len(errors),
        "synthesis_record_count": len(syntheses),
    }
