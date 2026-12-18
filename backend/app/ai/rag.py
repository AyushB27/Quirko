"""Token-aware, section-preserving chunks and hybrid RAG retrieval."""

from dataclasses import dataclass
import hashlib
import re

import numpy as np


@dataclass(frozen=True)
class SourceChunk:
    chunk_id: str
    heading: str | None
    heading_path: tuple[str, ...]
    content: str
    page_start: int
    page_end: int
    section_level: int
    source_block_ids: tuple[str, ...] = ()

    @property
    def heading_path_text(self) -> str:
        return " > ".join(self.heading_path)


@dataclass(frozen=True)
class ChunkCandidate:
    chunk_id: str
    heading: str | None
    content: str
    embedding_bytes: bytes | None
    page_start: int | None = None
    page_end: int | None = None
    heading_path: str | None = None


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    heading: str | None
    content: str
    score: float
    page_start: int | None = None
    page_end: int | None = None


def _words(text: str) -> list[str]:
    return re.findall(r"\S+", text)


def _normal_key(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def _split_long_paragraph(text: str, max_tokens: int) -> list[str]:
    words = _words(text)
    if len(words) <= max_tokens:
        return [text.strip()]
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    pieces: list[str] = []
    current: list[str] = []
    for sentence in sentences:
        sentence_words = _words(sentence)
        if current and len(current) + len(sentence_words) > max_tokens:
            pieces.append(" ".join(current).strip())
            current = []
        if len(sentence_words) > max_tokens:
            for start in range(0, len(sentence_words), max_tokens):
                pieces.append(" ".join(sentence_words[start : start + max_tokens]))
        else:
            current.extend(sentence_words)
    if current:
        pieces.append(" ".join(current).strip())
    return [piece for piece in pieces if piece]


def build_source_chunks(document: object, *, target_tokens: int = 700, overlap_tokens: int = 100, id_prefix: str = "") -> list[SourceChunk]:
    """Pack extracted paragraphs into 500–800-token-ish source chunks.

    A section is never mixed with a different section.  Overlap is taken from
    trailing paragraphs only, so it cannot create arbitrary word fragments.
    """
    chunks: list[SourceChunk] = []
    seen: set[str] = set()
    sections = getattr(document, "sections", [])
    for section_index, section in enumerate(sections):
        paragraphs: list[tuple[int, str]] = []
        for page_number, paragraph in getattr(section, "paragraphs", []):
            for piece in _split_long_paragraph(str(paragraph), target_tokens):
                if piece.strip():
                    paragraphs.append((int(page_number), piece.strip()))
        if not paragraphs:
            continue
        cursor = 0
        chunk_index = 0
        while cursor < len(paragraphs):
            group: list[tuple[int, str]] = []
            token_count = 0
            end = cursor
            while end < len(paragraphs):
                candidate_tokens = len(_words(paragraphs[end][1]))
                if group and token_count + candidate_tokens > target_tokens:
                    break
                group.append(paragraphs[end])
                token_count += candidate_tokens
                end += 1
            content = "\n\n".join(text for _, text in group).strip()
            normalized = _normal_key(content)
            page_key = f"{min(page for page, _ in group)}:{max(page for page, _ in group)}:{normalized}"
            if normalized and page_key not in seen:
                seen.add(page_key)
                digest = hashlib.sha256(f"{id_prefix}:{section_index}:{chunk_index}:{normalized}".encode()).hexdigest()[:12]
                chunks.append(
                    SourceChunk(
                        chunk_id=f"chk_{digest}",
                        heading=getattr(section, "title", None),
                        heading_path=tuple(getattr(section, "heading_path", ()) or ()),
                        content=content,
                        page_start=min(page for page, _ in group),
                        page_end=max(page for page, _ in group),
                        section_level=int(getattr(section, "level", 1)),
                    )
                )
            if end >= len(paragraphs):
                break
            overlap: list[tuple[int, str]] = []
            overlap_count = 0
            for item in reversed(group):
                item_tokens = len(_words(item[1]))
                if overlap and overlap_count + item_tokens > overlap_tokens:
                    break
                overlap.insert(0, item)
                overlap_count += item_tokens
            cursor = max(end - len(overlap), cursor + 1)
            chunk_index += 1
    return chunks


def chunk_text(text: str, *, max_chars: int = 3200, overlap_chars: int = 500) -> list[tuple[str | None, str]]:
    """Backward-compatible text chunker with strict heading detection.

    Existing seed data uses this function.  New PDF ingestion uses
    :func:`build_source_chunks`, which additionally keeps page provenance.
    """
    normalized = text.replace("\r\n", "\n").strip()
    if not normalized:
        return []
    heading_re = re.compile(r"^(?:#{1,4}\s+.+|(?:chapter|unit|part|module)\b.+|\d+(?:\.\d+){0,3}\s+\S.+)$", re.I)
    sections: list[tuple[str | None, str]] = []
    heading: str | None = None
    buffer: list[str] = []
    for line in normalized.splitlines():
        stripped = line.strip()
        if stripped and heading_re.match(stripped) and len(stripped) <= 150:
            if buffer:
                sections.append((heading, "\n".join(buffer).strip()))
                buffer = []
            heading = stripped.lstrip("# ").rstrip(":")
        elif stripped:
            buffer.append(stripped)
    if buffer:
        sections.append((heading, "\n".join(buffer).strip()))
    if not sections:
        sections = [(None, normalized)]
    output: list[tuple[str | None, str]] = []
    for section_heading, body in sections:
        if len(body) <= max_chars:
            output.append((section_heading, body))
            continue
        start = 0
        while start < len(body):
            end = min(len(body), start + max_chars)
            if end < len(body):
                split_at = max(body.rfind("\n\n", start + max_chars // 2, end), body.rfind(". ", start + max_chars // 2, end))
                if split_at >= start:
                    end = split_at + (2 if body[split_at : split_at + 2] == "\n\n" else 1)
            piece = body[start:end].strip()
            if piece:
                output.append((section_heading, piece))
            if end >= len(body):
                break
            start = max(end - overlap_chars, start + 1)
    return output


def encode_embedding(vector: list[float] | None) -> bytes | None:
    if not vector:
        return None
    return np.asarray(vector, dtype=np.float32).tobytes()


def decode_embedding(blob: bytes | None) -> np.ndarray | None:
    if not blob:
        return None
    return np.frombuffer(blob, dtype=np.float32)


def _lexical_overlap_score(query: str, text: str) -> float:
    q_tokens = {tok for tok in re.findall(r"[a-z0-9]{3,}", query.lower())}
    t_tokens = {tok for tok in re.findall(r"[a-z0-9]{3,}", text.lower())}
    return len(q_tokens & t_tokens) / max(len(q_tokens), 1) if q_tokens and t_tokens else 0.0


def retrieve_top_chunks(*, query_text: str, query_embedding: list[float] | None,
                        candidates: list[ChunkCandidate], top_k: int = 5) -> list[RetrievedChunk]:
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
        scored.append(RetrievedChunk(
            cand.chunk_id, cand.heading, cand.content, round(combined, 4),
            getattr(cand, "page_start", None), getattr(cand, "page_end", None),
        ))
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:top_k]
