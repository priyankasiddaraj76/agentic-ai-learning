# Day 16: Expanded RAG Evaluation

Day 16 extends the computational-biology RAG pipeline with evidence checking,
abstention evaluation, and tools for creating and reviewing evaluation
questions. The FastAPI endpoint streams answers only when retrieved context
passes the evidence check.

## RAG pipeline

For each question, the API:

1. Rewrites the question to improve search.
2. Retrieves candidates with pgvector semantic search and PostgreSQL
   full-text search.
3. Combines rankings with Reciprocal Rank Fusion (RRF).
4. Reranks candidates with a Sentence Transformers CrossEncoder.
5. Checks whether the retrieved text supports an answer.
6. Streams a Gemini answer when evidence is sufficient; otherwise returns
   `I don't know based on the documents available.`

The retrievers can return chunks without a matching `documents` row. In that
case, the chunk's `source` is used as the display title, if available.

## Project layout

```text
rag-evaluation-expanded/
  evaluation/
    abstention_metrics.py   # Abstention accuracy and answerable coverage
    add_unanswerable.py     # Adds unanswerable benchmark questions
    candidate_questions.json
    generate_questions.py   # Generates candidates from stored chunks
    golden_dataset.json     # Reviewed questions and expected behavior
    review_candidates.py    # Interactive human review
  src/
    api/
      main.py               # POST /ask/stream
      schemas.py            # API request and response models
    conversation/
      citations.py
      memory.py
      query_rewritter.py
      streaming_generator.py
    advanced_retriever.py   # Query rewrite, hybrid search, fusion, reranking
    config.py
    embeddings.py
    evidence_checker.py
    hybrid_retriever.py
    rag_pipeline.py
    reranker.py
    retriever.py
    rrf.py
  Dockerfile
  requirements.txt
```

There is no end-to-end evaluation runner in this project yet. The evaluation
folder contains dataset preparation and metric helpers.

## Requirements and database

- Python 3.13, or Docker Desktop on Windows.
- PostgreSQL with pgvector, full-text search support, and populated
  `document_chunks`.
- A Gemini API key with access to the configured embedding and generation
  models.

The retrievers use these `document_chunks` columns: `id`, `document_id`,
`content`, `source`, `page_number`, `embedding`, and `search_vector`. When a
matching `documents` row exists, its `title` and `source_url` provide
additional metadata. This project does not include PDF ingestion; load
documents using the Day 13 ingestion project or another compatible process.

## Configuration

Create a local `.env` file in the project root:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
DATABASE_URL=postgresql://appuser:your-password@day9-postgre:5432/vectordb
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
```

Keep `.env` private and out of Git. The variable is spelled
`EMBEDDING_DIMENSION` (singular). When running in Docker, use the PostgreSQL
container/service name in `DATABASE_URL`, not `localhost`. The sample assumes
the database is attached to `vector-database_default`; adjust the network and
host for your setup. The configured dimension must match the database vector
column.

## Run the API with Docker

Windows Application Control may block PyTorch DLLs. Docker runs the backend in
a Linux container. From PowerShell in the project directory:

```powershell
cd "C:\path\to\agentic-ai\Day16\rag-evaluation-expanded"

docker build -t day16-rag .

docker run --rm -it `
  -p 8006:8000 `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day16-rag `
  python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

The Dockerfile installs dependencies; the bind mount supplies the project
source. If host port 8006 is occupied, replace it with a free port in the
`-p HOST_PORT:8000` mapping.

Open the FastAPI documentation at
[`http://127.0.0.1:8006/docs`](http://127.0.0.1:8006/docs).

### Streaming endpoint

`POST /ask/stream` accepts a JSON body:

```json
{
  "question": "What does the document say about genome sequencing?"
}
```

The question must contain 3–2000 characters. The response is
`text/event-stream`, with answer text in `data:` records and `data: [DONE]`
when generation completes. The request schema also accepts `top_k`; the
retrieval pipeline currently uses the configured `FINAL_TOP_K`.

## Create and review evaluation questions

`evaluation/generate_questions.py` reads chunks from the configured database
and writes generated candidates to `evaluation/candidate_questions.json`.
From another PowerShell terminal in the project directory, after building the
image:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day16-rag `
  python -m evaluation.generate_questions --limit 30
```

Use `--source "exact-source-name"` to restrict generation to one document.
The default limit is 30 chunks. This calls Gemini and may consume API quota.

Review the generated candidates interactively:

```powershell
python -m evaluation.review_candidates
```

Approved records are appended to `evaluation/golden_dataset.json` and
renumbered. Review the dataset before using it as a benchmark.

The optional helper below appends ten unanswerable examples and renumbers the
dataset:

```powershell
python -m evaluation.add_unanswerable
```

It is append-only; running it repeatedly adds duplicates. Its current example
questions are not all aligned with the computational-biology corpus, so edit
them to match the evaluated documents before using them for benchmark results.

## Evaluation helpers

`evaluation/abstention_metrics.py` provides:

- **Abstention accuracy**: fraction of unanswerable questions for which the
  system abstains.
- **Answerable coverage**: fraction of answerable questions for which the
  system returns a non-abstention answer.

These are helper functions; the project does not currently run the full
dataset through the API or print aggregate scores automatically.

## Development checks

Compile the Python modules from the project root:

```powershell
python -m compileall src evaluation
```

On Windows, run the API and model-dependent checks in Docker if Application
Control blocks native Python dependencies.