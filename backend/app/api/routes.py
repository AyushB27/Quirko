"""FastAPI API routes for Quirko's five destinations and Learning Debugger."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.ai.generator import generate_grounded_artifact, generate_grounded_question
from app.ai.ingestion import extract_document_from_bytes, ingest_material_and_extract_outline
from app.ai.pipeline import find_confused_partner, process_graded_submission
from app.ai.provider import AIProvider
from app.api.deps import get_ai_provider, get_repository
from app.db.repository import QuirkoRepository
from app.engine.adaptive import AdaptiveTechniqueSelector
from app.engine.knowledge_graph import next_recommended_concepts
from app.engine.mastery import refresh_retrievability
from app.engine.types import Technique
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
from app.seed.osi_demo import seed_osi_demo_space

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


@router.post("/spaces/demo-osi")
def create_osi_demo_space(
    reset: bool = False,
    repo: QuirkoRepository = Depends(get_repository),
    ai: AIProvider = Depends(get_ai_provider),
):
    return seed_osi_demo_space(repo, ai, reset=reset)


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
        document=extract_document_from_bytes(filename="notes.txt", data=req.text.encode("utf-8")),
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
        document = extract_document_from_bytes(filename=file.filename or "notes.txt", data=raw_bytes)
        extracted = document.raw_text
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if len(extracted) < 20 and not (file.filename or "").lower().endswith(".pdf"):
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
        document=document,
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
        "latest_artifact": repo.get_latest_artifact(concept_id),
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

    confused_partner = find_confused_partner(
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
    partner = find_confused_partner(repo, concept["space_id"], concept_id, req.focus_confused_with_id)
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
    return process_graded_submission(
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
    partner = find_confused_partner(repo, concept["space_id"], concept_id)
    question = generate_grounded_question(
        repo=repo,
        ai=ai,
        space_id=concept["space_id"],
        concept=concept,
        question_type="feynman_teach_back",
        is_unassisted=True,
        confused_with=partner,
    )
    return process_graded_submission(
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

    result = process_graded_submission(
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
