import hashlib
import tempfile
from pathlib import Path

from src.ingestion.pdf_loader import (extract_pdf_pages, extract_pdf_metadata)
from src.ingestion.metadata import build_document_metadata

# Connect these imports to your existing project.
from src.database.repository import repository
from src.chunking import chunk_text
from src.embeddings import generate_embeddings

def calculate_sha256(file_path: str) -> str:
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(block)

    return sha256.hexdigest()

def prepare_chunks(pages: list[dict]) -> list[dict]:
    chunks = []

    for page in pages:
        page_chunks = chunk_text(page["content"])

        for section_index, content in enumerate(page_chunks):
            content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

            chunks.append({
                "content": content,
                "page_number": page["page_number"],
                "chunk_index": section_index,
                "content_hash": content_hash
            })

    return chunks

def ingest_pdf(file_path: str, source_key: str, metadata: dict) -> dict:
    version_hash = calculate_sha256(file_path)

    existing = repository.get_document_by_source_key(source_key)

    # Case 1: exact same version is already stored.
    if existing and existing["version_hash"] == version_hash:
        return {
            "status": "skipped",
            "reason": "Document version already ingested",
            "document_id": str(existing["id"]),
            "chunks_created": 0
        }

    # Parse the document.
    pages = extract_pdf_pages(file_path)
    pdf_metadata = extract_pdf_metadata(file_path)

    full_metadata = build_document_metadata(
        filename=metadata["filename"],
        pdf_metadata=pdf_metadata,
        source_url=metadata.get("source_url"),
        publisher=metadata.get("publisher"),
        document_type=metadata.get("document_type", "regulatory_guidance"),
        publication_date=metadata.get("publication_date"),
        effective_date=metadata.get("effective_date"),
        updated_date=metadata.get("updated_date")
    )
    full_metadata["version_hash"] = version_hash

    chunks = prepare_chunks(pages)

    if not chunks:
        raise ValueError("PDF produced zero chunks")

    # Generate embeddings in batches.
    texts = [chunk["content"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    if len(embeddings)!= len(chunks):
        raise ValueError("Embedding count does not match chunk count")

    for chunk ,embedding in zip(chunks, embeddings):
        chunk["embedding"] = embedding

     # Persist atomically.
    if existing:
        document_id = repository.replace_document_and_chunks(
            document_id=existing["id"],
            metadata=full_metadata,
            chunks=chunks
        )
        status="updated"
    else:
        document_id=repository.insert_document_and_chunks(
            source_key=source_key,
            metadata=full_metadata,
            chunks=chunks
        )
        status="ingested"

    return {
        "status": status,
        "document_id": document_id,
        "chunks_created": len(chunks),
        "version_hash": version_hash
    }