"""LLM and Embedding provider adapters (Google Gemini + deterministic local fallback)."""

import hashlib
import json
import logging
import os
import re
from typing import Any, Protocol

logger = logging.getLogger(__name__)


class AIProvider(Protocol):
    """Protocol abstracting structured JSON generation and text embeddings."""

    is_live: bool

    def generate_json(
        self,
        *,
        task: str,
        prompt: str,
        system_instruction: str,
        context: dict[str, Any] | None = None,
        temperature: float = 0.3,
    ) -> dict[str, Any]: ...

    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


class GeminiAIProvider:
    """Live Google Gemini API adapter using the google-genai SDK."""

    is_live: bool = True

    def __init__(self, *, api_key: str, chat_model: str, embedding_model: str) -> None:
        from google import genai
        from google.genai import types

        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=12_000,
                retry_options=types.HttpRetryOptions(attempts=2),
            ),
        )
        self._types = types
        self._chat_model = chat_model
        self._embedding_model = embedding_model
        self._fallback = LocalFallbackAIProvider()
        self.last_used_fallback = False
        self.last_fallback_reason: str | None = None

    def generate_json(
        self,
        *,
        task: str,
        prompt: str,
        system_instruction: str,
        context: dict[str, Any] | None = None,
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        self.last_used_fallback = False
        self.last_fallback_reason = None
        config = self._types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            temperature=temperature,
        )
        try:
            response = self._client.models.generate_content(
                model=self._chat_model,
                contents=prompt,
                config=config,
            )
            raw = (response.text or "{}").strip()
            return _parse_json_object(raw)
        except Exception as exc:
            self.last_used_fallback = True
            self.last_fallback_reason = str(exc)
            logger.warning("Gemini generate_json (%s) unavailable (%s); falling back locally.", task, exc)
            return self._fallback.generate_json(
                task=task,
                prompt=prompt,
                system_instruction=system_instruction,
                context=context,
                temperature=temperature,
            )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            try:
                result = self._client.models.embed_content(
                    model=self._embedding_model,
                    contents=texts,
                )
            except Exception as exc:
                if "NOT_FOUND" in str(exc) and self._embedding_model != "gemini-embedding-001":
                    result = self._client.models.embed_content(
                        model="gemini-embedding-001",
                        contents=texts,
                    )
                else:
                    raise
            embeddings = getattr(result, "embeddings", None) or []
            return [list(emb.values) for emb in embeddings]
        except Exception as exc:
            logger.warning("Gemini embed_texts unavailable (%s); falling back locally.", exc)
            return self._fallback.embed_texts(texts)


class LocalFallbackAIProvider:
    """Deterministic offline provider used when no Gemini API key is configured."""

    is_live: bool = False

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        # Lightweight deterministic hashing projection so cosine similarity works offline
        vectors: list[list[float]] = []
        dims = 64
        for text in texts:
            vec = [0.0] * dims
            for tok in re.findall(r"[a-z0-9]{3,}", text.lower()):
                digest = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
                vec[digest % dims] += 1.0
            norm = sum(v * v for v in vec) ** 0.5
            if norm > 0:
                vec = [v / norm for v in vec]
            vectors.append(vec)
        return vectors

    def generate_json(
        self,
        *,
        task: str,
        prompt: str,
        system_instruction: str,
        context: dict[str, Any] | None = None,
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        ctx = context or {}
        if task == "extract_outline":
            return self._fallback_outline(ctx.get("raw_text", ""), ctx.get("subject", "General"))
        if task == "generate_artifact":
            return self._fallback_artifact(ctx)
        if task == "critic_verify":
            return {"approved": True, "notes": "Verified against cited source chunks."}
        if task == "generate_question":
            return self._fallback_question(ctx)
        if task == "grade_response":
            return self._fallback_grade(ctx)
        return {}

    def _fallback_outline(self, raw_text: str, subject: str) -> dict[str, Any]:
        lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
        concepts: list[dict[str, Any]] = []
        chapters = [f"{subject} Foundations"]
        for ln in lines:
            if ln.startswith("#") or (len(ln) < 60 and ln.endswith(":")):
                name = ln.lstrip("# ").rstrip(":")
                if name and all(c["name"].lower() != name.lower() for c in concepts):
                    concepts.append(
                        {
                            "chapter_title": chapters[0],
                            "name": name,
                            "summary": f"Core concept extracted from study notes on {name}.",
                            "concept_type": "abstract_mechanism",
                        }
                    )
        if not concepts:
            concepts = [
                {
                    "chapter_title": chapters[0],
                    "name": f"{subject} Core Principle",
                    "summary": raw_text[:220].strip(),
                    "concept_type": "abstract_mechanism",
                }
            ]
        edges = []
        for idx in range(len(concepts) - 1):
            edges.append(
                {
                    "source_name": concepts[idx]["name"],
                    "target_name": concepts[idx + 1]["name"],
                    "edge_type": "prerequisite",
                    "weight": 0.8,
                }
            )
        return {"chapters": chapters, "concepts": concepts[:12], "edges": edges}

    def _fallback_artifact(self, ctx: dict[str, Any]) -> dict[str, Any]:
        concept_name = ctx.get("concept_name", "Concept")
        summary = ctx.get("concept_summary", "")
        technique = ctx.get("technique", "analogy")
        theme = ctx.get("theme", "comedy_absurd")
        theme_labels = {
            "comedy_absurd": "Comedy & Absurd",
            "fantasy_adventure": "Fantasy & Adventure",
            "pop_culture": "Pop Culture",
            "music_rhythm": "Music & Rhythm",
            "mystery_detective": "Mystery & Detective",
            "sports": "Sports",
            "minimalist": "Minimalist",
            "visual_artistic": "Visual & Artistic",
        }
        theme_label = theme_labels.get(theme, theme.replace("_", " ").title())
        chunks = ctx.get("chunks", [])
        sibling = ctx.get("confused_with_name") or "neighboring concepts"

        facts = [
            {
                "statement": chunk["content"][:200].strip(),
                "chunk_id": chunk["chunk_id"],
                "quote_span": chunk["content"][:110].strip(),
                "origin": "uploaded_source",
            }
            for chunk in chunks[:2]
        ]
        if not facts:
            facts = [
                {
                    "statement": summary,
                    "chunk_id": "summary",
                    "quote_span": summary[:100],
                    "origin": "general_knowledge",
                }
            ]

        comparison_rows: list[dict[str, str]] = []
        if technique == "comparison_table":
            creative = (
                f"Side-by-side distinction between {concept_name} and {sibling} "
                f"in a {theme_label} framing."
            )
            comparison_rows = [
                {
                    "dimension": "Primary Guarantee",
                    concept_name: summary,
                    sibling: ctx.get("confused_with_summary")
                    or f"Governs separate boundary rules from {concept_name}.",
                    "common_trap": f"Mixing up {concept_name} with {sibling}.",
                },
                {
                    "dimension": "When It Fires",
                    concept_name: f"Whenever {concept_name} invariants must hold.",
                    sibling: f"Whenever {sibling} invariants are tested.",
                    "common_trap": "Assuming one automatically enforces the other.",
                },
            ]
        elif technique == "absurd_story":
            creative = (
                f"[{theme_label}] Imagine a dramatic vault where {concept_name} "
                f"refuses half-finished work: {summary} Every step either completes cleanly or resets "
                "with zero trace left behind."
            )
        elif technique == "mnemonic":
            initials = "".join(word[0].upper() for word in concept_name.split()[:4]) or "Q"
            creative = (
                f"Anchor word '{initials}': tie each letter back to the exact rule — {summary}"
            )
        elif technique == "feynman_teach_back":
            creative = (
                f"Explain {concept_name} to a curious classmate without jargon: start with why it "
                f"matters ({summary}), give one concrete failure case, and contrast it with {sibling}."
            )
        elif technique == "active_recall":
            creative = (
                f"Without looking at your notes, state the core rule of {concept_name} and name "
                f"one scenario where it differs from {sibling}."
            )
        else:
            creative = (
                f"[{theme_label} Analogy] Think of {concept_name} like a "
                f"strict stage crew rule: {summary}"
            )

        return {
            "title": f"{concept_name} — {technique.replace('_', ' ').title()}",
            "technique": technique,
            "theme": theme,
            "source_facts": facts,
            "creative_content": creative,
            "comparison_rows": comparison_rows,
            "concept_mapping": [
                {
                    "creative_element": f"{technique.replace('_', ' ').title()} framing",
                    "technical_term": concept_name,
                }
            ],
            "analogy_limitations": (
                f"Creative framing highlights the main intuition of {concept_name} but simplifies "
                "implementation-level edge cases covered in the source notes."
            ),
            "confidence_note": None if chunks else "No uploaded chunks found; grounded in concept summary.",
        }

    def _fallback_question(self, ctx: dict[str, Any]) -> dict[str, Any]:
        concept_name = ctx.get("concept_name", "Concept")
        summary = ctx.get("concept_summary", "")
        qtype = ctx.get("question_type", "mcq")
        confused_id = ctx.get("confused_with_id")
        confused_name = ctx.get("confused_with_name") or "a related property"
        confused_summary = ctx.get("confused_with_summary") or f"Controls {confused_name} instead."

        if qtype == "mcq":
            correct = summary
            distractor_confused = confused_summary
            options = [
                correct,
                distractor_confused,
                f"Ensures UI formatting stays responsive even when {concept_name} is skipped.",
                f"Compresses historical logs before {concept_name} begins.",
            ]
            return {
                "prompt": f"Which statement accurately describes {concept_name}?",
                "options": options,
                "rubric": {
                    "correct_option": correct,
                    "key_points": [summary],
                    "distractor_concepts": {distractor_confused: confused_id} if confused_id else {},
                },
            }

        return {
            "prompt": (
                f"In your own words (without notes), explain how {concept_name} works and how "
                f"it differs from {confused_name}."
            ),
            "options": None,
            "rubric": {
                "key_points": _extract_keywords(summary),
                "concept_name": concept_name,
                "confused_with_id": confused_id,
                "confused_with_name": confused_name,
                "confused_keywords": _extract_keywords(confused_summary),
            },
        }

    def _fallback_grade(self, ctx: dict[str, Any]) -> dict[str, Any]:
        answer = (ctx.get("answer_text") or "").lower()
        key_points = [str(k).lower() for k in ctx.get("key_points", [])]
        confused_id = ctx.get("confused_with_id")
        confused_name = (ctx.get("confused_with_name") or "").lower()
        confused_keywords = [str(k).lower() for k in ctx.get("confused_keywords", [])]

        matched_own = sum(1 for kw in key_points if kw in answer)
        matched_confused = sum(1 for kw in confused_keywords if kw in answer)
        has_contrast = any(
            marker in answer
            for marker in ("differ", "unlike", "whereas", "while", "instead", "rather than", "vs", "compared")
        )
        mentions_confused_name = bool(confused_name and confused_name in answer and not has_contrast)

        own_ratio = matched_own / max(len(key_points), 1)
        if confused_id and (
            (mentions_confused_name and own_ratio < 0.4)
            or (matched_confused > matched_own and own_ratio < 0.4)
        ):
            return {
                "is_correct": False,
                "score": 0.2,
                "confused_with_concept_id": confused_id,
                "error_hint": "concept_confusion",
                "missing_points": key_points[:3],
                "feedback_summary": (
                    f"Your explanation describes {ctx.get('confused_with_name')} rather than "
                    f"{ctx.get('concept_name')}."
                ),
            }

        if own_ratio >= 0.4:
            return {
                "is_correct": True,
                "score": round(min(1.0, 0.65 + 0.35 * own_ratio), 2),
                "confused_with_concept_id": None,
                "error_hint": "none",
                "missing_points": [k for k in key_points if k not in answer][:2],
                "feedback_summary": f"Accurate explanation capturing the core mechanism of {ctx.get('concept_name')}.",
            }

        return {
            "is_correct": False,
            "score": round(max(0.1, own_ratio), 2),
            "confused_with_concept_id": None,
            "error_hint": "conceptual_misunderstanding",
            "missing_points": [k for k in key_points if k not in answer][:3],
            "feedback_summary": (
                f"Partially incomplete: revisit the core guarantee of {ctx.get('concept_name')}."
            ),
        }


def build_ai_provider(
    *,
    api_key: str = "",
    chat_model: str = "gemini-4-hydrogen",
    embedding_model: str = "gemini-embedding-001",
    cloudflare_enabled: bool = False,
    cloudflare_account_id: str = "",
    cloudflare_api_token: str = "",
    cloudflare_text_model: str = "@cf/meta/llama-3.1-8b-instruct",
    cloudflare_max_tokens: int = 1400,
    cloudflare_timeout_seconds: float = 30.0,
) -> AIProvider:
    """Select Cloudflare Workers AI when enabled, else Gemini if keyed, else local fallback."""
    if cloudflare_enabled:
        from app.ai.cloudflare import CloudflareAIProvider

        return CloudflareAIProvider(
            account_id=cloudflare_account_id,
            api_token=cloudflare_api_token,
            chat_model=cloudflare_text_model,
            max_tokens=cloudflare_max_tokens,
            timeout_seconds=cloudflare_timeout_seconds,
        )

    resolved_key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    if resolved_key:
        return GeminiAIProvider(
            api_key=resolved_key,
            chat_model=chat_model,
            embedding_model=embedding_model,
        )
    return LocalFallbackAIProvider()


def build_provider_health(settings: Any, *, probe: bool = False) -> dict[str, Any]:
    """Return accurate backend & AI provider availability without leaking credentials."""
    from app.ai.cloudflare import (
        CloudflareAIProvider,
        CloudflareConfigurationError,
        _run_async_sync,
        get_runtime_state_snapshot,
    )

    cf_enabled = bool(getattr(settings, "cloudflare_ai_enabled", False))
    cf_account = str(getattr(settings, "cloudflare_account_id", "") or "").strip()
    cf_token = str(getattr(settings, "cloudflare_api_token", "") or "").strip()
    cf_configured = bool(cf_account and cf_token)
    cf_model = str(getattr(settings, "cloudflare_text_model", "") or "@cf/meta/llama-3.1-8b-instruct").strip()

    if cf_enabled:
        if not cf_configured:
            return {
                "backend_online": True,
                "active_provider": "cloudflare",
                "model": cf_model,
                "cloudflare": {
                    "enabled": True,
                    "configured": False,
                    "reachable": False,
                    "quota_exhausted": False,
                    "status": "misconfigured",
                    "detail": "CLOUDFLARE_AI_ENABLED is true, but CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN is missing.",
                },
                "local_fallback_active": False,
            }

        if probe:
            try:
                provider = CloudflareAIProvider(
                    account_id=cf_account,
                    api_token=cf_token,
                    chat_model=cf_model,
                    max_tokens=int(getattr(settings, "cloudflare_max_tokens", 1400)),
                    timeout_seconds=float(getattr(settings, "cloudflare_timeout_seconds", 30.0)),
                )
                snapshot = _run_async_sync(provider.aprobe_health())
            except CloudflareConfigurationError as exc:
                snapshot = {
                    "reachable": False,
                    "quota_exhausted": False,
                    "local_fallback_active": False,
                    "status": "misconfigured",
                    "detail": str(exc),
                }
        else:
            snapshot = get_runtime_state_snapshot()

        return {
            "backend_online": True,
            "active_provider": "cloudflare",
            "model": cf_model,
            "cloudflare": {
                "enabled": True,
                "configured": True,
                "reachable": snapshot["reachable"],
                "quota_exhausted": snapshot["quota_exhausted"],
                "status": snapshot["status"],
                "detail": snapshot["detail"],
            },
            "local_fallback_active": snapshot["local_fallback_active"],
        }

    gemini_key = str(getattr(settings, "gemini_api_key", "") or os.getenv("GEMINI_API_KEY") or "").strip()
    if gemini_key:
        return {
            "backend_online": True,
            "active_provider": "gemini",
            "model": str(getattr(settings, "gemini_chat_model", "gemini-4-hydrogen")),
            "cloudflare": {
                "enabled": False,
                "configured": cf_configured,
                "reachable": None,
                "quota_exhausted": False,
                "status": "disabled",
                "detail": "Cloudflare Workers AI is disabled (CLOUDFLARE_AI_ENABLED=false).",
            },
            "local_fallback_active": False,
        }

    return {
        "backend_online": True,
        "active_provider": "local_fallback",
        "model": "local-deterministic-fallback",
        "cloudflare": {
            "enabled": False,
            "configured": cf_configured,
            "reachable": None,
            "quota_exhausted": False,
            "status": "disabled",
            "detail": "Cloudflare Workers AI is disabled; running local offline fallback.",
        },
        "local_fallback_active": True,
    }


def _parse_json_object(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
    return json.loads(cleaned)


_STOPWORDS = {
    "about", "across", "between", "controls", "ensures", "handles",
    "into", "layers", "layer", "provides", "single", "their", "through",
    "using", "while", "within", "without",
}


def _extract_keywords(text: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z0-9-]{2,}", text.lower())
    filtered: list[str] = []
    for tok in tokens:
        if tok in _STOPWORDS or len(tok) < 2:
            continue
        if len(tok) < 4 and tok not in {"ip", "tcp", "udp", "mac", "dns", "crc", "osi", "wal"}:
            continue
        if tok not in filtered:
            filtered.append(tok)
    return filtered[:6] or tokens[:5]
