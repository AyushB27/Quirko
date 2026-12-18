"""PDF/text extraction and bounded, source-grounded document ingestion."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import hashlib
import re
from statistics import median
from typing import Any

from app.ai.provider import AIProvider
from app.ai.rag import build_source_chunks, encode_embedding
from app.db.repository import QuirkoRepository, new_id


@dataclass
class ExtractedPage:
    page_number: int
    text: str
    blocks: list[dict[str, Any]] = field(default_factory=list)
    is_scanned: bool = False


@dataclass
class DocumentSection:
    title: str | None
    level: int
    page_start: int
    page_end: int
    paragraphs: list[tuple[int, str]]
    heading_path: tuple[str, ...] = ()

    @property
    def content(self) -> str:
        return "\n\n".join(text for _, text in self.paragraphs).strip()


@dataclass
class ExtractedDocument:
    raw_text: str
    pages: list[ExtractedPage]
    toc: list[dict[str, Any]]
    sections: list[DocumentSection]
    warnings: list[str]
    failed_pages: list[int]

    @property
    def total_pages(self) -> int:
        return len(self.pages)

    @property
    def scanned_pages(self) -> list[int]:
        return [page.page_number for page in self.pages if page.is_scanned]


_NUMBERED_HEADING = re.compile(r"^(?P<number>\d+(?:\.\d+){0,3})\s+(?P<title>\S.*)$")
_CHAPTER_HEADING = re.compile(
    r"^(?:chapter|unit|part|module|appendix)\s+(?:[\divx]+|[a-z])(?:\s*[:.-]\s*|\s+).+$",
    re.IGNORECASE,
)
_PART_HEADING = re.compile(r"^(?:part|unit)\s+[a-zivx\d]+(?:\s*[:.-].*)?$", re.IGNORECASE)


def _clean_line(value: str) -> str:
    return re.sub(r"\s+", " ", value.replace("\u00a0", " ")).strip()


def _normal_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _heading_level(text: str, *, font_size: float, bold: bool, body_size: float) -> int | None:
    """Numbering is authoritative; typography is supporting evidence only."""
    candidate = _clean_line(text)
    if not candidate or len(candidate) > 150 or len(candidate.split()) > 18:
        return None
    if candidate.endswith((".", ";", ",")):
        return None
    numbered = _NUMBERED_HEADING.match(candidate)
    if numbered:
        return min(3, numbered.group("number").count(".") + 1)
    if _CHAPTER_HEADING.match(candidate) or _PART_HEADING.match(candidate):
        return 1
    if bold and font_size >= max(body_size * 1.16, body_size + 1.0) and len(candidate.split()) <= 14:
        return 2
    return None


def _order_page_blocks(blocks: list[dict[str, Any]], page_width: float) -> list[dict[str, Any]]:
    """Order full-width blocks followed by left and right newspaper columns."""
    if len(blocks) < 4:
        return sorted(blocks, key=lambda item: (item["y0"], item["x0"]))
    full_width = [b for b in blocks if b["x1"] - b["x0"] >= page_width * 0.72]
    columns = [b for b in blocks if b not in full_width]
    if len(columns) < 4:
        return sorted(blocks, key=lambda item: (item["y0"], item["x0"]))
    left = [b for b in columns if (b["x0"] + b["x1"]) / 2 <= page_width / 2]
    right = [b for b in columns if b not in left]
    if len(left) < 2 or len(right) < 2:
        return sorted(blocks, key=lambda item: (item["y0"], item["x0"]))
    return (
        sorted(full_width, key=lambda item: (item["y0"], item["x0"]))
        + sorted(left, key=lambda item: (item["y0"], item["x0"]))
        + sorted(right, key=lambda item: (item["y0"], item["x0"]))
    )


def _page_blocks(page: Any, body_size: float) -> list[dict[str, Any]]:
    payload = page.get_text("dict", sort=False)
    blocks: list[dict[str, Any]] = []
    for raw in payload.get("blocks", []):
        if raw.get("type") != 0:
            continue
        spans = [span for line in raw.get("lines", []) for span in line.get("spans", [])]
        text = "\n".join(
            _clean_line("".join(span.get("text", "") for span in line.get("spans", [])))
            for line in raw.get("lines", [])
        ).strip()
        if not text:
            continue
        size = max((float(span.get("size", body_size)) for span in spans), default=body_size)
        bold = any("bold" in str(span.get("font", "")).lower() for span in spans)
        blocks.append(
            {
                "text": text,
                "x0": float(raw["bbox"][0]),
                "y0": float(raw["bbox"][1]),
                "x1": float(raw["bbox"][2]),
                "y1": float(raw["bbox"][3]),
                "font_size": size,
                "bold": bold,
                "heading_level": _heading_level(text, font_size=size, bold=bold, body_size=body_size),
            }
        )
    return blocks


def _toc_entries(doc: Any) -> list[dict[str, Any]]:
    try:
        raw_toc = doc.get_toc(simple=True) or []
    except Exception:
        return []
    return [
        {"level": int(level), "title": _clean_line(str(title)), "page": int(page)}
        for level, title, page, *rest in raw_toc
        if str(title).strip()
    ]


def _sections_from_toc(pages: list[ExtractedPage], toc: list[dict[str, Any]]) -> list[DocumentSection]:
    """Use the embedded TOC as the authoritative outline when layout text is sparse."""
    out: list[DocumentSection] = []
    for idx, entry in enumerate(toc):
        start = max(1, min(entry["page"], len(pages)))
        next_page = toc[idx + 1]["page"] if idx + 1 < len(toc) else len(pages) + 1
        end = max(start, min(len(pages), next_page - 1))
        paragraphs = [(page.page_number, page.text) for page in pages[start - 1 : end] if page.text.strip()]
        out.append(
            DocumentSection(
                title=entry["title"],
                level=min(3, max(1, entry["level"])),
                page_start=start,
                page_end=end,
                paragraphs=paragraphs,
                heading_path=(entry["title"],),
            )
        )
    return out


def _extract_pdf(data: bytes) -> ExtractedDocument:
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise RuntimeError(
            "PyMuPDF (pymupdf) is required for PDF extraction. Install it or paste text directly."
        ) from exc
    doc = fitz.open(stream=data, filetype="pdf")
    all_sizes: list[float] = []
    for page in doc:
        try:
            payload = page.get_text("dict", sort=False)
            all_sizes.extend(
                float(span.get("size", 0))
                for block in payload.get("blocks", [])
                if block.get("type") == 0
                for line in block.get("lines", [])
                for span in line.get("spans", [])
                if float(span.get("size", 0)) > 0
            )
        except Exception:
            continue
    body_size = median(all_sizes) if all_sizes else 10.0
    pages: list[ExtractedPage] = []
    failed_pages: list[int] = []
    warnings: list[str] = []
    for index, page in enumerate(doc):
        page_number = index + 1
        try:
            blocks = _page_blocks(page, body_size)
            pages.append(ExtractedPage(page_number, "\n\n".join(b["text"] for b in blocks), blocks, not bool(blocks)))
        except Exception as exc:
            failed_pages.append(page_number)
            pages.append(ExtractedPage(page_number, "", [], True))
            warnings.append(f"Page {page_number} could not be text-extracted: {type(exc).__name__}.")

    # Remove repeated running headers/footers without removing meaningful
    # headings from the body.  PyMuPDF page sizes vary, so use block position
    # relative to the page's media box when available.
    repeated: Counter[str] = Counter()
    page_count = max(len(pages), 1)
    for page_obj, page in zip(doc, pages):
        height = float(page_obj.rect.height)
        for block in page.blocks:
            if block["y0"] < height * 0.13 or block["y1"] > height * 0.87:
                for line in block["text"].splitlines():
                    key = _normal_key(line)
                    if key and len(key.split()) <= 12:
                        repeated[key] += 1
    repeated_noise = {key for key, count in repeated.items() if count >= max(3, int(page_count * 0.2))}
    for page in pages:
        for block in page.blocks:
            block["text"] = "\n".join(
                line for line in block["text"].splitlines() if _normal_key(line) not in repeated_noise
            ).strip()
        page.blocks = [block for block in page.blocks if block["text"]]
        page.text = "\n\n".join(block["text"] for block in page.blocks)

    sections: list[DocumentSection] = []
    path: list[str] = []
    current: DocumentSection | None = None
    for page in pages:
        page_width = max((block["x1"] for block in page.blocks), default=612.0) + 1
        for block in _order_page_blocks(page.blocks, page_width):
            text = block["text"].strip()
            if not text:
                continue
            level = block.get("heading_level")
            if level:
                path = path[: level - 1]
                path.append(text)
                current = DocumentSection(text, level, page.page_number, page.page_number, [], tuple(path))
                sections.append(current)
            elif current is None:
                current = DocumentSection(None, 1, page.page_number, page.page_number, [], ())
                sections.append(current)
                current.paragraphs.append((page.page_number, text))
            else:
                current.page_end = page.page_number
                current.paragraphs.append((page.page_number, text))

    toc = _toc_entries(doc)
    if toc and (not sections or sum(1 for section in sections if section.title) < 2):
        sections = _sections_from_toc(pages, toc)
    if not toc:
        warnings.append("No embedded PDF table of contents was available; layout headings were used.")
    scanned = [page.page_number for page in pages if page.is_scanned]
    if scanned:
        warnings.append(
            f"{len(scanned)} page(s) contain no extractable text and may require OCR: "
            + ", ".join(map(str, scanned[:20])) + ("…" if len(scanned) > 20 else "")
        )
    raw_text = "\n\n".join(f"[Page {page.page_number}]\n{page.text}" for page in pages if page.text.strip()).strip()
    return ExtractedDocument(raw_text, pages, toc, sections, warnings, failed_pages)


def _sections_from_plain_text(text: str) -> list[DocumentSection]:
    lines = text.replace("\r\n", "\n").splitlines()
    sections: list[DocumentSection] = []
    current: DocumentSection | None = None
    path: list[str] = []
    for line in lines:
        value = line.strip()
        if not value:
            continue
        level: int | None = None
        title = value
        if value.startswith("#"):
            level = min(3, len(value) - len(value.lstrip("#")))
            title = value.lstrip("# ").rstrip(":")
        else:
            match = _NUMBERED_HEADING.match(value)
            if match and len(value) <= 150:
                level = min(3, match.group("number").count(".") + 1)
        if level:
            path = path[: level - 1] + [title]
            current = DocumentSection(title, level, 1, 1, [], tuple(path))
            sections.append(current)
        else:
            if current is None:
                current = DocumentSection(None, 1, 1, 1, [], ())
                sections.append(current)
            current.paragraphs.append((1, value))
    return sections or [DocumentSection(None, 1, 1, 1, [(1, text)], ())]


def extract_document_from_bytes(*, filename: str, data: bytes) -> ExtractedDocument:
    if filename.lower().endswith(".pdf"):
        return _extract_pdf(data)
    text = data.decode("utf-8", errors="replace").strip()
    return ExtractedDocument(text, [ExtractedPage(1, text)], [], _sections_from_plain_text(text), [], [])


def extract_text_from_bytes(*, filename: str, data: bytes) -> str:
    """Backward-compatible text-only extraction wrapper."""
    return extract_document_from_bytes(filename=filename, data=data).raw_text


def _token_set(value: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]{3,}", value.lower())}


def _concept_type(summary: str) -> str:
    lower = summary.lower()
    if any(word in lower for word in ("step", "procedure", "algorithm", "first", "then")):
        return "procedure"
    if any(word in lower for word in ("compare", "versus", "unlike", "whereas", "difference")):
        return "comparative"
    if any(word in lower for word in ("following", "types", "categories", "consists of")):
        return "ordered_list"
    return "abstract_mechanism"


def _summary(content: str) -> str:
    clean = re.sub(r"\s+", " ", content).strip()
    return " ".join(re.split(r"(?<=[.!?])\s+", clean)[:2])[:500].strip() or clean[:500]


def _grounded_ai_concepts(*, ai: AIProvider, chapter_title: str, chapter_text: str, subject: str, warnings: list[str]) -> list[dict[str, Any]]:
    if len(chapter_text.strip()) < 80:
        return []
    try:
        result = ai.generate_json(
            task="extract_outline",
            system_instruction=(
                "Extract only meaningful study concepts from this one chapter. Return JSON with "
                "chapters and concepts ({chapter_title,name,summary,concept_type}). Every name and "
                "summary must be directly supported by the supplied chapter text. Do not return "
                "single words, fragments, generic placeholders, or concepts from other chapters."
            ),
            prompt=f"Subject: {subject}\nChapter: {chapter_title}\n\nChapter source:\n{chapter_text[:14000]}",
            context={"raw_text": chapter_text, "subject": subject},
            temperature=0.1,
        )
    except Exception as exc:
        warnings.append(f"AI refinement skipped for '{chapter_title}': {type(exc).__name__}.")
        return []
    chapter_tokens = _token_set(chapter_text)
    accepted: list[dict[str, Any]] = []
    for item in result.get("concepts", []) if isinstance(result, dict) else []:
        if not isinstance(item, dict):
            continue
        name = re.sub(r"\s+", " ", str(item.get("name") or "")).strip(" .:-")
        summary = re.sub(r"\s+", " ", str(item.get("summary") or "")).strip()
        if len(name) < 4 or not _token_set(name) or len(summary) < 30:
            continue
        if not (_token_set(name) & chapter_tokens) or len(_token_set(summary) & chapter_tokens) < 2:
            continue
        ctype = item.get("concept_type")
        accepted.append({
            "chapter_title": chapter_title,
            "name": name,
            "summary": summary[:500],
            "concept_type": ctype if ctype in {"abstract_mechanism", "ordered_list", "comparative", "procedure"} else _concept_type(summary),
        })
    if getattr(ai, "last_used_fallback", False):
        warnings.append(f"AI refinement for '{chapter_title}' used the local deterministic fallback.")
    return accepted


def ingest_material_and_extract_outline(
    *, repo: QuirkoRepository, ai: AIProvider, space_id: str, subject: str, title: str,
    source_type: str, raw_text: str, document: ExtractedDocument | None = None,
) -> tuple[dict, int]:
    """Persist source pages/chunks, build a bounded outline, and report quality."""
    document = document or ExtractedDocument(raw_text, [ExtractedPage(1, raw_text)], [], _sections_from_plain_text(raw_text), [], [])
    source_hash = hashlib.sha256(document.raw_text.encode("utf-8")).hexdigest()
    existing = repo.get_completed_material_by_hash(space_id=space_id, title=title, source_hash=source_hash)
    if existing:
        outline = repo.get_outline(space_id)
        outline["ingestion"] = existing
        return outline, 0
    material_id = new_id("mat")
    source_chunks = build_source_chunks(document, id_prefix=material_id)
    chunk_texts = [f"{chunk.heading_path_text}\n{chunk.content}".strip() for chunk in source_chunks]
    embeddings = ai.embed_texts(chunk_texts) if chunk_texts else []
    packed_chunks = [
        (chunk.chunk_id, chunk.heading, chunk.content, encode_embedding(embeddings[idx] if idx < len(embeddings) else None), chunk.page_start,
         chunk.page_end, chunk.heading_path_text, chunk.section_level, chunk.source_block_ids)
        for idx, chunk in enumerate(source_chunks)
    ]
    material_id = repo.save_material_with_chunks(
        material_id=material_id, space_id=space_id, title=title, source_type=source_type, raw_text=document.raw_text,
        chunks=packed_chunks, total_pages=document.total_pages,
        processed_pages=document.total_pages - len(document.failed_pages), failed_pages=len(document.failed_pages),
        failed_page_numbers=document.failed_pages, scanned_page_numbers=document.scanned_pages,
        extracted_sections=len(document.sections),
        warnings=document.warnings, source_hash=source_hash,
    )
    section_rows = []
    for idx, section in enumerate(document.sections):
        if section.title or section.content:
            section_rows.append({
                "title": section.title or "Introduction", "kind": "chapter" if section.level == 1 else "section" if section.level == 2 else "subsection",
                "parent_title": section.heading_path[-2] if len(section.heading_path) > 1 else None,
                "page_start": section.page_start, "page_end": section.page_end, "order_index": idx,
            })
    section_rows_saved = repo.replace_space_sections(space_id=space_id, material_id=material_id, sections=section_rows)
    title_to_section = {row["title"].lower(): row["id"] for row in section_rows_saved}
    chapter_titles: list[str] = []
    structural_by_chapter: dict[str, list[dict[str, Any]]] = {}
    for section in document.sections:
        if not section.content:
            continue
        chapter_title = section.heading_path[0] if section.heading_path else "Core Concepts"
        if chapter_title not in chapter_titles:
            chapter_titles.append(chapter_title)
        if len(_token_set(section.content)) < 4:
            continue
        has_child = any(other.heading_path[:1] == (chapter_title,) and len(other.heading_path) > len(section.heading_path) for other in document.sections)
        if section.level == 1 and has_child and re.match(r"^(chapter|unit|part|module)\b", section.title or "", re.I):
            continue
        matching_chunks = [
            chunk.chunk_id for chunk in source_chunks
            if chunk.page_end >= section.page_start and chunk.page_start <= section.page_end
            and (not section.title or section.title in chunk.heading_path)
        ]
        structural_by_chapter.setdefault(chapter_title, []).append({
            "chapter_title": chapter_title, "name": section.title or _summary(section.content).split(".")[0][:90],
            "summary": _summary(section.content), "concept_type": _concept_type(section.content),
            "section_id": title_to_section.get((section.title or "Introduction").lower()),
            "page_start": section.page_start, "page_end": section.page_end, "source_chunk_ids": matching_chunks,
        })

    concepts: list[dict[str, Any]] = []
    for chapter_title, items in structural_by_chapter.items():
        chapter_text = "\n\n".join(section.content for section in document.sections if section.heading_path and section.heading_path[0] == chapter_title)
        refined = _grounded_ai_concepts(ai=ai, chapter_title=chapter_title, chapter_text=chapter_text, subject=subject, warnings=document.warnings)
        by_name = {item["name"].lower(): item for item in items}
        for item in refined:
            existing = by_name.get(item["name"].lower())
            if existing:
                existing["summary"], existing["concept_type"] = item["summary"], item["concept_type"]
        concepts.extend(items)

    if not concepts and document.raw_text.strip():
        chapter = chapter_titles[0] if chapter_titles else "Core Concepts"
        concepts = [{"chapter_title": chapter, "name": f"{subject} Fundamentals", "summary": _summary(document.raw_text),
                     "concept_type": "abstract_mechanism", "page_start": 1, "page_end": document.total_pages,
                     "source_chunk_ids": [chunk.chunk_id for chunk in source_chunks[:3]]}]
        if not chapter_titles:
            chapter_titles = [chapter]
    if getattr(ai, "last_used_fallback", False):
        document.warnings.append("AI refinement used the local deterministic fallback; outline is structural and unverified.")
    if document.failed_pages:
        document.warnings.append("Ingestion completed with failed pages; outline coverage is incomplete.")
    repo.update_material_ingestion(
        material_id=material_id,
        warnings=document.warnings,
        extracted_sections=len(section_rows),
    )
    chapter_titles = chapter_titles or ["Core Concepts"]
    edges = [
        {"source_name": items[idx]["name"], "target_name": items[idx + 1]["name"], "edge_type": "prerequisite", "weight": 0.7}
        for items in structural_by_chapter.values() for idx in range(len(items) - 1)
    ]
    outline, removed = repo.replace_space_outline(space_id=space_id, chapters=chapter_titles, concepts=concepts, edges=edges)
    outline["ingestion"] = {
        "material_id": material_id, "status": "completed_with_warnings" if document.warnings else "completed",
        "total_pages": document.total_pages, "processed_pages": document.total_pages - len(document.failed_pages),
        "failed_pages": document.failed_pages, "scanned_pages": document.scanned_pages,
        "extracted_sections": len(section_rows), "chunk_count": len(source_chunks),
        "warnings": list(dict.fromkeys(document.warnings)),
        "quality_score": round(max(0.0, min(1.0, (document.total_pages - len(document.failed_pages)) / max(document.total_pages, 1))) * (1.0 if source_chunks else 0.0), 3),
    }
    return outline, removed
