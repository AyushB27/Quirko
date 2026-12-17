"""Multi-dimensional mastery scoring and deterministic learning-state machine."""

from dataclasses import replace
from datetime import datetime, timezone

from app.engine.fsrs import compute_retrievability, schedule_review
from app.engine.types import (
    AttemptEvidence,
    ConceptMasteryRecord,
    ConfidenceLevel,
    LearningState,
    QuestionType,
)

CONFIDENCE_NUMERIC: dict[ConfidenceLevel, float] = {
    "low": 0.25,
    "medium": 0.60,
    "high": 0.95,
}

# Weight by cognitive depth (Section 6.4 & 7.7: independent transfer/teach-back weigh most)
QUESTION_TYPE_WEIGHTS: dict[QuestionType, float] = {
    "mcq": 0.25,
    "short_answer": 0.35,
    "feynman_teach_back": 0.45,
    "transfer": 0.45,
}


def calibration_score(confidence: ConfidenceLevel, is_correct: bool) -> float:
    """Measure confidence-vs-accuracy calibration in [-1.0, +1.0].

    High confidence on a wrong answer produces a strong negative score (illusion of competence).
    """
    c = CONFIDENCE_NUMERIC[confidence]
    actual = 1.0 if is_correct else 0.0
    error = abs(c - actual)
    # Map error in [0, 1] -> calibration in [+1, -1]
    return round(1.0 - 2.0 * error, 3)


def resolve_learning_state(
    *,
    attempt_count: int,
    understanding_score: float,
    retrievability: float,
    independent_pass_count: int,
    recent_error_streak: int,
    has_active_confusion: bool,
    last_attempt_was_assisted: bool,
    next_review_at: datetime | None,
    now: datetime,
) -> LearningState:
    """Resolve deterministic concept state from observed evidence."""
    if attempt_count == 0:
        return "not_explored"

    if has_active_confusion or recent_error_streak >= 2 or (attempt_count >= 2 and understanding_score < 0.45):
        return "struggling"

    is_due = next_review_at is not None and now >= next_review_at
    if (
        understanding_score >= 0.80
        and independent_pass_count >= 2
        and retrievability >= 0.85
        and not last_attempt_was_assisted
        and not is_due
    ):
        return "retained"

    if (
        understanding_score >= 0.65
        and independent_pass_count >= 1
        and (retrievability < 0.85 or is_due or last_attempt_was_assisted)
    ):
        return "needs_revision"

    return "learning"


def update_mastery(
    current: ConceptMasteryRecord,
    attempt: AttemptEvidence,
    *,
    has_active_confusion: bool = False,
    now: datetime | None = None,
) -> ConceptMasteryRecord:
    """Return an updated ConceptMasteryRecord after grading a student attempt."""
    current_time = now or attempt.created_at or datetime.now(timezone.utc)

    # Assisted answers cannot push understanding past a capped ceiling or count as independent passes
    alpha = QUESTION_TYPE_WEIGHTS[attempt.question_type]
    if not attempt.is_unassisted:
        alpha *= 0.4

    target_score = max(0.0, min(1.0, attempt.score))
    if current.attempt_count == 0:
        new_understanding = target_score if attempt.is_unassisted else min(0.55, target_score)
    else:
        new_understanding = (1.0 - alpha) * current.understanding_score + alpha * target_score
        if not attempt.is_unassisted:
            new_understanding = min(new_understanding, 0.64)

    new_understanding = round(max(0.0, min(1.0, new_understanding)), 3)

    if attempt.is_correct and attempt.is_unassisted and attempt.score >= 0.65:
        new_independent_passes = current.independent_pass_count + 1
        new_error_streak = 0
    elif attempt.is_correct:
        new_independent_passes = current.independent_pass_count
        new_error_streak = 0
    else:
        new_independent_passes = current.independent_pass_count
        new_error_streak = current.recent_error_streak + 1

    schedule = schedule_review(
        stability_days=current.stability_days,
        difficulty=current.difficulty,
        last_reviewed_at=current.last_reviewed_at,
        is_correct=attempt.is_correct,
        score=attempt.score,
        confidence=attempt.confidence,
        now=current_time,
    )

    new_attempt_count = current.attempt_count + 1
    new_state = resolve_learning_state(
        attempt_count=new_attempt_count,
        understanding_score=new_understanding,
        retrievability=schedule.retrievability,
        independent_pass_count=new_independent_passes,
        recent_error_streak=new_error_streak,
        has_active_confusion=has_active_confusion,
        last_attempt_was_assisted=not attempt.is_unassisted,
        next_review_at=schedule.next_review_at,
        now=current_time,
    )

    return replace(
        current,
        state=new_state,
        understanding_score=new_understanding,
        stability_days=schedule.stability_days,
        difficulty=schedule.difficulty,
        retrievability=schedule.retrievability,
        independent_pass_count=new_independent_passes,
        recent_error_streak=new_error_streak,
        attempt_count=new_attempt_count,
        last_reviewed_at=current_time,
        next_review_at=schedule.next_review_at,
    )


def refresh_retrievability(
    record: ConceptMasteryRecord,
    *,
    has_active_confusion: bool = False,
    now: datetime | None = None,
) -> ConceptMasteryRecord:
    """Recompute time-decayed retrievability and state without recording a new attempt."""
    current_time = now or datetime.now(timezone.utc)
    if record.last_reviewed_at is None or record.attempt_count == 0:
        return record

    elapsed_days = max(0.0, (current_time - record.last_reviewed_at).total_seconds() / 86400.0)
    r_now = round(compute_retrievability(elapsed_days, record.stability_days), 3)
    new_state = resolve_learning_state(
        attempt_count=record.attempt_count,
        understanding_score=record.understanding_score,
        retrievability=r_now,
        independent_pass_count=record.independent_pass_count,
        recent_error_streak=record.recent_error_streak,
        has_active_confusion=has_active_confusion,
        last_attempt_was_assisted=False,
        next_review_at=record.next_review_at,
        now=current_time,
    )
    return replace(record, retrievability=r_now, state=new_state)
