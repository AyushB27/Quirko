# Quirko

**Learn weird. Remember better.**

Quirko is an adaptive AI learning companion that turns dense technical material into memorable explanations, diagnoses why concepts get confused, and schedules unassisted recall for long-term retention. Rather than acting as a generic study chat or flashcard wrapper, Quirko strictly separates **grounded AI content generation** from a **deterministic Python learning engine**.

---

## Key Capabilities

- **Source-Grounded Material Ingestion:** Upload PDFs, Markdown/text files, or pasted notes (`PyMuPDF` + heading-aware chunking) and edit the extracted concept outline and prerequisite DAG before studying.
- **Adaptive Teaching Techniques (Core 6):** Dynamically ranks and renders **Analogies**, **Absurd Stories**, **Mnemonics**, **Comparison Tables**, **Feynman Teach-Back**, and **Active Recall** based on concept type, historical student outcomes, and recent recall performance.
- **Two-Stage Grounding & Honest Verification:** Every generated lesson separates cited `source_facts`, maps creative elements back to exact technical terms, and explicitly states *"Where This Analogy Stops"*. A critic verification pass checks alignment with uploaded chunks; whenever a live model falls back locally, artifacts are transparently marked `flagged` rather than `verified`.
- **Learning Debugger:** Distinguishes one-off slips from recurring confusion pairs or missing prerequisites using deterministic evidence thresholds, surfaces the responses that triggered the diagnosis, switches to a side-by-side **Comparison Table**, and confirms resolution with an unassisted reassessment check (**Verify & Untangle**).
- **Retention Intelligence & Knowledge Map:** Tracks multi-dimensional mastery (`not_explored` → `learning` → `needs_revision` / `struggling` → `retained`), FSRS spaced repetition (`stability`, `difficulty`, `retrievability`), confidence-vs-accuracy calibration, and an interactive React Flow prerequisite graph.
- **Per-User Workspaces & Isolated Demo Mode:** Salted scrypt password hashing and 30-day SHA-256 bearer sessions with an isolated SQLite database per user, plus a one-click **Explore Interactive Demo** (`POST /api/auth/demo`) preloaded with a Computer Networks OSI Reference Model study space.

---

## Architecture & Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS, Framer Motion, `@xyflow/react`, Recharts |
| **Backend** | Python 3.11+, FastAPI, Pydantic v2, `httpx`, PyMuPDF (`fitz`), NumPy |
| **Deterministic Engine** | Pure Python (`backend/app/engine/`) for FSRS, mastery state transitions, cycle-safe DAGs, debugger diagnosis rules, and adaptive technique scoring |
| **AI Providers** | Cloudflare Workers AI (`CloudflareAIProvider` via async `httpx`), Google Gemini (`GeminiAIProvider`), and offline `LocalFallbackAIProvider` |
| **Persistence & RAG** | Per-user SQLite databases + float32 chunk embeddings with cosine similarity and lexical overlap retrieval |

### Repository Layout

- [backend/](./backend) — FastAPI API (`app/api/`), authentication & per-user DB isolation (`app/auth.py`, `app/db/`), deterministic engine (`app/engine/`), AI adapters & RAG grounding (`app/ai/`), OSI demo seeder (`app/seed/osi_demo.py`), and `pytest` suite (`tests/`).
- [frontend/](./frontend) — Landing page, authentication dialog, Today dashboard, Subjects, Learning Studio, Practice (Recall Center), and Knowledge Map.
- [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) — Detailed technical architecture, SQLite schema, API contracts, and engine rules.
- [docs/PRODUCT_SPEC.md](./docs/PRODUCT_SPEC.md) — Product specification and design principles.

---

## Getting Started

### Prerequisites

- Python 3.11+ (tested on Python 3.13)
- Node.js 18+ and npm

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

Configure environment variables by copying [backend/.env.example](./backend/.env.example) to `backend/.env`:

| Variable | Default | Purpose |
|---|---|---|
| `QUIRKO_DB_PATH` | `./data/quirko.db` | Primary auth/session database path (per-user DBs are created alongside it) |
| `QUIRKO_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins |
| `CLOUDFLARE_AI_ENABLED` | `false` | When `true`, routes generation through Cloudflare Workers AI and never calls Gemini |
| `CLOUDFLARE_ACCOUNT_ID` | — | Cloudflare account ID (required when `CLOUDFLARE_AI_ENABLED=true`) |
| `CLOUDFLARE_API_TOKEN` | — | Cloudflare Workers AI API token (required when `CLOUDFLARE_AI_ENABLED=true`) |
| `CLOUDFLARE_TEXT_MODEL` | `@cf/meta/llama-3.1-8b-instruct` | Cloudflare Workers AI text generation model |
| `CLOUDFLARE_MAX_TOKENS` | `1400` | Maximum output tokens per Cloudflare generation request |
| `CLOUDFLARE_TIMEOUT_SECONDS` | `30.0` | Async `httpx` request timeout for Cloudflare API calls |
| `QUIRKO_GEMINI_API_KEY` | — | Optional Google Gemini API key (used when `CLOUDFLARE_AI_ENABLED=false`) |
| `QUIRKO_GEMINI_CHAT_MODEL` | `gemini-4-hydrogen` | Gemini model ID for generation and grading |
| `QUIRKO_GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` | Gemini embedding model ID |

> Without external AI credentials (or if Cloudflare hits rate limits/timeouts/upstream errors), Quirko uses `LocalFallbackAIProvider` so the learning engine, RAG, and UI continue operating offline while flagging fallback-generated artifacts for review.

Start the FastAPI server:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Verify Cloudflare connectivity or inspect backend health:

```powershell
# Optional: standalone Cloudflare REST connectivity test
cd backend
.\.venv\Scripts\python.exe scripts/test_cloudflare_ai.py
```

- `GET http://127.0.0.1:8000/health` — Backend liveness (`{"status": "ok", "service": "quirko-api"}`).
- `GET http://127.0.0.1:8000/health/ai` (`?probe=true` for live reachability check) — Distinguishes `backend_online`, `active_provider`, `cloudflare` status (`configured`, `reachable`, `quota_exhausted`), and `local_fallback_active`.

### 2. Frontend Setup

```powershell
cd frontend
npm install
npm run dev -- --port 5173
```

Open `http://localhost:5173`.

---

## Testing & Builds

Run the full backend test suite (uses mocked HTTP transports for Cloudflare so no external API quota is consumed):

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Build the frontend production bundle:

```powershell
cd frontend
npm run build
```

---

## Interactive Demo Walkthrough (OSI Reference Model)

Quirko includes a self-contained demo account preloaded with **Computer Networks — Understanding the OSI Reference Model**:

1. Click **Explore Interactive Demo** on the landing page to sign in via `POST /api/auth/demo` with an isolated demo database containing all seven OSI layers (`Application`, `Presentation`, `Session`, `Transport`, `Network`, `Data Link`, `Physical`).
2. On **Today**, review the **Learning Debugger Insight** surfacing a seeded confusion between **Network Layer** (IP addressing & routers) and **Transport Layer** (TCP/UDP ports & segmentation).
3. Open **Learn** on **Application Layer** to inspect the grounded *"All People Seem To Need Data Processing"* mnemonic (`Source Facts` and *"Where This Analogy Stops"*), or **Transport Layer** for an **Absurd Story**.
4. Open **Network Layer** (or click **Open Comparison Table**), review the side-by-side comparison table, enter an unassisted explanation, select a confidence rating, and click **Verify & Untangle** to resolve the intervention.
5. Inspect the updated prerequisite and confusion graph in **Knowledge Map**, practice due concepts with FSRS scheduling in **Practice**, or click **Restore Initial Demo** (`POST /api/spaces/demo-osi?reset=true`) to reset the workspace.
