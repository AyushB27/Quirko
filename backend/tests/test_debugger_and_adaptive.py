"""Unit tests for Learning Debugger rules and Adaptive Technique Selector."""

from app.engine.adaptive import AdaptiveTechniqueSelector
from app.engine.debugger_rules import diagnose_attempt, update_confusion_pair
from app.engine.types import AttemptEvidence, TechniqueStatsRecord


def test_osi_confusion_triggers_debugger_and_adaptive_switch() -> None:
    attempt_1 = AttemptEvidence(
        response_id="resp-1",
        concept_id="network_layer",
        question_type="mcq",
        is_correct=False,
        score=0.0,
        confidence="low",
        technique_used_before="absurd_story",
        confused_with_concept_id="transport_layer",
    )
    pair = update_confusion_pair(
        None,
        concept_id="network_layer",
        confused_with_id="transport_layer",
        response_id="resp-1",
    )
    diag_1 = diagnose_attempt(
        concept_id="network_layer",
        latest_attempt=attempt_1,
        recent_attempts=[],
        confusion_pair=pair,
    )
    # Single low-confidence miss should not trigger heavy intervention yet
    assert not diag_1.should_intervene
    assert diag_1.error_category == "recall_failure"

    attempt_2 = AttemptEvidence(
        response_id="resp-2",
        concept_id="network_layer",
        question_type="short_answer",
        is_correct=False,
        score=0.2,
        confidence="medium",
        technique_used_before="absurd_story",
        confused_with_concept_id="transport_layer",
    )
    pair = update_confusion_pair(
        pair,
        concept_id="network_layer",
        confused_with_id="transport_layer",
        response_id="resp-2",
    )
    diag_2 = diagnose_attempt(
        concept_id="network_layer",
        latest_attempt=attempt_2,
        recent_attempts=[attempt_1],
        confusion_pair=pair,
    )
    assert diag_2.should_intervene
    assert diag_2.error_category == "concept_confusion"
    assert diag_2.confused_with_concept_id == "transport_layer"
    assert diag_2.evidence_response_ids == ["resp-1", "resp-2"]

    selector = AdaptiveTechniqueSelector()
    rec = selector.recommend(
        concept_type="comparative",
        diagnosis=diag_2,
        last_failed_technique="absurd_story",
        stats_by_technique={
            "absurd_story": TechniqueStatsRecord("absurd_story", attempts=2, subsequent_passes=0),
            "comparison_table": TechniqueStatsRecord("comparison_table", attempts=2, subsequent_passes=2),
        },
    )
    assert rec.recommended == "comparison_table"
    assert rec.ranked[-1].technique == "absurd_story"


def test_missing_prerequisite_triggers_before_confusion() -> None:
    attempt = AttemptEvidence(
        response_id="resp-3",
        concept_id="transport_layer",
        question_type="transfer",
        is_correct=False,
        score=0.2,
        confidence="medium",
    )
    diag = diagnose_attempt(
        concept_id="transport_layer",
        latest_attempt=attempt,
        recent_attempts=[],
        weak_prerequisite_ids=["network_layer"],
    )
    assert diag.should_intervene
    assert diag.error_category == "missing_prerequisite"
    assert diag.missing_prerequisite_ids == ["network_layer"]
