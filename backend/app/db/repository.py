"""SQLite repository layer for Quirko workspaces, mastery, and debugger state."""

from datetime import datetime, timezone
import json
import sqlite3
import uuid

from app.ai.rag import ChunkCandidate
from app.engine.debugger_rules import canonical_pair, update_confusion_pair
from app.engine.knowledge_graph import break_prerequisite_cycles
from app.engine.types import (
    AttemptEvidence,
    ConceptEdge,
    ConceptMasteryRecord,
    ConceptType,
    ConfusionPairRecord,
    ErrorCategory,
    Technique,
    TechniqueStatsRecord,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


class QuirkoRepository:
    """Parameterized SQLite persistence operations."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    # ── Learning Spaces ────────────────────────────────────────────────────────
    def create_space(
        self,
        *,
        title: str,
        subject: str,
        preferred_theme: str = "comedy_absurd",
        complexity_level: str = "balanced",
        space_id: str | None = None,
    ) -> dict:
        sid = space_id or new_id("space")
        now = utc_now_iso()
        self.conn.execute(
            """
            INSERT INTO learning_spaces (id, title, subject, preferred_theme, complexity_level, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (sid, title, subject, preferred_theme, complexity_level, now),
        )
        return self.get_space(sid)

    def list_spaces(self) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT s.*,
                   COUNT(c.id) AS concept_count,
                   SUM(CASE WHEN cm.state = 'retained' THEN 1 ELSE 0 END) AS retained_count
            FROM learning_spaces s
            LEFT JOIN concepts c ON c.space_id = s.id
            LEFT JOIN concept_mastery cm ON cm.concept_id = c.id
            GROUP BY s.id
            ORDER BY s.created_at DESC
            """
        ).fetchall()
        return [self._space_row(r) for r in rows]

    def get_space(self, space_id: str) -> dict | None:
        row = self.conn.execute(
            """
            SELECT s.*,
                   COUNT(c.id) AS concept_count,
                   SUM(CASE WHEN cm.state = 'retained' THEN 1 ELSE 0 END) AS retained_count
            FROM learning_spaces s
            LEFT JOIN concepts c ON c.space_id = s.id
            LEFT JOIN concept_mastery cm ON cm.concept_id = c.id
            WHERE s.id = ?
            GROUP BY s.id
            """,
            (space_id,),
        ).fetchone()
        return self._space_row(row) if row else None

    def delete_space(self, space_id: str) -> None:
        self.conn.execute("DELETE FROM learning_spaces WHERE id = ?", (space_id,))

    @staticmethod
    def _space_row(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "title": row["title"],
            "subject": row["subject"],
            "preferred_theme": row["preferred_theme"],
            "complexity_level": row["complexity_level"],
            "created_at": row["created_at"],
            "concept_count": int(row["concept_count"] or 0),
            "retained_count": int(row["retained_count"] or 0),
        }

    # ── Materials & Chunks ─────────────────────────────────────────────────────
    def save_material_with_chunks(
        self,
        *,
        material_id: str | None = None,
        space_id: str,
        title: str,
        source_type: str,
        raw_text: str,
        chunks: list[tuple],
        total_pages: int = 1,
        processed_pages: int = 1,
        failed_pages: int = 0,
        failed_page_numbers: list[int] | None = None,
        scanned_page_numbers: list[int] | None = None,
        extracted_sections: int = 0,
        warnings: list[str] | None = None,
        source_hash: str | None = None,
    ) -> str:
        mat_id = material_id or new_id("mat")
        now = utc_now_iso()
        self.conn.execute(
            """
            INSERT INTO materials
            (id, space_id, title, source_type, raw_text, source_hash, ingestion_status,
             total_pages, processed_pages, failed_pages, failed_pages_json, scanned_pages_json,
             extracted_sections, warnings_json,
             quality_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                mat_id, space_id, title, source_type, raw_text, source_hash,
                "completed_with_warnings" if (warnings or failed_pages) else "completed",
                total_pages, processed_pages, failed_pages, json.dumps(failed_page_numbers or []),
                json.dumps(scanned_page_numbers or []), extracted_sections, json.dumps(warnings or []),
                processed_pages / max(total_pages, 1), now,
            ),
        )
        for idx, chunk in enumerate(chunks):
            if len(chunk) >= 9:
                chunk_id, heading, content, emb_bytes, page_start, page_end, heading_path, section_level, source_blocks = chunk[:9]
            elif len(chunk) >= 8:
                chunk_id = new_id("chk")
                heading, content, emb_bytes, page_start, page_end, heading_path, section_level, source_blocks = chunk[:8]
            else:
                chunk_id = new_id("chk")
                heading, content, emb_bytes = chunk[:3]
                page_start = page_end = None
                heading_path = None
                section_level = 1
                source_blocks = []
            self.conn.execute(
                """
                INSERT INTO material_chunks
                (id, material_id, space_id, heading, heading_path, section_level, page_start,
                 page_end, source_block_ids_json, chunk_index, content, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (chunk_id, mat_id, space_id, heading, heading_path, section_level, page_start,
                 page_end, json.dumps(list(source_blocks or [])), idx, content, emb_bytes),
            )
        return mat_id

    def get_completed_material_by_hash(self, *, space_id: str, title: str, source_hash: str) -> dict | None:
        row = self.conn.execute(
            """SELECT id, ingestion_status, total_pages, processed_pages, failed_pages,
                      failed_pages_json, scanned_pages_json, extracted_sections, warnings_json, quality_score
               FROM materials WHERE space_id = ? AND title = ? AND source_hash = ?
               ORDER BY created_at DESC LIMIT 1""",
            (space_id, title, source_hash),
        ).fetchone()
        if not row or int(row["failed_pages"] or 0) > 0:
            return None
        return {
            "material_id": row["id"], "status": row["ingestion_status"],
            "total_pages": int(row["total_pages"] or 0), "processed_pages": int(row["processed_pages"] or 0),
            "failed_pages": json.loads(row["failed_pages_json"] or "[]"),
            "scanned_pages": json.loads(row["scanned_pages_json"] or "[]"),
            "extracted_sections": int(row["extracted_sections"] or 0),
            "chunk_count": int(self.conn.execute("SELECT COUNT(*) FROM material_chunks WHERE material_id = ?", (row["id"],)).fetchone()[0]),
            "warnings": json.loads(row["warnings_json"] or "[]"), "quality_score": float(row["quality_score"] or 0),
        }

    def get_space_chunks(self, space_id: str) -> list[ChunkCandidate]:
        rows = self.conn.execute(
            """SELECT id, heading, content, embedding, page_start, page_end, heading_path
               FROM material_chunks WHERE space_id = ? ORDER BY chunk_index""",
            (space_id,),
        ).fetchall()
        return [
            ChunkCandidate(
                chunk_id=r["id"],
                heading=r["heading"],
                content=r["content"],
                embedding_bytes=r["embedding"],
                page_start=r["page_start"],
                page_end=r["page_end"],
                heading_path=r["heading_path"],
            )
            for r in rows
        ]

    def update_material_ingestion(self, *, material_id: str, warnings: list[str], extracted_sections: int) -> None:
        self.conn.execute(
            """UPDATE materials SET ingestion_status = ?, warnings_json = ?, extracted_sections = ?,
               quality_score = processed_pages / max(total_pages, 1) WHERE id = ?""",
            (
                "completed_with_warnings" if warnings else "completed",
                json.dumps(list(dict.fromkeys(warnings))),
                extracted_sections,
                material_id,
            ),
        )

    def replace_space_sections(self, *, space_id: str, material_id: str, sections: list[dict]) -> list[dict]:
        """Replace only the latest material's navigational sections."""
        self.conn.execute("DELETE FROM document_sections WHERE space_id = ?", (space_id,))
        ids_by_title: dict[str, str] = {}
        saved: list[dict] = []
        for item in sections:
            section_id = new_id("sect")
            parent_id = ids_by_title.get((item.get("parent_title") or "").lower())
            self.conn.execute(
                """INSERT INTO document_sections
                   (id, material_id, space_id, parent_id, kind, title, page_start, page_end, order_index)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (section_id, material_id, space_id, parent_id, item.get("kind", "section"),
                 item["title"], item.get("page_start"), item.get("page_end"), item.get("order_index", 0)),
            )
            ids_by_title[item["title"].lower()] = section_id
            saved.append({**item, "id": section_id, "parent_id": parent_id})
        return saved

    # ── Chapters, Concepts & Knowledge Graph ───────────────────────────────────
    def replace_space_outline(
        self,
        *,
        space_id: str,
        chapters: list[str],
        concepts: list[dict],
        edges: list[dict],
        preserve_existing: bool = False,
    ) -> tuple[dict, int]:
        """Persist extracted or edited outline after enforcing DAG prerequisite acyclicity."""
        self.conn.execute("DELETE FROM concept_edges WHERE space_id = ?", (space_id,))

        if not preserve_existing:
            self.conn.execute("DELETE FROM concepts WHERE space_id = ?", (space_id,))
            self.conn.execute("DELETE FROM chapters WHERE space_id = ?", (space_id,))

        existing_chapters = {
            r["title"]: r["id"]
            for r in self.conn.execute(
                "SELECT id, title FROM chapters WHERE space_id = ?", (space_id,)
            ).fetchall()
        }
        existing_concepts = {
            r["id"]: r["id"]
            for r in self.conn.execute(
                "SELECT id FROM concepts WHERE space_id = ?", (space_id,)
            ).fetchall()
        } if preserve_existing else {}

        chapter_ids: dict[str, str] = {}
        for idx, ch_title in enumerate(chapters):
            cid = existing_chapters.get(ch_title) or new_id("chap")
            chapter_ids[ch_title] = cid
            self.conn.execute(
                "INSERT INTO chapters (id, space_id, title, order_index) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET title = excluded.title, order_index = excluded.order_index",
                (cid, space_id, ch_title, idx),
            )

        name_to_id: dict[str, str] = {}
        for item in concepts:
            ch_title = item.get("chapter_title") or "Core Concepts"
            if ch_title not in chapter_ids:
                cid = new_id("chap")
                chapter_ids[ch_title] = cid
                existing_chapters[ch_title] = cid
                self.conn.execute(
                    "INSERT INTO chapters (id, space_id, title, order_index) VALUES (?, ?, ?, ?)",
                    (cid, space_id, ch_title, len(chapter_ids)),
                )
            requested_id = item.get("id")
            if preserve_existing:
                concept_id = requested_id if requested_id in existing_concepts else new_id("con")
            elif requested_id:
                conflict = self.conn.execute(
                    "SELECT 1 FROM concepts WHERE id = ? AND space_id != ?",
                    (requested_id, space_id),
                ).fetchone()
                concept_id = new_id("con") if conflict else requested_id
            else:
                concept_id = new_id("con")
            name_to_id[item["name"].lower()] = concept_id
            self.conn.execute(
                """
                INSERT INTO concepts
                (id, space_id, chapter_id, section_id, parent_concept_id, name, summary,
                 page_start, page_end, source_chunk_ids_json, concept_type, difficulty_prior, is_approved)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET chapter_id=excluded.chapter_id, name=excluded.name,
                    section_id=COALESCE(excluded.section_id, concepts.section_id),
                    parent_concept_id=COALESCE(excluded.parent_concept_id, concepts.parent_concept_id),
                    summary=excluded.summary, page_start=COALESCE(excluded.page_start, concepts.page_start),
                    page_end=COALESCE(excluded.page_end, concepts.page_end),
                    source_chunk_ids_json=CASE WHEN excluded.source_chunk_ids_json != '[]' THEN excluded.source_chunk_ids_json ELSE concepts.source_chunk_ids_json END,
                    concept_type=excluded.concept_type, is_approved=excluded.is_approved
                """,
                (
                    concept_id,
                    space_id,
                    chapter_ids[ch_title],
                    item.get("section_id"),
                    item.get("parent_concept_id"),
                    item["name"],
                    item["summary"],
                    item.get("page_start"),
                    item.get("page_end"),
                    json.dumps(item.get("source_chunk_ids", [])),
                    item.get("concept_type", "abstract_mechanism"),
                    float(item.get("difficulty_prior", 5.0)),
                    1 if item.get("is_approved", True) else 0,
                ),
            )
            self.conn.execute(
                "INSERT OR IGNORE INTO concept_mastery (concept_id) VALUES (?)",
                (concept_id,),
            )

        if preserve_existing:
            retained_ids = set(name_to_id.values())
            for old_id in existing_concepts:
                if old_id not in retained_ids:
                    self.conn.execute("DELETE FROM concepts WHERE id = ?", (old_id,))

        raw_edges: list[ConceptEdge] = []
        for e in edges:
            src = e.get("source_concept_id") or name_to_id.get((e.get("source_name") or "").lower())
            tgt = e.get("target_concept_id") or name_to_id.get((e.get("target_name") or "").lower())
            if src and tgt and src != tgt:
                raw_edges.append(
                    ConceptEdge(
                        source_concept_id=src,
                        target_concept_id=tgt,
                        edge_type=e.get("edge_type", "prerequisite"),
                        weight=float(e.get("weight", 1.0)),
                    )
                )

        kept_edges, removed = break_prerequisite_cycles(raw_edges)
        for ke in kept_edges:
            self.conn.execute(
                """
                INSERT OR IGNORE INTO concept_edges
                (id, space_id, source_concept_id, target_concept_id, edge_type, weight, evidence_source)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id("edge"),
                    space_id,
                    ke.source_concept_id,
                    ke.target_concept_id,
                    ke.edge_type,
                    ke.weight,
                    "extracted",
                ),
            )

        return self.get_outline(space_id), len(removed)

    def get_outline(self, space_id: str) -> dict:
        ch_rows = self.conn.execute(
            "SELECT * FROM chapters WHERE space_id = ? ORDER BY order_index",
            (space_id,),
        ).fetchall()
        con_rows = self.conn.execute(
            """
            SELECT c.*, cm.state, cm.understanding_score, cm.retrievability, cm.stability_days,
                   cm.independent_pass_count, cm.next_review_at
            FROM concepts c
            LEFT JOIN concept_mastery cm ON cm.concept_id = c.id
            WHERE c.space_id = ?
            ORDER BY c.rowid
            """,
            (space_id,),
        ).fetchall()
        edge_rows = self.conn.execute(
            "SELECT * FROM concept_edges WHERE space_id = ?",
            (space_id,),
        ).fetchall()
        section_rows = self.conn.execute(
            "SELECT * FROM document_sections WHERE space_id = ? ORDER BY order_index", (space_id,)
        ).fetchall()
        latest_material = self.conn.execute(
            """SELECT id, ingestion_status, total_pages, processed_pages, failed_pages,
                      failed_pages_json, scanned_pages_json, extracted_sections, warnings_json, quality_score
               FROM materials WHERE space_id = ? ORDER BY created_at DESC LIMIT 1""",
            (space_id,),
        ).fetchone()
        ingestion = None
        if latest_material:
            ingestion = {
                "material_id": latest_material["id"],
                "status": latest_material["ingestion_status"],
                "total_pages": int(latest_material["total_pages"] or 0),
                "processed_pages": int(latest_material["processed_pages"] or 0),
                "failed_pages": json.loads(latest_material["failed_pages_json"] or "[]"),
                "scanned_pages": json.loads(latest_material["scanned_pages_json"] or "[]"),
                "extracted_sections": int(latest_material["extracted_sections"] or 0),
                "chunk_count": int(self.conn.execute("SELECT COUNT(*) FROM material_chunks WHERE material_id = ?", (latest_material["id"],)).fetchone()[0]),
                "warnings": json.loads(latest_material["warnings_json"] or "[]"),
                "quality_score": float(latest_material["quality_score"] or 0),
            }
        return {
            "space_id": space_id,
            "chapters": [dict(r) for r in ch_rows],
            "sections": [dict(r) for r in section_rows],
            "concepts": [self._concept_row(r) for r in con_rows],
            "edges": [dict(r) for r in edge_rows],
            "ingestion": ingestion,
        }

    def get_concept(self, concept_id: str) -> dict | None:
        row = self.conn.execute(
            """
            SELECT c.*, cm.state, cm.understanding_score, cm.retrievability, cm.stability_days,
                   cm.difficulty, cm.independent_pass_count, cm.recent_error_streak,
                   cm.last_reviewed_at, cm.next_review_at
            FROM concepts c
            LEFT JOIN concept_mastery cm ON cm.concept_id = c.id
            WHERE c.id = ?
            """,
            (concept_id,),
        ).fetchone()
        if not row:
            return None
        data = self._concept_row(row)
        data["space_id"] = row["space_id"]
        data["difficulty"] = float(row["difficulty"] if row["difficulty"] is not None else 5.0)
        data["recent_error_streak"] = int(row["recent_error_streak"] or 0)
        data["last_reviewed_at"] = row["last_reviewed_at"]
        return data

    def get_mastery_map(self, space_id: str) -> dict[str, ConceptMasteryRecord]:
        rows = self.conn.execute(
            """
            SELECT c.id AS cid, cm.*,
                   (SELECT COUNT(*) FROM student_responses sr WHERE sr.concept_id = c.id) AS attempt_count
            FROM concepts c
            JOIN concept_mastery cm ON cm.concept_id = c.id
            WHERE c.space_id = ?
            """,
            (space_id,),
        ).fetchall()
        out: dict[str, ConceptMasteryRecord] = {}
        for r in rows:
            out[r["cid"]] = ConceptMasteryRecord(
                concept_id=r["cid"],
                state=r["state"],
                understanding_score=float(r["understanding_score"]),
                stability_days=float(r["stability_days"]),
                difficulty=float(r["difficulty"]),
                retrievability=float(r["retrievability"]),
                independent_pass_count=int(r["independent_pass_count"]),
                recent_error_streak=int(r["recent_error_streak"]),
                attempt_count=int(r["attempt_count"]),
                last_reviewed_at=parse_iso(r["last_reviewed_at"]),
                next_review_at=parse_iso(r["next_review_at"]),
            )
        return out

    def save_mastery(self, rec: ConceptMasteryRecord) -> None:
        self.conn.execute(
            """
            UPDATE concept_mastery
            SET state = ?, understanding_score = ?, stability_days = ?, difficulty = ?,
                retrievability = ?, independent_pass_count = ?, recent_error_streak = ?,
                last_reviewed_at = ?, next_review_at = ?
            WHERE concept_id = ?
            """,
            (
                rec.state,
                rec.understanding_score,
                rec.stability_days,
                rec.difficulty,
                rec.retrievability,
                rec.independent_pass_count,
                rec.recent_error_streak,
                rec.last_reviewed_at.isoformat() if rec.last_reviewed_at else None,
                rec.next_review_at.isoformat() if rec.next_review_at else None,
                rec.concept_id,
            ),
        )

    def get_space_edges(self, space_id: str) -> list[ConceptEdge]:
        rows = self.conn.execute(
            "SELECT source_concept_id, target_concept_id, edge_type, weight FROM concept_edges WHERE space_id = ?",
            (space_id,),
        ).fetchall()
        return [
            ConceptEdge(
                source_concept_id=r["source_concept_id"],
                target_concept_id=r["target_concept_id"],
                edge_type=r["edge_type"],
                weight=float(r["weight"]),
            )
            for r in rows
        ]

    @staticmethod
    def _concept_row(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "chapter_id": row["chapter_id"],
            "section_id": row["section_id"],
            "parent_concept_id": row["parent_concept_id"],
            "name": row["name"],
            "summary": row["summary"],
            "page_start": row["page_start"],
            "page_end": row["page_end"],
            "source_chunk_ids": json.loads(row["source_chunk_ids_json"] or "[]"),
            "concept_type": row["concept_type"],
            "difficulty_prior": float(row["difficulty_prior"]),
            "is_approved": bool(row["is_approved"]),
            "state": row["state"] or "not_explored",
            "understanding_score": float(row["understanding_score"] or 0.0),
            "retrievability": float(row["retrievability"] or 0.0),
            "stability_days": float(row["stability_days"] or 0.0),
            "independent_pass_count": int(row["independent_pass_count"] or 0),
            "next_review_at": row["next_review_at"],
        }

    # ── Studio Artifacts & Technique Stats ─────────────────────────────────────
    def save_artifact(
        self,
        *,
        concept_id: str,
        technique: str,
        theme: str,
        complexity: str,
        payload: dict,
        validation_status: str,
    ) -> dict:
        aid = new_id("art")
        now = utc_now_iso()
        self.conn.execute(
            """
            INSERT INTO generated_artifacts
            (id, concept_id, technique, theme, complexity, payload_json, validation_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (aid, concept_id, technique, theme, complexity, json.dumps(payload), validation_status, now),
        )
        return {
            "id": aid,
            "concept_id": concept_id,
            "technique": technique,
            "theme": theme,
            "complexity": complexity,
            "validation_status": validation_status,
            "payload": payload,
            "created_at": now,
        }

    def get_latest_artifact(self, concept_id: str) -> dict | None:
        row = self.conn.execute(
            """
            SELECT * FROM generated_artifacts
            WHERE concept_id = ?
            ORDER BY created_at DESC, rowid DESC
            LIMIT 1
            """,
            (concept_id,),
        ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "concept_id": row["concept_id"],
            "technique": row["technique"],
            "theme": row["theme"],
            "complexity": row["complexity"],
            "validation_status": row["validation_status"],
            "critic_notes": None,
            "payload": json.loads(row["payload_json"]),
            "created_at": row["created_at"],
        }

    def get_technique_stats(self, space_id: str) -> dict[Technique, TechniqueStatsRecord]:
        rows = self.conn.execute(
            "SELECT * FROM technique_stats WHERE space_id = ?",
            (space_id,),
        ).fetchall()
        return {
            r["technique"]: TechniqueStatsRecord(
                technique=r["technique"],
                attempts=int(r["attempts"]),
                subsequent_passes=int(r["subsequent_passes"]),
                rejections=int(r["rejections"]),
            )
            for r in rows
        }

    def record_technique_outcome(
        self,
        *,
        space_id: str,
        technique: str,
        attempted: bool = False,
        passed: bool = False,
        rejected: bool = False,
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO technique_stats (space_id, technique, attempts, subsequent_passes, rejections)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(space_id, technique) DO UPDATE SET
                attempts = attempts + excluded.attempts,
                subsequent_passes = subsequent_passes + excluded.subsequent_passes,
                rejections = rejections + excluded.rejections
            """,
            (
                space_id,
                technique,
                1 if attempted else 0,
                1 if passed else 0,
                1 if rejected else 0,
            ),
        )

    # ── Questions, Responses, Confusion Pairs & Debugger ───────────────────────
    def save_question(
        self,
        *,
        concept_id: str,
        question_type: str,
        prompt: str,
        options: list[str] | None,
        rubric: dict,
        is_unassisted: bool = True,
    ) -> dict:
        qid = new_id("q")
        now = utc_now_iso()
        self.conn.execute(
            """
            INSERT INTO questions (id, concept_id, question_type, prompt, options_json, rubric_json, is_unassisted, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                qid,
                concept_id,
                question_type,
                prompt,
                json.dumps(options) if options is not None else None,
                json.dumps(rubric),
                1 if is_unassisted else 0,
                now,
            ),
        )
        return {
            "id": qid,
            "concept_id": concept_id,
            "question_type": question_type,
            "prompt": prompt,
            "options": options,
            "rubric": rubric,
            "is_unassisted": is_unassisted,
            "created_at": now,
        }

    def get_question(self, question_id: str) -> dict | None:
        row = self.conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "concept_id": row["concept_id"],
            "question_type": row["question_type"],
            "prompt": row["prompt"],
            "options": json.loads(row["options_json"]) if row["options_json"] else None,
            "rubric": json.loads(row["rubric_json"]),
            "is_unassisted": bool(row["is_unassisted"]),
            "created_at": row["created_at"],
        }

    def get_recent_attempts(self, concept_id: str, limit: int = 10) -> list[AttemptEvidence]:
        rows = self.conn.execute(
            """
            SELECT sr.*, q.question_type, q.is_unassisted
            FROM student_responses sr
            JOIN questions q ON q.id = sr.question_id
            WHERE sr.concept_id = ?
            ORDER BY sr.created_at ASC
            LIMIT ?
            """,
            (concept_id, limit),
        ).fetchall()
        return [
            AttemptEvidence(
                response_id=r["id"],
                concept_id=r["concept_id"],
                question_type=r["question_type"],
                is_correct=bool(r["is_correct"]),
                score=float(r["score"]),
                confidence=r["confidence"],
                is_unassisted=bool(r["is_unassisted"]),
                technique_used_before=r["technique_used_before"],
                confused_with_concept_id=r["confused_with_concept_id"],
                semantic_error_hint=r["error_category"],
                created_at=parse_iso(r["created_at"]),
            )
            for r in rows
        ]

    def save_response(
        self,
        *,
        question_id: str,
        concept_id: str,
        technique_used_before: str | None,
        answer_text: str,
        confidence: str,
        is_correct: bool,
        score: float,
        error_category: ErrorCategory,
        confused_with_concept_id: str | None,
        feedback: dict,
        response_id: str | None = None,
    ) -> str:
        rid = response_id or new_id("resp")
        self.conn.execute(
            """
            INSERT INTO student_responses (
                id, question_id, concept_id, technique_used_before, answer_text,
                confidence, is_correct, score, error_category, confused_with_concept_id,
                feedback_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rid,
                question_id,
                concept_id,
                technique_used_before,
                answer_text,
                confidence,
                1 if is_correct else 0,
                float(score),
                error_category,
                confused_with_concept_id,
                json.dumps(feedback),
                utc_now_iso(),
            ),
        )
        return rid

    def upsert_confusion_pair(
        self,
        *,
        space_id: str,
        concept_id: str,
        confused_with_id: str,
        response_id: str,
    ) -> ConfusionPairRecord:
        a, b = canonical_pair(concept_id, confused_with_id)
        row = self.conn.execute(
            "SELECT * FROM confusion_pairs WHERE space_id = ? AND concept_a_id = ? AND concept_b_id = ?",
            (space_id, a, b),
        ).fetchone()
        existing = (
            ConfusionPairRecord(
                concept_a_id=row["concept_a_id"],
                concept_b_id=row["concept_b_id"],
                occurrence_count=int(row["occurrence_count"]),
                status=row["status"],
                evidence_ids=json.loads(row["evidence_json"]),
            )
            if row
            else None
        )
        updated = update_confusion_pair(
            existing,
            concept_id=concept_id,
            confused_with_id=confused_with_id,
            response_id=response_id,
        )
        now = utc_now_iso()
        if row is None:
            self.conn.execute(
                """
                INSERT INTO confusion_pairs
                (id, space_id, concept_a_id, concept_b_id, occurrence_count, status, evidence_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id("conf"),
                    space_id,
                    updated.concept_a_id,
                    updated.concept_b_id,
                    updated.occurrence_count,
                    updated.status,
                    json.dumps(updated.evidence_ids),
                    now,
                ),
            )
        else:
            self.conn.execute(
                """
                UPDATE confusion_pairs
                SET occurrence_count = ?, status = 'active', evidence_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (updated.occurrence_count, json.dumps(updated.evidence_ids), now, row["id"]),
            )
        # Ensure Knowledge Map also reflects the confusion link
        self.conn.execute(
            """
            INSERT OR IGNORE INTO concept_edges
            (id, space_id, source_concept_id, target_concept_id, edge_type, weight, evidence_source)
            VALUES (?, ?, ?, ?, 'often_confused_with', 1.0, 'debugger')
            """,
            (new_id("edge"), space_id, a, b),
        )
        return updated

    def resolve_confusion_pairs_for_concept(self, space_id: str, concept_id: str) -> None:
        self.conn.execute(
            """
            UPDATE confusion_pairs
            SET status = 'resolved', updated_at = ?
            WHERE space_id = ? AND (concept_a_id = ? OR concept_b_id = ?)
            """,
            (utc_now_iso(), space_id, concept_id, concept_id),
        )

    def has_active_confusion(self, space_id: str, concept_id: str) -> bool:
        row = self.conn.execute(
            """
            SELECT 1 FROM confusion_pairs
            WHERE space_id = ? AND status = 'active' AND occurrence_count >= 2
              AND (concept_a_id = ? OR concept_b_id = ?)
            LIMIT 1
            """,
            (space_id, concept_id, concept_id),
        ).fetchone()
        return row is not None

    def list_confusion_pairs(self, space_id: str) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT cp.*, ca.name AS concept_a_name, cb.name AS concept_b_name
            FROM confusion_pairs cp
            JOIN concepts ca ON ca.id = cp.concept_a_id
            JOIN concepts cb ON cb.id = cp.concept_b_id
            WHERE cp.space_id = ?
            ORDER BY cp.occurrence_count DESC
            """,
            (space_id,),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "concept_a_id": r["concept_a_id"],
                "concept_a_name": r["concept_a_name"],
                "concept_b_id": r["concept_b_id"],
                "concept_b_name": r["concept_b_name"],
                "occurrence_count": int(r["occurrence_count"]),
                "status": r["status"],
                "evidence_ids": json.loads(r["evidence_json"]),
            }
            for r in rows
        ]

    def save_debugger_intervention(
        self,
        *,
        space_id: str,
        concept_id: str,
        confused_with_concept_id: str | None,
        diagnosis_category: str,
        evidence_summary: str,
        recommended_technique: str,
        intervention_payload: dict,
        verification_question_id: str | None,
    ) -> dict:
        iid = new_id("dbg")
        now = utc_now_iso()
        self.conn.execute(
            """
            INSERT INTO debugger_interventions (
                id, space_id, concept_id, confused_with_concept_id, diagnosis_category,
                evidence_summary, recommended_technique, intervention_payload_json,
                verification_question_id, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?)
            """,
            (
                iid,
                space_id,
                concept_id,
                confused_with_concept_id,
                diagnosis_category,
                evidence_summary,
                recommended_technique,
                json.dumps(intervention_payload),
                verification_question_id,
                now,
            ),
        )
        return self.get_debugger_intervention(iid)

    def get_debugger_intervention(self, intervention_id: str) -> dict | None:
        r = self.conn.execute(
            """
            SELECT di.*, c.name AS concept_name, cw.name AS confused_with_name
            FROM debugger_interventions di
            JOIN concepts c ON c.id = di.concept_id
            LEFT JOIN concepts cw ON cw.id = di.confused_with_concept_id
            WHERE di.id = ?
            """,
            (intervention_id,),
        ).fetchone()
        if not r:
            return None
        q = self.get_question(r["verification_question_id"]) if r["verification_question_id"] else None
        return {
            "id": r["id"],
            "space_id": r["space_id"],
            "concept_id": r["concept_id"],
            "concept_name": r["concept_name"],
            "confused_with_concept_id": r["confused_with_concept_id"],
            "confused_with_name": r["confused_with_name"],
            "diagnosis_category": r["diagnosis_category"],
            "evidence_summary": r["evidence_summary"],
            "recommended_technique": r["recommended_technique"],
            "intervention_payload": json.loads(r["intervention_payload_json"]),
            "verification_question": q,
            "status": r["status"],
            "created_at": r["created_at"],
        }

    def list_active_interventions(self, space_id: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id FROM debugger_interventions WHERE space_id = ? AND status = 'open' ORDER BY created_at DESC",
            (space_id,),
        ).fetchall()
        return [self.get_debugger_intervention(r["id"]) for r in rows]

    def resolve_intervention(self, intervention_id: str) -> None:
        self.conn.execute(
            "UPDATE debugger_interventions SET status = 'verified_resolved' WHERE id = ?",
            (intervention_id,),
        )

    def list_calibration_history(self, space_id: str, limit: int = 20) -> list[dict]:
        rows = self.conn.execute(
            """
            SELECT sr.id, sr.confidence, sr.is_correct, sr.score, sr.error_category,
                   sr.created_at, c.name AS concept_name,
                   q.question_type, q.is_unassisted
            FROM student_responses sr
            JOIN concepts c ON c.id = sr.concept_id
            JOIN questions q ON q.id = sr.question_id
            WHERE c.space_id = ?
            ORDER BY sr.created_at DESC
            LIMIT ?
            """,
            (space_id, limit),
        ).fetchall()
        return [dict(r) for r in reversed(rows)]
