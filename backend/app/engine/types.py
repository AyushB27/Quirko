"""Shared domain types for Quirko's deterministic learning engine."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

ConceptType = Literal["abstract_mechanism", "ordered_list", "comparative", "procedure"]
LearningState = Literal["not_explored", "learning", "needs_revision", "struggling", "retained"]
ConfidenceLevel = Literal["low", "medium", "high"]
Technique = Literal[
    "analogy",
    "absurd_story",
    "mnemonic",
    "comparison_table",
    "feynman_teach_back",
    "active_recall",
]
QuestionType = Literal["mcq", "short_answer", "feynman_teach_back", "transfer"]
ErrorCategory = Literal[
    "none",
    "slip",
    "recall_failure",
    "conceptual_misunderstanding",
    "concept_confusion",
    "missing_prerequisite",
]
EdgeType = Literal["prerequisite", "related", "often_confused_with"]

CORE_TECHNIQUES: tuple[Technique, ...] = (
    "analogy",
    "absurd_story",
    "mnemonic",
    "comparison_table",
    "feynman_teach_back",
    "active_recall",
)


@dataclass(frozen=True)
class ConceptEdge:
    """Directed or symmetric edge between two concepts in a learning space."""

    source_concept_id: str
    target_concept_id: str
    edge_type: EdgeType
    weight: float = 1.0


@dataclass
class ConceptMasteryRecord:
    """Multi-dimensional mastery state for a single concept."""

    concept_id: str
    state: LearningState = "not_explored"
    understanding_score: float = 0.0
    stability_days: float = 0.0
    difficulty: float = 5.0
    retrievability: float = 0.0
    independent_pass_count: int = 0
    recent_error_streak: int = 0
    attempt_count: int = 0
    last_reviewed_at: datetime | None = None
    next_review_at: datetime | None = None


@dataclass(frozen=True)
class AttemptEvidence:
    """Observed evidence from a single graded student response."""

    response_id: str
    concept_id: str
    question_type: QuestionType
    is_correct: bool
    score: float
    confidence: ConfidenceLevel
    is_unassisted: bool = True
    technique_used_before: Technique | None = None
    confused_with_concept_id: str | None = None
    semantic_error_hint: ErrorCategory | None = None
    created_at: datetime | None = None


@dataclass
class ConfusionPairRecord:
    """Tracks recurring confusion between two concepts."""

    concept_a_id: str
    concept_b_id: str
    occurrence_count: int = 0
    status: Literal["active", "resolved"] = "active"
    evidence_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class TechniqueStatsRecord:
    """Observed historical effectiveness of a technique for a student/space."""

    technique: Technique
    attempts: int = 0
    subsequent_passes: int = 0
    rejections: int = 0


@dataclass(frozen=True)
class DebuggerDiagnosis:
    """Deterministic diagnosis output produced after evaluating attempt evidence."""

    should_intervene: bool
    error_category: ErrorCategory
    confused_with_concept_id: str | None
    missing_prerequisite_ids: list[str]
    evidence_response_ids: list[str]
    recommended_technique: Technique | None
    summary: str


@dataclass(frozen=True)
class TechniqueScore:
    """Scored candidate technique with an inspectable explanation."""

    technique: Technique
    score: float
    reason: str


@dataclass(frozen=True)
class RecommendationResult:
    """Ranked teaching technique recommendation from the adaptive engine."""

    recommended: Technique
    ranked: list[TechniqueScore]
    reason: str
