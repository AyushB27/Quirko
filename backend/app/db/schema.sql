PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- Workspaces & Content
CREATE TABLE IF NOT EXISTS learning_spaces (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    subject TEXT NOT NULL,
    preferred_theme TEXT NOT NULL DEFAULT 'comedy_absurd',
    complexity_level TEXT NOT NULL DEFAULT 'balanced',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS materials (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK (source_type IN ('pdf', 'manual_text', 'syllabus')),
    raw_text TEXT NOT NULL,
    source_hash TEXT,
    ingestion_status TEXT NOT NULL DEFAULT 'completed',
    total_pages INTEGER NOT NULL DEFAULT 1,
    processed_pages INTEGER NOT NULL DEFAULT 1,
    failed_pages INTEGER NOT NULL DEFAULT 0,
    failed_pages_json TEXT NOT NULL DEFAULT '[]',
    scanned_pages_json TEXT NOT NULL DEFAULT '[]',
    extracted_sections INTEGER NOT NULL DEFAULT 0,
    warnings_json TEXT NOT NULL DEFAULT '[]',
    quality_score REAL NOT NULL DEFAULT 1.0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS material_chunks (
    id TEXT PRIMARY KEY,
    material_id TEXT NOT NULL REFERENCES materials(id) ON DELETE CASCADE,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    heading TEXT,
    heading_path TEXT,
    section_level INTEGER NOT NULL DEFAULT 1,
    page_start INTEGER,
    page_end INTEGER,
    source_block_ids_json TEXT NOT NULL DEFAULT '[]',
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding BLOB
);

CREATE TABLE IF NOT EXISTS chapters (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    order_index INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS document_sections (
    id TEXT PRIMARY KEY,
    material_id TEXT NOT NULL REFERENCES materials(id) ON DELETE CASCADE,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    parent_id TEXT REFERENCES document_sections(id) ON DELETE SET NULL,
    kind TEXT NOT NULL CHECK (kind IN ('chapter', 'section', 'subsection')),
    title TEXT NOT NULL,
    page_start INTEGER,
    page_end INTEGER,
    order_index INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS concepts (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    chapter_id TEXT REFERENCES chapters(id) ON DELETE SET NULL,
    section_id TEXT REFERENCES document_sections(id) ON DELETE SET NULL,
    parent_concept_id TEXT REFERENCES concepts(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    summary TEXT NOT NULL,
    page_start INTEGER,
    page_end INTEGER,
    source_chunk_ids_json TEXT NOT NULL DEFAULT '[]',
    concept_type TEXT NOT NULL CHECK (
        concept_type IN ('abstract_mechanism', 'ordered_list', 'comparative', 'procedure')
    ),
    difficulty_prior REAL NOT NULL DEFAULT 5.0,
    is_approved INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS concept_edges (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    source_concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    target_concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    edge_type TEXT NOT NULL CHECK (
        edge_type IN ('prerequisite', 'related', 'often_confused_with')
    ),
    weight REAL NOT NULL DEFAULT 1.0,
    evidence_source TEXT NOT NULL DEFAULT 'extracted' CHECK (
        evidence_source IN ('extracted', 'user_edited', 'debugger')
    ),
    UNIQUE (space_id, source_concept_id, target_concept_id, edge_type)
);

-- Generated Studio Artifacts
CREATE TABLE IF NOT EXISTS generated_artifacts (
    id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    technique TEXT NOT NULL,
    theme TEXT NOT NULL,
    complexity TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    validation_status TEXT NOT NULL CHECK (validation_status IN ('verified', 'flagged')),
    created_at TEXT NOT NULL
);

-- Assessment, Mastery & Debugger State
CREATE TABLE IF NOT EXISTS concept_mastery (
    concept_id TEXT PRIMARY KEY REFERENCES concepts(id) ON DELETE CASCADE,
    state TEXT NOT NULL DEFAULT 'not_explored' CHECK (
        state IN ('not_explored', 'learning', 'needs_revision', 'struggling', 'retained')
    ),
    understanding_score REAL NOT NULL DEFAULT 0.0,
    stability_days REAL NOT NULL DEFAULT 0.0,
    difficulty REAL NOT NULL DEFAULT 5.0,
    retrievability REAL NOT NULL DEFAULT 0.0,
    independent_pass_count INTEGER NOT NULL DEFAULT 0,
    recent_error_streak INTEGER NOT NULL DEFAULT 0,
    last_reviewed_at TEXT,
    next_review_at TEXT
);

CREATE TABLE IF NOT EXISTS confusion_pairs (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    concept_a_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    concept_b_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    occurrence_count INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'resolved')),
    evidence_json TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (space_id, concept_a_id, concept_b_id)
);

CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    question_type TEXT NOT NULL CHECK (
        question_type IN ('mcq', 'short_answer', 'feynman_teach_back', 'transfer')
    ),
    prompt TEXT NOT NULL,
    options_json TEXT,
    rubric_json TEXT NOT NULL,
    is_unassisted INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS student_responses (
    id TEXT PRIMARY KEY,
    question_id TEXT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    technique_used_before TEXT,
    answer_text TEXT NOT NULL,
    confidence TEXT NOT NULL CHECK (confidence IN ('low', 'medium', 'high')),
    is_correct INTEGER NOT NULL,
    score REAL NOT NULL,
    error_category TEXT CHECK (
        error_category IN (
            'none',
            'slip',
            'recall_failure',
            'conceptual_misunderstanding',
            'concept_confusion',
            'missing_prerequisite'
        )
    ),
    confused_with_concept_id TEXT REFERENCES concepts(id) ON DELETE SET NULL,
    feedback_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS technique_stats (
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    technique TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    subsequent_passes INTEGER NOT NULL DEFAULT 0,
    rejections INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (space_id, technique)
);

CREATE TABLE IF NOT EXISTS debugger_interventions (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES learning_spaces(id) ON DELETE CASCADE,
    concept_id TEXT NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
    confused_with_concept_id TEXT REFERENCES concepts(id) ON DELETE SET NULL,
    diagnosis_category TEXT NOT NULL,
    evidence_summary TEXT NOT NULL,
    recommended_technique TEXT NOT NULL,
    intervention_payload_json TEXT NOT NULL,
    verification_question_id TEXT REFERENCES questions(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'verified_resolved')),
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chunks_space ON material_chunks(space_id);
CREATE INDEX IF NOT EXISTS idx_sections_space ON document_sections(space_id, order_index);
CREATE INDEX IF NOT EXISTS idx_concepts_space ON concepts(space_id);
CREATE INDEX IF NOT EXISTS idx_edges_space ON concept_edges(space_id);
CREATE INDEX IF NOT EXISTS idx_responses_concept ON student_responses(concept_id, created_at);
CREATE INDEX IF NOT EXISTS idx_mastery_review ON concept_mastery(next_review_at);
