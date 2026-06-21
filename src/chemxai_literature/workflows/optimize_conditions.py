from __future__ import annotations

import json
from pathlib import Path

from chemxai_literature.config import Settings
from chemxai_literature.database import LiteratureDatabase
from chemxai_literature.prompts import PromptRegistry
from chemxai_literature.providers.openai_chat import OpenAIChatProvider
from chemxai_literature.schemas.comparison import ExperimentComparisonOutput
from chemxai_literature.schemas.optimization import OptimizationRecommendationOutput


async def optimize_conditions(
    *,
    comparison_json: Path,
    settings: Settings,
    limit: int = 30,
) -> Path:
    settings.require_api_key()

    comparison = ExperimentComparisonOutput.model_validate_json(
        comparison_json.read_text(encoding="utf-8")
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
        schema=OptimizationRecommendationOutput,
        system_prompt=prompts.load("propose_next_experiments"),
        user_prompt=(
            "VALIDATED COMPARISON:\n"
            + comparison.model_dump_json(indent=2)
            + "\n\nVALIDATED LITERATURE SYNTHESIS RECORDS:\n"
            + json.dumps(literature, ensure_ascii=False, indent=2)
        ),
        model=settings.reasoning_model,
    )
    result.based_on_comparison_ids = [comparison.id]

    output_dir = settings.root_dir / "output" / "optimal-parameters"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{comparison_json.stem}_recommendations.json"
    output_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return output_path
