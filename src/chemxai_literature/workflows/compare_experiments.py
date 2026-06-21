from __future__ import annotations

import json
from pathlib import Path

from chemxai_literature.config import Settings
from chemxai_literature.database import LiteratureDatabase
from chemxai_literature.prompts import PromptRegistry
from chemxai_literature.providers.openai_chat import OpenAIChatProvider
from chemxai_literature.schemas.comparison import (
    ExperimentalConditionInput,
    ExperimentComparisonOutput,
)


async def compare_experiment(
    *,
    experiment_json: Path,
    settings: Settings,
    limit: int = 30,
) -> Path:
    settings.require_api_key()

    experiment = ExperimentalConditionInput.model_validate_json(
        experiment_json.read_text(encoding="utf-8")
    )
    database = LiteratureDatabase(settings.root_dir / "data" / "literature.sqlite")
    literature = database.list_syntheses(limit=limit)
    if not literature:
        raise RuntimeError("The literature database is empty. Run extraction first.")

    prompts = PromptRegistry(settings.root_dir / "prompts")
    provider = OpenAIChatProvider(
        api_key=settings.openai_api_key,
        default_model=settings.reasoning_model,
    )
    result, _ = await provider.extract(
        schema=ExperimentComparisonOutput,
        system_prompt=prompts.load("compare_experiment"),
        user_prompt=(
            "EXPERIMENTAL RESULT:\n"
            + experiment.model_dump_json(indent=2)
            + "\n\nVALIDATED LITERATURE SYNTHESIS RECORDS:\n"
            + json.dumps(literature, ensure_ascii=False, indent=2)
        ),
        model=settings.reasoning_model,
    )
    result.your_conditions = experiment.model_dump(mode="json")

    output_dir = settings.root_dir / "output" / "comparisons"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{experiment_json.stem}_comparison.json"
    output_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return output_path
