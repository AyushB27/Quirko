"""FastAPI dependency providers."""

from collections.abc import Iterator
from contextlib import contextmanager
from fastapi import Depends, Header, HTTPException
import hashlib

from app.ai.cloudflare import CloudflareConfigurationError
from app.ai.provider import AIProvider, build_ai_provider
from app.config import get_settings
from app.db.database import create_connection, init_db
from app.db.repository import QuirkoRepository


def get_auth_connection() -> Iterator:
    settings = get_settings()
    conn = create_connection(settings.db_path)
    try:
        init_db(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    from app.auth import get_user_for_token

    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    token = authorization.split(" ", maxsplit=1)[1].strip()
    conn = create_connection(get_settings().db_path)
    try:
        init_db(conn)
        user = get_user_for_token(conn, token)
    finally:
        conn.close()
    if not user:
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again.")
    return user


@contextmanager
def open_user_repository(user_id: str) -> Iterator[QuirkoRepository]:
    settings = get_settings()
    account_db = settings.db_path.with_name(
        f"{settings.db_path.stem}-{hashlib.sha256(user_id.encode()).hexdigest()[:24]}{settings.db_path.suffix}"
    )
    conn = create_connection(account_db)
    try:
        init_db(conn)
        yield QuirkoRepository(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_repository(user: dict = Depends(get_current_user)) -> Iterator[QuirkoRepository]:
    with open_user_repository(user["id"]) as repo:
        yield repo


def get_ai_provider() -> AIProvider:
    settings = get_settings()
    try:
        return build_ai_provider(
            api_key=settings.gemini_api_key,
            chat_model=settings.gemini_chat_model,
            embedding_model=settings.gemini_embedding_model,
            cloudflare_enabled=settings.cloudflare_ai_enabled,
            cloudflare_account_id=settings.cloudflare_account_id,
            cloudflare_api_token=settings.cloudflare_api_token,
            cloudflare_text_model=settings.cloudflare_text_model,
            cloudflare_max_tokens=settings.cloudflare_max_tokens,
            cloudflare_timeout_seconds=settings.cloudflare_timeout_seconds,
        )
    except CloudflareConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
