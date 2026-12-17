"""Material extraction (PDF / text) and structured concept-outline ingestion."""

from app.ai.provider import AIProvider
from app.ai.rag import chunk_text, encode_embedding
from app.db.repository import QuirkoRepository


def extract_text_from_bytes(*, filename: str, data: bytes) -> str:
    """Extract UTF-8 text from plain text/markdown or PDF bytes via PyMuPDF."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        try:
            import fitz  # PyMuPDF
        except ImportError as exc:
            raise RuntimeError(
                "PyMuPDF (pymupdf) is required for PDF extraction. Install it or paste text directly."
            ) from exc
        doc = fitz.open(stream=data, filetype="pdf")
        pages = [page.get_text("text") for page in doc]
        return "\n\n".join(pages).strip()

    return data.decode("utf-8", errors="replace").strip()


def ingest_material_and_extract_outline(
    *,
    repo: QuirkoRepository,
    ai: AIProvider,
    space_id: str,
    subject: str,
    title: str,
    source_type: str,
    raw_text: str,
) -> tuple[dict, int]:
    """Chunk material, compute embeddings, extract concept DAG, and persist outline."""
    raw_chunks = chunk_text(raw_text)
    chunk_texts = [f"{h or ''}\n{c}".strip() for h, c in raw_chunks]
    embeddings = ai.embed_texts(chunk_texts) if chunk_texts else []

    packed_chunks: list[tuple[str | None, str, bytes | None]] = []
    for idx, (heading, content) in enumerate(raw_chunks):
        vec = embeddings[idx] if idx < len(embeddings) else None
        packed_chunks.append((heading, content, encode_embedding(vec)))

    repo.save_material_with_chunks(
        space_id=space_id,
        title=title,
        source_type=source_type,
        raw_text=raw_text,
        chunks=packed_chunks,
    )

    outline_json = ai.generate_json(
        task="extract_outline",
        system_instruction=(
            "You extract structured academic outlines. Return JSON with keys: "
            "'chapters' (list of chapter titles), 'concepts' (list of {chapter_title, name, "
            "summary, concept_type} where concept_type is one of abstract_mechanism, ordered_list, "
            "comparative, procedure), and 'edges' (list of {source_name, target_name, edge_type, weight} "
            "where edge_type is prerequisite, related, or often_confused_with). Do not create a node per sentence."
        ),
        prompt=(
            f"Subject: {subject}\nMaterial title: {title}\n\n"
            f"Extract the key concepts, chapters, prerequisite dependencies, and commonly confused pairs "
            f"from this study material:\n\n{raw_text[:12000]}"
        ),
        context={"raw_text": raw_text, "subject": subject},
        temperature=0.2,
    )

    chapters = outline_json.get("chapters") or ["Core Concepts"]
    concepts = outline_json.get("concepts") or []
    edges = outline_json.get("edges") or []
    return repo.replace_space_outline(
        space_id=space_id,
        chapters=chapters,
        concepts=concepts,
        edges=edges,
    )
