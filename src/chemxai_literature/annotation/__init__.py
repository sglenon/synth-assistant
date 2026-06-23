"""Annotation infrastructure for human review and quality metrics."""

from chemxai_literature.annotation.schemas import (
    EvidenceReviewResult,
    FieldReviewResult,
    RationaleReviewResult,
    RecordAnnotation,
    ReviewStatus,
)
from chemxai_literature.annotation.audit_export import (
    export_records_to_csv,
    generate_reviewer_guidelines,
)
from chemxai_literature.annotation.audit_import import import_annotations_from_csv
from chemxai_literature.annotation.metrics import (
    calculate_field_accuracy,
    calculate_hallucination_rate,
    calculate_inter_rater_agreement,
    calculate_omission_rate,
    calculate_evidence_support_rate,
    generate_metrics_report,
)
from chemxai_literature.annotation.sampling import generate_validation_sample

__all__ = [
    # schemas
    "FieldReviewResult",
    "EvidenceReviewResult",
    "RationaleReviewResult",
    "RecordAnnotation",
    "ReviewStatus",
    # export
    "export_records_to_csv",
    "generate_reviewer_guidelines",
    # import
    "import_annotations_from_csv",
    # metrics
    "calculate_field_accuracy",
    "calculate_hallucination_rate",
    "calculate_omission_rate",
    "calculate_evidence_support_rate",
    "calculate_inter_rater_agreement",
    "generate_metrics_report",
    # sampling
    "generate_validation_sample",
]
