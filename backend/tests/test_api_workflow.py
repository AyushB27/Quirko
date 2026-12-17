"""End-to-end API tests for ingestion, grounded Core-6 generation, and ACID Debugger loop."""

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app


def _make_client(tmp_path, monkeypatch) -> TestClient:
    db_file = tmp_path / "quirko_m2.db"
    monkeypatch.setenv("QUIRKO_DB_PATH", str(db_file))
    monkeypatch.setenv("QUIRKO_GEMINI_API_KEY", "")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    get_settings.cache_clear()
    app = create_app()
    client = TestClient(app)
    signup = client.post(
        "/api/auth/signup",
        json={"display_name": "Test Student", "email": "student@example.com", "password": "correct-horse-battery"},
    )
    assert signup.status_code == 201
    client.headers.update({"Authorization": f"Bearer {signup.json()['token']}"})
    return client


def test_manual_ingestion_and_outline_edit(tmp_path, monkeypatch) -> None:
    with _make_client(tmp_path, monkeypatch) as client:
        space_res = client.post(
            "/api/spaces",
            json={"title": "OS Memory", "subject": "Operating Systems"},
        )
        assert space_res.status_code == 200
        space_id = space_res.json()["id"]

        ingest_res = client.post(
            f"/api/spaces/{space_id}/materials",
            json={
                "title": "Virtual Memory Notes",
                "source_type": "manual_text",
                "text": (
                    "# Paging\nPaging divides physical memory into fixed-size frames and logical memory into pages.\n\n"
                    "# Thrashing\nThrashing happens when a process spends more time paging than executing instructions."
                ),
            },
        )
        assert ingest_res.status_code == 200
        outline = ingest_res.json()
        names = [c["name"] for c in outline["concepts"]]
        assert "Paging" in names
        assert "Thrashing" in names

        edit_res = client.put(
            f"/api/spaces/{space_id}/outline",
            json={
                "concepts": [
                    {
                        "chapter_title": "Memory Management",
                        "name": "Paging",
                        "summary": "Maps virtual pages to physical frames via a page table.",
                        "concept_type": "abstract_mechanism",
                    },
                    {
                        "chapter_title": "Memory Management",
                        "name": "Thrashing",
                        "summary": "Excessive page faults degrade CPU utilization.",
                        "concept_type": "abstract_mechanism",
                    },
                ],
                "edges": [
                    {
                        "source_name": "Paging",
                        "target_name": "Thrashing",
                        "edge_type": "prerequisite",
                        "weight": 0.9,
                    }
                ],
            },
        )
        assert edit_res.status_code == 200
        assert len(edit_res.json()["edges"]) == 1
    get_settings.cache_clear()


def test_acid_demo_end_to_end_debugger_intervention_and_resolution(tmp_path, monkeypatch) -> None:
    with _make_client(tmp_path, monkeypatch) as client:
        demo_res = client.post("/api/spaces/demo-acid")
        assert demo_res.status_code == 200
        demo = demo_res.json()
        space_id = demo["space"]["id"]
        concepts = {c["name"]: c for c in demo["outline"]["concepts"]}
        atomicity = concepts["Atomicity"]
        isolation = concepts["Isolation"]

        # 1. Recommendation & Grounded Studio Generation
        rec_res = client.get(f"/api/concepts/{atomicity['id']}/recommend")
        assert rec_res.status_code == 200
        assert rec_res.json()["recommended"] == "analogy"

        gen_res = client.post(
            f"/api/concepts/{atomicity['id']}/generate",
            json={"technique": "absurd_story", "theme": "comedy_absurd"},
        )
        assert gen_res.status_code == 200
        artifact = gen_res.json()
        assert artifact["validation_status"] == "verified"
        assert len(artifact["payload"]["source_facts"]) >= 1
        assert artifact["payload"]["analogy_limitations"]

        # 2. Generate MCQ and intentionally confuse Atomicity with Isolation twice
        q1_res = client.post(
            f"/api/concepts/{atomicity['id']}/questions",
            json={"question_type": "mcq", "is_unassisted": True},
        )
        assert q1_res.status_code == 200
        q1 = q1_res.json()
        isolation_distractor = next(opt for opt in q1["options"] if "concurrent" in opt.lower() or "2pl" in opt.lower())

        sub1 = client.post(
            f"/api/questions/{q1['id']}/submit",
            json={
                "answer_text": isolation_distractor,
                "confidence": "low",
                "technique_used_before": "absurd_story",
            },
        )
        assert sub1.status_code == 200
        assert not sub1.json()["is_correct"]
        assert sub1.json()["confused_with_concept_id"] == isolation["id"]
        assert sub1.json()["debugger_intervention"] is None

        # Second confusion via Feynman teach-back describing Isolation instead of Atomicity
        feynman_res = client.post(
            f"/api/concepts/{atomicity['id']}/feynman",
            json={
                "explanation_text": (
                    "Isolation prevents concurrent transactions from reading intermediate uncommitted "
                    "state using Two-Phase Locking or MVCC."
                ),
                "confidence": "medium",
                "technique_used_before": "absurd_story",
            },
        )
        assert feynman_res.status_code == 200
        eval2 = feynman_res.json()
        assert not eval2["is_correct"]
        assert eval2["error_category"] == "concept_confusion"
        assert eval2["updated_mastery"]["state"] == "struggling"

        intervention = eval2["debugger_intervention"]
        assert intervention is not None
        assert intervention["diagnosis_category"] == "concept_confusion"
        assert intervention["recommended_technique"] == "comparison_table"
        assert len(intervention["intervention_payload"]["comparison_rows"]) >= 1
        assert intervention["verification_question"] is not None

        # 3. Knowledge Map shows active confusion pair
        kmap = client.get(f"/api/spaces/{space_id}/knowledge-map").json()
        assert any(cp["status"] == "active" and cp["occurrence_count"] >= 2 for cp in kmap["confusion_pairs"])

        # 4. Pass the unassisted verification question to resolve the intervention
        verif_res = client.post(
            f"/api/debugger/{intervention['id']}/verify",
            json={
                "answer_text": (
                    "Atomicity enforces all-or-nothing execution for a single transaction so partial "
                    "operations commit together or roll back completely, unlike Isolation which controls concurrency."
                ),
                "confidence": "high",
            },
        )
        assert verif_res.status_code == 200
        verif = verif_res.json()
        assert verif["is_correct"]
        assert verif["updated_mastery"]["state"] != "struggling"
        assert verif["updated_mastery"]["next_review_at"] is not None

        # 5. Active interventions cleared & dashboard reports telemetry
        active_dbg = client.get(f"/api/spaces/{space_id}/debugger/active").json()
        assert active_dbg == []

        dash = client.get(f"/api/spaces/{space_id}/dashboard").json()
        assert dash["space"]["id"] == space_id
        assert len(dash["calibration_history"]) >= 3
        assert len(dash["technique_stats"]) >= 1
    get_settings.cache_clear()
