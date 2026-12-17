"""Deterministic Learning Debugger diagnosis & confusion-pair tracking."""

from app.engine.types import (
    AttemptEvidence,
    ConfusionPairRecord,
    DebuggerDiagnosis,
)


def canonical_pair(concept_a_id: str, concept_b_id: str) -> tuple[str, str]:
    """Return a normalized symmetric ordering for a pair of concept IDs."""
    return (concept_a_id, concept_b_id) if concept_a_id <= concept_b_id else (concept_b_id, concept_a_id)


def update_confusion_pair(
    existing: ConfusionPairRecord | None,
    *,
    concept_id: str,
    confused_with_id: str,
    response_id: str,
) -> ConfusionPairRecord:
    """Increment or create a symmetric confusion-pair record from new evidence."""
    a, b = canonical_pair(concept_id, confused_with_id)
    if existing is None:
        return ConfusionPairRecord(
            concept_a_id=a,
            concept_b_id=b,
            occurrence_count=1,
            status="active",
            evidence_ids=[response_id],
        )

    evidence = list(existing.evidence_ids)
    if response_id not in evidence:
        evidence.append(response_id)

    return ConfusionPairRecord(
        concept_a_id=a,
        concept_b_id=b,
        occurrence_count=existing.occurrence_count + 1,
        status="active",
        evidence_ids=evidence,
    )


def diagnose_attempt(
    *,
    concept_id: str,
    latest_attempt: AttemptEvidence,
    recent_attempts: list[AttemptEvidence],
    confusion_pair: ConfusionPairRecord | None = None,
    weak_prerequisite_ids: list[str] | None = None,
    concept_name: str | None = None,
    confused_with_name: str | None = None,
    weak_prerequisite_names: list[str] | None = None,
) -> DebuggerDiagnosis:
    """Determine whether an attempt signals a simple slip or an actionable misconception."""
    if latest_attempt.is_correct and latest_attempt.score >= 0.65:
        return DebuggerDiagnosis(
            should_intervene=False,
            error_category="none",
            confused_with_concept_id=None,
            missing_prerequisite_ids=[],
            evidence_response_ids=[],
            recommended_technique=None,
            summary="Demonstrated accurate recall without misconception indicators.",
        )

    display_concept = concept_name or concept_id
    weak_prereqs = weak_prerequisite_ids or []
    weak_prereq_labels = weak_prerequisite_names or weak_prereqs
    history = [a for a in recent_attempts if a.concept_id == concept_id]
    if all(a.response_id != latest_attempt.response_id for a in history):
        history = history + [latest_attempt]

    recent_window = history[-5:]
    miss_ids = [a.response_id for a in recent_window if not a.is_correct or a.score < 0.55]

    # 1. Prerequisite gap when failing application/transfer with unmastered prerequisites
    if weak_prereqs and latest_attempt.question_type in ("transfer", "feynman_teach_back", "short_answer"):
        return DebuggerDiagnosis(
            should_intervene=True,
            error_category="missing_prerequisite",
            confused_with_concept_id=None,
            missing_prerequisite_ids=weak_prereqs,
            evidence_response_ids=miss_ids or [latest_attempt.response_id],
            recommended_technique="analogy",
            summary=(
                f"Struggled on {latest_attempt.question_type.replace('_', ' ')} while prerequisite concept(s) "
                f"{', '.join(weak_prereq_labels)} remain unmastered."
            ),
        )

    # 2. Concept confusion between a pair of related concepts
    confused_id = latest_attempt.confused_with_concept_id
    if confused_id:
        display_confused = confused_with_name or confused_id
        pair_count = confusion_pair.occurrence_count if confusion_pair else 1
        high_conf_mixup = latest_attempt.confidence == "high"
        if pair_count >= 2 or high_conf_mixup:
            evidence_ids = list(confusion_pair.evidence_ids) if confusion_pair else []
            if latest_attempt.response_id not in evidence_ids:
                evidence_ids.append(latest_attempt.response_id)
            return DebuggerDiagnosis(
                should_intervene=True,
                error_category="concept_confusion",
                confused_with_concept_id=confused_id,
                missing_prerequisite_ids=[],
                evidence_response_ids=evidence_ids,
                recommended_technique="comparison_table",
                summary=(
                    f"Detected recurring or high-confidence confusion between "
                    f"{display_concept} and {display_confused} across {len(evidence_ids)} response(s)."
                ),
            )

    # 3. Genuine conceptual misunderstanding (recurring misses or high-confidence wrong mechanism)
    if len(miss_ids) >= 2 or (
        latest_attempt.confidence == "high"
        and latest_attempt.semantic_error_hint == "conceptual_misunderstanding"
    ):
        return DebuggerDiagnosis(
            should_intervene=True,
            error_category="conceptual_misunderstanding",
            confused_with_concept_id=confused_id,
            missing_prerequisite_ids=[],
            evidence_response_ids=miss_ids or [latest_attempt.response_id],
            recommended_technique="feynman_teach_back",
            summary=(
                f"Detected repeated or high-confidence conceptual gap on {display_concept} "
                f"({len(miss_ids)} recent misses)."
            ),
        )

    # 4. Isolated single miss -> slip or recall failure (no heavy intervention yet)
    category = "recall_failure" if latest_attempt.confidence == "low" else "slip"
    return DebuggerDiagnosis(
        should_intervene=False,
        error_category=category,
        confused_with_concept_id=confused_id,
        missing_prerequisite_ids=[],
        evidence_response_ids=[latest_attempt.response_id],
        recommended_technique="mnemonic" if category == "recall_failure" else None,
        summary=(
            f"Single isolated miss classified as {category}; scheduling earlier recall "
            "without switching into full debugger intervention."
        ),
    )
