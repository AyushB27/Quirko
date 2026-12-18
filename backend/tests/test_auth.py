"""Tests for account authentication, per-user isolation, and Gemini config aliases."""

from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import create_app


def test_signup_signin_signout_and_cross_user_isolation(tmp_path, monkeypatch) -> None:
    db_file = tmp_path / "quirko_auth.db"
    monkeypatch.setenv("QUIRKO_DB_PATH", str(db_file))
    get_settings.cache_clear()
    app = create_app()

    with TestClient(app) as client:
        # Unauthenticated space listing fails
        assert client.get("/api/spaces").status_code == 401

        # Sign up User A
        res_a = client.post(
            "/api/auth/signup",
            json={
                "display_name": "Alice",
                "email": "Alice@Example.com",
                "password": "super-secret-password",
            },
        )
        assert res_a.status_code == 201
        token_a = res_a.json()["token"]
        assert res_a.json()["user"]["email"] == "alice@example.com"

        # Duplicate signup (case-insensitive) returns 409
        dup = client.post(
            "/api/auth/signup",
            json={
                "display_name": "Alice Two",
                "email": "alice@example.com",
                "password": "another-password",
            },
        )
        assert dup.status_code == 409

        # Wrong password returns 401
        bad_login = client.post(
            "/api/auth/signin",
            json={"email": "alice@example.com", "password": "wrong-password"},
        )
        assert bad_login.status_code == 401

        # Valid login + /me
        login = client.post(
            "/api/auth/signin",
            json={"email": "alice@example.com", "password": "super-secret-password"},
        )
        assert login.status_code == 200
        headers_a = {"Authorization": f"Bearer {token_a}"}
        me_res = client.get("/api/auth/me", headers=headers_a)
        assert me_res.status_code == 200
        assert me_res.json()["display_name"] == "Alice"

        # User A creates a space
        created = client.post(
            "/api/spaces",
            json={"title": "Alice DBMS", "subject": "DBMS"},
            headers=headers_a,
        )
        assert created.status_code == 200

        # Sign up User B and verify User B does not see User A's spaces
        res_b = client.post(
            "/api/auth/signup",
            json={
                "display_name": "Bob",
                "email": "bob@example.com",
                "password": "bob-secret-password",
            },
        )
        assert res_b.status_code == 201
        headers_b = {"Authorization": f"Bearer {res_b.json()['token']}"}
        assert client.get("/api/spaces", headers=headers_b).json() == []
        assert len(client.get("/api/spaces", headers=headers_a).json()) == 1

        # Sign out revokes token
        out = client.post("/api/auth/signout", headers=headers_a)
        assert out.status_code == 204
        assert client.get("/api/auth/me", headers=headers_a).status_code == 401

        # Demo entry issues a valid session without registration, preloads OSI idempotently, and stays isolated
        demo_res = client.post("/api/auth/demo")
        assert demo_res.status_code == 200
        assert demo_res.json()["user"]["is_demo"] is True
        demo_token = demo_res.json()["token"]
        demo_headers = {"Authorization": f"Bearer {demo_token}"}
        demo_me = client.get("/api/auth/me", headers=demo_headers)
        assert demo_me.status_code == 200
        assert demo_me.json()["email"] == "demo@quirko.app"
        assert demo_me.json()["is_demo"] is True

        demo_spaces = client.get("/api/spaces", headers=demo_headers).json()
        assert len(demo_spaces) == 1
        assert demo_spaces[0]["title"] == "Understanding the OSI Reference Model"
        assert demo_spaces[0]["subject"] == "Computer Networks"
        assert demo_spaces[0]["concept_count"] == 7

        # Repeated demo login does not duplicate spaces or concepts
        demo_res_2 = client.post("/api/auth/demo")
        assert demo_res_2.status_code == 200
        demo_headers_2 = {"Authorization": f"Bearer {demo_res_2.json()['token']}"}
        demo_spaces_2 = client.get("/api/spaces", headers=demo_headers_2).json()
        assert len(demo_spaces_2) == 1
        assert demo_spaces_2[0]["concept_count"] == 7

        # Regular User B still sees zero spaces
        assert client.get("/api/spaces", headers=headers_b).json() == []

    get_settings.cache_clear()


def test_settings_accepts_both_gemini_key_env_names(tmp_path, monkeypatch) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("GEMINI_API_KEY=unprefixed-key\n", encoding="utf-8")
    monkeypatch.delenv("QUIRKO_GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    s1 = Settings(_env_file=env_file)
    assert s1.gemini_api_key == "unprefixed-key"

    env_file.write_text("QUIRKO_GEMINI_API_KEY=prefixed-key\n", encoding="utf-8")
    s2 = Settings(_env_file=env_file)
    assert s2.gemini_api_key == "prefixed-key"
