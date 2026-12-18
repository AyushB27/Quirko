"""Standalone Cloudflare Workers AI connectivity check for Quirko."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402

DEFAULT_MODEL = "@cf/meta/llama-3.1-8b-instruct"
PROMPT = "Explain the OSI model in two sentences."
REQUEST_TIMEOUT_SECONDS = 20.0


def _extract_error_detail(payload: object) -> str:
    if not isinstance(payload, dict):
        return ""
    errors = payload.get("errors")
    if isinstance(errors, list) and errors:
        parts: list[str] = []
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


def _extract_generated_text(payload: object) -> str | None:
    if not isinstance(payload, dict):
        return None
    result = payload.get("result")
    if isinstance(result, str) and result.strip():
        return result.strip()
    if isinstance(result, dict):
        response = result.get("response")
        if isinstance(response, str) and response.strip():
            return response.strip()
        choices = result.get("choices")
        if isinstance(choices, list) and choices:
            first = choices[0]
            if isinstance(first, dict):
                message = first.get("message")
                if isinstance(message, dict) and isinstance(message.get("content"), str):
                    return message["content"].strip()
    return None


def run_connectivity_check() -> int:
    env_file = BACKEND_DIR / ".env"
    settings = Settings(_env_file=env_file if env_file.exists() else None)

    account_id = settings.cloudflare_account_id.strip()
    api_token = settings.cloudflare_api_token.strip()
    model_name = settings.cloudflare_text_model.strip() or DEFAULT_MODEL

    missing: list[str] = []
    if not account_id:
        missing.append("CLOUDFLARE_ACCOUNT_ID")
    if not api_token:
        missing.append("CLOUDFLARE_API_TOKEN")
    if missing:
        print(
            f"Configuration error: missing required backend environment variable(s): {', '.join(missing)}.",
            file=sys.stderr,
        )
        return 1

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model_name}"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }

    print(f"Testing Cloudflare Workers AI connectivity (model: {model_name})...")

    try:
        with httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            resp = client.post(url, headers=headers, json={"prompt": PROMPT})
    except httpx.TimeoutException:
        print(
            f"Network timeout: Cloudflare Workers AI did not respond within {REQUEST_TIMEOUT_SECONDS:.0f}s.",
            file=sys.stderr,
        )
        return 1
    except httpx.RequestError as exc:
        safe_detail = str(exc).replace(account_id, "<redacted-account-id>")
        print(
            f"Network error contacting Cloudflare Workers AI ({type(exc).__name__}): {safe_detail}",
            file=sys.stderr,
        )
        return 1

    try:
        payload = resp.json()
    except (json.JSONDecodeError, ValueError) as exc:
        print(
            f"Malformed response (HTTP {resp.status_code}): expected JSON from Cloudflare Workers AI ({exc}).",
            file=sys.stderr,
        )
        return 1

    detail = _extract_error_detail(payload)

    if resp.status_code in (401, 403):
        print(
            f"Authentication error (HTTP {resp.status_code}): verify CLOUDFLARE_API_TOKEN permissions "
            f"and CLOUDFLARE_ACCOUNT_ID.{f' Detail: {detail}' if detail else ''}",
            file=sys.stderr,
        )
        return 1

    if resp.status_code == 429:
        print(
            f"Quota or rate limit exceeded (HTTP 429).{f' Detail: {detail}' if detail else ''}",
            file=sys.stderr,
        )
        return 1

    if resp.status_code in (400, 404):
        print(
            f"Invalid request or model ID '{model_name}' (HTTP {resp.status_code})."
            f"{f' Detail: {detail}' if detail else ''}",
            file=sys.stderr,
        )
        return 1

    if resp.status_code >= 500:
        print(
            f"Cloudflare service error (HTTP {resp.status_code})."
            f"{f' Detail: {detail}' if detail else ''}",
            file=sys.stderr,
        )
        return 1

    if not resp.is_success or payload.get("success") is False:
        print(
            f"Cloudflare Workers AI request failed (HTTP {resp.status_code})."
            f"{f' Detail: {detail}' if detail else ''}",
            file=sys.stderr,
        )
        return 1

    generated_text = _extract_generated_text(payload)
    if not generated_text:
        print(
            "Malformed response: HTTP 200 succeeded but generated text was missing from payload.result.",
            file=sys.stderr,
        )
        return 1

    print("Cloudflare Workers AI connectivity succeeded.")
    print(f"Prompt: {PROMPT}")
    print(f"Response:\n{generated_text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_connectivity_check())
