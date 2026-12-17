"""Pre-seeded DBMS Transactions & ACID demo workspace."""

from app.ai.provider import AIProvider
from app.ai.rag import chunk_text, encode_embedding
from app.db.repository import QuirkoRepository, new_id
from app.engine.mastery import update_mastery
from app.engine.types import AttemptEvidence, ConceptMasteryRecord

ACID_RAW_TEXT = """# Database Transactions
A database transaction is a single logical unit of work that accesses and possibly modifies the contents of a database using one or more read and write operations. For example, transferring funds from Account A to Account B consists of debiting Account A and crediting Account B as one indivisible unit.

# Atomicity
Atomicity guarantees the all-or-nothing rule for a single transaction. Either every operation in the transaction is committed permanently to the database, or if any failure occurs midway, all partial changes are rolled back so the database looks as if the transaction never started. Write-Ahead Logging (WAL) undo records allow the recovery manager to roll back uncommitted transactions after a crash.

# Consistency
Consistency ensures that a transaction moves the database from one valid state to another valid state, preserving all defined integrity constraints, foreign keys, and domain invariants (such as total balance conservation across accounts).

# Isolation
Isolation ensures that concurrent transactions executing at the same time do not interfere with each other's intermediate, uncommitted state. Each transaction appears to execute serially without dirty reads, non-repeatable reads, or lost updates, enforced via concurrency control mechanisms such as Two-Phase Locking (2PL) or MVCC.

# Durability
Durability guarantees that once a transaction has committed successfully, its changes survive system crashes, power outages, or restarts because commit records are flushed to non-volatile storage via Write-Ahead Logging (WAL) redo logs."""


def seed_acid_demo_space(repo: QuirkoRepository, ai: AIProvider) -> dict:
    """Create and populate the DBMS: Transactions & ACID hackathon demo space."""
    space = repo.create_space(
        title="DBMS: Transactions & ACID",
        subject="Database Management Systems",
        preferred_theme="comedy_absurd",
        complexity_level="balanced",
    )
    space_id = space["id"]

    raw_chunks = chunk_text(ACID_RAW_TEXT)
    chunk_texts = [f"{h or ''}\n{c}".strip() for h, c in raw_chunks]
    embeddings = ai.embed_texts(chunk_texts) if chunk_texts else []
    packed = [
        (h, c, encode_embedding(embeddings[i] if i < len(embeddings) else None))
        for i, (h, c) in enumerate(raw_chunks)
    ]
    repo.save_material_with_chunks(
        space_id=space_id,
        title="Chapter 14: Transaction Processing & ACID Properties",
        source_type="manual_text",
        raw_text=ACID_RAW_TEXT,
        chunks=packed,
    )

    tx_id = new_id("con")
    atomicity_id = new_id("con")
    consistency_id = new_id("con")
    isolation_id = new_id("con")
    durability_id = new_id("con")

    concepts = [
        {
            "id": tx_id,
            "chapter_title": "Transaction Fundamentals",
            "name": "Database Transaction",
            "summary": "A single logical unit of database work (reads and writes) that must execute reliably as one unit.",
            "concept_type": "abstract_mechanism",
            "difficulty_prior": 3.5,
        },
        {
            "id": atomicity_id,
            "chapter_title": "ACID Guarantees",
            "name": "Atomicity",
            "summary": "All-or-nothing execution for a single transaction: either all operations commit or partial effects roll back completely.",
            "concept_type": "abstract_mechanism",
            "difficulty_prior": 5.0,
        },
        {
            "id": consistency_id,
            "chapter_title": "ACID Guarantees",
            "name": "Consistency",
            "summary": "Transitions the database from one valid state to another while preserving all integrity constraints and invariants.",
            "concept_type": "abstract_mechanism",
            "difficulty_prior": 4.5,
        },
        {
            "id": isolation_id,
            "chapter_title": "ACID Guarantees",
            "name": "Isolation",
            "summary": "Prevents concurrent transactions from seeing or corrupting each other's intermediate uncommitted state (e.g., via 2PL or MVCC).",
            "concept_type": "comparative",
            "difficulty_prior": 6.0,
        },
        {
            "id": durability_id,
            "chapter_title": "ACID Guarantees",
            "name": "Durability",
            "summary": "Guarantees that committed transaction updates survive crashes and restarts via non-volatile redo logs.",
            "concept_type": "procedure",
            "difficulty_prior": 4.5,
        },
    ]

    edges = [
        {"source_concept_id": tx_id, "target_concept_id": atomicity_id, "edge_type": "prerequisite", "weight": 0.95},
        {"source_concept_id": tx_id, "target_concept_id": consistency_id, "edge_type": "prerequisite", "weight": 0.95},
        {"source_concept_id": tx_id, "target_concept_id": isolation_id, "edge_type": "prerequisite", "weight": 0.95},
        {"source_concept_id": tx_id, "target_concept_id": durability_id, "edge_type": "prerequisite", "weight": 0.95},
        {"source_concept_id": atomicity_id, "target_concept_id": isolation_id, "edge_type": "often_confused_with", "weight": 0.9},
        {"source_concept_id": atomicity_id, "target_concept_id": durability_id, "edge_type": "related", "weight": 0.7},
    ]

    outline, _ = repo.replace_space_outline(
        space_id=space_id,
        chapters=["Transaction Fundamentals", "ACID Guarantees"],
        concepts=concepts,
        edges=edges,
    )

    # Seed prerequisite 'Database Transaction' with baseline mastery so ACID concepts are unblocked
    tx_rec = ConceptMasteryRecord(concept_id=tx_id)
    for idx in range(2):
        q = repo.save_question(
            concept_id=tx_id,
            question_type="short_answer",
            prompt="Define a database transaction as a logical unit of work.",
            options=None,
            rubric={"key_points": ["logical", "unit", "work"]},
        )
        tx_rec = update_mastery(
            tx_rec,
            AttemptEvidence(
                response_id=f"seed_tx_{idx}",
                concept_id=tx_id,
                question_type="short_answer",
                is_correct=True,
                score=0.92,
                confidence="high",
                is_unassisted=True,
            ),
        )
        repo.save_response(
            question_id=q["id"],
            concept_id=tx_id,
            technique_used_before="analogy",
            answer_text="A transaction is a single logical unit of work over reads and writes.",
            confidence="high",
            is_correct=True,
            score=0.92,
            error_category="none",
            confused_with_concept_id=None,
            feedback={"feedback_summary": "Seeded baseline mastery."},
        )
    repo.save_mastery(tx_rec)

    return {
        "space": repo.get_space(space_id),
        "outline": outline,
    }
