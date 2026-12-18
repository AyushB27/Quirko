"""SQLite connection and schema initialization utilities."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
import sqlite3

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def create_connection(db_path: Path | str) -> sqlite3.Connection:
    """Open a SQLite connection configured with row factory and foreign keys."""
    if str(db_path) != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    if str(db_path) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Apply idempotent DDL from schema.sql to the given SQLite connection."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    # SQLite's CREATE TABLE IF NOT EXISTS does not evolve existing per-user
    # databases.  These additive migrations preserve all material, embedding,
    # mastery, and learning-history records from earlier releases.
    migrations = {
        "materials": {
            "source_hash": "TEXT",
            "ingestion_status": "TEXT NOT NULL DEFAULT 'completed'",
            "total_pages": "INTEGER NOT NULL DEFAULT 1",
            "processed_pages": "INTEGER NOT NULL DEFAULT 1",
            "failed_pages": "INTEGER NOT NULL DEFAULT 0",
            "failed_pages_json": "TEXT NOT NULL DEFAULT '[]'",
            "scanned_pages_json": "TEXT NOT NULL DEFAULT '[]'",
            "extracted_sections": "INTEGER NOT NULL DEFAULT 0",
            "warnings_json": "TEXT NOT NULL DEFAULT '[]'",
            "quality_score": "REAL NOT NULL DEFAULT 1.0",
        },
        "material_chunks": {
            "heading_path": "TEXT",
            "section_level": "INTEGER NOT NULL DEFAULT 1",
            "page_start": "INTEGER",
            "page_end": "INTEGER",
            "source_block_ids_json": "TEXT NOT NULL DEFAULT '[]'",
        },
        "concepts": {
            "section_id": "TEXT",
            "parent_concept_id": "TEXT",
            "page_start": "INTEGER",
            "page_end": "INTEGER",
            "source_chunk_ids_json": "TEXT NOT NULL DEFAULT '[]'",
        },
    }
    for table, columns in migrations.items():
        existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        for column, definition in columns.items():
            if column not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_pages ON material_chunks(space_id, page_start, page_end)")
    conn.commit()


@contextmanager
def db_session(db_path: Path | str) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a SQLite connection that commits or rolls back."""
    conn = create_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
