# Quirko

**Learn weird. Remember better.**

Quirko is an adaptive AI-powered learning companion built for **Ryze Hacks 2026** (AI in Education / Accessible Education). Rather than acting as a generic study chatbot or note summarizer, Quirko separates grounded content generation from deterministic learning intelligence:

New students can create a private account from the landing page or enter directly via the **Explore Interactive Demo** account (`POST /api/auth/demo`). Each account has its own isolated SQLite learning database; passwords are stored as salted scrypt hashes and bearer sessions expire after 30 days. No email verification or password recovery flow is configured yet.

- **Adaptive Teaching Techniques (Core 6):** Analogies, Absurd Stories, Mnemonics, Comparison Tables, Feynman Teach-Back, and Active Recall — selected dynamically from concept structure, observed recall outcomes, and student preferences.
- **Grounded Generation + Honest Verification:** Separates cited `source_facts` from creative framing, maps elements back to real terminology, explicitly states where analogies break down, and uses a critic verification gate. Whenever a live AI call falls back locally, generated artifacts are honestly marked `flagged` rather than `verified`.
- **Learning Debugger:** Distinguishes simple slips from recurring conceptual confusion or missing prerequisites, surfaces observed evidence, switches to a contrasting explanation (e.g., side-by-side **Comparison Table**), and verifies resolution with an unassisted check.
- **Retention Intelligence & Knowledge Map:** Multi-dimensional mastery state machine (`not_explored` → `learning` → `needs_revision` / `struggling` → `retained`), FSRS spaced repetition, confidence-vs-accuracy calibration, and an interactive prerequisite DAG.

---

## Project Structure

- [docs/PRODUCT_SPEC.md](./docs/PRODUCT_SPEC.md) — Product vision, philosophy, and feature specification.
- [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) — Finalized technical architecture, resolved design decisions, SQLite schema, and API surface.
- [backend/](./backend) — FastAPI API, per-user SQLite persistence, Cloudflare Workers AI / Google Gemini / local fallback `AIProvider` layer, RAG grounding pipeline, OSI Reference Model demo seeder, and deterministic `app/engine/` modules.
- [frontend/](./frontend) — React + TypeScript + Vite + Tailwind CSS UI featuring the redesigned Landing Page & Auth flow, Today Dashboard, Subjects, Learning Studio, Practice (Recall Center), and React Flow Knowledge Map.

---

## Local Setup & Running

### 1. Backend (Python 3.11+ / FastAPI)

```powershell
cd backend
pip install -e ".[dev]"
```

Optional AI configuration (`backend/.env` copied from `backend/.env.example`):
- **Cloudflare Workers AI (primary when enabled):** Set `CLOUDFLARE_AI_ENABLED=true`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, and optionally `CLOUDFLARE_TEXT_MODEL` (defaults to `@cf/meta/llama-3.1-8b-instruct`), `CLOUDFLARE_MAX_TOKENS` (`1400`), and `CLOUDFLARE_TIMEOUT_SECONDS` (`30.0`). When Cloudflare is enabled, Gemini is never invoked. You can test raw connectivity with `cd backend; python scripts/test_cloudflare_ai.py`.
- **Google Gemini (used when `CLOUDFLARE_AI_ENABLED=false`):** Set `QUIRKO_GEMINI_API_KEY` (or `GEMINI_API_KEY`).
- **Offline Deterministic Fallback:** Without external AI credentials (or on eligible Cloudflare runtime failures such as `429` rate limits, `5xx` errors, timeouts, or malformed output), Quirko uses `LocalFallbackAIProvider` so the full workflow stays runnable while clearly flagging fallback outputs.

Run the backend server:

```powershell
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Check backend and AI provider health separately:
- `GET /health` — Backend liveness (`{"status": "ok", "service": "quirko-api"}`).
- `GET /health/ai` (`?probe=true` to actively probe Cloudflare) — Reports `backend_online`, `active_provider`, `cloudflare` status (`configured`, `reachable`, `quota_exhausted`), and `local_fallback_active`.

Run backend unit & end-to-end API tests:

```powershell
cd backend
python -m pytest -v
```

### 2. Frontend (React + TypeScript + Vite)

```powershell
cd frontend
npm install
npm run dev -- --port 5173
```

Build production bundle:

```powershell
cd frontend
npm run build
```

---

## Recommended Hackathon Demo Flow (Computer Networks: OSI Reference Model)

1. Open `http://localhost:5173` and click **Explore Interactive Demo** on the landing page (authenticates the isolated demo account via `POST /api/auth/demo` and loads **Understanding the OSI Reference Model** with all 7 layers: Application, Presentation, Session, Transport, Network, Data Link, and Physical).
2. On **Today**, inspect current mastery metrics and the **Learning Debugger Insight** banner highlighting the seeded misconception between **Network Layer** and **Transport Layer** alongside a side-by-side comparison preview.
3. Open **Learn** (Learning Studio) and select **Application Layer** to view the grounded *"All People Seem To Need Data Processing"* mnemonic (`Source Facts` and `Where This Analogy Stops`), or **Transport Layer** for an **Absurd Story** with concept mappings.
4. Open **Network Layer** (or click **Open Comparison Table** from Today) to review the **Network Layer vs. Transport Layer** comparison table, enter an unassisted explanation, select a confidence rating, and click **Verify & Untangle**.
5. Open **Knowledge Map** to inspect the 7-layer dependency and confusion graph, review **Practice** for FSRS spaced-recall scheduling, or click **Restore Initial Demo** (`POST /api/spaces/demo-osi?reset=true`) at any time to reset the demo workspace.
