"""Application configuration settings."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration loaded from environment or .env."""

    app_name: str = "Quirko API"
    app_version: str = "0.1.0"
    db_path: Path = Path("./data/quirko.db")
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    gemini_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("QUIRKO_GEMINI_API_KEY", "GEMINI_API_KEY"),
    )
    gemini_chat_model: str = Field(
        default="gemini-4-hydrogen",
        validation_alias=AliasChoices("QUIRKO_GEMINI_CHAT_MODEL", "GEMINI_CHAT_MODEL"),
    )
    gemini_embedding_model: str = Field(
        default="gemini-embedding-001",
        validation_alias=AliasChoices("QUIRKO_GEMINI_EMBEDDING_MODEL", "GEMINI_EMBEDDING_MODEL"),
    )

    cloudflare_ai_enabled: bool = Field(
        default=False,
        validation_alias=AliasChoices("QUIRKO_CLOUDFLARE_AI_ENABLED", "CLOUDFLARE_AI_ENABLED"),
    )
    cloudflare_account_id: str = Field(
        default="",
        validation_alias=AliasChoices("QUIRKO_CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_ACCOUNT_ID"),
    )
    cloudflare_api_token: str = Field(
        default="",
        validation_alias=AliasChoices("QUIRKO_CLOUDFLARE_API_TOKEN", "CLOUDFLARE_API_TOKEN"),
    )
    cloudflare_text_model: str = Field(
        default="@cf/meta/llama-3.1-8b-instruct",
        validation_alias=AliasChoices("QUIRKO_CLOUDFLARE_TEXT_MODEL", "CLOUDFLARE_TEXT_MODEL"),
    )
    cloudflare_max_tokens: int = Field(
        default=1400,
        validation_alias=AliasChoices("QUIRKO_CLOUDFLARE_MAX_TOKENS", "CLOUDFLARE_MAX_TOKENS"),
    )
    cloudflare_timeout_seconds: float = Field(
        default=30.0,
        validation_alias=AliasChoices("QUIRKO_CLOUDFLARE_TIMEOUT_SECONDS", "CLOUDFLARE_TIMEOUT_SECONDS"),
    )

    model_config = SettingsConfigDict(
        env_prefix="QUIRKO_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
