"""Chunking and hybrid vector + lexical RAG retrieval helpers."""

from dataclasses import dataclass
import re

import numpy as np


@dataclass(frozen=True)
class ChunkCandidate:
    chunk_id: str
    heading: str | None
    content: str
    embedding_bytes: bytes | None


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    heading: str | None
    content: str
    score: float


def chunk_text(text: str, *, max_chars: int = 850, overlap_chars: int = 120) -> list[tuple[str | None, str]]:
    """Split raw academic material into section-aware chunks."""
    normalized = text.replace("\r\n", "\n").strip()
    if not normalized:
        return []

    lines = normalized.split("\n")
    sections: list[tuple[str | None, str]] = []
    current_heading: str | None = None
    buffer: list[str] = []

    heading_pattern = re.compile(r"^(#{1,4}\s+.+|[A-Z][A-Za-z0-9\s,&:-]{2,60}:?)$")

    for line in lines:
        stripped = line.strip()
        is_md_heading = stripped.startswith("#")
        is_short_title = (
            bool(stripped)
            and len(stripped) <= 65
            and not stripped.endswith(".")
            and heading_pattern.match(stripped) is not None
            and len(stripped.split()) <= 8
        )
        if is_md_heading or is_short_title:
            if buffer:
                body = "\n".join(buffer).strip()
                if body:
                    sections.append((current_heading, body))
                buffer = []
            current_heading = stripped.lstrip("# ").rstrip(":")
        else:
            buffer.append(line)

    if buffer:
        body = "\n".join(buffer).strip()
        if body:
            sections.append((current_heading, body))

    if not sections:
        sections = [(None, normalized)]

    chunks: list[tuple[str | None, str]] = []
    for heading, body in sections:
        if len(body) <= max_chars:
            chunks.append((heading, body))
            continue
        start = 0
        while start < len(body):
            end = min(len(body), start + max_chars)
            if end < len(body):
                split_at = body.rfind("\n", start + max_chars // 2, end)
                if split_at == -1:
                    split_at = body.rfind(". ", start + max_chars // 2, end)
                if split_at != -1:
                    end = split_at + 1
            piece = body[start:end].strip()
            if piece:
                chunks.append((heading, piece))
            if end >= len(body):
                break
            start = max(end - overlap_chars, start + 1)

    return chunks


def encode_embedding(vector: list[float] | None) -> bytes | None:
    """Serialize a float embedding into compact float32 bytes."""
    if not vector:
        return None
    arr = np.asarray(vector, dtype=np.float32)
    return arr.tobytes()


def decode_embedding(blob: bytes | None) -> np.ndarray | None:
    """Deserialize float32 bytes into a 1-D NumPy vector."""
    if not blob:
        return None
    return np.frombuffer(blob, dtype=np.float32)


def _lexical_overlap_score(query: str, text: str) -> float:
    q_tokens = {tok for tok in re.findall(r"[a-z0-9]{3,}", query.lower())}
    t_tokens = {tok for tok in re.findall(r"[a-z0-9]{3,}", text.lower())}
    if not q_tokens or not t_tokens:
        return 0.0
    return len(q_tokens & t_tokens) / max(len(q_tokens), 1)


def retrieve_top_chunks(
    *,
    query_text: str,
    query_embedding: list[float] | None,
    candidates: list[ChunkCandidate],
    top_k: int = 5,
) -> list[RetrievedChunk]:
    """Rank chunks using cosine similarity when embeddings exist, plus lexical fallback."""
    if not candidates:
        return []

    q_vec = np.asarray(query_embedding, dtype=np.float32) if query_embedding else None
    q_norm = float(np.linalg.norm(q_vec)) if q_vec is not None else 0.0

    scored: list[RetrievedChunk] = []
    for cand in candidates:
        lex_score = _lexical_overlap_score(query_text, f"{cand.heading or ''} {cand.content}")
        cos_score = 0.0
        c_vec = decode_embedding(cand.embedding_bytes)
        if q_vec is not None and q_norm > 0 and c_vec is not None and c_vec.shape == q_vec.shape:
            c_norm = float(np.linalg.norm(c_vec))
            if c_norm > 0:
                cos_score = float(np.dot(q_vec, c_vec) / (q_norm * c_norm))

        combined = 0.75 * max(0.0, cos_score) + 0.25 * lex_score if q_norm > 0 else lex_score
        scored.append(
            RetrievedChunk(
                chunk_id=cand.chunk_id,
                heading=cand.heading,
                content=cand.content,
                score=round(combined, 4),
            )
        )

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:top_k]
