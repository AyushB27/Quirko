"""Unit tests for multi-dimensional mastery scoring and state machine."""

from datetime import datetime, timedelta, timezone

from app.engine.mastery import calibration_score, refresh_retrievability, update_mastery
from app.engine.types import AttemptEvidence, ConceptMasteryRecord


def test_calibration_penalizes_overconfident_errors() -> None:
    assert calibration_score("high", True) > 0.8
    assert calibration_score("high", False) < -0.8
    assert calibration_score("low", False) > 0.4


def test_assisted_recall_cannot_reach_retained() -> None:
    t0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
    rec = ConceptMasteryRecord(concept_id="atomicity")
    for idx in range(3):
        rec = update_mastery(
            rec,
            AttemptEvidence(
                response_id=f"r{idx}",
                concept_id="atomicity",
                question_type="mcq",
                is_correct=True,
                score=1.0,
                confidence="high",
                is_unassisted=False,
                created_at=t0 + timedelta(days=idx),
            ),
        )
    assert rec.independent_pass_count == 0
    assert rec.understanding_score <= 0.64
    assert rec.state != "retained"


def test_mastery_progression_and_time_decay() -> None:
    t0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
    rec = ConceptMasteryRecord(concept_id="atomicity")
    assert rec.state == "not_explored"

    rec = update_mastery(
        rec,
        AttemptEvidence(
            response_id="r1",
            concept_id="atomicity",
            question_type="feynman_teach_back",
            is_correct=True,
            score=0.88,
            confidence="medium",
            is_unassisted=True,
            created_at=t0,
        ),
    )
    assert rec.state == "learning"
    assert rec.independent_pass_count == 1

    rec = update_mastery(
        rec,
        AttemptEvidence(
            response_id="r2",
            concept_id="atomicity",
            question_type="transfer",
            is_correct=True,
            score=0.92,
            confidence="high",
            is_unassisted=True,
            created_at=t0 + timedelta(days=2),
        ),
    )
    assert rec.independent_pass_count == 2
    assert rec.understanding_score >= 0.80
    assert rec.state == "retained"

    decayed = refresh_retrievability(rec, now=t0 + timedelta(days=30))
    assert decayed.retrievability < 0.85
    assert decayed.state == "needs_revision"
