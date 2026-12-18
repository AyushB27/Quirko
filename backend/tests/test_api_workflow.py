"""End-to-end API tests for ingestion, grounded Core-6 generation, and OSI Debugger loop."""

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app


def _make_client(tmp_path, monkeypatch) -> TestClient:
    db_file = tmp_path / "quirko_m2.db"
    monkeypatch.setenv("QUIRKO_DB_PATH", str(db_file))
    monkeypatch.setenv("QUIRKO_GEMINI_API_KEY", "")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("QUIRKO_CLOUDFLARE_AI_ENABLED", "false")
    monkeypatch.setenv("CLOUDFLARE_AI_ENABLED", "false")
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


def test_osi_demo_end_to_end_debugger_intervention_and_resolution(tmp_path, monkeypatch) -> None:
    with _make_client(tmp_path, monkeypatch) as client:
        demo_res = client.post("/api/spaces/demo-osi")
        assert demo_res.status_code == 200
        demo = demo_res.json()
        space_id = demo["space"]["id"]
        assert demo["space"]["subject"] == "Computer Networks"
        assert demo["space"]["title"] == "Understanding the OSI Reference Model"

        concepts = {c["name"]: c for c in demo["outline"]["concepts"]}
        expected_layers = {
            "Application Layer",
            "Presentation Layer",
            "Session Layer",
            "Transport Layer",
            "Network Layer",
            "Data Link Layer",
            "Physical Layer",
        }
        assert set(concepts.keys()) == expected_layers
        assert len(demo["outline"]["edges"]) >= 8

        # Idempotent re-seed does not duplicate spaces or concepts
        demo_res_again = client.post("/api/spaces/demo-osi")
        assert demo_res_again.status_code == 200
        assert len(client.get("/api/spaces").json()) == 1
        assert len(demo_res_again.json()["outline"]["concepts"]) == 7

        network = concepts["Network Layer"]
        transport = concepts["Transport Layer"]
        application = concepts["Application Layer"]
        assert network["state"] == "struggling"

        # 1. Recommendation & Pre-seeded Mnemonic + Grounded Studio Generation
        rec_app = client.get(f"/api/concepts/{application['id']}/recommend")
        assert rec_app.status_code == 200
        assert rec_app.json()["latest_artifact"] is not None
        assert "All People Seem To Need Data Processing" in rec_app.json()["latest_artifact"]["payload"]["title"]

        rec_net = client.get(f"/api/concepts/{network['id']}/recommend")
        assert rec_net.status_code == 200
        assert rec_net.json()["recommended"] == "comparison_table"
        assert rec_net.json()["active_diagnosis"] is not None

        gen_res = client.post(
            f"/api/concepts/{transport['id']}/generate",
            json={"technique": "absurd_story", "theme": "comedy_absurd"},
        )
        assert gen_res.status_code == 200
        artifact = gen_res.json()
        assert artifact["validation_status"] == "verified"
        assert len(artifact["payload"]["source_facts"]) >= 1
        assert artifact["payload"]["analogy_limitations"]

        # 2. Seeded Dashboard & Knowledge Map show active Network <-> Transport confusion
        dash_before = client.get(f"/api/spaces/{space_id}/dashboard").json()
        assert len(dash_before["active_interventions"]) == 1
        assert len(dash_before["due_concepts"]) >= 1
        intervention = dash_before["active_interventions"][0]
        assert intervention["diagnosis_category"] == "concept_confusion"
        assert intervention["recommended_technique"] == "comparison_table"
        assert intervention["confused_with_concept_id"] == transport["id"]
        assert len(intervention["intervention_payload"]["comparison_rows"]) >= 1
        assert intervention["verification_question"] is not None

        kmap = client.get(f"/api/spaces/{space_id}/knowledge-map").json()
        assert any(cp["status"] == "active" and cp["occurrence_count"] >= 2 for cp in kmap["confusion_pairs"])

        # 3. Pass the unassisted verification question to resolve the intervention
        verif_res = client.post(
            f"/api/debugger/{intervention['id']}/verify",
            json={
                "answer_text": (
                    "The Network Layer handles logical IP addressing, packet forwarding, and routing "
                    "across networks via routers, whereas the Transport Layer handles port numbers and "
                    "end-to-end delivery via TCP and UDP."
                ),
                "confidence": "high",
            },
        )
        assert verif_res.status_code == 200
        verif = verif_res.json()
        assert verif["is_correct"]
        assert verif["updated_mastery"]["state"] != "struggling"
        assert verif["updated_mastery"]["next_review_at"] is not None

        # 4. Active interventions cleared & dashboard telemetry preserved
        active_dbg = client.get(f"/api/spaces/{space_id}/debugger/active").json()
        assert active_dbg == []

        dash = client.get(f"/api/spaces/{space_id}/dashboard").json()
        assert dash["space"]["id"] == space_id
        assert len(dash["calibration_history"]) >= 6
        assert len(dash["technique_stats"]) >= 3

        # 5. Reset restores the initial active debugger intervention cleanly
        reset_res = client.post("/api/spaces/demo-osi?reset=true")
        assert reset_res.status_code == 200
        active_after_reset = client.get(f"/api/spaces/{space_id}/debugger/active").json()
        assert len(active_after_reset) == 1
    get_settings.cache_clear()
