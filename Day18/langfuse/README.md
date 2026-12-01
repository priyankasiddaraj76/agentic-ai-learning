# Day 18: Langfuse Observability for RAG

This project extends a computational-biology Retrieval-Augmented Generation
(RAG) API with Langfuse tracing and Google GenAI instrumentation. It also
includes the question-generation and LLM-judge evaluation workflow.

## What it does

For each question, the RAG pipeline:

1. Rewrites the question to improve retrieval.
2. Searches PostgreSQL using vector similarity and full-text search.
3. Combines the result lists with Reciprocal Rank Fusion (RRF).
4. Reranks candidate chunks with a CrossEncoder.
5. Checks whether the retrieved evidence can answer the question.
6. Streams an answer from Gemini, or abstains when evidence is insufficient.

The FastAPI application initializes Langfuse and the Google GenAI
OpenInference instrumentor at startup. The pipeline records a request trace,
including retrieval and evidence-decision spans; Gemini calls are captured by
the instrumentor.

> **Trace data:** traces can include user questions, retrieved document text,
> and generated answers. Review your data-handling requirements and Langfuse
> access controls before using sensitive content.

## Project layout

```text
langfuse/
  src/
    api/                 # FastAPI streaming endpoint and request schemas
    conversation/        # Prompt construction and answer streaming
    config.py            # Gemini, database, embedding, and retrieval settings
    instrumentation.py   # Google GenAI OpenInference instrumentation
    observability.py     # Langfuse client and authentication check
    rag_pipeline.py      # RAG orchestration and Langfuse spans
    ...                  # Retrieval, reranking, and evidence checking
  evaluation/
    generate_questions.py  # Generate question candidates from stored chunks
    review_candidates.py   # Review candidates into the golden dataset
    run_judge.py           # Score samples with the LLM judge
    compare_judges.py      # Compare human labels with judge results
    ...
  Dockerfile
  requirements.txt
```

## Requirements and configuration

- Docker Desktop using Linux containers, or a compatible Linux environment.
- A Gemini API key.
- A reachable PostgreSQL database with `pgvector`, the `documents` and
  `document_chunks` tables, and the vector/full-text columns used by the
  retrievers.
- A Langfuse project and its public key, secret key, and base URL.

Create a local `.env` file in the project root:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DB_NAME
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
LANGFUSE_PUBLIC_KEY=your-langfuse-public-key
LANGFUSE_SECRET_KEY=your-langfuse-secret-key
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

Use your deployment's Langfuse URL if it is self-hosted. The code reads
`EMBEDDING_DIMENSION` (singular); a plural `EMBEDDING_DIMENSIONS` setting is
ignored. Ensure this dimension matches the database vector column and the
embeddings already stored there.

`src.config` and `src.observability` load `.env` before reading settings.
Keep `.env` private; it is excluded by `.gitignore`. When running in Docker,
`localhost` refers to the application container. Use a hostname reachable from
that container (for example, `host.docker.internal` for a host service, or the
service name on a shared Docker network).

## Build and run the API

The Dockerfile installs the Python dependencies. The source tree is mounted
when the container runs. From this project directory in PowerShell:

```powershell
docker build -t day18-langfuse .

docker run --rm -it `
  -p 8008:8000 `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day18-langfuse `
  python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

The image includes PyTorch and Sentence Transformers, so the first build can
take a while and use substantial disk space. If PostgreSQL or a self-hosted
Langfuse instance runs in Docker, make sure the API container can reach those
services through a shared network or published host ports.

Open the FastAPI documentation at
[`http://127.0.0.1:8008/docs`](http://127.0.0.1:8008/docs). The endpoint is
`POST /ask/stream`; it accepts a JSON body such as:

```json
{
  "question": "What does the document say about genome sequencing?"
}
```

The endpoint streams Server-Sent Events (`data:` records) and finishes with
`data: [DONE]`. Questions must be between 3 and 2,000 characters. Application
startup checks Langfuse authentication; invalid or missing Langfuse
credentials prevent instrumentation from initializing.

## Evaluation workflow

Run these commands from the project root in the built image. The bind mount
means generated JSON files are saved in the project directory.

Generate candidate questions from database chunks (requires database access
and a Gemini API key):

```powershell
docker run --rm -it `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day18-langfuse `
  python -m evaluation.generate_questions --limit 30
```

Optionally filter to an exact source name with `--source "source-name"`.
Review candidates interactively and append approved questions to
`evaluation/golden_dataset.json`:

```powershell
docker run --rm -it `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  day18-langfuse `
  python -m evaluation.review_candidates
```

Run the LLM judge on `evaluation/judge_samples.json`; it writes
`evaluation/judge_results.json`:

```powershell
docker run --rm -it `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day18-langfuse `
  python -m evaluation.run_judge
```

The judge scores faithfulness against retrieved context and correctness
against the reference answer, each on a 1–5 scale. Add human ratings to
`evaluation/human_labels.json` using matching `question_id` values, then
compare the scores:

```powershell
docker run --rm -it `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  day18-langfuse `
  python -m evaluation.compare_judges
```

`evaluation/abstention_metrics.py` contains helpers for abstention accuracy
and answerable coverage; there is no project-wide runner that aggregates
those metrics over the full dataset.

## Notes

- Gemini calls and question generation use the configured Gemini API key and
  may incur API usage.
- The RAG API reads from the existing PostgreSQL database; this project does
  not provide a document-ingestion endpoint.
- Human labels are independent references for comparison; review judge
  disagreements before using evaluation scores to make pipeline decisions.