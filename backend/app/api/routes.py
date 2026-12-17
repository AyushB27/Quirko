"""FastAPI API routes for Quirko's five destinations and Learning Debugger."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.ai.generator import generate_grounded_artifact, generate_grounded_question
from app.ai.grader import evaluate_student_response
from app.ai.ingestion import extract_text_from_bytes, ingest_material_and_extract_outline
from app.ai.provider import AIProvider
from app.api.deps import get_ai_provider, get_repository
from app.db.repository import QuirkoRepository, new_id
from app.engine.adaptive import AdaptiveTechniqueSelector
from app.engine.debugger_rules import canonical_pair, diagnose_attempt
from app.engine.knowledge_graph import find_weak_prerequisites, next_recommended_concepts
from app.engine.mastery import calibration_score, refresh_retrievability, update_mastery
from app.engine.types import AttemptEvidence, ConfusionPairRecord, Technique
from app.schemas import (
    AnswerEvaluationOut,
    AnswerSubmitRequest,
    ArtifactResponse,
    ConceptOut,
    DashboardOut,
    DebuggerInterventionOut,
    FeynmanSubmitRequest,
    GenerateRequest,
    KnowledgeMapOut,
    MaterialTextRequest,
    OutlineResponse,
    OutlineUpdateRequest,
    QuestionGenerateRequest,
    QuestionOut,
    RecommendationOut,
    SpaceCreateRequest,
    SpaceResponse,
    TechniqueFeedbackRequest,
)
from app.seed.acid_demo import seed_acid_demo_space

router = APIRouter(prefix="/api", tags=["quirko"])
_selector = AdaptiveTechniqueSelector()


def _require_space(repo: QuirkoRepository, space_id: str) -> dict:
    space = repo.get_space(space_id)
    if not space:
        raise HTTPException(status_code=404, detail=f"Learning space '{space_id}' not found.")
    return space


def _require_concept(repo: QuirkoRepository, concept_id: str) -> dict:
    concept = repo.get_concept(concept_id)
    if not concept:
        raise HTTPException(status_code=404, detail=f"Concept '{concept_id}' not found.")
    return concept


def _find_confused_partner(
    repo: QuirkoRepository,
    space_id: str,
    concept_id: str,
    explicit_partner_id: str | None = None,
) -> dict | None:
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


# ── Spaces & Onboarding ────────────────────────────────────────────────────────
@router.get("/spaces", response_model=list[SpaceResponse])
def list_spaces(repo: QuirkoRepository = Depends(get_repository)):
    return repo.list_spaces()


@router.post("/spaces", response_model=SpaceResponse)
def create_space(req: SpaceCreateRequest, repo: QuirkoRepository = Depends(get_repository)):
    return repo.create_space(
        title=req.title,
        subject=req.subject,
        preferred_theme=req.preferred_theme,
        complexity_level=req.complexity_level,
    )


@router.post("/spaces/demo-acid")
def create_acid_demo_space(
    repo: QuirkoRepository = Depends(get_repository),
    ai: AIProvider = Depends(get_ai_provider),
):
    return seed_acid_demo_space(repo, ai)


# ── My Learning: Material Ingestion & Outline ──────────────────────────────────
@router.post("/spaces/{space_id}/materials", response_model=OutlineResponse)
def ingest_text_material(
    space_id: str,
    req: MaterialTextRequest,
    repo: QuirkoRepository = Depends(get_repository),
    ai: AIProvider = Depends(get_ai_provider),
):
    space = _require_space(repo, space_id)
    outline, removed = ingest_material_and_extract_outline(
        repo=repo,
        ai=ai,
        space_id=space_id,
        subject=space["subject"],
        title=req.title,
        source_type=req.source_type,
        raw_text=req.text,
    )
    outline["removed_cycle_edges"] = removed
    return outline


@router.post("/spaces/{space_id}/materials/upload", response_model=OutlineResponse)
async def upload_file_material(
    space_id: str,
    title: str = Form(...),
    file: UploadFile = File(...),
    repo: QuirkoRepository = Depends(get_repository),
    ai: AIProvider = Depends(get_ai_provider),
):
    space = _require_space(repo, space_id)
    raw_bytes = await file.read()
    try:
        extracted = extract_text_from_bytes(filename=file.filename or "notes.txt", data=raw_bytes)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if len(extracted) < 20:
        raise HTTPException(status_code=400, detail="Uploaded file yielded insufficient text.")

    source_type = "pdf" if (file.filename or "").lower().endswith(".pdf") else "manual_text"
    outline, removed = ingest_material_and_extract_outline(
        repo=repo,
        ai=ai,
        space_id=space_id,
        subject=space["subject"],
        title=title,
        source_type=source_type,
        raw_text=extracted,
    )
    outline["removed_cycle_edges"] = removed
    return outline


@router.get("/spaces/{space_id}/outline", response_model=OutlineResponse)
def get_outline(space_id: str, repo: QuirkoRepository = Depends(get_repository)):
    _require_space(repo, space_id)
    outline = repo.get_outline(space_id)
    outline["removed_cycle_edges"] = 0
    return outline


@router.put("/spaces/{space_id}/outline", response_model=OutlineResponse)
def update_outline(
    space_id: str,
    req: OutlineUpdateRequest,
    repo: QuirkoRepository = Depends(get_repository),
):
    _require_space(repo, space_id)
    chapters: list[str] = []
    for c in req.concepts:
        if c.chapter_title not in chapters:
            chapters.append(c.chapter_title)
    outline, removed = repo.replace_space_outline(
        space_id=space_id,
        chapters=chapters or ["Core Concepts"],
        concepts=[c.model_dump() for c in req.concepts],
        edges=[e.model_dump() for e in req.edges],
        preserve_existing=True,
    )
    outline["removed_cycle_edges"] = removed
    return outline


# ── Learning Studio: Adaptive Recommendations & Grounded Content ───────────────
@router.get("/concepts/{concept_id}/recommend", response_model=RecommendationOut)
def recommend_technique(concept_id: str, repo: QuirkoRepository = Depends(get_repository)):
    concept = _require_concept(repo, concept_id)
    space_id = concept["space_id"]
    stats = repo.get_technique_stats(space_id)
    recent = repo.get_recent_attempts(concept_id)
    last_failed_tech: Technique | None = None
    if recent and (not recent[-1].is_correct or recent[-1].score < 0.55):
        last_failed_tech = recent[-1].technique_used_before

    active_interventions = [
        i for i in repo.list_active_interventions(space_id) if i["concept_id"] == concept_id
    ]
    diag = None
    if active_interventions:
        latest = active_interventions[0]
        from app.engine.types import DebuggerDiagnosis

        diag = DebuggerDiagnosis(
            should_intervene=True,
            error_category=latest["diagnosis_category"],
            confused_with_concept_id=latest["confused_with_concept_id"],
            missing_prerequisite_ids=[],
            evidence_response_ids=[],
            recommended_technique=latest["recommended_technique"],
            summary=latest["evidence_summary"],
        )

    rec = _selector.recommend(
        concept_type=concept["concept_type"],
        stats_by_technique=stats,
        diagnosis=diag,
        last_failed_technique=last_failed_tech,
        understanding_score=concept["understanding_score"],
    )
    return {
        "concept_id": concept_id,
        "recommended": rec.recommended,
        "reason": rec.reason,
        "ranked": [{"technique": r.technique, "score": r.score, "reason": r.reason} for r in rec.ranked],
        "active_diagnosis": active_interventions[0] if active_interventions else None,
    }


@router.post("/concepts/{concept_id}/generate", response_model=ArtifactResponse)
def generate_studio_content(
    concept_id: str,
    req: GenerateRequest,
    repo: QuirkoRepository = Depends(get_repository),
    ai: AIProvider = Depends(get_ai_provider),
):
    concept = _require_concept(repo, concept_id)
    space = _require_space(repo, concept["space_id"])

    technique = req.technique
    if technique is None:
        rec = recommend_technique(concept_id, repo)
        technique = rec["recommended"]

    confused_partner = _find_confused_partner(
        repo, space["id"], concept_id, req.confused_with_concept_id
    )
    artifact, critic_notes = generate_grounded_artifact(
        repo=repo,
        ai=ai,
        space_id=space["id"],
        concept=concept,
        technique=technique,
        theme=req.theme or space["preferred_theme"],
        complexity=req.complexity or space["complexity_level"],
        confused_with=confused_partner,
    )
    artifact["critic_notes"] = critic_notes
    return artifact


@router.post("/concepts/{concept_id}/feedback")
def record_technique_feedback(
    concept_id: str,
    req: TechniqueFeedbackRequest,
    repo: QuirkoRepository = Depends(get_repository),
):
    concept = _require_concept(repo, concept_id)
    repo.record_technique_outcome(
        space_id=concept["space_id"],
        technique=req.technique,
        rejected=(req.action == "reject"),
    )
    return {"status": "recorded", "technique": req.technique, "action": req.action}


# ── Recall Center, Feynman Teach-Back & Learning Debugger ──────────────────────
@router.get("/spaces/{space_id}/recall/due", response_model=list[ConceptOut])
def get_due_recall_concepts(space_id: str, repo: QuirkoRepository = Depends(get_repository)):
    _require_space(repo, space_id)
    outline = repo.get_outline(space_id)
    mastery_map = repo.get_mastery_map(space_id)
    now = datetime.now(timezone.utc)
    due: list[dict] = []
    for concept in outline["concepts"]:
        rec = mastery_map.get(concept["id"])
        if not rec or rec.attempt_count == 0:
            continue
        refreshed = refresh_retrievability(
            rec,
            has_active_confusion=repo.has_active_confusion(space_id, concept["id"]),
            now=now,
        )
        if refreshed.state in ("struggling", "needs_revision") or (
            refreshed.next_review_at is not None and refreshed.next_review_at <= now
        ):
            concept["state"] = refreshed.state
            concept["retrievability"] = refreshed.retrievability
            due.append(concept)
    return due


@router.post("/concepts/{concept_id}/questions", response_model=QuestionOut)
def create_question(
    concept_id: str,
    req: QuestionGenerateRequest,
    repo: QuirkoRepository = Depends(get_repository),
    ai: AIProvider = Depends(get_ai_provider),
):
    concept = _require_concept(repo, concept_id)
    partner = _find_confused_partner(repo, concept["space_id"], concept_id, req.focus_confused_with_id)
    return generate_grounded_question(
        repo=repo,
        ai=ai,
        space_id=concept["space_id"],
        concept=concept,
        question_type=req.question_type,
        is_unassisted=req.is_unassisted,
        confused_with=partner,
    )


@router.post("/questions/{question_id}/submit", response_model=AnswerEvaluationOut)
def submit_answer(
    question_id: str,
    req: AnswerSubmitRequest,
    repo: QuirkoRepository = Depends(get_repository),
    ai: AIProvider = Depends(get_ai_provider),
):
    question = repo.get_question(question_id)
    if not question:
        raise HTTPException(status_code=404, detail=f"Question '{question_id}' not found.")
    return _process_graded_submission(
        repo=repo,
        ai=ai,
        question=question,
        answer_text=req.answer_text,
        confidence=req.confidence,
        technique_used_before=req.technique_used_before,
    )


@router.post("/concepts/{concept_id}/feynman", response_model=AnswerEvaluationOut)
def submit_feynman_teach_back(
    concept_id: str,
    req: FeynmanSubmitRequest,
    repo: QuirkoRepository = Depends(get_repository),
    ai: AIProvider = Depends(get_ai_provider),
):
    concept = _require_concept(repo, concept_id)
    partner = _find_confused_partner(repo, concept["space_id"], concept_id)
    question = generate_grounded_question(
        repo=repo,
        ai=ai,
        space_id=concept["space_id"],
        concept=concept,
        question_type="feynman_teach_back",
        is_unassisted=True,
        confused_with=partner,
    )
    return _process_graded_submission(
        repo=repo,
        ai=ai,
        question=question,
        answer_text=req.explanation_text,
        confidence=req.confidence,
        technique_used_before=req.technique_used_before,
    )


@router.get("/spaces/{space_id}/debugger/active", response_model=list[DebuggerInterventionOut])
def list_active_debugger(space_id: str, repo: QuirkoRepository = Depends(get_repository)):
    _require_space(repo, space_id)
    return repo.list_active_interventions(space_id)


@router.post("/debugger/{intervention_id}/verify", response_model=AnswerEvaluationOut)
def verify_debugger_intervention(
    intervention_id: str,
    req: AnswerSubmitRequest,
    repo: QuirkoRepository = Depends(get_repository),
    ai: AIProvider = Depends(get_ai_provider),
):
    intervention = repo.get_debugger_intervention(intervention_id)
    if not intervention:
        raise HTTPException(status_code=404, detail=f"Intervention '{intervention_id}' not found.")
    vq = intervention.get("verification_question")
    if not vq:
        raise HTTPException(status_code=400, detail="Intervention has no verification question.")

    result = _process_graded_submission(
        repo=repo,
        ai=ai,
        question=vq,
        answer_text=req.answer_text,
        confidence=req.confidence,
        technique_used_before=intervention["recommended_technique"],
        allow_new_intervention=False,
    )
    if result["is_correct"] and result["score"] >= 0.65:
        repo.resolve_intervention(intervention_id)
        repo.resolve_confusion_pairs_for_concept(intervention["space_id"], intervention["concept_id"])
        # Recompute mastery cleanly now that active confusion is cleared
        mastery_map = repo.get_mastery_map(intervention["space_id"])
        rec = mastery_map[intervention["concept_id"]]
        rec = refresh_retrievability(rec, has_active_confusion=False)
        repo.save_mastery(rec)
        result["updated_mastery"] = repo.get_concept(intervention["concept_id"])
    return result


# ── Knowledge Map & Dashboard ──────────────────────────────────────────────────
@router.get("/spaces/{space_id}/knowledge-map", response_model=KnowledgeMapOut)
def get_knowledge_map(space_id: str, repo: QuirkoRepository = Depends(get_repository)):
    _require_space(repo, space_id)
    outline = repo.get_outline(space_id)
    pairs = repo.list_confusion_pairs(space_id)
    return {
        "space_id": space_id,
        "nodes": outline["concepts"],
        "edges": outline["edges"],
        "confusion_pairs": pairs,
    }


@router.get("/spaces/{space_id}/dashboard", response_model=DashboardOut)
def get_dashboard(space_id: str, repo: QuirkoRepository = Depends(get_repository)):
    space = _require_space(repo, space_id)
    outline = repo.get_outline(space_id)
    concepts = outline["concepts"]
    edges = repo.get_space_edges(space_id)
    mastery_map = repo.get_mastery_map(space_id)

    state_counts = {
        "not_explored": 0,
        "learning": 0,
        "needs_revision": 0,
        "struggling": 0,
        "retained": 0,
    }
    for c in concepts:
        state_counts[c["state"]] = state_counts.get(c["state"], 0) + 1

    due = get_due_recall_concepts(space_id, repo)
    rec_ids = next_recommended_concepts(
        [c["id"] for c in concepts], edges, mastery_map, limit=3
    )
    by_id = {c["id"]: c for c in concepts}
    recommended_next = [by_id[cid] for cid in rec_ids if cid in by_id]

    stats = repo.get_technique_stats(space_id)
    tech_stats = [
        {
            "technique": t,
            "attempts": s.attempts,
            "subsequent_passes": s.subsequent_passes,
            "rejections": s.rejections,
        }
        for t, s in stats.items()
    ]

    return {
        "space": space,
        "state_counts": state_counts,
        "due_concepts": due,
        "recommended_next": recommended_next,
        "active_interventions": repo.list_active_interventions(space_id),
        "calibration_history": repo.list_calibration_history(space_id),
        "technique_stats": tech_stats,
    }


# ── Internal Grading & Intervention Pipeline ───────────────────────────────────
def _process_graded_submission(
    *,
    repo: QuirkoRepository,
    ai: AIProvider,
    question: dict,
    answer_text: str,
    confidence: str,
    technique_used_before: Technique | None,
    allow_new_intervention: bool = True,
) -> dict:
    concept = _require_concept(repo, question["concept_id"])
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
        partner = _find_confused_partner(
            repo, space_id, concept["id"], diagnosis.confused_with_concept_id
        )
        space = _require_space(repo, space_id)
        artifact, _ = generate_grounded_artifact(
            repo=repo,
            ai=ai,
            space_id=space_id,
            concept=concept,
            technique=rec.recommended,
            theme=space["preferred_theme"],
            complexity=space["complexity_level"],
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
