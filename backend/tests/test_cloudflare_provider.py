from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.ai.cloudflare import (
    CloudflareAIProvider,
    CloudflareAuthError,
    CloudflareConfigurationError,
    CloudflareModelError,
    normalize_model_text,
    parse_and_clean_json,
    reset_cloudflare_runtime_state,
)
from app.ai.generator import generate_grounded_artifact
from app.ai.provider import GeminiAIProvider, build_ai_provider, build_provider_health
from app.config import Settings
from app.main import app


@pytest.fixture(autouse=True)
def _reset_cf_state() -> None:
    reset_cloudflare_runtime_state()
    yield
    reset_cloudflare_runtime_state()


def _cf_chat_response(content: str, *, model: str = "@cf/meta/llama-3.1-8b-instruct") -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "result": {
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": content},
                    }
                ],
                "model": model,
            },
            "success": True,
            "errors": [],
            "messages": [],
        },
    )


def _valid_artifact_payload() -> dict[str, Any]:
    return {
        "title": "Intelligent Agents — Mnemonic Guide",
        "technique": "mnemonic",
        "theme": "pop_culture",
        "source_facts": [
            {
                "statement": "Intelligent agents include simple reflex, model-based, goal-based, utility-based, and learning agents.",
                "chunk_id": "chk_1",
                "quote_span": "simple reflex, model-based, goal-based, utility-based, and learning agents",
                "origin": "uploaded_source",
            }
        ],
        "creative_content": "S-M-G-U-L: Simple Spotters, Model Trackers, Goal Planners, Utility Calculators, Learning Rookies.",
        "comparison_rows": [],
        "concept_mapping": [
            {"creative_element": "Simple Spotter", "technical_term": "Simple Reflex Agent (current percept -> rule)"},
            {"creative_element": "Model Tracker", "technical_term": "Model-Based Reflex Agent (internal state)"},
        ],
        "analogy_limitations": "The heist crew metaphor ignores formal Markov observability limits.",
        "confidence_note": "Grounded in lecture notes.",
    }


class _StubRepo:
    def get_space_chunks(self, space_id: str) -> list[Any]:
        return [
            SimpleNamespace(
                chunk_id="chk_1",
                heading="Agents",
                content="Intelligent agents include simple reflex, model-based, goal-based, utility-based, and learning agents.",
                embedding_bytes=None,
            )
        ]

    def save_artifact(self, **kwargs: Any) -> dict[str, Any]:
        return {"id": "art_test_1", **kwargs}


def test_cloudflare_chat_payload_and_successful_generation() -> None:
    captured: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured.append(
            {
                "method": request.method,
                "url": str(request.url),
                "auth": request.headers.get("authorization"),
                "body": body,
            }
        )
        payload = _valid_artifact_payload()
        payload["creative_content"] = (
            "Each agent selects actions \\begin{tabular}{ll} using percepts & rules \\end{tabular} in **O(1)** lookup."
        )
        fenced = f"```json\n{json.dumps(payload)}\n```"
        return _cf_chat_response(fenced)

    provider = CloudflareAIProvider(
        account_id="test-acct-1234",
        api_token="secret-cf-token-xyz",
        chat_model="@cf/meta/llama-3.1-8b-instruct",
        max_tokens=900,
        timeout_seconds=12.0,
        transport=httpx.MockTransport(handler),
    )

    result = provider.generate_json(
        task="generate_artifact",
        prompt="Generate a mnemonic for Types of Intelligent Agents.",
        system_instruction="You are Quirko.",
        context={"concept_name": "Types of Intelligent Agents"},
        temperature=0.25,
    )

    assert len(captured) == 1
    req = captured[0]
    assert req["method"] == "POST"
    assert req["url"] == "https://api.cloudflare.com/client/v4/accounts/test-acct-1234/ai/run/@cf/meta/llama-3.1-8b-instruct"
    assert req["auth"] == "Bearer secret-cf-token-xyz"
    assert req["body"]["messages"][0]["role"] == "system"
    assert "You are Quirko." in req["body"]["messages"][0]["content"]
    assert req["body"]["messages"][1] == {
        "role": "user",
        "content": "Generate a mnemonic for Types of Intelligent Agents.",
    }
    assert req["body"]["temperature"] == 0.25
    assert req["body"]["max_tokens"] == 900
    assert req["body"]["response_format"] == {"type": "json_object"}

    assert result["title"] == "Intelligent Agents — Mnemonic Guide"
    assert "\\begin{tabular}" not in result["creative_content"]
    assert "**O(1)**" in result["creative_content"]
    assert provider.last_used_fallback is False


def test_cloudflare_retries_without_response_format_when_model_rejects_json_mode() -> None:
    calls: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        calls.append(body)
        if "response_format" in body:
            return httpx.Response(
                400,
                json={"success": False, "errors": [{"code": 400, "message": "response_format json_object unsupported"}]},
            )
        return _cf_chat_response(
            json.dumps(
                {
                    "chapters": ["Agent Foundations"],
                    "concepts": [
                        {
                            "chapter_title": "Agent Foundations",
                            "name": "Reflex Agents",
                            "summary": "Condition-action rules.",
                            "concept_type": "abstract_mechanism",
                        }
                    ],
                    "edges": [],
                }
            )
        )

    provider = CloudflareAIProvider(
        account_id="acct-1",
        api_token="tok-1",
        transport=httpx.MockTransport(handler),
    )

    out = provider.generate_json(
        task="extract_outline",
        prompt="Extract outline.",
        system_instruction="Return outline JSON.",
    )
    assert len(calls) == 2
    assert "response_format" in calls[0]
    assert "response_format" not in calls[1]
    assert out["concepts"][0]["name"] == "Reflex Agents"


def test_cloudflare_auth_failure_does_not_fallback_or_leak_credentials() -> None:
    secret_token = "cf_super_secret_token_value"
    acct_id = "acct_private_9988"

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={"success": False, "errors": [{"code": 10000, "message": f"Invalid token {secret_token} for {acct_id}"}]},
        )

    provider = CloudflareAIProvider(
        account_id=acct_id,
        api_token=secret_token,
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(CloudflareAuthError) as exc_info:
        provider.generate_json(
            task="generate_artifact",
            prompt="Teach agents",
            system_instruction="System",
        )

    assert secret_token not in str(exc_info.value)
    assert acct_id not in str(exc_info.value)
    health = build_provider_health(
        Settings(
            cloudflare_ai_enabled=True,
            cloudflare_account_id=acct_id,
            cloudflare_api_token=secret_token,
        ),
        probe=False,
    )
    assert health["cloudflare"]["status"] == "auth_error"
    assert health["local_fallback_active"] is False


def test_cloudflare_invalid_model_raises_model_error() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            404,
            json={"success": False, "errors": [{"code": 7000, "message": "No route for model"}]},
        )

    provider = CloudflareAIProvider(
        account_id="acct-1",
        api_token="tok-1",
        chat_model="@cf/nonexistent/model",
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(CloudflareModelError):
        provider.generate_json(
            task="extract_outline",
            prompt="Outline",
            system_instruction="System",
        )


def test_cloudflare_missing_credentials_reports_configuration_error() -> None:
    with pytest.raises(CloudflareConfigurationError):
        build_ai_provider(
            cloudflare_enabled=True,
            cloudflare_account_id="",
            cloudflare_api_token="",
        )

    health = build_provider_health(
        Settings(
            cloudflare_ai_enabled=True,
            cloudflare_account_id="",
            cloudflare_api_token="",
        ),
        probe=False,
    )
    assert health["backend_online"] is True
    assert health["cloudflare"]["configured"] is False
    assert health["cloudflare"]["status"] == "misconfigured"


def test_cloudflare_rate_limit_activates_fallback_and_marks_quota_exhausted() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            json={"success": False, "errors": [{"code": 3040, "message": "Daily neuron allocation exceeded"}]},
        )

    provider = CloudflareAIProvider(
        account_id="acct-1",
        api_token="tok-1",
        transport=httpx.MockTransport(handler),
    )

    out = provider.generate_json(
        task="generate_artifact",
        prompt="Create mnemonic",
        system_instruction="System",
        context={
            "concept_name": "Network Layer",
            "concept_summary": "Logical addressing and routing",
            "technique": "mnemonic",
            "theme": "pop_culture",
            "chunks": [
                {
                    "chunk_id": "chk_net",
                    "heading": "OSI Layer 3",
                    "content": "The Network Layer routes packets across networks using IP addresses.",
                }
            ],
        },
    )

    assert provider.last_used_fallback is True
    assert "Network Layer" in out["title"]
    assert "offline fallback" in out["confidence_note"].lower()

    health = build_provider_health(
        Settings(cloudflare_ai_enabled=True, cloudflare_account_id="acct-1", cloudflare_api_token="tok-1"),
        probe=False,
    )
    assert health["backend_online"] is True
    assert health["cloudflare"]["reachable"] is True
    assert health["cloudflare"]["quota_exhausted"] is True
    assert health["cloudflare"]["status"] == "quota_exhausted"
    assert health["local_fallback_active"] is True


def test_cloudflare_timeout_and_network_failure_activate_fallback_without_leaking_secrets() -> None:
    acct_id = "acct_hidden_id_777"
    token = "tok_hidden_secret_777"

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    timeout_provider = CloudflareAIProvider(
        account_id=acct_id,
        api_token=token,
        transport=httpx.MockTransport(timeout_handler),
    )
    res_timeout = timeout_provider.generate_json(
        task="generate_question",
        prompt="Ask questions",
        system_instruction="System",
        context={"concept_name": "Session Layer", "concept_summary": "Manages sessions", "question_type": "short_answer"},
    )
    assert timeout_provider.last_used_fallback is True
    assert res_timeout["prompt"]
    assert acct_id not in (timeout_provider.last_fallback_reason or "")
    assert token not in (timeout_provider.last_fallback_reason or "")

    def network_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"DNS lookup failed for {acct_id} with {token}", request=request)

    net_provider = CloudflareAIProvider(
        account_id=acct_id,
        api_token=token,
        transport=httpx.MockTransport(network_handler),
    )
    res_net = net_provider.generate_json(
        task="generate_question",
        prompt="Ask questions",
        system_instruction="System",
        context={"concept_name": "Session Layer", "concept_summary": "Manages sessions", "question_type": "short_answer"},
    )
    assert net_provider.last_used_fallback is True
    assert res_net["prompt"]
    assert acct_id not in (net_provider.last_fallback_reason or "")
    assert token not in (net_provider.last_fallback_reason or "")

    health = build_provider_health(
        Settings(cloudflare_ai_enabled=True, cloudflare_account_id=acct_id, cloudflare_api_token=token),
        probe=False,
    )
    assert health["cloudflare"]["reachable"] is False
    assert health["local_fallback_active"] is True


@pytest.mark.parametrize(
    "response_body",
    [
        httpx.Response(200, text="<html>not valid json</html>"),
        _cf_chat_response("Sorry, I cannot comply right now."),
        _cf_chat_response(json.dumps({"title": "Incomplete only"})),
        _cf_chat_response(json.dumps({**_valid_artifact_payload(), "analogy_limitations": "", "source_facts": []})),
    ],
)
def test_cloudflare_malformed_or_invalid_structured_json_activates_fallback(response_body: httpx.Response) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return response_body

    provider = CloudflareAIProvider(
        account_id="acct-1",
        api_token="tok-1",
        transport=httpx.MockTransport(handler),
    )

    out = provider.generate_json(
        task="generate_artifact",
        prompt="Generate",
        system_instruction="System",
        context={
            "concept_name": "Transport Layer",
            "concept_summary": "End-to-end delivery",
            "technique": "analogy",
            "theme": "minimalist",
            "chunks": [
                {
                    "chunk_id": "chk_tr",
                    "heading": "OSI Layer 4",
                    "content": "Transport layer handles segmentation and flow control using TCP or UDP.",
                }
            ],
        },
    )
    assert provider.last_used_fallback is True
    assert "Transport Layer" in out["title"]


def test_honest_verification_status_when_cloudflare_falls_back() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            json={"success": False, "errors": [{"code": 3040, "message": "Quota exceeded"}]},
        )

    provider = CloudflareAIProvider(
        account_id="acct-1",
        api_token="tok-1",
        transport=httpx.MockTransport(handler),
    )

    artifact, note = generate_grounded_artifact(
        repo=_StubRepo(),
        ai=provider,
        space_id="spc_1",
        concept={
            "id": "c-1",
            "name": "Intelligent Agents",
            "summary": "Agents perceive and act.",
        },
        technique="mnemonic",
        theme="pop_culture",
        complexity="standard",
    )

    assert artifact["payload"]["title"]
    assert artifact["validation_status"] == "flagged"
    assert artifact["validation_status"] != "verified"
    assert note and "fallback" in note.lower()


def test_honest_verification_status_when_critic_step_falls_back() -> None:
    call_count = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return _cf_chat_response(json.dumps(_valid_artifact_payload()))
        return httpx.Response(503, json={"success": False, "errors": [{"code": 503, "message": "Upstream busy"}]})

    provider = CloudflareAIProvider(
        account_id="acct-1",
        api_token="tok-1",
        transport=httpx.MockTransport(handler),
    )

    artifact, note = generate_grounded_artifact(
        repo=_StubRepo(),
        ai=provider,
        space_id="spc_1",
        concept={
            "id": "c-1",
            "name": "Types of Intelligent Agents",
            "summary": "Five agent types.",
        },
        technique="mnemonic",
        theme="pop_culture",
        complexity="standard",
    )

    assert call_count == 2
    assert artifact["validation_status"] == "flagged"
    assert note and ("critic" in note.lower() or "fallback" in note.lower())


def test_gemini_never_invoked_when_cloudflare_selected(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_gemini_init(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("GeminiAIProvider must NOT be initialized when CLOUDFLARE_AI_ENABLED=true")

    def fail_gemini_gen(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("GeminiAIProvider must NOT generate when CLOUDFLARE_AI_ENABLED=true")

    monkeypatch.setattr(GeminiAIProvider, "__init__", fail_gemini_init)
    monkeypatch.setattr(GeminiAIProvider, "generate_json", fail_gemini_gen)

    provider = build_ai_provider(
        api_key="AIzaFakeGeminiKeyShouldBeIgnored",
        cloudflare_enabled=True,
        cloudflare_account_id="acct-1",
        cloudflare_api_token="tok-1",
    )
    assert isinstance(provider, CloudflareAIProvider)
    embeddings = provider.embed_texts(["hello world"])
    assert len(embeddings) == 1 and len(embeddings[0]) == 64


def test_normalize_model_text_preserves_markdown_and_removes_latex_tabular() -> None:
    raw = "### Layer 3\n\\begin{tabular}{ll}\nPacket & IP\n\\end{tabular}\nSupports **IPv4** and $O(n \\log n)$."
    cleaned = normalize_model_text(raw)
    assert "### Layer 3" in cleaned
    assert "**IPv4**" in cleaned
    assert "\\begin{tabular}" not in cleaned
    assert "Packet" in cleaned

    parsed = parse_and_clean_json('Here is the result:\n```json\n{"a": 1, "b": "ok"}\n```')
    assert parsed == {"a": 1, "b": "ok"}


def test_health_endpoints_distinguish_backend_and_ai_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.main.get_settings",
        lambda: Settings(
            cloudflare_ai_enabled=True,
            cloudflare_account_id="acct-1",
            cloudflare_api_token="tok-1",
            cloudflare_text_model="@cf/meta/llama-3.1-8b-instruct",
        ),
    )

    client = TestClient(app)
    r_basic = client.get("/health")
    assert r_basic.status_code == 200
    assert r_basic.json() == {"status": "ok", "service": "quirko-api"}

    r_ai = client.get("/health/ai")
    assert r_ai.status_code == 200
    body = r_ai.json()
    assert body["backend_online"] is True
    assert body["active_provider"] == "cloudflare"
    assert body["cloudflare"]["configured"] is True
    assert body["cloudflare"]["quota_exhausted"] is False
    assert body["local_fallback_active"] is False
