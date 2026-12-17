"""Deterministic Learning Engine public API."""

from app.engine.adaptive import AdaptiveTechniqueSelector
from app.engine.debugger_rules import canonical_pair, diagnose_attempt, update_confusion_pair
from app.engine.fsrs import compute_retrievability, schedule_review, score_to_rating
from app.engine.knowledge_graph import (
    break_prerequisite_cycles,
    find_weak_prerequisites,
    next_recommended_concepts,
    topological_order,
)
from app.engine.mastery import calibration_score, refresh_retrievability, resolve_learning_state, update_mastery
from app.engine.types import (
    CORE_TECHNIQUES,
    AttemptEvidence,
    ConceptEdge,
    ConceptMasteryRecord,
    ConceptType,
    ConfidenceLevel,
    ConfusionPairRecord,
    DebuggerDiagnosis,
    ErrorCategory,
    LearningState,
    QuestionType,
    RecommendationResult,
    Technique,
    TechniqueScore,
    TechniqueStatsRecord,
)

__all__ = [
    "AdaptiveTechniqueSelector",
    "AttemptEvidence",
    "CORE_TECHNIQUES",
    "ConceptEdge",
    "ConceptMasteryRecord",
    "ConceptType",
    "ConfidenceLevel",
    "ConfusionPairRecord",
    "DebuggerDiagnosis",
    "ErrorCategory",
    "LearningState",
    "QuestionType",
    "RecommendationResult",
    "Technique",
    "TechniqueScore",
    "TechniqueStatsRecord",
    "break_prerequisite_cycles",
    "calibration_score",
    "canonical_pair",
    "compute_retrievability",
    "diagnose_attempt",
    "find_weak_prerequisites",
    "next_recommended_concepts",
    "refresh_retrievability",
    "resolve_learning_state",
    "schedule_review",
    "score_to_rating",
    "topological_order",
    "update_confusion_pair",
    "update_mastery",
]
