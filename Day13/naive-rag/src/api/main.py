import logging
import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException

from src.api.schemas import (AskRequest, AskResponse, IngestResponse, Citation)
from src.ingestion.ingestion_service import ingest_pdf
from src.ingestion.pdf_loader import extract_pdf_metadata
from src.ingestion.metadata import build_document_metadata

from src.advanced_retriever import advanced_search
from src.generator import generate_answer

logger = logging.getLogger(__name__)

app = FastAPI(title="Regulatory Document RAG API", version="1.0.0")

@app.get("/health")
def health():
    return{
        "status": "healthy",
        "service": "regulatory-document-rag"
    }

@app.post("/ingest", response_model=IngestResponse)
def ingest(
    file: UploadFile = File(...),
    source_key: str = Form(...),
    source_url: str | None = Form(None),
    publisher: str | None = Form(None),
    document_type: str = Form("regulatory_guidance"),
    publication_date: str | None = Form(None),
    effective_date: str | None = Form(None),
    updated_date: str | None = Form(None)
):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    temp_path = None
    try:
        # Save the uploaded file temporarily.
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            temp_path = temp_file.name

            while True:
                block = file.file.read(1024 * 1024)
                if not block:
                    break
                temp_file.write(block)

        if os.path.getsize(temp_path) == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded PDF is empty"
            )

        metadata = {
            "filename": file.filename,
            "source_url": source_url,
            "publisher": publisher,
            "document_type": document_type,
            "publication_date": publication_date,
            "effective_date": effective_date,
            "updated_date": updated_date
        }

        result = ingest_pdf(file_path=temp_path, source_key=source_key, metadata=metadata)

        return IngestResponse(**result)

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        logger.exception("Document ingestion failed")
        raise HTTPException(
            status_code=500,
            detail="Document ingestion failed"
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    # Day 12: query rewrite -> hybrid search -> RRF -> reranking.
    chunks = advanced_search(request.question, top_k=request.top_k)

    if not chunks:
        return AskResponse(
            question=request.question,
            answer="I could not find relevant information in the ingested documents.",
            citations=[]
        )

    # Use your existing Gemini generation function.
    result = generate_answer(question=request.question, chunks=chunks)

    answer = result["answer"]
    citations = []

    # Build citations from the retrieved database records.
    retrieved_chunk_ids = {
        str(chunk["id"]) for chunk in chunks
    }

    for citation in result.get("citations", []):
        chunk_id = str(citation["chunk_id"])

        # Never accept a citation for an unretrieved chunk.
        if chunk_id not in retrieved_chunk_ids:
            continue

        citations.append(Citation(
            document_id=str(citation["document_id"]),
            title=citation["title"],
            page_number=int(citation["page_number"]),
            chunk_id=chunk_id
        ))

    return AskResponse(
        question=request.question,
        answer=answer,
        citations=citations
    )