# Quirko

**Learn weird. Remember better.**

Quirko is an adaptive AI-powered learning companion built for **Ryze Hacks 2026** (AI in Education / Accessible Education). Rather than acting as a generic study chatbot or note summarizer, Quirko separates grounded content generation from deterministic learning intelligence:

New students can create a private account from the landing page. Each account has its own learning database; passwords are stored as scrypt hashes and bearer sessions expire after 30 days. No email verification or password recovery flow is configured yet.

- **Adaptive Teaching Techniques (Core 6):** Analogies, Absurd Stories, Mnemonics, Comparison Tables, Feynman Teach-Back, and Active Recall — selected dynamically from concept structure, observed recall outcomes, and student preferences.
- **Grounded Generation + Accuracy Critic:** Separates cited `source_facts` from creative framing, maps elements back to real terminology, and explicitly states where analogies break down.
- **Learning Debugger:** Distinguishes simple slips from recurring conceptual confusion or missing prerequisites, surfaces observed evidence, switches to a contrasting explanation, and verifies resolution with an unassisted transfer check.
- **Retention Intelligence & Knowledge Map:** Multi-dimensional mastery state machine (`not_explored` → `learning` → `needs_revision` / `struggling` → `retained`), FSRS spaced repetition, confidence-vs-accuracy calibration, and an interactive prerequisite DAG.

---

## Project Structure

- [docs/PRODUCT_SPEC.md](./docs/PRODUCT_SPEC.md) — Product vision, philosophy, and feature specification.
- [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) — Finalized technical architecture, resolved design decisions, SQLite schema, and API surface.
- [backend/](./backend) — FastAPI API, SQLite persistence, Google Gemini + RAG grounding pipeline, DBMS ACID demo seeder, and deterministic `app/engine/` modules.
- [frontend/](./frontend) — React + TypeScript + Vite + Tailwind CSS UI featuring Dashboard, My Learning, Learning Studio, Recall Center, and React Flow Knowledge Map.

---

## Local Setup & Running

### 1. Backend (Python 3.11+ / FastAPI)

```powershell
cd backend
pip install -e ".[dev]"
```

Optional: copy `backend/.env.example` to `backend/.env` and set `QUIRKO_GEMINI_API_KEY` (or `GEMINI_API_KEY`) to enable live Google Gemini generation and embeddings. Without an API key, Quirko uses its deterministic local fallback provider so the full workflow remains runnable offline.

Run the backend server:

```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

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

## Recommended Hackathon Demo Flow (DBMS: Transactions & ACID)

1. Open `http://localhost:5173`, create an account, and optionally choose **Seed DBMS ACID Demo** from Subjects.
2. Open **Learning Studio**, select **Atomicity**, and generate an **Absurd Story** to inspect grounded source citations and analogy limitations.
3. Intentionally confuse **Atomicity** with **Isolation** across the Quick Unassisted Check and Feynman Teach-Back.
4. Watch the **Learning Debugger** diagnose `concept_confusion`, highlight the confusion edge on the **Knowledge Map**, and switch to a **Comparison Table**.
5. Pass the Debugger's unassisted verification check to resolve the confusion pair and schedule the next FSRS review in **Recall Center**.
