"""Deterministic FSRS-inspired spaced repetition scheduler."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.engine.types import ConfidenceLevel

# Rating scale: 1 = Again, 2 = Hard, 3 = Good, 4 = Easy
FSRS_INIT_STABILITY = {
    1: 0.4,
    2: 1.0,
    3: 2.5,
    4: 5.0,
}


@dataclass(frozen=True)
class ScheduleUpdate:
    """Result of updating spaced-repetition parameters after a review."""

    rating: int
    stability_days: float
    difficulty: float
    retrievability: float
    interval_days: float
    next_review_at: datetime


def compute_retrievability(elapsed_days: float, stability_days: float) -> float:
    """Compute FSRS power-law retrievability R(t) in [0.0, 1.0]."""
    if stability_days <= 0.0:
        return 0.0
    if elapsed_days <= 0.0:
        return 1.0
    return 1.0 / (1.0 + elapsed_days / (9.0 * stability_days))


def score_to_rating(is_correct: bool, score: float, confidence: ConfidenceLevel) -> int:
    """Map observed correctness, rubric score, and confidence into an FSRS rating (1..4)."""
    if not is_correct or score < 0.55:
        return 1
    if score < 0.75 or confidence == "low":
        return 2
    if score >= 0.90 and confidence == "high":
        return 4
    return 3


def schedule_review(
    *,
    stability_days: float,
    difficulty: float,
    last_reviewed_at: datetime | None,
    is_correct: bool,
    score: float,
    confidence: ConfidenceLevel,
    now: datetime | None = None,
) -> ScheduleUpdate:
    """Compute updated FSRS stability, difficulty, and next review timestamp."""
    current_time = now or datetime.now(timezone.utc)
    rating = score_to_rating(is_correct=is_correct, score=score, confidence=confidence)

    if last_reviewed_at is None or stability_days <= 0.0:
        new_stability = FSRS_INIT_STABILITY[rating]
        # Initial difficulty shifts down on easy recall and up on failure
        new_difficulty = _clamp_difficulty(difficulty + (3 - rating) * 0.6)
    else:
        elapsed_days = max(0.0, (current_time - last_reviewed_at).total_seconds() / 86400.0)
        r_now = compute_retrievability(elapsed_days, stability_days)

        # Mean-reverting difficulty update
        delta_d = -0.55 * (rating - 3)
        new_difficulty = _clamp_difficulty(0.9 * (difficulty + delta_d) + 0.1 * 5.0)

        if rating == 1:
            # Lapse reduces stability sharply while preserving partial memory trace
            new_stability = max(0.3, min(stability_days * 0.35, 1.5))
        else:
            hard_penalty = 0.75 if rating == 2 else 1.0
            easy_bonus = 1.35 if rating == 4 else 1.0
            difficulty_factor = max(0.25, (11.0 - new_difficulty) / 6.0)
            spacing_gain = 1.0 + 0.9 * difficulty_factor * (1.0 - r_now * 0.5)
            new_stability = round(
                min(180.0, stability_days * spacing_gain * hard_penalty * easy_bonus),
                3,
            )

    interval_days = _stability_to_interval(new_stability, rating)
    next_review_at = current_time + timedelta(days=interval_days)
    # Immediately after review, retrievability resets near 1.0 (lower on lapse)
    post_retrievability = 0.45 if rating == 1 else 1.0

    return ScheduleUpdate(
        rating=rating,
        stability_days=round(new_stability, 3),
        difficulty=round(new_difficulty, 3),
        retrievability=post_retrievability,
        interval_days=round(interval_days, 2),
        next_review_at=next_review_at,
    )


def _stability_to_interval(stability_days: float, rating: int) -> float:
    """Convert stability into a concrete review interval targeting ~90% retention."""
    if rating == 1:
        # Re-test soon when a lapse occurs
        return 0.25
    return max(1.0, round(stability_days, 2))


def _clamp_difficulty(value: float) -> float:
    return max(1.0, min(10.0, value))
