"""Shared assessment grading, mastery update, and Learning Debugger pipeline."""

from app.ai.generator import generate_grounded_artifact, generate_grounded_question
from app.ai.grader import evaluate_student_response
from app.ai.provider import AIProvider
from app.db.repository import QuirkoRepository, new_id
from app.engine.adaptive import AdaptiveTechniqueSelector
from app.engine.debugger_rules import diagnose_attempt
from app.engine.knowledge_graph import find_weak_prerequisites
from app.engine.mastery import calibration_score, update_mastery
from app.engine.types import AttemptEvidence, ConfusionPairRecord, Technique

_selector = AdaptiveTechniqueSelector()


def find_confused_partner(
    repo: QuirkoRepository,
    space_id: str,
    concept_id: str,
    explicit_partner_id: str | None = None,
) -> dict | None:
    """Resolve an explicit or graph-linked commonly confused sibling concept."""
    if explicit_partner_id:
        return repo.get_concept(explicit_partner_id)
    edges = repo.get_space_edges(space_id)
    for edge in edges:
        if edge.edge_type == "often_confused_with":
            if edge.source_concept_id == concept_id:
                return repo.get_concept(edge.target_concept_id)
            if edge.target_concept_id == concept_id:
                return repo.get_concept(edge.source_concept_id)
    return None


def process_graded_submission(
    *,
    repo: QuirkoRepository,
    ai: AIProvider,
    question: dict,
    answer_text: str,
    confidence: str,
    technique_used_before: Technique | None,
    allow_new_intervention: bool = True,
) -> dict:
    """Grade a student response, update FSRS mastery, and trigger debugger interventions."""
    concept = repo.get_concept(question["concept_id"])
    if not concept:
        raise ValueError(f"Concept '{question['concept_id']}' not found.")
    space_id = concept["space_id"]
    outline = repo.get_outline(space_id)
    siblings = outline["concepts"]

    graded = evaluate_student_response(
        ai=ai,
        question=question,
        concept=concept,
        answer_text=answer_text,
        sibling_concepts=siblings,
    )
    is_correct = bool(graded.get("is_correct"))
    score = float(graded.get("score", 1.0 if is_correct else 0.0))
    confused_with_id = graded.get("confused_with_concept_id")
    if confused_with_id and not repo.get_concept(confused_with_id):
        confused_with_id = None

    response_id = new_id("resp")
    recent_attempts = repo.get_recent_attempts(concept["id"])
    attempt = AttemptEvidence(
        response_id=response_id,
        concept_id=concept["id"],
        question_type=question["question_type"],
        is_correct=is_correct,
        score=score,
        confidence=confidence,
        is_unassisted=question["is_unassisted"],
        technique_used_before=technique_used_before,
        confused_with_concept_id=confused_with_id,
        semantic_error_hint=graded.get("error_hint"),
    )

    pair_record: ConfusionPairRecord | None = None
    if not is_correct and confused_with_id:
        pair_record = repo.upsert_confusion_pair(
            space_id=space_id,
            concept_id=concept["id"],
            confused_with_id=confused_with_id,
            response_id=response_id,
        )

    edges = repo.get_space_edges(space_id)
    mastery_map = repo.get_mastery_map(space_id)
    weak_prereqs = find_weak_prerequisites(concept["id"], edges, mastery_map)
    name_by_id = {c["id"]: c["name"] for c in siblings}

    diagnosis = diagnose_attempt(
        concept_id=concept["id"],
        latest_attempt=attempt,
        recent_attempts=recent_attempts,
        confusion_pair=pair_record,
        weak_prerequisite_ids=weak_prereqs,
        concept_name=concept["name"],
        confused_with_name=name_by_id.get(confused_with_id) if confused_with_id else None,
        weak_prerequisite_names=[name_by_id.get(pid, pid) for pid in weak_prereqs],
    )

    repo.save_response(
        response_id=response_id,
        question_id=question["id"],
        concept_id=concept["id"],
        technique_used_before=technique_used_before,
        answer_text=answer_text,
        confidence=confidence,
        is_correct=is_correct,
        score=score,
        error_category=diagnosis.error_category,
        confused_with_concept_id=confused_with_id,
        feedback=graded,
    )

    if technique_used_before:
        repo.record_technique_outcome(
            space_id=space_id,
            technique=technique_used_before,
            attempted=True,
            passed=(is_correct and question["is_unassisted"] and score >= 0.65),
        )

    has_active_conf = repo.has_active_confusion(space_id, concept["id"])
    updated_mastery = update_mastery(
        mastery_map[concept["id"]],
        attempt,
        has_active_confusion=has_active_conf,
    )
    repo.save_mastery(updated_mastery)

    intervention_out = None
    if allow_new_intervention and diagnosis.should_intervene:
        stats = repo.get_technique_stats(space_id)
        rec = _selector.recommend(
            concept_type=concept["concept_type"],
            stats_by_technique=stats,
            diagnosis=diagnosis,
            last_failed_technique=technique_used_before,
            understanding_score=updated_mastery.understanding_score,
        )
        partner = find_confused_partner(
            repo, space_id, concept["id"], diagnosis.confused_with_concept_id
        )
        space = repo.get_space(space_id)
        artifact, _ = generate_grounded_artifact(
            repo=repo,
            ai=ai,
            space_id=space_id,
            concept=concept,
            technique=rec.recommended,
            theme=space["preferred_theme"] if space else "comedy_absurd",
            complexity=space["complexity_level"] if space else "balanced",
            confused_with=partner,
        )
        verif_q = generate_grounded_question(
            repo=repo,
            ai=ai,
            space_id=space_id,
            concept=concept,
            question_type="transfer",
            is_unassisted=True,
            confused_with=partner,
        )
        intervention_out = repo.save_debugger_intervention(
            space_id=space_id,
            concept_id=concept["id"],
            confused_with_concept_id=diagnosis.confused_with_concept_id,
            diagnosis_category=diagnosis.error_category,
            evidence_summary=diagnosis.summary,
            recommended_technique=rec.recommended,
            intervention_payload=artifact["payload"],
            verification_question_id=verif_q["id"],
        )

    return {
        "response_id": response_id,
        "concept_id": concept["id"],
        "is_correct": is_correct,
        "score": round(score, 3),
        "calibration": calibration_score(confidence, is_correct),
        "error_category": diagnosis.error_category,
        "confused_with_concept_id": confused_with_id,
        "feedback_summary": graded.get("feedback_summary") or "",
        "missing_points": graded.get("missing_points") or [],
        "updated_mastery": repo.get_concept(concept["id"]),
        "debugger_intervention": intervention_out,
    }
