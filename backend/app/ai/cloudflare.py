"""Cloudflare Workers AI async REST adapter, response normalization, and health tracking."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
import logging
import re
from threading import Lock
from typing import Any

import httpx
from pydantic import ValidationError

from app.schemas import GeneratedPayload

logger = logging.getLogger(__name__)

DEFAULT_CLOUDFLARE_MODEL = "@cf/meta/llama-3.1-8b-instruct"
CLOUDFLARE_API_BASE = "https://api.cloudflare.com/client/v4"
_VALID_CONCEPT_TYPES = {"abstract_mechanism", "ordered_list", "comparative", "procedure"}


class CloudflareError(RuntimeError):
    """Base error for Cloudflare Workers AI failures (never includes credentials)."""


class CloudflareConfigurationError(CloudflareError):
    """Raised when Cloudflare AI is enabled but required credentials are missing."""


class CloudflareAuthError(CloudflareError):
    """Raised on HTTP 401/403 authentication or token-permission failures."""


class CloudflareModelError(CloudflareError):
    """Raised on HTTP 400/404 invalid model ID or bad model request."""


class CloudflareRateLimitError(CloudflareError):
    """Raised on HTTP 429 rate-limit or quota exhaustion."""


class CloudflareServiceError(CloudflareError):
    """Raised on HTTP 5xx Cloudflare upstream errors."""


class CloudflareTimeoutError(CloudflareError):
    """Raised when a Cloudflare Workers AI request times out."""


class CloudflareNetworkError(CloudflareError):
    """Raised on network or transport failures contacting Cloudflare."""


class CloudflareResponseError(CloudflareError):
    """Raised when Cloudflare returns non-JSON, malformed JSON, or invalid schema."""


@dataclass
class _RuntimeHealthState:
    reachable: bool | None = None
    quota_exhausted: bool = False
    local_fallback_active: bool = False
    status: str = "not_probed"
    detail: str | None = None


_HEALTH_LOCK = Lock()
_RUNTIME_STATE = _RuntimeHealthState()


def reset_cloudflare_runtime_state() -> None:
    """Reset in-memory Cloudflare runtime health state (primarily for tests)."""
    with _HEALTH_LOCK:
        _RUNTIME_STATE.reachable = None
        _RUNTIME_STATE.quota_exhausted = False
        _RUNTIME_STATE.local_fallback_active = False
        _RUNTIME_STATE.status = "not_probed"
        _RUNTIME_STATE.detail = None


def _record_runtime_state(
    *,
    reachable: bool | None,
    quota_exhausted: bool,
    local_fallback_active: bool,
    status: str,
    detail: str | None = None,
) -> None:
    with _HEALTH_LOCK:
        _RUNTIME_STATE.reachable = reachable
        _RUNTIME_STATE.quota_exhausted = quota_exhausted
        _RUNTIME_STATE.local_fallback_active = local_fallback_active
        _RUNTIME_STATE.status = status
        _RUNTIME_STATE.detail = detail


def get_runtime_state_snapshot() -> dict[str, Any]:
    with _HEALTH_LOCK:
        return {
            "reachable": _RUNTIME_STATE.reachable,
            "quota_exhausted": _RUNTIME_STATE.quota_exhausted,
            "local_fallback_active": _RUNTIME_STATE.local_fallback_active,
            "status": _RUNTIME_STATE.status,
            "detail": _RUNTIME_STATE.detail,
        }


_SPECIAL_TOKENS_RE = re.compile(
    r"<\|(?:eot_id|begin_of_text|end_of_text|start_header_id|end_header_id|im_start|im_end)\|>"
)
_TABULAR_ENV_RE = re.compile(r"\\(?:begin|end)\{tabular\}(?:\{[^}]*\})?")
_STRAY_LINE_NOISE_RE = re.compile(r"(?m)^\s*(?:\*\*\s*)?(?:&\s*)?\\\\\s*$")
_LEADING_ARTIFACT_RE = re.compile(r"^\s*\*\*\s*\\\\\s*(?:\\end\{tabular\}\s*)?")


def normalize_model_text(text: str) -> str:
    """Remove stray formatting/LaTeX tabular artifacts while preserving Markdown & technical notation."""
    cleaned = text.replace("\r\n", "\n")
    cleaned = _SPECIAL_TOKENS_RE.sub("", cleaned)
    cleaned = _TABULAR_ENV_RE.sub("", cleaned)
    cleaned = _LEADING_ARTIFACT_RE.sub("", cleaned)
    cleaned = _STRAY_LINE_NOISE_RE.sub("", cleaned)
    # Remove trailing isolated LaTeX tabular cell separators like " & \\" at end of lines
    cleaned = re.sub(r"[ \t]*&\s*\\\\[ \t]*(?=\n|$)", "", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def _normalize_nested_strings(value: Any) -> Any:
    if isinstance(value, str):
        return normalize_model_text(value)
    if isinstance(value, list):
        return [_normalize_nested_strings(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _normalize_nested_strings(v) for k, v in value.items()}
    return value


def _extract_outer_json_object(text: str) -> str:
    """Extract the outermost JSON object if surrounded by markdown fences or prose."""
    cleaned = text.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```\s*$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    if cleaned.startswith("{") and cleaned.endswith("}"):
        return cleaned

    start = cleaned.find("{")
    if start == -1:
        return cleaned

    depth = 0
    in_string = False
    escaped = False
    for idx in range(start, len(cleaned)):
        ch = cleaned[idx]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return cleaned[start : idx + 1]
    return cleaned


def parse_and_clean_json(raw_text: str) -> dict[str, Any]:
    """Parse strict JSON from model output after cleaning accidental fences/noise."""
    candidate = _extract_outer_json_object(raw_text)
    try:
        parsed = json.loads(candidate)
    except (json.JSONDecodeError, TypeError) as exc:
        raise CloudflareResponseError(f"Model output was not valid JSON: {exc}") from exc

    if not isinstance(parsed, dict):
        raise CloudflareResponseError("Model output JSON must be an object.")

    return _normalize_nested_strings(parsed)


def validate_task_payload(task: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Validate structured model output against Quirko's task schemas without fabricating fields."""
    if task == "extract_outline":
        raw_concepts = payload.get("concepts")
        if not isinstance(raw_concepts, list) or not raw_concepts:
            raise CloudflareResponseError("extract_outline payload missing non-empty 'concepts' list.")
        validated_concepts: list[dict[str, Any]] = []
        for item in raw_concepts:
            if not isinstance(item, dict):
                raise CloudflareResponseError("extract_outline concept entry must be an object.")
            name = str(item.get("name") or "").strip()
            summary = str(item.get("summary") or "").strip()
            if not name or not summary:
                raise CloudflareResponseError("extract_outline concept must include non-empty name and summary.")
            ctype = str(item.get("concept_type") or "abstract_mechanism").strip()
            if ctype not in _VALID_CONCEPT_TYPES:
                raise CloudflareResponseError(f"Invalid concept_type '{ctype}' in extract_outline response.")
            validated_concepts.append(
                {
                    "chapter_title": str(item.get("chapter_title") or "Core Concepts").strip() or "Core Concepts",
                    "name": name,
                    "summary": summary,
                    "concept_type": ctype,
                }
            )
        chapters = payload.get("chapters")
        if chapters is not None and not isinstance(chapters, list):
            raise CloudflareResponseError("extract_outline 'chapters' must be a list.")
        edges = payload.get("edges") or []
        if not isinstance(edges, list):
            raise CloudflareResponseError("extract_outline 'edges' must be a list.")
        return {
            "chapters": [str(ch).strip() for ch in (chapters or ["Core Concepts"]) if str(ch).strip()],
            "concepts": validated_concepts,
            "edges": edges,
        }

    if task == "generate_artifact":
        # Clean accidental bracket notation around chunk IDs like "[chk_abc]" -> "chk_abc"
        facts = payload.get("source_facts")
        if isinstance(facts, list):
            for fact in facts:
                if isinstance(fact, dict) and isinstance(fact.get("chunk_id"), str):
                    fact["chunk_id"] = fact["chunk_id"].strip().strip("[]")
        try:
            validated = GeneratedPayload.model_validate(payload)
        except ValidationError as exc:
            raise CloudflareResponseError(f"generate_artifact failed schema validation: {exc.errors()[0]['msg']}") from exc

        if not validated.title.strip() or not validated.creative_content.strip():
            raise CloudflareResponseError("generate_artifact requires non-empty title and creative_content.")
        if not validated.analogy_limitations.strip():
            raise CloudflareResponseError("generate_artifact requires non-empty analogy_limitations.")
        if not validated.source_facts:
            raise CloudflareResponseError("generate_artifact requires at least one source_fact.")
        return validated.model_dump()

    if task == "critic_verify":
        if not isinstance(payload.get("approved"), bool):
            raise CloudflareResponseError("critic_verify requires boolean 'approved'.")
        notes = payload.get("notes")
        if notes is not None and not isinstance(notes, str):
            raise CloudflareResponseError("critic_verify 'notes' must be a string.")
        return {"approved": payload["approved"], "notes": (notes or "").strip()}

    if task == "generate_question":
        prompt = str(payload.get("prompt") or "").strip()
        if not prompt:
            raise CloudflareResponseError("generate_question requires a non-empty 'prompt'.")
        options = payload.get("options")
        if options is not None:
            if not isinstance(options, list) or not options or not all(isinstance(o, str) and o.strip() for o in options):
                raise CloudflareResponseError("generate_question 'options' must be a non-empty list of strings or null.")
        rubric = payload.get("rubric")
        if not isinstance(rubric, dict):
            raise CloudflareResponseError("generate_question requires a 'rubric' object.")
        return {"prompt": prompt, "options": options, "rubric": rubric}

    if task == "grade_response":
        if not isinstance(payload.get("is_correct"), bool):
            raise CloudflareResponseError("grade_response requires boolean 'is_correct'.")
        score = payload.get("score")
        if not isinstance(score, (int, float)) or isinstance(score, bool):
            raise CloudflareResponseError("grade_response requires numeric 'score'.")
        feedback = str(payload.get("feedback_summary") or "").strip()
        if not feedback:
            raise CloudflareResponseError("grade_response requires non-empty 'feedback_summary'.")
        return {
            "is_correct": payload["is_correct"],
            "score": max(0.0, min(1.0, float(score))),
            "confused_with_concept_id": payload.get("confused_with_concept_id"),
            "error_hint": str(payload.get("error_hint") or ("none" if payload["is_correct"] else "recall_failure")),
            "missing_points": payload.get("missing_points") if isinstance(payload.get("missing_points"), list) else [],
            "feedback_summary": feedback,
        }

    return payload


def _extract_cf_error_detail(payload: Any) -> str:
    if not isinstance(payload, dict):
        return ""
    errors = payload.get("errors")
    if isinstance(errors, list) and errors:
        parts = []
        for item in errors:
            if isinstance(item, dict):
                code = item.get("code")
                msg = item.get("message")
                if code is not None and msg:
                    parts.append(f"[{code}] {msg}")
                elif msg:
                    parts.append(str(msg))
            elif item:
                parts.append(str(item))
        if parts:
            return "; ".join(parts)
    if payload.get("message"):
        return str(payload["message"])
    return ""


def _extract_cf_assistant_text(payload: Any) -> str:
    if not isinstance(payload, dict):
        raise CloudflareResponseError("Cloudflare response JSON must be an object.")
    result = payload.get("result")
    if isinstance(result, str) and result.strip():
        return result
    if isinstance(result, dict):
        choices = result.get("choices")
        if isinstance(choices, list) and choices:
            first = choices[0]
            if isinstance(first, dict):
                msg = first.get("message")
                if isinstance(msg, dict) and isinstance(msg.get("content"), str) and msg["content"].strip():
                    return msg["content"]
        response = result.get("response")
        if isinstance(response, str) and response.strip():
            return response
    raise CloudflareResponseError("Cloudflare response did not contain generated assistant text.")


def _run_async_sync(coro: Any) -> Any:
    """Execute an async coroutine safely from synchronous FastAPI/test code."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


class CloudflareAIProvider:
    """Live Cloudflare Workers AI adapter using async httpx against REST /ai/run."""

    is_live: bool = True

    def __init__(
        self,
        *,
        account_id: str,
        api_token: str,
        chat_model: str = DEFAULT_CLOUDFLARE_MODEL,
        max_tokens: int = 1400,
        timeout_seconds: float = 30.0,
        fallback: Any | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._account_id = account_id.strip()
        self._api_token = api_token.strip()
        if not self._account_id or not self._api_token:
            raise CloudflareConfigurationError(
                "Cloudflare Workers AI is enabled, but CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN is missing."
            )
        self._chat_model = chat_model.strip() or DEFAULT_CLOUDFLARE_MODEL
        self._max_tokens = max(64, int(max_tokens))
        self._timeout = float(timeout_seconds)
        self._transport = transport
        self._supports_json_mode = True
        self.last_used_fallback = False
        self.last_fallback_reason: str | None = None

        if fallback is None:
            from app.ai.provider import LocalFallbackAIProvider

            self._fallback = LocalFallbackAIProvider()
        else:
            self._fallback = fallback

    @property
    def model_name(self) -> str:
        return self._chat_model

    def _endpoint(self) -> str:
        return f"{CLOUDFLARE_API_BASE}/accounts/{self._account_id}/ai/run/{self._chat_model}"

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_token}",
            "Content-Type": "application/json",
        }

    def _sanitize_error_text(self, text: str) -> str:
        sanitized = text.replace(self._account_id, "<redacted-account-id>")
        return sanitized.replace(self._api_token, "<redacted-token>")

    async def _post_chat_completion(
        self,
        *,
        system_instruction: str,
        prompt: str,
        temperature: float,
        max_tokens: int | None = None,
        use_json_mode: bool = True,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens or self._max_tokens,
        }
        if use_json_mode and self._supports_json_mode:
            body["response_format"] = {"type": "json_object"}

        client_kwargs: dict[str, Any] = {"timeout": self._timeout}
        if self._transport is not None:
            client_kwargs["transport"] = self._transport

        try:
            async with httpx.AsyncClient(**client_kwargs) as client:
                resp = await client.post(self._endpoint(), headers=self._headers(), json=body)
        except httpx.TimeoutException as exc:
            _record_runtime_state(
                reachable=False,
                quota_exhausted=False,
                local_fallback_active=True,
                status="unreachable",
                detail=f"Request timed out after {self._timeout:.0f}s.",
            )
            raise CloudflareTimeoutError(
                f"Cloudflare Workers AI request timed out after {self._timeout:.0f}s."
            ) from exc
        except httpx.RequestError as exc:
            safe = self._sanitize_error_text(str(exc))
            _record_runtime_state(
                reachable=False,
                quota_exhausted=False,
                local_fallback_active=True,
                status="unreachable",
                detail=f"Network error ({type(exc).__name__}).",
            )
            raise CloudflareNetworkError(
                f"Network error contacting Cloudflare Workers AI ({type(exc).__name__}): {safe}"
            ) from exc

        try:
            payload = resp.json()
        except (json.JSONDecodeError, ValueError) as exc:
            _record_runtime_state(
                reachable=True,
                quota_exhausted=False,
                local_fallback_active=True,
                status="malformed_response",
                detail=f"Non-JSON response (HTTP {resp.status_code}).",
            )
            raise CloudflareResponseError(
                f"Cloudflare returned malformed non-JSON response (HTTP {resp.status_code})."
            ) from exc

        detail = self._sanitize_error_text(_extract_cf_error_detail(payload))

        if resp.status_code in (401, 403):
            _record_runtime_state(
                reachable=True,
                quota_exhausted=False,
                local_fallback_active=False,
                status="auth_error",
                detail=f"Authentication failed (HTTP {resp.status_code}).",
            )
            raise CloudflareAuthError(
                f"Cloudflare authentication failed (HTTP {resp.status_code}). Check CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID."
            )

        if resp.status_code == 429:
            _record_runtime_state(
                reachable=True,
                quota_exhausted=True,
                local_fallback_active=True,
                status="quota_exhausted",
                detail=detail or "Cloudflare Workers AI rate limit or daily neuron quota exhausted.",
            )
            raise CloudflareRateLimitError(
                f"Cloudflare Workers AI quota or rate limit exceeded (HTTP 429).{f' {detail}' if detail else ''}"
            )

        if resp.status_code == 400 and body.get("response_format") and any(
            kw in detail.lower() for kw in ("response_format", "json_object", "json_schema")
        ):
            self._supports_json_mode = False
            return await self._post_chat_completion(
                system_instruction=system_instruction,
                prompt=prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                use_json_mode=False,
            )

        if resp.status_code in (400, 404):
            _record_runtime_state(
                reachable=True,
                quota_exhausted=False,
                local_fallback_active=False,
                status="invalid_model",
                detail=detail or f"Invalid model or request (HTTP {resp.status_code}).",
            )
            raise CloudflareModelError(
                f"Invalid Cloudflare model '{self._chat_model}' or request (HTTP {resp.status_code}).{f' {detail}' if detail else ''}"
            )

        if resp.status_code >= 500:
            _record_runtime_state(
                reachable=False,
                quota_exhausted=False,
                local_fallback_active=True,
                status="service_error",
                detail=detail or f"Cloudflare upstream error (HTTP {resp.status_code}).",
            )
            raise CloudflareServiceError(
                f"Cloudflare Workers AI service error (HTTP {resp.status_code}).{f' {detail}' if detail else ''}"
            )

        if not resp.is_success or (isinstance(payload, dict) and payload.get("success") is False):
            _record_runtime_state(
                reachable=True,
                quota_exhausted=False,
                local_fallback_active=True,
                status="malformed_response",
                detail=detail or f"Unexpected error (HTTP {resp.status_code}).",
            )
            raise CloudflareResponseError(
                f"Cloudflare Workers AI error (HTTP {resp.status_code}).{f' {detail}' if detail else ''}"
            )

        return payload

    async def agenerate_json(
        self,
        *,
        task: str,
        prompt: str,
        system_instruction: str,
        context: dict[str, Any] | None = None,
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        """Call Cloudflare chat API asynchronously, normalize text, and validate task JSON."""
        strict_system = (
            f"{system_instruction.strip()}\n\n"
            "Return ONLY a single valid JSON object matching the requested schema. "
            "Do not include Markdown code fences, commentary, or LaTeX wrappers."
        )
        raw_payload = await self._post_chat_completion(
            system_instruction=strict_system,
            prompt=prompt,
            temperature=temperature,
        )
        assistant_text = _extract_cf_assistant_text(raw_payload)
        parsed = parse_and_clean_json(assistant_text)
        validated = validate_task_payload(task, parsed)
        _record_runtime_state(
            reachable=True,
            quota_exhausted=False,
            local_fallback_active=False,
            status="ready",
            detail="Cloudflare Workers AI responding normally.",
        )
        return validated

    def generate_json(
        self,
        *,
        task: str,
        prompt: str,
        system_instruction: str,
        context: dict[str, Any] | None = None,
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        """Synchronous AIProvider contract backed by async httpx + eligible local fallback."""
        self.last_used_fallback = False
        self.last_fallback_reason = None
        try:
            return _run_async_sync(
                self.agenerate_json(
                    task=task,
                    prompt=prompt,
                    system_instruction=system_instruction,
                    context=context,
                    temperature=temperature,
                )
            )
        except (CloudflareAuthError, CloudflareModelError, CloudflareConfigurationError):
            raise
        except (
            CloudflareRateLimitError,
            CloudflareServiceError,
            CloudflareTimeoutError,
            CloudflareNetworkError,
            CloudflareResponseError,
        ) as exc:
            self.last_used_fallback = True
            self.last_fallback_reason = str(exc)
            logger.warning("Cloudflare generate_json (%s) unavailable (%s); falling back locally.", task, exc)
            _record_runtime_state(
                reachable=isinstance(exc, (CloudflareRateLimitError, CloudflareResponseError)),
                quota_exhausted=isinstance(exc, CloudflareRateLimitError),
                local_fallback_active=True,
                status="quota_exhausted" if isinstance(exc, CloudflareRateLimitError) else "fallback_active",
                detail=str(exc),
            )
            fallback_payload = self._fallback.generate_json(
                task=task,
                prompt=prompt,
                system_instruction=system_instruction,
                context=context,
                temperature=temperature,
            )
            if task == "generate_artifact" and isinstance(fallback_payload, dict):
                fallback_payload["confidence_note"] = (
                    f"Generated with local offline fallback because Cloudflare AI was unavailable ({exc})."
                )
            return fallback_payload

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Preserve existing 64-dim RAG compatibility without calling Gemini or re-indexing."""
        return self._fallback.embed_texts(texts)

    async def aprobe_health(self) -> dict[str, Any]:
        """Actively probe Cloudflare Workers AI reachability with a minimal JSON request."""
        try:
            await self._post_chat_completion(
                system_instruction='Reply ONLY with {"ok": true}.',
                prompt="ping",
                temperature=0.0,
                max_tokens=16,
            )
            _record_runtime_state(
                reachable=True,
                quota_exhausted=False,
                local_fallback_active=False,
                status="ready",
                detail="Cloudflare Workers AI reachable.",
            )
        except CloudflareError as exc:
            logger.warning("Cloudflare health probe failed: %s", exc)
        return get_runtime_state_snapshot()
