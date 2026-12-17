"""Semantic + deterministic response grading against concept rubrics."""

from typing import Any

from app.ai.provider import AIProvider


def evaluate_student_response(
    *,
    ai: AIProvider,
    question: dict[str, Any],
    concept: dict[str, Any],
    answer_text: str,
    sibling_concepts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Grade MCQ deterministically or free-text via semantic evaluator."""
    rubric = question.get("rubric") or {}
    qtype = question["question_type"]

    if qtype == "mcq" and rubric.get("correct_option"):
        correct_opt = str(rubric["correct_option"]).strip()
        chosen = answer_text.strip()
        is_correct = chosen.lower() == correct_opt.lower()
        distractor_map: dict[str, str] = rubric.get("distractor_concepts") or {}
        confused_with = None
        if not is_correct:
            for option_text, cid in distractor_map.items():
                if option_text.strip().lower() == chosen.lower():
                    confused_with = cid
                    break
        return {
            "is_correct": is_correct,
            "score": 1.0 if is_correct else 0.0,
            "confused_with_concept_id": confused_with,
            "error_hint": "concept_confusion" if confused_with else ("none" if is_correct else "recall_failure"),
            "missing_points": [] if is_correct else [correct_opt],
            "feedback_summary": (
                f"Correct — that captures {concept['name']}."
                if is_correct
                else f"Not quite. Expected: {correct_opt}"
            ),
        }

    siblings_text = "\n".join(
        f"- {s['id']}: {s['name']} — {s['summary']}"
        for s in sibling_concepts
        if s["id"] != concept["id"]
    )
    ctx = {
        "answer_text": answer_text,
        "concept_name": concept["name"],
        "key_points": rubric.get("key_points") or [concept["summary"]],
        "confused_with_id": rubric.get("confused_with_id"),
        "confused_with_name": rubric.get("confused_with_name"),
        "confused_keywords": rubric.get("confused_keywords") or [],
    }
    return ai.generate_json(
        task="grade_response",
        system_instruction=(
            "You evaluate student recall & Feynman teach-back answers. Return JSON with: "
            "is_correct (bool), score (0.0-1.0), confused_with_concept_id (string or null from sibling list), "
            "error_hint ('none' | 'recall_failure' | 'conceptual_misunderstanding' | 'concept_confusion'), "
            "missing_points (list of strings), feedback_summary (concise actionable feedback)."
        ),
        prompt=(
            f"Target concept ({concept['id']}): {concept['name']} — {concept['summary']}\n"
            f"Question: {question['prompt']}\n"
            f"Expected key points: {ctx['key_points']}\n"
            f"Sibling concepts:\n{siblings_text}\n\n"
            f"Student answer:\n{answer_text}"
        ),
        context=ctx,
        temperature=0.1,
    )
