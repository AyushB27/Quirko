"""Deterministic fixtures for textbook extraction, provenance, and chunk quality."""

import fitz

from app.ai.ingestion import extract_document_from_bytes, ingest_material_and_extract_outline
from app.ai.provider import LocalFallbackAIProvider
from app.db.database import create_connection, init_db
from app.db.repository import QuirkoRepository
from app.ai.rag import build_source_chunks


def _pdf_bytes(*, scanned: bool = False, with_toc: bool = False) -> bytes:
    doc = fitz.open()
    for index, title in enumerate(("Chapter 1: Foundations", "Chapter 2: Operations"), start=1):
        page = doc.new_page()
        if not scanned:
            page.insert_text((60, 70), title, fontsize=18, fontname="helv")
            page.insert_text((60, 110), f"{index}.1 Meaningful Section", fontsize=14, fontname="helv")
            page.insert_textbox(
                (60, 140, 540, 740),
                "This paragraph explains the mechanism and preserves an accurate page reference. "
                "It also includes a list: first, validate input; second, process data; third, report results.",
            )
    if with_toc:
        doc.set_toc([[1, "Chapter 1: Foundations", 1], [2, "1.1 Core Architecture", 1], [1, "Chapter 2: Operations", 2]])
    return doc.tobytes()


def test_pdf_pages_toc_headings_and_page_provenance() -> None:
    document = extract_document_from_bytes(filename="book.pdf", data=_pdf_bytes(with_toc=True))
    assert document.total_pages == 2
    assert [entry["title"] for entry in document.toc] == ["Chapter 1: Foundations", "1.1 Core Architecture", "Chapter 2: Operations"]
    assert any(section.title == "Chapter 2: Operations" for section in document.sections)
    chunks = build_source_chunks(document)
    assert chunks
    assert {chunk.page_start for chunk in chunks} == {1, 2}
    assert all(len(chunk.content.split()) > 8 for chunk in chunks)


def test_scanned_pages_are_reported_not_silently_accepted() -> None:
    document = extract_document_from_bytes(filename="scanned.pdf", data=_pdf_bytes(scanned=True))
    assert document.scanned_pages == [1, 2]
    assert any("OCR" in warning for warning in document.warnings)


def test_outline_persists_sections_chunks_and_full_page_coverage() -> None:
    conn = create_connection(":memory:")
    init_db(conn)
    repo = QuirkoRepository(conn)
    repo.create_space(space_id="space_test", title="Book", subject="Computer Science")
    document = extract_document_from_bytes(filename="book.pdf", data=_pdf_bytes())
    outline, _ = ingest_material_and_extract_outline(
        repo=repo,
        ai=LocalFallbackAIProvider(),
        space_id="space_test",
        subject="Computer Science",
        title="Book",
        source_type="pdf",
        raw_text=document.raw_text,
        document=document,
    )
    assert outline["ingestion"]["total_pages"] == 2
    assert outline["ingestion"]["processed_pages"] == 2
    assert len(outline["sections"]) >= 4
    assert len(outline["concepts"]) >= 2
    assert all(concept["source_chunk_ids"] for concept in outline["concepts"])
    assert all(concept["page_start"] in (1, 2) for concept in outline["concepts"])
    second, _ = ingest_material_and_extract_outline(
        repo=repo,
        ai=LocalFallbackAIProvider(),
        space_id="space_test",
        subject="Computer Science",
        title="Book",
        source_type="pdf",
        raw_text=document.raw_text,
        document=document,
    )
    assert second["ingestion"]["material_id"] == outline["ingestion"]["material_id"]
