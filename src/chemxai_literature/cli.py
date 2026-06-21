from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console

from chemxai_literature.config import Settings
from chemxai_literature.workflows import (
    compare_experiment,
    extract_folder,
    optimize_conditions,
)

app = typer.Typer(no_args_is_help=True)
console = Console()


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
) -> None:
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


if __name__ == "__main__":
    app()
