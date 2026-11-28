# Day 13: Regulatory Document RAG API

A FastAPI service for ingesting regulatory PDF documents and answering
questions over the ingested content. The intended question-answering pipeline
rewrites the query, retrieves candidates with vector and PostgreSQL full-text
search, fuses the results with Reciprocal Rank Fusion (RRF), reranks them with
a Sentence Transformers CrossEncoder, and generates a cited answer with
Gemini.

## Features

- `POST /ingest` accepts a PDF and document metadata.
- PDF text is extracted page by page, chunked, and assigned a SHA-256 version
  hash.
- Gemini creates document embeddings using the configured embedding model and
  dimension.
- Document and chunk records are stored in PostgreSQL with pgvector.
- Re-uploading an unchanged source version is skipped; a changed version
  replaces the document's stored chunks.
- `POST /ask` uses the advanced retrieval pipeline and returns an answer with
  citations.
- `GET /health` reports service health.
- FastAPI exposes interactive API documentation at `/docs`.

## Request endpoints

### `GET /health`

Returns a simple health response:

```json
{
  "status": "healthy",
  "service": "regulatory-document-rag"
}
```

### `POST /ingest`

Submit a `multipart/form-data` request with:

| Field | Required | Description |
| --- | --- | --- |
| `file` | Yes | A PDF file. |
| `source_key` | Yes | Stable identifier used to detect updates to the same source. |
| `source_url` | No | URL of the source document. |
| `publisher` | No | Publishing organization. |
| `document_type` | No | Defaults to `regulatory_guidance`. |
| `publication_date` | No | ISO date, such as `2025-01-31`. |
| `effective_date` | No | ISO date. |
| `updated_date` | No | ISO date. |

The response reports whether the document was ingested, updated, or skipped,
along with its ID and number of chunks created.

### `POST /ask`

Send a JSON request:

```json
{
  "question": "What requirements apply to record retention?",
  "top_k": 5
}
```

`question` must contain 3–2000 characters. `top_k` defaults to 5 and must be
between 1 and 10. The response includes the question, answer, and citations.

## Project layout

```text
naive-rag/
  src/
    api/
      main.py              # FastAPI routes
      schemas.py           # Request and response models
    database/
      repository.py        # PostgreSQL document/chunk persistence
    ingestion/
      ingestion_service.py # Versioning, chunking, embedding, persistence
      metadata.py          # Document metadata assembly
      pdf_loader.py        # PDF text and metadata extraction
    advanced_retriever.py  # Query rewrite, hybrid search, fusion, reranking
    chunking.py            # Overlapping text chunks
    config.py              # Model and database settings
    embeddings.py          # Gemini document and query embeddings
    generator.py           # Gemini answer generation
    hybrid_retriever.py    # Vector and PostgreSQL full-text retrieval
    prompt.py              # Grounded answer-generation prompt
    query_rewriter.py      # Search-query rewriting
    reranker.py            # CrossEncoder reranking
    retriever.py           # Vector search
    rrf.py                 # Reciprocal Rank Fusion
  schema.sql               # Document table and chunk-table migration
  requirements.txt
```

## Requirements

- Python 3.13, or Docker Desktop on Windows.
- PostgreSQL with the pgvector extension.
- A Gemini API key with access to the configured embedding and generation
  models.
- A database containing the base `document_chunks` table with a vector column
  whose dimension matches `EMBEDDING_DIMENSION` (768 by default).

The Day13 `schema.sql` is a **migration**, not a complete database bootstrap:
it creates the `documents` table and adds document-ingestion metadata columns
to an existing `document_chunks` table. Create the database, enable pgvector,
and create the compatible base `document_chunks` table before applying this
migration. Apply it only when its new columns and table do not already exist.

## Configuration

Create a local `.env` file in the project root:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
DATABASE_URL=postgresql://appuser:your-password@localhost:5432/vectordb
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
```

Keep the real API key and database credentials private. Do not commit `.env`.
When the API runs inside Docker on the same Docker network as PostgreSQL, use
the database container/service name instead of `localhost`, for example
`day9-postgre`.

## Install and run

### Windows with Docker

Windows Application Control may block native DLLs used by packages such as
scikit-learn or psycopg. Running the API in a Linux container avoids those
Windows DLL loads.

Ensure PostgreSQL is running on the `vector-database_default` network and that
the `.env` database hostname resolves to the PostgreSQL container. From
PowerShell in the project directory:

```powershell
docker run --rm -it `
  -p 8001:8000 `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  python:3.13-slim `
  sh -c "pip install --no-cache-dir -r requirements.txt && uvicorn src.api.main:app --host 0.0.0.0 --port 8000"
```

Open the API docs at **http://127.0.0.1:8001/docs**. Port 8001 avoids conflict
with another service already using host port 8000.

The command installs packages into a temporary container. Because it uses
`--rm`, those packages are discarded when the container exits and will be
installed again next run. PyTorch and the CrossEncoder dependencies are large;
first-time installation and model loading can take time and disk space.

### Local Python environment

If Windows permits the native dependencies to load:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --reload --port 8001
```

Use `python -m pip` and `python -m uvicorn` rather than the standalone
executables if Windows Application Control blocks those launchers.

## Database migration

The migration expects PostgreSQL and pgvector to be available. Run it from
PowerShell in the project directory, substituting your container, username,
and database:

```powershell
Get-Content .\schema.sql | docker exec -i day9-postgre psql -U appuser -d vectordb
```

PowerShell uses a pipe to send SQL into `psql`; `< schema.sql` is not valid
PowerShell input redirection. Inspect the database before rerunning the
migration.

## Current implementation note

The project is still being integrated. Resolve these issues before expecting
the ingest and ask workflows to run end to end:

- The `/ask` route passes `top_k` to `advanced_search`, whose current function
  signature accepts only `question`. Align the route and function signatures.

These are source-code issues, not configuration steps. The documented API
contract describes the intended behavior; verify each route after addressing
the implementation gaps.

## Dependencies

See `requirements.txt` for the complete list, including FastAPI, Uvicorn,
python-multipart, pypdf, Psycopg, pgvector, Google Gen AI, Sentence
Transformers, and PyTorch.