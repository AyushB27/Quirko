"""Tests for SQLite schema initialization and FastAPI health endpoint."""

from fastapi.testclient import TestClient

from app.db import create_connection, init_db
from app.main import create_app


def test_schema_initializes_all_tables() -> None:
    conn = create_connection(":memory:")
    try:
        init_db(conn)
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        table_names = {row["name"] for row in rows}
        expected = {
            "learning_spaces",
            "materials",
            "material_chunks",
            "chapters",
            "concepts",
            "concept_edges",
            "generated_artifacts",
            "concept_mastery",
            "confusion_pairs",
            "questions",
            "student_responses",
            "technique_stats",
            "debugger_interventions",
        }
        assert expected.issubset(table_names)
        fk_enabled = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        assert fk_enabled == 1
    finally:
        conn.close()


def test_health_endpoint(tmp_path, monkeypatch) -> None:
    db_file = tmp_path / "test_quirko.db"
    monkeypatch.setenv("QUIRKO_DB_PATH", str(db_file))
    from app.config import get_settings

    get_settings.cache_clear()
    app = create_app()
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "service": "quirko-api"}
    get_settings.cache_clear()
