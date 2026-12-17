"""Unit tests for the deterministic FSRS spaced repetition scheduler."""

from datetime import datetime, timedelta, timezone

from app.engine.fsrs import compute_retrievability, schedule_review, score_to_rating


def test_retrievability_decays_with_elapsed_time() -> None:
    assert compute_retrievability(0.0, 5.0) == 1.0
    assert compute_retrievability(1.0, 0.0) == 0.0
    r_day_1 = compute_retrievability(1.0, 4.0)
    r_day_10 = compute_retrievability(10.0, 4.0)
    assert 0.0 < r_day_10 < r_day_1 < 1.0


def test_score_to_rating_maps_accuracy_and_confidence() -> None:
    assert score_to_rating(False, 0.2, "high") == 1
    assert score_to_rating(True, 0.85, "low") == 2
    assert score_to_rating(True, 0.85, "medium") == 3
    assert score_to_rating(True, 0.95, "high") == 4


def test_schedule_grows_on_success_and_drops_on_lapse() -> None:
    t0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
    first = schedule_review(
        stability_days=0.0,
        difficulty=5.0,
        last_reviewed_at=None,
        is_correct=True,
        score=0.9,
        confidence="medium",
        now=t0,
    )
    assert first.stability_days == 2.5
    assert first.interval_days >= 2.0

    t1 = t0 + timedelta(days=2)
    second = schedule_review(
        stability_days=first.stability_days,
        difficulty=first.difficulty,
        last_reviewed_at=t0,
        is_correct=True,
        score=0.95,
        confidence="high",
        now=t1,
    )
    assert second.stability_days > first.stability_days
    assert second.next_review_at > t1

    t2 = t1 + timedelta(days=3)
    lapse = schedule_review(
        stability_days=second.stability_days,
        difficulty=second.difficulty,
        last_reviewed_at=t1,
        is_correct=False,
        score=0.2,
        confidence="high",
        now=t2,
    )
    assert lapse.rating == 1
    assert lapse.stability_days < second.stability_days
    assert lapse.interval_days == 0.25
