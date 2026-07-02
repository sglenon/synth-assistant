from __future__ import annotations

import asyncio
import shutil
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from chemxai_literature.config import Settings
from chemxai_literature.versioning import get_baseline_config
from chemxai_literature.workflows import (
    compare_experiment,
    extract_folder,
    optimize_conditions,
)

app = typer.Typer(
    no_args_is_help=True,
    help=(
        "chemxai-lit — evidence-grounded extraction of chemistry literature.\n\n"
        "Versioning: use 'version-report' to inspect the frozen baseline config. "
        "Pass --model-version / --prompt-version to 'extract' to pin specific versions. "
        "See docs/versioning.md for the full versioning guide."
    ),
)
console = Console()

# ---------------------------------------------------------------------------
# Corpus sub-app
# ---------------------------------------------------------------------------
corpus_app = typer.Typer(no_args_is_help=True, help="Corpus management commands.")
app.add_typer(corpus_app, name="corpus")


@app.command("init")
def initialize(root_dir: Path = typer.Option(Path.cwd(), exists=True, file_okay=False)) -> None:
    root = root_dir.resolve()
    directories = (
        root / "input" / "papers",
        root / "input" / "research-topic",
        root / "input" / "experimental-results" / "spectra",
        root / "output" / "runs",
        root / "output" / "latest",
        root / "data",
    )
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

    topic_file = root / "input" / "research-topic" / "topic.md"
    if not topic_file.exists():
        topic_file.write_text(
            "Synthesis of new aminoquinoline-derived Schiff bases for optical "
            "qualitative detection of Cu(II) ions.\n",
            encoding="utf-8",
        )
    console.print(f"Initialized project folders in [bold]{root}[/bold]")


@app.command("version-report")
def version_report_command(
    registry: Optional[Path] = typer.Option(
        None,
        "--registry",
        dir_okay=False,
        help="Path to prompt_registry.json. Omit to show baseline config only.",
    ),
    prompt_name: Optional[str] = typer.Option(
        None,
        "--prompt-name",
        help="Show the latest registered prompt version for this name.",
    ),
) -> None:
    """Print baseline model, temperature, seed, and (optionally) prompt version.

    The frozen baseline config is the single source of truth for all study
    extraction runs. See docs/versioning.md for details.
    """
    cfg = get_baseline_config()
    console.print("[bold]Baseline ModelConfig[/bold]")
    console.print(f"  model    : {cfg.model_id}")
    console.print(f"  temp     : {cfg.temperature}")
    console.print(f"  seed     : {cfg.seed}")
    console.print(f"  max_tok  : {cfg.max_tokens}")
    console.print(f"  frozen   : {cfg.frozen}")

    if registry is not None:
        if not registry.exists():
            console.print(f"[red]Registry file not found: {registry}[/red]")
            raise typer.Exit(1)
        from chemxai_literature.versioning import PromptRegistry

        reg = PromptRegistry(registry)
        if prompt_name:
            try:
                pv = reg.latest(prompt_name)
                console.print(f"\n[bold]Prompt version ({prompt_name})[/bold]")
                console.print(f"  version_id : {pv.version_id}")
                console.print(f"  model_id   : {pv.model_id}")
                console.print(f"  temperature: {pv.temperature}")
                console.print(f"  frozen     : {pv.is_frozen}")
                console.print(f"  created_at : {pv.created_at}")
            except KeyError as exc:
                console.print(f"[red]{exc}[/red]")
                raise typer.Exit(1)
        else:
            all_versions = reg.all_versions()
            console.print(f"\n[bold]Prompt registry[/bold] ({len(reg)} versions)")
            for pv in all_versions:
                frozen_flag = "[green]frozen[/green]" if pv.is_frozen else "[yellow]draft[/yellow]"
                console.print(f"  {pv.version_id:12s} {pv.name:30s} {frozen_flag}")


@app.command("extract")
def extract_command(
    input_dir: Path = typer.Option(
        Path("input/papers"),
        exists=True,
        file_okay=False,
    ),
    topic_file: Path = typer.Option(
        Path("input/research-topic/topic.md"),
        exists=True,
        dir_okay=False,
    ),
    root_dir: Path = typer.Option(Path.cwd(), exists=True, file_okay=False),
    model_version: Optional[str] = typer.Option(
        None,
        "--model-version",
        help=(
            "Override extraction model identifier (e.g. 'gpt-4o-2024-11-20'). "
            "Defaults to the frozen baseline. See 'chemxai-lit version-report'."
        ),
    ),
    prompt_version: Optional[str] = typer.Option(
        None,
        "--prompt-version",
        help=(
            "Prompt version_id to use (e.g. 'v1.0'). Requires --registry. "
            "When omitted the extraction uses the built-in prompt templates."
        ),
    ),
    registry: Optional[Path] = typer.Option(
        None,
        "--registry",
        dir_okay=False,
        help="Path to prompt_registry.json (required when --prompt-version is set).",
    ),
) -> None:
    """Extract synthesis conditions from PDFs in input/papers/.

    Version flags (--model-version, --prompt-version) let you pin exact model
    snapshots and prompt versions for reproducible study runs.
    See docs/versioning.md for the full versioning workflow.
    """
    if prompt_version and registry is None:
        console.print("[red]--prompt-version requires --registry[/red]")
        raise typer.Exit(1)

    if model_version:
        console.print(f"[yellow]Model override: {model_version}[/yellow]")
    if prompt_version:
        console.print(f"[yellow]Prompt version override: {prompt_version}[/yellow]")

    settings = Settings.from_env(root_dir)
    result = asyncio.run(
        extract_folder(
            input_dir=input_dir,
            topic_file=topic_file,
            settings=settings,
        )
    )
    console.print_json(data=result)


@app.command("compare")
def compare_command(
    experiment_json: Path = typer.Option(..., exists=True, dir_okay=False),
    root_dir: Path = typer.Option(Path.cwd(), exists=True, file_okay=False),
) -> None:
    settings = Settings.from_env(root_dir)
    path = asyncio.run(
        compare_experiment(
            experiment_json=experiment_json,
            settings=settings,
        )
    )
    console.print(f"Saved comparison to [bold]{path}[/bold]")


@app.command("optimize")
def optimize_command(
    comparison_json: Path = typer.Option(..., exists=True, dir_okay=False),
    root_dir: Path = typer.Option(Path.cwd(), exists=True, file_okay=False),
) -> None:
    settings = Settings.from_env(root_dir)
    path = asyncio.run(
        optimize_conditions(
            comparison_json=comparison_json,
            settings=settings,
        )
    )
    console.print(f"Saved recommendations to [bold]{path}[/bold]")


@app.command("topic")
def topic_command(
    text: str | None = typer.Argument(None, help="New topic text. Omit to print current topic."),
    root_dir: Path = typer.Option(Path.cwd(), exists=True, file_okay=False),
) -> None:
    topic_file = root_dir.resolve() / "input" / "research-topic" / "topic.md"
    if text is None:
        if topic_file.exists():
            console.print(topic_file.read_text(encoding="utf-8").strip())
        else:
            console.print("[yellow]No topic file found. Run chemxai-lit init first.[/yellow]")
    else:
        topic_file.parent.mkdir(parents=True, exist_ok=True)
        topic_file.write_text(text.strip() + "\n", encoding="utf-8")
        console.print(f"Topic updated: [bold]{text.strip()}[/bold]")


@app.command("upload")
def upload_command(
    pdf: Path = typer.Argument(..., exists=True, dir_okay=False, help="PDF file to upload."),
    root_dir: Path = typer.Option(Path.cwd(), exists=True, file_okay=False),
) -> None:
    if pdf.suffix.lower() != ".pdf":
        console.print(f"[red]Expected a .pdf file, got: {pdf.suffix}[/red]")
        raise typer.Exit(1)
    dest_dir = root_dir.resolve() / "input" / "papers"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / pdf.name
    shutil.copy2(pdf, dest)
    console.print(f"Uploaded [bold]{pdf.name}[/bold] → input/papers/")


@corpus_app.command("create-corpus")
def create_corpus_command(
    papers_dir: Path = typer.Option(
        Path("input/papers"),
        "--papers-dir",
        help="Directory containing PDF papers.",
        file_okay=False,
    ),
    output_dir: Path = typer.Option(
        Path("data"),
        "--output-dir",
        help="Directory where manifest.csv and screening_template.csv are written.",
        file_okay=False,
    ),
) -> None:
    """Scan input/papers/, create a corpus manifest and a screening template."""
    from chemxai_literature.corpus.manifest import create_corpus_manifest
    from chemxai_literature.corpus.screening import create_screening_log

    papers_path = papers_dir.resolve()
    output_path = output_dir.resolve()

    if not papers_path.exists():
        console.print(f"[red]Papers directory not found: {papers_path}[/red]")
        raise typer.Exit(1)

    output_path.mkdir(parents=True, exist_ok=True)

    console.print(f"Scanning [bold]{papers_path}[/bold] for PDFs …")
    manifest_df = create_corpus_manifest(papers_path)
    manifest_csv = output_path / "manifest.csv"
    manifest_df.to_csv(manifest_csv, index=False)
    console.print(f"  Manifest saved → [bold]{manifest_csv}[/bold] ({len(manifest_df)} papers)")

    pdfs = sorted(papers_path.glob("*.pdf"))
    screening_df = create_screening_log(
        candidate_papers=pdfs,
        inclusion_criteria={
            "language": "Papers must be in English",
            "topic": "Must be relevant to the research topic",
            "type": "Must be primary research articles",
        },
    )
    screening_csv = output_path / "screening_template.csv"
    screening_df.to_csv(screening_csv, index=False)
    console.print(
        f"  Screening template saved → [bold]{screening_csv}[/bold] ({len(screening_df)} entries)"
    )


@corpus_app.command("validate-corpus")
def validate_corpus_command(
    papers_dir: Path = typer.Option(
        Path("input/papers"),
        "--papers-dir",
        file_okay=False,
    ),
    manifest_csv: Path = typer.Option(
        Path("data/manifest.csv"),
        "--manifest",
        dir_okay=False,
    ),
) -> None:
    """Check corpus integrity: all papers exist, manifest has no duplicates."""
    import pandas as pd

    from chemxai_literature.corpus.manifest import validate_manifest

    papers_path = papers_dir.resolve()
    manifest_path = manifest_csv.resolve()

    if not manifest_path.exists():
        console.print(f"[red]Manifest not found: {manifest_path}[/red]")
        raise typer.Exit(1)

    manifest_df = pd.read_csv(manifest_path)
    valid = validate_manifest(manifest_df, papers_directory=papers_path)

    if valid:
        console.print("[green]Corpus manifest is valid.[/green]")
    else:
        console.print("[red]Corpus manifest validation FAILED.[/red]")
        console.print(
            "Check for: missing required columns, duplicate paper_id values, "
            "or PDFs listed in the manifest that cannot be found on disk."
        )
        raise typer.Exit(1)


@corpus_app.command("validate-parsing")
def validate_parsing_command(
    papers_dir: Path = typer.Option(
        Path("input/papers"),
        "--papers-dir",
        file_okay=False,
    ),
    min_chars: int = typer.Option(
        100,
        "--min-chars",
        help="Minimum total character count to consider parsing successful.",
    ),
) -> None:
    """Test each PDF in the corpus for successful text extraction."""
    from chemxai_literature.corpus.parsing import generate_validation_report, validate_parsing

    papers_path = papers_dir.resolve()

    if not papers_path.exists():
        console.print(f"[red]Papers directory not found: {papers_path}[/red]")
        raise typer.Exit(1)

    console.print(f"Validating parsing for PDFs in [bold]{papers_path}[/bold] …")
    results = validate_parsing(papers_path, min_chars=min_chars)
    report = generate_validation_report(results)
    console.print(report)

    errors = [pid for pid, (status, _, _) in results.items() if status == "error"]
    if errors:
        raise typer.Exit(1)


@app.command("generate-manuscript")
def generate_manuscript_command(
    output_dir: Path = typer.Option(
        Path("output/manuscript"),
        "--output-dir",
        help="Directory to write manuscript.md, figures/, and tables/.",
        file_okay=False,
    ),
    metrics_json: Path = typer.Option(
        None,
        "--metrics-json",
        help="Path to validation metrics JSON file.",
        dir_okay=False,
    ),
    batches_json: Path = typer.Option(
        None,
        "--batches-json",
        help="Path to experimental batches JSON or CSV file.",
        dir_okay=False,
    ),
    ftir_json: Path = typer.Option(
        None,
        "--ftir-json",
        help="Path to FTIR analysis results JSON file.",
        dir_okay=False,
    ),
    config_json: Path = typer.Option(
        None,
        "--config-json",
        help="Path to pipeline infrastructure config JSON file.",
        dir_okay=False,
    ),
    manifest_csv: Path = typer.Option(
        None,
        "--manifest-csv",
        help="Path to corpus manifest CSV file.",
        dir_okay=False,
    ),
    error_analysis_json: Path = typer.Option(
        None,
        "--error-analysis-json",
        help="Path to error taxonomy JSON file.",
        dir_okay=False,
    ),
) -> None:
    """Orchestrate full manuscript generation: sections, figures, and tables."""
    from chemxai_literature.manuscript.orchestrator import ManuscriptGenerator

    generator = ManuscriptGenerator(
        metrics_path=metrics_json,
        batches_path=batches_json,
        ftir_results_path=ftir_json,
        config_path=config_json,
        manifest_path=manifest_csv,
        error_analysis_path=error_analysis_json,
    )
    manuscript = generator.generate_manuscript(output_dir=output_dir)
    n_lines = manuscript.count("\n")
    console.print(
        f"Manuscript generated: [bold]{output_dir / 'manuscript.md'}[/bold] ({n_lines} lines)"
    )
    console.print(f"  Figures → [bold]{output_dir / 'figures'}[/bold]")
    console.print(f"  Tables  → [bold]{output_dir / 'tables'}[/bold]")


if __name__ == "__main__":
    app()
