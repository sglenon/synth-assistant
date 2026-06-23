"""Accuracy, hallucination, omission, evidence-support, and inter-rater metrics."""

from __future__ import annotations

import math
from typing import List

from chemxai_literature.annotation.schemas import RecordAnnotation


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _all_field_statuses(annotations: List[RecordAnnotation]) -> list[str]:
    """Flatten all reviewer statuses across all annotations."""
    statuses: list[str] = []
    for ann in annotations:
        for fr in ann.field_reviews:
            statuses.append(fr.reviewed_status)
    return statuses


def _interpret_rate(label: str, rate: float, threshold: float, low_is_good: bool) -> str:
    """Return a human-readable interpretation of a metric rate."""
    pct = f"{rate:.1%}"
    if low_is_good:
        quality = "within threshold" if rate <= threshold else "above threshold — review needed"
    else:
        quality = "above threshold" if rate >= threshold else "below threshold — review needed"
    return f"{label}: {rate:.4f} ({pct} — {quality})"


# ---------------------------------------------------------------------------
# Field accuracy
# ---------------------------------------------------------------------------

def calculate_field_accuracy(
    annotations: List[RecordAnnotation],
    ground_truth: dict | None = None,
) -> dict:
    """Calculate per-field and overall extraction accuracy.

    Parameters
    ----------
    annotations:
        Annotated records.
    ground_truth:
        Optional ``{field_name: correct_value}`` mapping for exact-match scoring.
        When provided, adds a ``ground_truth_match`` sub-dict to output.

    Returns
    -------
    dict with keys:
        - ``overall``: overall accuracy dict
        - ``per_field``: per-field accuracy dicts
        - ``interpretation``: human-readable summary string
    """
    from collections import defaultdict

    per_field: dict[str, dict] = defaultdict(
        lambda: {
            "correct": 0,
            "partial": 0,
            "incorrect": 0,
            "unsupported": 0,
            "missing": 0,
            "not_reported": 0,
            "ambiguous": 0,
            "total": 0,
        }
    )

    for ann in annotations:
        for fr in ann.field_reviews:
            bucket = per_field[fr.field_name]
            bucket["total"] += 1
            status = fr.reviewed_status
            if status == "Correct":
                bucket["correct"] += 1
            elif status == "Partially correct":
                bucket["partial"] += 1
            elif status == "Incorrect":
                bucket["incorrect"] += 1
            elif status == "Unsupported":
                bucket["unsupported"] += 1
            elif status == "Missing":
                bucket["missing"] += 1
            elif status == "Not reported":
                bucket["not_reported"] += 1
            elif status == "Ambiguous":
                bucket["ambiguous"] += 1

    # Compute per-field accuracy (correct / total excluding not_reported)
    per_field_accuracy: dict[str, dict] = {}
    for field, counts in per_field.items():
        denominator = counts["total"] - counts["not_reported"]
        accuracy = counts["correct"] / denominator if denominator > 0 else None
        per_field_accuracy[field] = {**counts, "accuracy": accuracy}

    # Overall aggregates
    totals: dict[str, int] = {
        "correct": 0,
        "partial": 0,
        "incorrect": 0,
        "unsupported": 0,
        "missing": 0,
        "not_reported": 0,
        "ambiguous": 0,
        "total": 0,
    }
    for counts in per_field.values():
        for k in totals:
            totals[k] += counts.get(k, 0)

    denom = totals["total"] - totals["not_reported"]
    overall_accuracy = totals["correct"] / denom if denom > 0 else 0.0

    result: dict = {
        "overall": {
            **totals,
            "accuracy": overall_accuracy,
        },
        "per_field": per_field_accuracy,
        "interpretation": (
            f"overall_accuracy: {overall_accuracy:.4f} ({overall_accuracy:.1%}) — "
            f"{totals['correct']}/{denom} fields correct (excluding 'Not reported')"
        ),
    }

    if ground_truth:
        gt_matches: dict[str, int] = {}
        for ann in annotations:
            for fr in ann.field_reviews:
                expected = ground_truth.get(fr.field_name)
                if expected is not None and fr.extracted_value is not None:
                    match = str(expected).strip().lower() == str(fr.extracted_value).strip().lower()
                    gt_matches[fr.field_name] = gt_matches.get(fr.field_name, 0) + int(match)
        result["ground_truth_match"] = gt_matches

    return result


# ---------------------------------------------------------------------------
# Hallucination rate
# ---------------------------------------------------------------------------

def calculate_hallucination_rate(annotations: List[RecordAnnotation]) -> float:
    """Calculate the hallucination rate across all annotated fields.

    Hallucination = ``Unsupported`` / (all populated fields, i.e. not ``Missing``
    and not ``Not reported``).

    Parameters
    ----------
    annotations:
        Annotated records.

    Returns
    -------
    float
        Hallucination rate in [0, 1].  Returns 0.0 when no populated fields exist.
    """
    unsupported = 0
    populated = 0

    for ann in annotations:
        for fr in ann.field_reviews:
            if fr.reviewed_status in ("Missing", "Not reported"):
                continue
            populated += 1
            if fr.reviewed_status == "Unsupported":
                unsupported += 1

    if populated == 0:
        return 0.0
    return unsupported / populated


def hallucination_report(annotations: List[RecordAnnotation]) -> str:
    """Return human-readable hallucination-rate string with threshold interpretation."""
    rate = calculate_hallucination_rate(annotations)
    return _interpret_rate("hallucination_rate", rate, threshold=0.15, low_is_good=True)


# ---------------------------------------------------------------------------
# Omission rate
# ---------------------------------------------------------------------------

def calculate_omission_rate(annotations: List[RecordAnnotation]) -> float:
    """Calculate the omission rate across all annotated fields.

    Omission = ``Missing`` / (all fields that are not ``Not reported``,
    i.e. fields that were reportable).

    Parameters
    ----------
    annotations:
        Annotated records.

    Returns
    -------
    float
        Omission rate in [0, 1].  Returns 0.0 when no reportable fields exist.
    """
    missing = 0
    reportable = 0

    for ann in annotations:
        for fr in ann.field_reviews:
            if fr.reviewed_status == "Not reported":
                continue
            reportable += 1
            if fr.reviewed_status == "Missing":
                missing += 1

    if reportable == 0:
        return 0.0
    return missing / reportable


def omission_report(annotations: List[RecordAnnotation]) -> str:
    """Return human-readable omission-rate string with threshold interpretation."""
    rate = calculate_omission_rate(annotations)
    return _interpret_rate("omission_rate", rate, threshold=0.20, low_is_good=True)


# ---------------------------------------------------------------------------
# Evidence support rate
# ---------------------------------------------------------------------------

def calculate_evidence_support_rate(annotations: List[RecordAnnotation]) -> float:
    """Calculate fraction of populated fields backed by a valid supporting quote.

    Evidence support = (fields whose ``EvidenceReviewResult.supports_extracted``
    is True) / (all populated factual fields, determined from ``FieldReviewResult``
    statuses that are not ``Missing`` or ``Not reported``).

    When no ``evidence_reviews`` are present, falls back to using ``Correct``
    field reviews as a proxy denominator.

    Parameters
    ----------
    annotations:
        Annotated records.

    Returns
    -------
    float
        Evidence-support rate in [0, 1].  Returns 0.0 when no evidence data exists.
    """
    supported = 0
    denominator = 0

    for ann in annotations:
        populated_count = sum(
            1
            for fr in ann.field_reviews
            if fr.reviewed_status not in ("Missing", "Not reported")
        )
        for er in ann.evidence_reviews:
            denominator += 1
            if er.supports_extracted:
                supported += 1

        # If no evidence_reviews present, estimate from field reviews
        if not ann.evidence_reviews:
            denominator += populated_count
            supported += sum(
                1
                for fr in ann.field_reviews
                if fr.reviewed_status == "Correct"
            )

    if denominator == 0:
        return 0.0
    return supported / denominator


def evidence_support_report(annotations: List[RecordAnnotation]) -> str:
    """Return human-readable evidence-support-rate string."""
    rate = calculate_evidence_support_rate(annotations)
    return _interpret_rate(
        "evidence_support_rate", rate, threshold=0.80, low_is_good=False
    )


# ---------------------------------------------------------------------------
# Inter-rater agreement (Cohen's kappa)
# ---------------------------------------------------------------------------

def calculate_inter_rater_agreement(
    primary_annotations: List[RecordAnnotation],
    secondary_annotations: List[RecordAnnotation],
) -> dict:
    """Calculate Cohen's kappa between two sets of pre-adjudication annotations.

    Annotations are matched by ``(anon_id, field_name)``.  Only pairs present
    in both sets are included.

    Parameters
    ----------
    primary_annotations:
        First rater's annotations.
    secondary_annotations:
        Second rater's annotations.

    Returns
    -------
    dict with keys:
        - ``kappa``: Cohen's kappa coefficient
        - ``ci_95``: tuple ``(lower, upper)`` approximate 95 % confidence interval
        - ``raw_agreement``: percentage of exact label matches
        - ``n_pairs``: number of matched (anon_id, field_name) pairs used
        - ``interpretation``: human-readable summary string
    """
    # Build lookup: (anon_id, field_name) -> status
    primary_map: dict[tuple[str, str], str] = {}
    for ann in primary_annotations:
        for fr in ann.field_reviews:
            primary_map[(ann.anon_id, fr.field_name)] = fr.reviewed_status

    secondary_map: dict[tuple[str, str], str] = {}
    for ann in secondary_annotations:
        for fr in ann.field_reviews:
            secondary_map[(ann.anon_id, fr.field_name)] = fr.reviewed_status

    # Intersect keys
    common_keys = sorted(set(primary_map) & set(secondary_map))
    n = len(common_keys)

    if n == 0:
        return {
            "kappa": None,
            "ci_95": (None, None),
            "raw_agreement": None,
            "n_pairs": 0,
            "interpretation": "No matched annotation pairs found.",
        }

    labels_a = [primary_map[k] for k in common_keys]
    labels_b = [secondary_map[k] for k in common_keys]

    # Raw agreement
    agrees = sum(a == b for a, b in zip(labels_a, labels_b))
    raw_agreement = agrees / n

    # Cohen's kappa (manual computation to avoid statsmodels dependency)
    categories = sorted(
        {
            "Correct",
            "Partially correct",
            "Incorrect",
            "Unsupported",
            "Missing",
            "Not reported",
            "Ambiguous",
        }
    )

    # Build confusion-matrix-based kappa
    cat_index = {c: i for i, c in enumerate(categories)}
    k = len(categories)
    mat = [[0] * k for _ in range(k)]
    for a, b in zip(labels_a, labels_b):
        i = cat_index.get(a, 0)
        j = cat_index.get(b, 0)
        mat[i][j] += 1

    row_sums = [sum(mat[i]) for i in range(k)]
    col_sums = [sum(mat[i][j] for i in range(k)) for j in range(k)]

    p_o = sum(mat[i][i] for i in range(k)) / n
    p_e = sum((row_sums[i] / n) * (col_sums[i] / n) for i in range(k))

    if abs(1 - p_e) < 1e-10:
        kappa = 1.0
    else:
        kappa = (p_o - p_e) / (1 - p_e)

    # Approximate 95 % CI via standard error (Fleiss 1981 approximation)
    if n > 1 and abs(1 - p_e) > 1e-10:
        se = math.sqrt(p_o * (1 - p_o) / (n * (1 - p_e) ** 2))
        ci_lower = max(-1.0, kappa - 1.96 * se)
        ci_upper = min(1.0, kappa + 1.96 * se)
    else:
        ci_lower = ci_upper = kappa

    # Qualitative interpretation of kappa
    if kappa >= 0.81:
        quality = "almost perfect agreement"
    elif kappa >= 0.61:
        quality = "substantial agreement"
    elif kappa >= 0.41:
        quality = "moderate agreement"
    elif kappa >= 0.21:
        quality = "fair agreement"
    else:
        quality = "slight or poor agreement"

    interpretation = (
        f"kappa={kappa:.3f} ({quality}); "
        f"raw_agreement={raw_agreement:.1%}; "
        f"95% CI [{ci_lower:.3f}, {ci_upper:.3f}]; "
        f"n={n} pairs"
    )

    return {
        "kappa": round(kappa, 6),
        "ci_95": (round(ci_lower, 6), round(ci_upper, 6)),
        "raw_agreement": round(raw_agreement, 6),
        "n_pairs": n,
        "interpretation": interpretation,
    }


# ---------------------------------------------------------------------------
# Metrics report
# ---------------------------------------------------------------------------

def generate_metrics_report(all_metrics: dict) -> str:
    """Generate a Markdown report from a metrics dictionary.

    Parameters
    ----------
    all_metrics:
        Dict containing any subset of:
        ``field_accuracy``, ``hallucination_rate``, ``omission_rate``,
        ``evidence_support_rate``, ``inter_rater_agreement``.

    Returns
    -------
    str
        Multi-line Markdown report.
    """
    lines: list[str] = [
        "# Extraction Quality Metrics Report\n",
        "---\n",
    ]

    # Field accuracy
    fa = all_metrics.get("field_accuracy")
    if fa:
        overall = fa.get("overall", {})
        acc = overall.get("accuracy", 0.0)
        lines.append("## Field Accuracy\n")
        lines.append(f"- **Overall accuracy**: {acc:.1%} ({overall.get('correct', 0)}/{overall.get('total', 0) - overall.get('not_reported', 0)} fields)\n")
        lines.append(f"- Correct: {overall.get('correct', 0)}\n")
        lines.append(f"- Partially correct: {overall.get('partial', 0)}\n")
        lines.append(f"- Incorrect: {overall.get('incorrect', 0)}\n")
        lines.append(f"- Unsupported: {overall.get('unsupported', 0)}\n")
        lines.append(f"- Missing: {overall.get('missing', 0)}\n")
        lines.append(f"- Not reported: {overall.get('not_reported', 0)}\n")
        lines.append(f"- Ambiguous: {overall.get('ambiguous', 0)}\n")

        interpretation = fa.get("interpretation", "")
        if interpretation:
            lines.append(f"\n> {interpretation}\n")
        lines.append("\n")

    # Hallucination rate
    hr = all_metrics.get("hallucination_rate")
    if hr is not None:
        lines.append("## Hallucination Rate\n")
        threshold = 0.15
        pct = f"{hr:.1%}"
        status = "within threshold (≤15%)" if hr <= threshold else "ABOVE threshold (>15%) — investigate"
        lines.append(f"- **Rate**: {hr:.4f} ({pct})\n")
        lines.append(f"- Status: {status}\n\n")

    # Omission rate
    omr = all_metrics.get("omission_rate")
    if omr is not None:
        lines.append("## Omission Rate\n")
        threshold = 0.20
        pct = f"{omr:.1%}"
        status = "within threshold (≤20%)" if omr <= threshold else "ABOVE threshold (>20%) — review prompt coverage"
        lines.append(f"- **Rate**: {omr:.4f} ({pct})\n")
        lines.append(f"- Status: {status}\n\n")

    # Evidence support rate
    esr = all_metrics.get("evidence_support_rate")
    if esr is not None:
        lines.append("## Evidence Support Rate\n")
        threshold = 0.80
        pct = f"{esr:.1%}"
        status = "meets threshold (≥80%)" if esr >= threshold else "BELOW threshold (<80%) — improve grounding"
        lines.append(f"- **Rate**: {esr:.4f} ({pct})\n")
        lines.append(f"- Status: {status}\n\n")

    # Inter-rater agreement
    ira = all_metrics.get("inter_rater_agreement")
    if ira:
        kappa = ira.get("kappa")
        ci = ira.get("ci_95", (None, None))
        raw_agr = ira.get("raw_agreement")
        n_pairs = ira.get("n_pairs", 0)
        interp = ira.get("interpretation", "")

        lines.append("## Inter-Rater Agreement (Cohen's κ)\n")
        if kappa is not None:
            lines.append(f"- **κ**: {kappa:.3f}\n")
            if ci[0] is not None:
                lines.append(f"- **95% CI**: [{ci[0]:.3f}, {ci[1]:.3f}]\n")
            if raw_agr is not None:
                lines.append(f"- **Raw agreement**: {raw_agr:.1%}\n")
            lines.append(f"- **Pairs evaluated**: {n_pairs}\n")
            lines.append(f"\n> {interp}\n")
        else:
            lines.append("- No matched pairs found.\n")
        lines.append("\n")

    lines.append("---\n")
    lines.append("*Generated by chemxai_literature annotation metrics module.*\n")

    return "".join(lines)
