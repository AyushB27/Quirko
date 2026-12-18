"""Account creation and sign-in routes."""

import re
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException

from app.ai.provider import AIProvider
from app.api.deps import get_ai_provider, get_auth_connection, open_user_repository
from app.auth import create_session, create_user, get_user_for_token, revoke_session, verify_password
from app.schemas import AuthResponse, SignInRequest, SignUpRequest, UserOut
from app.seed.osi_demo import seed_osi_demo_space

router = APIRouter(prefix="/api/auth", tags=["accounts"])
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
DEMO_EMAIL = "demo@quirko.app"
DEMO_DISPLAY_NAME = "Demo Student"


def _with_demo_flag(user: dict) -> dict:
    return {
        "id": user["id"],
        "email": user["email"],
        "display_name": user["display_name"],
        "is_demo": user["email"].lower() == DEMO_EMAIL,
    }


def _token(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    return authorization.split(" ", maxsplit=1)[1].strip()


@router.post("/signup", response_model=AuthResponse, status_code=201)
def signup(req: SignUpRequest, conn=Depends(get_auth_connection)):
    email = req.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    try:
        user = create_user(conn, email=email, display_name=req.display_name, password=req.password)
        token, expires_at = create_session(conn, user["id"])
        conn.commit()
    except Exception as exc:
        conn.rollback()
        if "UNIQUE constraint failed: users.email" in str(exc):
            raise HTTPException(status_code=409, detail="An account with this email already exists.") from exc
        raise
    return {"token": token, "expires_at": expires_at, "user": _with_demo_flag(user)}


@router.post("/signin", response_model=AuthResponse)
def signin(req: SignInRequest, conn=Depends(get_auth_connection)):
    row = conn.execute(
        "SELECT id, email, display_name, password_hash FROM users WHERE email=? COLLATE NOCASE",
        (req.email.strip(),),
    ).fetchone()
    if not row or not verify_password(req.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    user = _with_demo_flag(
        {"id": row["id"], "email": row["email"], "display_name": row["display_name"]}
    )
    token, expires_at = create_session(conn, user["id"])
    conn.commit()
    return {"token": token, "expires_at": expires_at, "user": user}


@router.post("/demo", response_model=AuthResponse)
def demo_signin(
    conn=Depends(get_auth_connection),
    ai: AIProvider = Depends(get_ai_provider),
):
    """Sign into the pre-configured OSI Model demo student account without credentials."""
    row = conn.execute(
        "SELECT id, email, display_name FROM users WHERE email=? COLLATE NOCASE",
        (DEMO_EMAIL,),
    ).fetchone()
    if row:
        if row["display_name"] != DEMO_DISPLAY_NAME:
            conn.execute(
                "UPDATE users SET display_name = ? WHERE id = ?",
                (DEMO_DISPLAY_NAME, row["id"]),
            )
        user = {"id": row["id"], "email": row["email"], "display_name": DEMO_DISPLAY_NAME}
    else:
        user = create_user(
            conn,
            email=DEMO_EMAIL,
            display_name=DEMO_DISPLAY_NAME,
            password=secrets.token_urlsafe(32),
        )
    token, expires_at = create_session(conn, user["id"])
    conn.commit()

    with open_user_repository(user["id"]) as demo_repo:
        # Clean up any legacy pre-migration ACID space inside the isolated demo DB only
        demo_repo.conn.execute(
            "DELETE FROM learning_spaces WHERE title = ?",
            ("DBMS: Transactions & ACID",),
        )
        seed_osi_demo_space(demo_repo, ai)

    return {"token": token, "expires_at": expires_at, "user": _with_demo_flag(user)}


@router.get("/me", response_model=UserOut)
def me(authorization: str | None = Header(default=None), conn=Depends(get_auth_connection)):
    user = get_user_for_token(conn, _token(authorization))
    if not user:
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again.")
    return _with_demo_flag(user)


@router.post("/signout", status_code=204)
def signout(authorization: str | None = Header(default=None), conn=Depends(get_auth_connection)):
    revoke_session(conn, _token(authorization))
    conn.commit()
