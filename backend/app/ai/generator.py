"""Two-stage grounded Core 6 content generator and question builder."""

from typing import Any

from app.ai.provider import AIProvider
from app.ai.rag import retrieve_top_chunks
from app.db.repository import QuirkoRepository
from app.engine.types import QuestionType, Technique


def generate_grounded_artifact(
    *,
    repo: QuirkoRepository,
    ai: AIProvider,
    space_id: str,
    concept: dict[str, Any],
    technique: Technique,
    theme: str,
    complexity: str,
    confused_with: dict[str, Any] | None = None,
) -> tuple[dict, str | None]:
    """Generate a Core-6 learning artifact grounded in RAG chunks and verified by a Critic."""
    chunks = repo.get_space_chunks(space_id)
    query = f"{concept['name']} {concept['summary']}"
    if confused_with:
        query += f" vs {confused_with['name']} {confused_with['summary']}"

    q_emb = ai.embed_texts([query])[0] if chunks else None
    top_chunks = retrieve_top_chunks(
        query_text=query,
        query_embedding=q_emb,
        candidates=chunks,
        top_k=5,
    )
    valid_chunk_ids = {c.chunk_id for c in top_chunks}
    chunk_dicts = [
        {"chunk_id": c.chunk_id, "heading": c.heading, "content": c.content}
        for c in top_chunks
    ]

    context = {
        "concept_name": concept["name"],
        "concept_summary": concept["summary"],
        "technique": technique,
        "theme": theme,
        "complexity": complexity,
        "chunks": chunk_dicts,
        "confused_with_name": confused_with["name"] if confused_with else None,
        "confused_with_summary": confused_with["summary"] if confused_with else None,
    }

    prompt = _build_generation_prompt(context)
    payload = _invoke_generation(ai, prompt, context)
    generation_used_fallback = bool(getattr(ai, "last_used_fallback", False))

    validation_status, critic_notes = _verify_payload(
        ai=ai,
        payload=payload,
        valid_chunk_ids=valid_chunk_ids,
        concept=concept,
        generation_used_fallback=generation_used_fallback,
    )
    critic_used_fallback = bool(getattr(ai, "last_used_fallback", False))
    if (
        validation_status == "flagged"
        and ai.is_live
        and not generation_used_fallback
        and not critic_used_fallback
    ):
        retry_prompt = f"{prompt}\n\nCRITIC CORRECTION REQUIRED:\n{critic_notes}"
        payload = _invoke_generation(ai, retry_prompt, context)
        generation_used_fallback = bool(getattr(ai, "last_used_fallback", False))
        validation_status, critic_notes = _verify_payload(
            ai=ai,
            payload=payload,
            valid_chunk_ids=valid_chunk_ids,
            concept=concept,
            generation_used_fallback=generation_used_fallback,
        )

    artifact = repo.save_artifact(
        concept_id=concept["id"],
        technique=technique,
        theme=theme,
        complexity=complexity,
        payload=payload,
        validation_status=validation_status,
    )
    return artifact, critic_notes


def generate_grounded_question(
    *,
    repo: QuirkoRepository,
    ai: AIProvider,
    space_id: str,
    concept: dict[str, Any],
    question_type: QuestionType,
    is_unassisted: bool = True,
    confused_with: dict[str, Any] | None = None,
) -> dict:
    """Create and persist a recall or transfer question anchored to the concept."""
    chunks = repo.get_space_chunks(space_id)
    q_emb = ai.embed_texts([concept["name"]])[0] if chunks else None
    top_chunks = retrieve_top_chunks(
        query_text=concept["name"],
        query_embedding=q_emb,
        candidates=chunks,
        top_k=3,
    )
    chunk_text_blob = "\n".join(c.content for c in top_chunks)

    context = {
        "concept_name": concept["name"],
        "concept_summary": concept["summary"],
        "question_type": question_type,
        "confused_with_id": confused_with["id"] if confused_with else None,
        "confused_with_name": confused_with["name"] if confused_with else None,
        "confused_with_summary": confused_with["summary"] if confused_with else None,
    }
    raw_q = ai.generate_json(
        task="generate_question",
        system_instruction=(
            "You create academic active-recall questions that test understanding, not mnemonic "
            "recognition. Return JSON with 'prompt', 'options' (array of 4 strings for mcq, else null), "
            "and 'rubric' ({correct_option, key_points, distractor_concepts})."
        ),
        prompt=(
            f"Concept: {concept['name']} — {concept['summary']}\n"
            f"Question type: {question_type}\n"
            f"Confused partner (if any): {confused_with['name'] if confused_with else 'None'}\n"
            f"Source context:\n{chunk_text_blob[:2500]}"
        ),
        context=context,
        temperature=0.3,
    )

    return repo.save_question(
        concept_id=concept["id"],
        question_type=question_type,
        prompt=raw_q["prompt"],
        options=raw_q.get("options"),
        rubric=raw_q.get("rubric") or {},
        is_unassisted=is_unassisted,
    )


def _invoke_generation(ai: AIProvider, prompt: str, context: dict[str, Any]) -> dict[str, Any]:
    return ai.generate_json(
        task="generate_artifact",
        system_instruction=(
            "You are Quirko's grounded educator. Accuracy comes strictly before creativity. "
            "Separate source-backed facts from creative framing and always state where an analogy "
            "or story breaks down. Return strict JSON with keys: title, technique, theme, "
            "source_facts (list of {statement, chunk_id, quote_span, origin}), creative_content, "
            "comparison_rows (list of {dimension, ...}), concept_mapping (list of {creative_element, "
            "technical_term}), analogy_limitations, confidence_note."
        ),
        prompt=prompt,
        context=context,
        temperature=0.4,
    )


def _build_generation_prompt(ctx: dict[str, Any]) -> str:
    chunks_str = "\n\n".join(
        f"[{c['chunk_id']}] ({c.get('heading') or 'Notes'}): {c['content']}"
        for c in ctx["chunks"]
    )
    confused_str = (
        f"\nExplicitly contrast against: {ctx['confused_with_name']} ({ctx['confused_with_summary']})"
        if ctx.get("confused_with_name")
        else ""
    )
    return (
        f"Concept: {ctx['concept_name']}\n"
        f"Summary: {ctx['concept_summary']}\n"
        f"Technique: {ctx['technique']}\n"
        f"Theme: {ctx['theme']}\n"
        f"Complexity: {ctx['complexity']}{confused_str}\n\n"
        f"Retrieved Source Chunks:\n{chunks_str or 'No uploaded chunks; rely on summary and mark origin=general_knowledge.'}"
    )


def _verify_payload(
    *,
    ai: AIProvider,
    payload: dict[str, Any],
    valid_chunk_ids: set[str],
    concept: dict[str, Any],
    generation_used_fallback: bool = False,
) -> tuple[str, str | None]:
    if generation_used_fallback:
        return "flagged", "Generated using local offline fallback (not AI-verified)."

    facts = payload.get("source_facts") or []
    limitations = (payload.get("analogy_limitations") or "").strip()
    if not facts or not limitations:
        return "flagged", "Payload must include non-empty source_facts and analogy_limitations."

    if valid_chunk_ids:
        for fact in facts:
            cid = fact.get("chunk_id")
            if fact.get("origin") == "uploaded_source" and cid not in valid_chunk_ids:
                return "flagged", f"Cited chunk_id '{cid}' was not in retrieved workspace chunks."

    if not ai.is_live:
        return "verified", None

    critic = ai.generate_json(
        task="critic_verify",
        system_instruction=(
            "You are an accuracy critic. Check whether creative_content or concept_mapping "
            "contradicts source_facts for the target concept. Return JSON: {approved: bool, notes: str}."
        ),
        prompt=(
            f"Target concept: {concept['name']}\n"
            f"Source facts: {facts}\n"
            f"Creative content: {payload.get('creative_content')}\n"
            f"Mapping: {payload.get('concept_mapping')}"
        ),
        temperature=0.1,
    )
    if getattr(ai, "last_used_fallback", False):
        return "flagged", "AI critic verification fell back locally; marked for review."
    if critic.get("approved", True):
        return "verified", critic.get("notes")
    return "flagged", critic.get("notes") or "Critic flagged a factual mismatch."
