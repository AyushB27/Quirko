# Quirko — Technical Architecture & Resolved Design Decisions

This document captures Quirko's finalized technical architecture, resolves the design questions from Section 15 of the [Product Specification](./PRODUCT_SPEC.md), and defines the contracts between the React frontend, FastAPI orchestration backend, deterministic Python Learning Engine (`backend/app/engine/`), per-user SQLite databases, and swappable AI layer (`CloudflareAIProvider`, `GeminiAIProvider`, and `LocalFallbackAIProvider`).

---

## 1. Finalized Stack & Architectural Decisions

### Account Boundary & Demo Isolation
The API exposes `/api/auth/signup`, `/api/auth/signin`, `/api/auth/demo`, `/api/auth/me`, and `/api/auth/signout`. Account passwords are stored using salted scrypt hashes; opaque bearer tokens are stored as SHA-256 hashes with a 30-day expiry. Learning APIs require a valid bearer session. Each authenticated account—including the dedicated Demo Student account (`POST /api/auth/demo`)—gets its own isolated SQLite learning database (`backend/data/quirko-<user_id>.db`), while account/session records live in the configured primary database. The frontend persists the bearer token in browser local storage. Email verification, password recovery, and administrative account deletion are not configured in this local-first version.

| Layer | Finalized Choice | Rationale |
|---|---|---|
| **Frontend** | React 19 + TypeScript + Vite + Tailwind CSS + Framer Motion + React Flow + Recharts | Interactive Landing Page & AuthDialog, Quirk mascot expressions, interactive Knowledge Map (`@xyflow/react`), and observable telemetry/calibration charts (`recharts`). |
| **Backend & API** | Python 3.13 + FastAPI + Pydantic v2 + `httpx` | Clean async HTTP provider integration, strict typed JSON contracts, and explicit provider health checks (`/health` and `/health/ai`). |
| **Deterministic Learning Engine** | Pure Python modules (`backend/app/engine/`) behind typed protocols | Strict separation from LLM calls: mastery states, FSRS intervals, cycle-safe DAGs, confusion counters, and technique ranking are 100% deterministic. |
| **AI & Embeddings** | `AIProvider` protocol with **Cloudflare Workers AI** (`CloudflareAIProvider` via async `httpx`, default `@cf/meta/llama-3.1-8b-instruct`), **Google Gemini** (`GeminiAIProvider` when Cloudflare is disabled), and `LocalFallbackAIProvider` | `CLOUDFLARE_AI_ENABLED=true` routes chat/JSON generation through Cloudflare without invoking Gemini. RAG embeddings currently preserve 64-dim fallback vectors when Cloudflare is active so existing chunk stores remain compatible (see Q4/Embeddings note on `@cf/baai/bge-base-en-v1.5`). |
| **Material Processing** | PyMuPDF (`fitz`) + heading-aware chunking | Extracts structured chunks from uploaded PDFs and pasted syllabi/notes. |
| **Database & Vectors** | Per-user SQLite (`sqlite3`) + NumPy cosine similarity over float32 chunk embeddings | Zero external DB dependencies, complete cross-user isolation, and fast local RAG with lexical overlap fallback. |
| **MVP Techniques (Core 6)** | Analogies, Absurd Stories, Mnemonics, Comparison Tables, Feynman Teach-Back, Active Recall | Full end-to-end grounded learning loop; Pre-chapter Guessing, Visualizations, and Music & Rhythm remain scoped as post-MVP extensions. |
| **Debugger & Mastery Split** | Deterministic FSRS + confusion-pair graph + state machine, paired with LLM semantic grader & explainer | Separates reproducible measurement and scheduling from language understanding and creative synthesis. |

---

## 2. System Architecture Overview

```
┌───────────────────────────────────────────────────────────────────────────┐
│                         React + TypeScript Frontend                       │
│  Landing & Auth │ Today │ Subjects │ Learn (Studio) │ Practice │ K-Map    │
└───────────────────────────────┬───────────────────────────────────────────┘
                                │ REST / JSON (FastAPI)
┌───────────────────────────────▼───────────────────────────────────────────┐
│                      FastAPI Orchestration Layer                          │
│  /api/auth/*  /api/spaces/*  /api/concepts/*  /api/questions/*  /health*  │
├─────────────────────────────────┬─────────────────────────────────────────┤
│   Deterministic Learning Engine │           Grounded AI Layer             │
│   (`backend/app/engine/`)       │   (`backend/app/ai/`: Cloudflare /      │
│                                 │    Gemini / LocalFallback)              │
│ • Knowledge Graph (DAG + cycle) │ • Concept & Hierarchy Extractor         │
│ • FSRS Spaced Repetition        │ • Grounded Technique Generator          │
│ • Multi-factor Mastery Model    │ • Two-Stage Critic Verification Gate    │
│ • Confusion-Pair Tracker        │ • Semantic Answer & Feynman Grader      │
│ • Adaptive Technique Selector   │ • Targeted Misconception Intervention   │
├─────────────────────────────────┴─────────────────────────────────────────┤
│               Per-User SQLite + Chunk Embedding Store                     │
└───────────────────────────────────────────────────────────────────────────┘
```

### Core Architectural Principle: Separate Generation from Intelligence
The LLM **never** directly sets mastery scores, decides spaced-repetition intervals, or mutates knowledge-graph state. Every state change flows through deterministic functions in `backend/engine/` using structured evidence produced by student responses and validated LLM grading outputs.

---

## 3. Resolution of Open Product & Design Questions (Section 15)

### Q1. Exact Signals Used by the Adaptive Learning Engine
The `AdaptiveTechniqueSelector` in `backend/engine/adaptive.py` scores each candidate technique $t \in \{\text{analogy}, \text{absurd\_story}, \text{mnemonic}, \text{comparison\_table}, \text{feynman\_teach\_back}, \text{active\_recall}\}$ using five explicit, inspectable signals:

1. **Concept Classification (`concept_type`):**
   - `abstract_mechanism` (e.g., Atomicity, Virtual Memory) → boosts `analogy`, `feynman_teach_back`.
   - `ordered_list_or_taxonomy` (e.g., OSI Layers, ACID acronym) → boosts `mnemonic`, `absurd_story`.
   - `frequently_confused_pair` (e.g., Atomicity vs. Isolation) → strongly boosts `comparison_table`, `analogy` (contrasting).
   - `applied_procedure` (e.g., Normalization, Deadlock detection) → boosts `active_recall`, `feynman_teach_back`.
2. **Active Debugger Diagnosis:**
   - `concept_confusion` → prioritizes `comparison_table` + contrasting `analogy`.
   - `conceptual_misunderstanding` → prioritizes `feynman_teach_back` or `analogy` (different domain).
   - `recall_failure` → prioritizes `mnemonic` followed by `active_recall`.
   - `missing_prerequisite` → recommends stepping back to the weak prerequisite concept first.
3. **Observed Student Technique Effectiveness:**
   - Tracked per `(user_id, technique)` and smoothed with a Bayesian prior ($\alpha = 2, \beta = 2$): ratio of *subsequent unassisted recall passes* after studying with technique $t$.
4. **Recent Failure / Repetition Penalty:**
   - If technique $t$ was used on this concept immediately before a failed recall attempt, apply a strong cooldown penalty so Quirko changes *how* it teaches rather than repeating the same approach.
5. **Student Autonomy Override (Section 6.5):**
   - Students can pin, switch, or reject any technique in Learning Studio. Rejections record a soft negative preference signal while showing why the AI suggested a particular method ("Recommended because you missed two distinction questions between Atomicity and Isolation").

---

### Q2. Distinguishing a Genuine Misunderstanding from a Simple Mistake
Quirko combines deterministic evidence thresholds with LLM semantic analysis:

- **Simple Slip / Minor Recall Lapse (`slip` / `recall_failure`):**
  - First-time miss on a concept with prior successful passes, OR
  - Low self-reported confidence paired with a partially accurate answer, OR
  - Simple factual omission without contradicting another concept.
  - *Action:* Gentle corrective feedback + schedule sooner FSRS review; do **not** trigger a full misconception intervention.

- **Genuine Conceptual Misunderstanding / Confusion (`conceptual_misunderstanding` / `concept_confusion`):**
  Triggered deterministically when **any** of the following conditions hold:
  1. **Recurring Error Threshold:** $\ge 2$ misses on the same concept within the last 5 attempts.
  2. **Illusion of Competence:** Student reports `high` confidence on an answer graded `incorrect`.
  3. **Targeted Confusion Edge:** Student selects a distractor mapped to another concept `C_other`, OR the LLM semantic grader identifies `confused_with_concept_id = C_other` in a short-answer or Feynman teach-back, and `confusion_pairs(C, C_other).count >= 2` (or `>= 1` if high confidence + explicit wrong mechanism).
  4. **Prerequisite Gap:** Student fails an application question while a direct prerequisite node has `state in {"not_explored", "struggling"}`.

---

### Q3. Mastery-Scoring Model & Learning State Machine
Mastery is multi-dimensional rather than a single quiz percentage, enforcing **Section 6.4 (Retention Over Content Consumption)** and **Section 7.7 (Independent Recall)**:

Each `(user_id, concept_id)` tracks:
- **`understanding_score` ($0.0 \to 1.0$):** Exponentially weighted average of performance on *application*, *comparison*, and *Feynman teach-back* evaluations (unassisted). Viewing an explanation or recognizing a mnemonic contributes `0.0` to `understanding_score`.
- **`stability` ($S$, in days) & `difficulty` ($D \in [1, 10]$):** Maintained by **FSRS** (`fsrs.py`), yielding current **`retrievability`** $R(t) = (1 + \frac{t}{9S})^{-1}$.
- **`calibration_score` ($-1.0 \to +1.0$):** Alignment between confidence (`low=0.25, medium=0.6, high=0.95`) and correctness (`0` or `1`). Highlights overconfidence ("illusion of competence") vs. underconfidence.
- **`independent_pass_count`:** Count of passed unassisted recall/transfer checks (with hints disabled).

#### Deterministic State Transitions (Section 7.8)
| State | Deterministic Rule |
|---|---|
| `not_explored` | No studio session and 0 attempts recorded. |
| `learning` | At least 1 studio interaction or attempt, does not meet `struggling`, `needs_revision`, or `retained`. |
| `struggling` | Active unresolved debugger diagnosis, OR $\ge 2$ errors in last 3 attempts, OR `understanding_score < 0.45` after $\ge 2$ attempts. |
| `needs_revision` | `understanding_score >= 0.65` AND `independent_pass_count >= 1`, AND (`retrievability < 0.85` OR due date passed OR `last_attempt_was_assisted`). |
| `retained` | `understanding_score >= 0.80`, `independent_pass_count >= 2` (across $\ge 2$ separate sessions/intervals), `retrievability >= 0.85`, and `0` unresolved confusion edges. |

---

### Q4. Grounding & Validation of AI-Generated Content (Accuracy Before Creativity)
Every explanation, analogy, story, or mnemonic goes through a **two-stage grounded pipeline**:

1. **Stage 1 — RAG-Grounded Structured Generation:**
   - Retrieve top-$k$ (`k=5`) source chunks for the concept from SQLite embeddings (matching shapes via NumPy cosine similarity, with automatic lexical overlap scoring if chunk dimensions differ).
   - Prompt the active `AIProvider` (`CloudflareAIProvider`, `GeminiAIProvider`, or `LocalFallbackAIProvider`) to emit strict JSON matching `GeneratedPayload`:
     - `source_facts`: array of `{ statement, chunk_id, quote_span, origin }`
     - `creative_content`: the analogy / story / mnemonic / comparison table
     - `comparison_rows`: structured side-by-side matrix rows for `comparison_table`
     - `concept_mapping`: explicit pairs `{ creative_element, technical_term }`
     - `analogy_limitations`: explicit statement of where the creative framing stops matching reality
     - `confidence_note`: supplemental note when uploaded chunks were sparse or local fallback ran
   - In `CloudflareAIProvider` (`backend/app/ai/cloudflare.py`), responses strip accidental Markdown code fences and stray wrappers (e.g. `\begin{tabular}...\end{tabular}`) while preserving Markdown and technical notation, and strictly reject malformed or schema-invalid payloads rather than fabricating missing fields.
2. **Stage 2 — Deterministic + Critic Verification Gate & Honest Status:**
   - **Deterministic check:** Verify every cited `chunk_id` with `origin="uploaded_source"` belongs to the retrieved workspace chunks and `source_facts` / `analogy_limitations` are non-empty.
   - **Critic check (`critic_verify`):** Verify `creative_content` and `concept_mapping` do not contradict `source_facts`. If rejected by a live critic, regenerate once with the critic's note.
   - **Honest fallback flagging:** If either generation or critic verification activates `LocalFallbackAIProvider` (e.g., on Cloudflare `429` quota exhaustion, `5xx`, timeout, network error, or invalid JSON), the artifact is strictly persisted as `validation_status = "flagged"`—never `"verified"`.
   - **Embedding Migration Note (`@cf/baai/bge-base-en-v1.5`):** Cloudflare's `@cf/baai/bge-base-en-v1.5` outputs 768-dim embeddings, whereas existing workspace DBs contain legacy 3072-dim (`gemini-embedding-001`) and 64-dim (`LocalFallbackAIProvider`) vectors. To preserve existing RAG retrieval without invalidating stored chunks, `CloudflareAIProvider.embed_texts` delegates to the 64-dim embedder; switching to 768-dim embeddings requires tracking embedding dimensions/models and re-indexing existing chunks per space.

---

### Q5. Knowledge Graph & Prerequisite Representation
- Stored as a **Directed Acyclic Graph (DAG)** in `concept_edges`:
  - `edge_type = "prerequisite"`: `source_concept_id -> target_concept_id` (e.g., `Database Transaction -> Atomicity`, `Concurrency Control -> Isolation`).
  - `edge_type = "often_confused_with"`: undirected/symmetric link seeded during extraction or dynamically created/strengthened by the Learning Debugger (e.g., `Atomicity <-> Isolation`).
  - `edge_type = "related"`: topical association within a chapter.
- **Cycle Prevention:** Before saving extracted prerequisites, `knowledge_graph.py` runs DFS cycle detection and topological sorting, dropping the lowest-confidence edge if a cycle occurs.
- **Human-in-the-Loop Approval:** During ingestion, students inspect and can reorder, merge, delete, or edit prerequisites in the proposed outline before finalizing the Learning Space.

---

### Q6. Initial Supported Learning Techniques (MVP)
The MVP supports the **Core 6** techniques end-to-end:
1. **Analogies** — Familiar real-world mappings + explicit `Where this analogy breaks down`.
2. **Absurd Stories** — Weird, high-imagery narrative vignettes (aligned with Quirko's *Learn weird. Remember better.* identity) + explicit concept-mapping key.
3. **Mnemonics** — Acronyms, acrostics, or keyword hooks *paired* with an understanding check so recognition isn't mistaken for mastery.
4. **Comparison Tables** — Structured side-by-side matrices (`Dimension | Concept A | Concept B | Common Trap`), first-class tool for resolving confusion pairs.
5. **Feynman Teach-Back** — Student explains the concept in plain language; the active `AIProvider` evaluates semantic completeness, missing causal steps, and accidental concept mix-ups against `source_facts`.
6. **Active Recall** — Unassisted MCQs (with targeted confusion distractors), short-answer, and transfer questions with confidence self-rating (`Low / Medium / High`).

*Customization layer:* Students can pick presentation themes (`Comedy & Absurd`, `Mystery & Detective`, `Fantasy & Adventure`, `Sports`, `Minimalist`) and complexity/length without altering factual meaning.

---

### Q7. Deterministic vs. AI Split in the Learning Debugger
| Responsibility | Owner | Details |
|---|---|---|
| Track attempt history, streaks, confidence vs. correctness | **Deterministic Python** | Exact arithmetic & rolling windows |
| Accumulate `confusion_pairs` edges & detect repeated mix-ups | **Deterministic Python** | Threshold rules ($\ge 2$ hits or high-confidence mismatch) |
| Check prerequisite node states for `missing_prerequisite` | **Deterministic Python** | Graph traversal on `concept_edges` |
| Classify error category when rules trigger | **Hybrid** | Deterministic rules catch recall/slip/prereq; LLM semantic grader extracts conceptual flaws & confused concepts from free text |
| Select next remedial teaching technique | **Deterministic Python** | `AdaptiveTechniqueSelector` scores techniques from diagnosis + history |
| Generate contrasting explanation & unassisted transfer question | **Active AI Provider** | Grounded in `source_facts` of both confused concepts (falls back cleanly to `LocalFallbackAIProvider` if unavailable) |
| Re-evaluate mastery, update Knowledge Map, schedule FSRS review | **Deterministic Python** | Runs after student completes the unassisted post-intervention check |

---

### Q8. First-Time Onboarding Experience
Designed for zero-friction adoption and immediate live evaluation:
1. **Product Landing Page & Authentication (`LandingPage.tsx`, `AuthDialog.tsx`):** Introduces Quirko's promise (*"Learn weird. Remember better."*), the interactive Learning Studio preview, the four-stage learning loop, the Learning Debugger preview, and Quirk mascot expressions (`curious`, `thinking`, `excited`, `encouraging`, `celebrating`) with two clear paths:
   - **Explore Interactive Demo (`POST /api/auth/demo`):** One-click entry into an isolated demo account preloaded with **Computer Networks — Understanding the OSI Reference Model** (`backend/app/seed/osi_demo.py`), complete with **Restore Initial Demo** (`POST /api/spaces/demo-osi?reset=true`).
   - **Sign up / Log in (`POST /api/auth/signup`, `/api/auth/signin`):** Create an isolated personal workspace and ingest custom PDFs or notes.
2. **Optional Lightweight Personalization:** Theme & complexity selectors live inside Learning Studio rather than blocking entry behind a multi-page questionnaire.

---

### Q9. End-to-End Hackathon Demo (OSI Reference Model Scenario)
Using the **Computer Networks — Understanding the OSI Reference Model** demo workspace:
1. **Preloaded Material & Knowledge Graph:** Structured chapter covering all 7 OSI layers (`Application`, `Presentation`, `Session`, `Transport`, `Network`, `Data Link`, `Physical`) connected by prerequisite, related, and `often_confused_with` edges.
2. **Learning Studio:**
   - **Application Layer:** Preloaded grounded **Mnemonic** (*"All People Seem To Need Data Processing"*) with `Source Facts` and *"Where This Analogy Stops"*.
   - **Transport Layer:** Preloaded **Absurd Story** with protocol-level mappings (`TCP`/`UDP`, ports, segmentation) and encapsulation limitations.
3. **Seeded Misconception & Learning Debugger Intervention:**
   - Realistic seeded attempt history mixes up **Network Layer** (Layer 3 IP addressing & routers) with **Transport Layer** (Layer 4 TCP/UDP ports & segmentation).
   - Today Dashboard and Learning Studio surface Quirk's `thinking` **Learning Debugger** card with a side-by-side **Network Layer vs. Transport Layer** Comparison Table.
4. **Unassisted Verification & Retention Scheduling:**
   - Student answers the unassisted **Reassessment** prompt (`Verify & Untangle`) in `DebuggerPanel.tsx`.
   - Answer passes → intervention resolves, confusion pair updates, **Knowledge Map** clears the struggling warning, and **FSRS** schedules the next review in **Practice** (`RecallCenterPage.tsx`).

---

### Q10. Reliable Demonstration Without Unsupported Efficacy Claims
Quirko avoids unsubstantiated claims (such as *"improves exam scores by 40%"*) and instead grounds every UI indicator in **transparent, verifiable session telemetry**:
- **Observable Evidence Trail:** Every debugger diagnosis links to the exact question IDs, student responses, and confidence ratings that triggered it.
- **Honest Retention Metrics:** Dashboard shows *Independent Recall Rate*, *Confidence Calibration Gap*, *Resolved vs. Active Confusion Pairs*, and *FSRS Due Reviews* rather than gamified XP/streaks.
- **Explicit Grounding:** Every generated fact cites its uploaded source chunk; creative analogies always display their limitations.

---

## 4. SQLite Data Model (`backend/db/schema.sql`)

```sql
-- Workspaces & Content
CREATE TABLE learning_spaces (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    subject TEXT NOT NULL,
    preferred_theme TEXT NOT NULL DEFAULT 'comedy_absurd',
    complexity_level TEXT NOT NULL DEFAULT 'balanced',
    created_at TEXT NOT NULL
);

CREATE TABLE materials (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    source_type TEXT NOT NULL, -- 'pdf' | 'manual_text' | 'syllabus'
    raw_text TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE material_chunks (
    id TEXT PRIMARY KEY,
    material_id TEXT NOT NULL REFERENCES materials(id) ON DELETE CASCADE,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    heading TEXT,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding BLOB -- float32 array bytes for fast numpy cosine similarity
);

CREATE TABLE chapters (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    order_index INTEGER NOT NULL
);

CREATE TABLE concepts (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    chapter_id TEXT REFERENCES chapters(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    summary TEXT NOT NULL,
    concept_type TEXT NOT NULL, -- 'abstract_mechanism' | 'ordered_list' | 'comparative' | 'procedure'
    difficulty_prior REAL NOT NULL DEFAULT 5.0,
    is_approved INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE concept_edges (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    source_concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    target_concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    edge_type TEXT NOT NULL, -- 'prerequisite' | 'related' | 'often_confused_with'
    weight REAL NOT NULL DEFAULT 1.0,
    evidence_source TEXT NOT NULL DEFAULT 'extracted' -- 'extracted' | 'user_edited' | 'debugger'
);

-- Generated Studio Artifacts
CREATE TABLE generated_artifacts (
    id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    technique TEXT NOT NULL,
    theme TEXT NOT NULL,
    complexity TEXT NOT NULL,
    payload_json TEXT NOT NULL, -- { source_facts, creative_content, concept_mapping, limitations }
    validation_status TEXT NOT NULL, -- 'verified' | 'flagged'
    created_at TEXT NOT NULL
);

-- Assessment, Mastery & Debugger State
CREATE TABLE concept_mastery (
    concept_id TEXT PRIMARY KEY REFERENCES concepts(id) ON DELETE CASCADE,
    state TEXT NOT NULL DEFAULT 'not_explored', -- 'not_explored' | 'learning' | 'needs_revision' | 'struggling' | 'retained'
    understanding_score REAL NOT NULL DEFAULT 0.0,
    stability_days REAL NOT NULL DEFAULT 0.0,
    difficulty REAL NOT NULL DEFAULT 5.0,
    retrievability REAL NOT NULL DEFAULT 0.0,
    independent_pass_count INTEGER NOT NULL DEFAULT 0,
    recent_error_streak INTEGER NOT NULL DEFAULT 0,
    last_reviewed_at TEXT,
    next_review_at TEXT
);

CREATE TABLE confusion_pairs (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    concept_a_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    concept_b_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    occurrence_count INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'active', -- 'active' | 'resolved'
    evidence_json TEXT NOT NULL, -- array of response IDs & snippets
    updated_at TEXT NOT NULL
);

CREATE TABLE questions (
    id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    question_type TEXT NOT NULL, -- 'mcq' | 'short_answer' | 'feynman_teach_back' | 'transfer'
    prompt TEXT NOT NULL,
    options_json TEXT, -- nullable for free text
    rubric_json TEXT NOT NULL, -- expected points + distractor concept mappings
    is_unassisted INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE student_responses (
    id TEXT PRIMARY KEY,
    question_id TEXT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    technique_used_before TEXT,
    answer_text TEXT NOT NULL,
    confidence TEXT NOT NULL, -- 'low' | 'medium' | 'high'
    is_correct INTEGER NOT NULL,
    score REAL NOT NULL,
    error_category TEXT, -- 'none' | 'slip' | 'recall_failure' | 'conceptual_misunderstanding' | 'concept_confusion' | 'missing_prerequisite'
    confused_with_concept_id TEXT REFERENCES concepts(id),
    feedback_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE technique_stats (
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    technique TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    subsequent_passes INTEGER NOT NULL DEFAULT 0,
    rejections INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (space_id, technique)
);

CREATE TABLE debugger_interventions (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    confused_with_concept_id TEXT REFERENCES concepts(id),
    diagnosis_category TEXT NOT NULL,
    evidence_summary TEXT NOT NULL,
    recommended_technique TEXT NOT NULL,
    intervention_payload_json TEXT NOT NULL,
    verification_question_id TEXT REFERENCES questions(id),
    status TEXT NOT NULL DEFAULT 'open', -- 'open' | 'verified_resolved'
    created_at TEXT NOT NULL
);
```

---

## 5. FastAPI Endpoints (Aligned with the UI & Auth Layer)

| Destination / Module | Key Endpoints |
|---|---|
| **System & AI Health** | `GET /health` (backend liveness), `GET /health/ai` (`?probe=true` for live Cloudflare reachability, quota, and local fallback visibility) |
| **Auth & Demo Entry** | `POST /api/auth/signup`, `POST /api/auth/signin`, `POST /api/auth/demo` (isolated OSI demo student session), `GET /api/auth/me`, `POST /api/auth/signout` |
| **Spaces & Demo Reset** | `GET /api/spaces`, `POST /api/spaces`, `POST /api/spaces/demo-osi` (`?reset=true` restores initial OSI demo state) |
| **Subjects (Ingestion)** | `POST /api/spaces/{id}/materials` (raw text), `POST /api/spaces/{id}/materials/upload` (PDF/TXT/MD multipart upload), `GET /api/spaces/{id}/outline`, `PUT /api/spaces/{id}/outline` |
| **Learn (Learning Studio)** | `GET /api/concepts/{id}/recommend` (deterministic adaptive selector), `POST /api/concepts/{id}/generate` (RAG + Critic), `POST /api/concepts/{id}/feedback`, `POST /api/concepts/{id}/feynman` |
| **Practice (Recall Center)** | `GET /api/spaces/{id}/recall/due`, `POST /api/concepts/{id}/questions`, `POST /api/questions/{id}/submit` (grader + mastery + FSRS + debugger check) |
| **Learning Debugger** | `GET /api/spaces/{id}/debugger/active`, `POST /api/debugger/{id}/verify` (unassisted reassessment & confusion resolution) |
| **Knowledge Map & Today** | `GET /api/spaces/{id}/knowledge-map`, `GET /api/spaces/{id}/dashboard` |

---

## 6. Repository Structure

```text
Quirko/
├── docs/
│   ├── PRODUCT_SPEC.md
│   └── ARCHITECTURE.md
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint, CORS, /health, /health/ai, error handlers
│   │   ├── config.py            # Pydantic Settings (Cloudflare, Gemini, DB path)
│   │   ├── auth.py              # Salted scrypt passwords, SHA-256 bearer sessions, per-user DBs
│   │   ├── schemas.py           # Shared API & GeneratedPayload schemas
│   │   ├── api/                 # auth_routes.py, deps.py, routes.py
│   │   ├── db/                  # database.py, repository.py, schema.sql
│   │   ├── engine/              # Pure Python deterministic Learning Engine
│   │   │   ├── fsrs.py          # FSRS stability/difficulty/retrievability math
│   │   │   ├── mastery.py       # Multi-factor mastery & state machine
│   │   │   ├── knowledge_graph.py # DAG cycle check, prereq gap analysis
│   │   │   ├── debugger_rules.py  # Evidence thresholds & confusion-pair tracking
│   │   │   ├── adaptive.py      # Technique scoring & recommendation engine
│   │   │   └── types.py         # Typed domain records
│   │   ├── ai/                  # Grounded AI provider & RAG pipeline
│   │   │   ├── provider.py      # AIProvider protocol, GeminiAIProvider, LocalFallbackAIProvider, selection & health
│   │   │   ├── cloudflare.py    # Async httpx Cloudflare Workers AI adapter, JSON/text normalization & error taxonomy
│   │   │   ├── rag.py           # Chunking, float32 vector codec, hybrid cosine + lexical retrieval
│   │   │   ├── ingestion.py     # PyMuPDF extraction & concept/DAG outline builder
│   │   │   ├── generator.py     # Grounded Core-6 technique generation + Critic gate + fallback flagging
│   │   │   ├── grader.py        # Semantic evaluation & misconception extraction
│   │   │   └── pipeline.py      # Post-grading deterministic engine & debugger orchestration
│   │   └── seed/                # osi_demo.py (Computer Networks: OSI Reference Model seeder)
│   ├── scripts/
│   │   └── test_cloudflare_ai.py # Standalone Cloudflare connectivity check
│   ├── tests/                   # Engine, auth, API workflow, and mocked Cloudflare unit tests
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── pages/               # LandingPage, DashboardPage, MyLearningPage, LearningStudioPage, RecallCenterPage, KnowledgeMapPage
│   │   ├── components/          # AuthDialog, ArtifactCard, DebuggerPanel, LandingStudioPreview, QuirkMascot, QuirkoLogo, StateBadge
│   │   ├── api/                 # client.ts, types.ts
│   │   └── index.css            # Quirko palette & Plus Jakarta Sans / Inter typography tokens
│   └── package.json
└── README.md
```

---

## 7. Implementation Status Summary

1. **Deterministic Engine & SQLite Layer:** Implemented and unit-tested (`fsrs.py`, `mastery.py`, `knowledge_graph.py`, `debugger_rules.py`, `adaptive.py`, `schema.sql`, `repository.py`).
2. **Multi-Provider Grounded AI Layer:** Implemented `CloudflareAIProvider` (`httpx` async REST chat + JSON mode fallback + normalization + error classification + `/health/ai`), `GeminiAIProvider`, `LocalFallbackAIProvider`, and honest `validation_status = "flagged"` fallback tracking.
3. **Redesigned Landing, Auth & Studio UI:** Implemented Quirko Landing Page, `AuthDialog`, Quirk mascot expressions, interactive Studio preview, and all 5 workspace destinations (`Today`, `Subjects`, `Learn`, `Practice`, `Knowledge Map`).
4. **OSI Reference Model Interactive Demo:** Replaced legacy DBMS ACID seeders with an isolated Demo Student account (`POST /api/auth/demo`) preloaded with all 7 OSI layers, Network vs. Transport Layer debugger flow, and **Restore Initial Demo** support (`POST /api/spaces/demo-osi?reset=true`).
