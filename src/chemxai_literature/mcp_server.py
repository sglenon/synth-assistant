from __future__ import annotations

import os
import shutil
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from chemxai_literature.config import Settings
from chemxai_literature.database import LiteratureDatabase
from chemxai_literature.workflows import compare_experiment, extract_folder, optimize_conditions

mcp = FastMCP("ChemXAI Literature Assistant")


def _root() -> Path:
    return Path(os.getenv("CHEMXAI_ROOT", Path.cwd())).resolve()


def _settings() -> Settings:
    return Settings.from_env(_root())


def _db() -> LiteratureDatabase:
    return LiteratureDatabase(_root() / "data" / "literature.sqlite")


# ── Topic management ──────────────────────────────────────────────────────────


@mcp.tool()
def get_topic() -> str:
    """Return the current research topic from input/research-topic/topic.md."""
    topic_file = _root() / "input" / "research-topic" / "topic.md"
    if not topic_file.exists():
        return "No topic file found. Run `chemxai-lit init` first."
    return topic_file.read_text(encoding="utf-8").strip()


@mcp.tool()
def set_topic(topic: str) -> str:
    """Overwrite the research topic in input/research-topic/topic.md."""
    topic_file = _root() / "input" / "research-topic" / "topic.md"
    topic_file.parent.mkdir(parents=True, exist_ok=True)
    topic_file.write_text(topic.strip() + "\n", encoding="utf-8")
    return f"Topic updated: {topic.strip()}"


# ── Paper management ──────────────────────────────────────────────────────────


@mcp.tool()
def upload_paper(file_path: str) -> str:
    """Copy a local PDF into input/papers/ so it will be picked up by run_extract."""
    src = Path(file_path).expanduser().resolve()
    if not src.exists():
        return f"File not found: {src}"
    if src.suffix.lower() != ".pdf":
        return f"Expected a .pdf file, got: {src.suffix}"
    dest_dir = _root() / "input" / "papers"
    dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest_dir / src.name)
    return f"Uploaded {src.name} → input/papers/"


@mcp.tool()
def list_papers() -> list[str]:
    """List all PDF files currently staged in input/papers/."""
    papers_dir = _root() / "input" / "papers"
    if not papers_dir.exists():
        return []
    return sorted(p.name for p in papers_dir.glob("*.pdf"))


# ── Pipeline workflows ────────────────────────────────────────────────────────


@mcp.tool()
async def run_extract() -> dict:
    """Run the 7-stage extraction pipeline on all PDFs in input/papers/. Returns a run summary."""
    settings = _settings()
    settings.require_api_key()
    root = _root()
    return await extract_folder(
        input_dir=root / "input" / "papers",
        topic_file=root / "input" / "research-topic" / "topic.md",
        settings=settings,
    )


@mcp.tool()
async def run_compare(experiment_json_path: str) -> str:
    """Compare an experimental result JSON against the literature database.

    experiment_json_path: absolute or relative path to the experiment JSON file
    (e.g. input/experimental-results/my_experiment.json).
    Returns the path to the saved comparison output file.
    """
    settings = _settings()
    settings.require_api_key()
    path = await compare_experiment(
        experiment_json=Path(experiment_json_path).expanduser().resolve(),
        settings=settings,
    )
    return str(path)


@mcp.tool()
async def run_optimize(comparison_json_path: str) -> str:
    """Generate 3–5 ranked next-experiment recommendations from a comparison output file.

    comparison_json_path: path to a file produced by run_compare.
    Returns the path to the saved recommendations file.
    """
    settings = _settings()
    settings.require_api_key()
    path = await optimize_conditions(
        comparison_json=Path(comparison_json_path).expanduser().resolve(),
        settings=settings,
    )
    return str(path)


# ── Database queries ──────────────────────────────────────────────────────────


@mcp.tool()
def query_literature(limit: int = 20) -> list[dict]:
    """Return up to `limit` synthesis condition records from the literature database."""
    return _db().list_syntheses(limit=limit)


@mcp.tool()
def get_status() -> dict:
    """Return a project overview: current topic, staged PDFs, DB record count, latest run path."""
    root = _root()
    topic_file = root / "input" / "research-topic" / "topic.md"
    papers_dir = root / "input" / "papers"

    topic = topic_file.read_text(encoding="utf-8").strip() if topic_file.exists() else None
    papers = sorted(p.name for p in papers_dir.glob("*.pdf")) if papers_dir.exists() else []

    db_count = 0
    db_path = root / "data" / "literature.sqlite"
    if db_path.exists():
        db_count = len(LiteratureDatabase(db_path).list_syntheses(limit=9999))

    latest = root / "output" / "latest"
    return {
        "topic": topic,
        "uploaded_papers": papers,
        "paper_count": len(papers),
        "db_synthesis_records": db_count,
        "latest_run": str(latest.resolve()) if latest.exists() else None,
    }


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
