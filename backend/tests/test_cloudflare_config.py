"""Unit tests for Cloudflare Workers AI configuration loading (without live network calls)."""

from app.config import Settings


def test_settings_loads_cloudflare_env_vars_and_defaults(tmp_path, monkeypatch) -> None:
    for var in (
        "QUIRKO_CLOUDFLARE_AI_ENABLED",
        "CLOUDFLARE_AI_ENABLED",
        "QUIRKO_CLOUDFLARE_ACCOUNT_ID",
        "CLOUDFLARE_ACCOUNT_ID",
        "QUIRKO_CLOUDFLARE_API_TOKEN",
        "CLOUDFLARE_API_TOKEN",
        "QUIRKO_CLOUDFLARE_TEXT_MODEL",
        "CLOUDFLARE_TEXT_MODEL",
    ):
        monkeypatch.delenv(var, raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "CLOUDFLARE_ACCOUNT_ID=acct-example\n"
        "CLOUDFLARE_API_TOKEN=token-example\n"
        "CLOUDFLARE_AI_ENABLED=true\n",
        encoding="utf-8",
    )

    s = Settings(_env_file=env_file)
    assert s.cloudflare_account_id == "acct-example"
    assert s.cloudflare_api_token == "token-example"
    assert s.cloudflare_ai_enabled is True
    assert s.cloudflare_text_model == "@cf/meta/llama-3.1-8b-instruct"


def test_settings_allows_custom_cloudflare_text_model(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("QUIRKO_CLOUDFLARE_TEXT_MODEL", raising=False)
    monkeypatch.delenv("CLOUDFLARE_TEXT_MODEL", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "CLOUDFLARE_TEXT_MODEL=@cf/meta/llama-3.3-70b-instruct-fp8-fast\n",
        encoding="utf-8",
    )
    s = Settings(_env_file=env_file)
    assert s.cloudflare_text_model == "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
