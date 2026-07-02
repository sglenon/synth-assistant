from __future__ import annotations

import argparse
import asyncio
import sys
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from chemxai_literature.config import Settings
from chemxai_literature.providers import build_chat_provider
from chemxai_literature.schemas.base import ReactionClass
from chemxai_literature.schemas.synthesis import SynthesisExtractionBatch


@dataclass(frozen=True)
class ValidationCase:
    name: str
    expected_class: ReactionClass
    excerpt: str


CASES = (
    ValidationCase(
        name="organic two-precursor",
        expected_class=ReactionClass.ORGANIC_TWO_PRECURSOR,
        excerpt=(
            "Synthesis of L1. 2-aminophenol (1 mmol) and salicylaldehyde "
            "(1 mmol) were dissolved in ethanol (20 mL). The mixture was "
            "refluxed for 4 h, then yellow crystals were collected in 78% yield."
        ),
    ),
    ValidationCase(
        name="metal complex",
        expected_class=ReactionClass.METAL_COMPLEX,
        excerpt=(
            "Synthesis of CuL1. Ligand L1 (0.5 mmol) was mixed with "
            "Cu(NO3)2.3H2O (0.5 mmol) in methanol. The solution was stirred "
            "for 2 h to afford a green Cu(II) complex."
        ),
    ),
    ValidationCase(
        name="inorganic",
        expected_class=ReactionClass.INORGANIC,
        excerpt=(
            "Synthesis of ZnO nanoparticles. Zinc acetate and citric acid were "
            "combined by a sol-gel method. The dried gel was calcined at 500 C "
            "for 3 h to produce crystalline ZnO powder."
        ),
    ),
)


SYSTEM_PROMPT = (
    "Extract synthesis records from chemistry text. Set reaction_class to one "
    "of organic_two_precursor, metal_complex, or inorganic. Fill only the class "
    "block matching the reaction_class and leave other class blocks null."
)


def _validate_case(case: ValidationCase, batch: SynthesisExtractionBatch) -> str:
    if not batch.syntheses:
        raise AssertionError(f"{case.name}: no syntheses returned")

    synthesis = batch.syntheses[0]
    if synthesis.reaction_class != case.expected_class:
        raise AssertionError(
            f"{case.name}: expected {case.expected_class.value}, "
            f"got {synthesis.reaction_type!r}"
        )

    if case.expected_class == ReactionClass.ORGANIC_TWO_PRECURSOR and not synthesis.organic:
        raise AssertionError(f"{case.name}: missing organic block")
    if case.expected_class == ReactionClass.METAL_COMPLEX and not synthesis.metal_complex:
        raise AssertionError(f"{case.name}: missing metal_complex block")
    if case.expected_class == ReactionClass.INORGANIC and not synthesis.inorganic:
        raise AssertionError(f"{case.name}: missing inorganic block")

    return synthesis.model_dump_json(indent=2)


async def _run(root_dir: Path) -> None:
    settings = Settings.from_env(root_dir)
    settings.require_api_key()
    provider = build_chat_provider(
        settings=settings,
        default_model=settings.extraction_model,
    )

    print(f"provider={settings.provider}")
    print(f"model={settings.extraction_model}")

    for case in CASES:
        batch, _ = await provider.extract(
            schema=SynthesisExtractionBatch,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=f"TEXT:\n{case.excerpt}",
            model=settings.extraction_model,
        )
        rendered = _validate_case(case, batch)
        print(f"\nPASS {case.name}: {case.expected_class.value}")
        print(rendered)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate provider structured output for synthesis extraction."
    )
    parser.add_argument(
        "--root-dir",
        type=Path,
        default=Path.cwd(),
        help="Project root containing .env and prompts.",
    )
    args = parser.parse_args()
    asyncio.run(_run(args.root_dir.resolve()))


if __name__ == "__main__":
    main()
