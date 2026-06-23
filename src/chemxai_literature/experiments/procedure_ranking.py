"""Procedure ranking workflow for selecting synthesis procedures."""

from __future__ import annotations

import csv
from pathlib import Path

from chemxai_literature.experiments.schemas import ProcedureRankingResult, SynthesisProcedure

# Target reference values for scoring (representative Schiff-base synthesis)
_TARGET_AMINES = {"benzaldehyde", "salicylaldehyde", "2-hydroxybenzaldehyde"}
_TARGET_SOLVENTS = {"ethanol", "methanol", "dmf", "acetonitrile", "water"}
_TARGET_REACTION_TYPES = {"condensation", "schiff", "imine", "reflux"}
_AVAILABLE_REAGENTS = {
    "triethylamine",
    "acetic acid",
    "sodium sulfate",
    "magnesium sulfate",
    "ethanol",
    "methanol",
    "dmf",
    "acetonitrile",
    "water",
}

DEFAULT_WEIGHTS: dict[str, float] = {
    "structural_similarity": 0.30,
    "reaction_type_similarity": 0.20,
    "completeness": 0.20,
    "reagent_availability": 0.15,
    "solvent_relevance": 0.15,
}


def _score_structural_similarity(procedure: SynthesisProcedure) -> float:
    """Score based on presence of amine/aldehyde components (0-1)."""
    score = 0.0
    if procedure.amine:
        score += 0.5
    if procedure.aldehyde:
        ald_lower = procedure.aldehyde.lower()
        if any(ref in ald_lower for ref in _TARGET_AMINES):
            score += 0.5
        else:
            score += 0.3
    elif procedure.extracted_text:
        # Partial credit if text mentions aldehyde-type components
        text_lower = procedure.extracted_text.lower()
        if any(t in text_lower for t in ("aldehyde", "benzaldehyde", "salicylaldehyde")):
            score += 0.2
    return min(score, 1.0)


def _score_reaction_type_similarity(procedure: SynthesisProcedure) -> float:
    """Score based on reaction type keywords in extracted text (0-1)."""
    if not procedure.extracted_text:
        return 0.3  # neutral when no text
    text_lower = procedure.extracted_text.lower()
    hits = sum(1 for kw in _TARGET_REACTION_TYPES if kw in text_lower)
    return min(hits / max(len(_TARGET_REACTION_TYPES), 1), 1.0)


def _score_completeness(procedure: SynthesisProcedure) -> float:
    """Use the procedure's own completeness_score directly."""
    return procedure.completeness_score


def _score_reagent_availability(procedure: SynthesisProcedure) -> float:
    """Fraction of reagents that are commonly available (0-1)."""
    if not procedure.reagents:
        return 0.5  # unknown — neutral
    available = sum(
        1 for r in procedure.reagents if r.lower() in _AVAILABLE_REAGENTS
    )
    return available / len(procedure.reagents)


def _score_solvent_relevance(procedure: SynthesisProcedure) -> float:
    """Score based on how common/green the solvent is (0-1)."""
    if not procedure.solvent:
        return 0.3
    solvent_lower = procedure.solvent.lower()
    if solvent_lower in _TARGET_SOLVENTS:
        return 1.0
    # Partial credit for common solvents
    if any(s in solvent_lower for s in ("chloroform", "dichloromethane", "thf", "toluene")):
        return 0.5
    return 0.2


def score_procedure(
    procedure: SynthesisProcedure,
    criteria_weights: dict[str, float] | None = None,
) -> float:
    """Compute a weighted score [0, 1] for a synthesis procedure.

    Args:
        procedure: The procedure to score.
        criteria_weights: Optional weight dict. Must sum to 1.0.
                         Keys: structural_similarity, reaction_type_similarity,
                         completeness, reagent_availability, solvent_relevance.

    Returns:
        Weighted score in [0, 1].
    """
    weights = criteria_weights if criteria_weights is not None else DEFAULT_WEIGHTS
    criteria_fns = {
        "structural_similarity": _score_structural_similarity,
        "reaction_type_similarity": _score_reaction_type_similarity,
        "completeness": _score_completeness,
        "reagent_availability": _score_reagent_availability,
        "solvent_relevance": _score_solvent_relevance,
    }
    total = 0.0
    for criterion, weight in weights.items():
        fn = criteria_fns.get(criterion)
        if fn is not None:
            total += weight * fn(procedure)
    return round(total, 6)


def rank_procedures(
    procedures: list[SynthesisProcedure],
    top_n: int = 8,
    criteria_weights: dict[str, float] | None = None,
    output_csv: Path | None = None,
) -> list[ProcedureRankingResult]:
    """Rank procedures by score and return top N results.

    Args:
        procedures: List of procedures to rank.
        top_n: Maximum number of results to return.
        criteria_weights: Optional custom weights (see score_procedure).
        output_csv: If provided, save all ranking results to this CSV path.

    Returns:
        Sorted list of ProcedureRankingResult (highest score first), length <= top_n.
    """
    weights = criteria_weights if criteria_weights is not None else DEFAULT_WEIGHTS

    criteria_fns = {
        "structural_similarity": _score_structural_similarity,
        "reaction_type_similarity": _score_reaction_type_similarity,
        "completeness": _score_completeness,
        "reagent_availability": _score_reagent_availability,
        "solvent_relevance": _score_solvent_relevance,
    }

    scored: list[tuple[float, dict[str, float], SynthesisProcedure]] = []
    for proc in procedures:
        criteria_scores = {
            criterion: fn(proc) for criterion, fn in criteria_fns.items()
        }
        total = sum(weights.get(k, 0.0) * v for k, v in criteria_scores.items())
        scored.append((round(total, 6), criteria_scores, proc))

    # Sort descending by score, then by procedure_id for determinism
    scored.sort(key=lambda x: (-x[0], x[2].procedure_id))

    results: list[ProcedureRankingResult] = []
    for rank, (score, criteria_scores, proc) in enumerate(scored, start=1):
        results.append(
            ProcedureRankingResult(
                procedure_id=proc.procedure_id,
                ranking_score=score,
                rank=rank,
                criteria_scores=criteria_scores,
            )
        )

    if output_csv is not None:
        _save_ranking_csv(results, output_csv)

    return results[:top_n]


def _save_ranking_csv(results: list[ProcedureRankingResult], path: Path) -> None:
    """Write ranking results to a CSV file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "rank",
        "procedure_id",
        "ranking_score",
        "chemist_approved",
        "adaptation_notes",
        "structural_similarity",
        "reaction_type_similarity",
        "completeness",
        "reagent_availability",
        "solvent_relevance",
    ]
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow(
                {
                    "rank": r.rank,
                    "procedure_id": r.procedure_id,
                    "ranking_score": r.ranking_score,
                    "chemist_approved": r.chemist_approved,
                    "adaptation_notes": r.adaptation_notes,
                    **r.criteria_scores,
                }
            )
