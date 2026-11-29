# Day 15: RAG Evaluation

This project evaluates a Retrieval-Augmented Generation (RAG) pipeline against
a golden question set. It measures retrieval quality with Recall@K and Mean
Reciprocal Rank (MRR), and asks Gemini to score generated answers for
faithfulness and relevance.

## What the project does

For each question in the evaluation dataset, the pipeline:

1. Rewrites the question to improve retrieval.
2. Retrieves candidates with pgvector semantic search and PostgreSQL full-text
   search.
3. Combines rankings using Reciprocal Rank Fusion (RRF).
4. Reranks candidates using a Sentence Transformers CrossEncoder.
5. Generates an answer from the retrieved context using Gemini.
6. Scores the answer for faithfulness and relevance using Gemini.

The evaluation reports:

- **Recall@5**: fraction of relevant chunks found in the top five results.
- **MRR**: average reciprocal rank of the first relevant chunk.
- **Average faithfulness**: Gemini score from 1 to 5 for support in retrieved
  context.
- **Average relevance**: Gemini score from 1 to 5 for addressing the question.

## Project layout

```text
rag-evaluation/
  evaluation/
    answer_metrics.py       # Gemini-based answer scoring
    golden_dataset.json     # Questions and expected relevant chunk IDs
    retrieval_metrics.py    # Recall@K and reciprocal-rank metrics
    run_evaluation.py       # Evaluation entry point
  src/
    api/main.py             # FastAPI streaming chat route
    conversation/           # Streaming, conversation memory, citations, SSE
    advanced_retriever.py   # Query rewrite, hybrid search, fusion, reranking
    config.py               # Environment and retrieval settings
    embeddings.py           # Gemini embeddings
    hybrid_retriever.py     # PostgreSQL full-text search
    query_rewriter.py       # Search query rewriting
    reranker.py             # CrossEncoder reranking
    retriever.py            # pgvector semantic search
    rrf.py                  # Reciprocal Rank Fusion
  Dockerfile
  requirements.txt
```

The checked-in golden dataset currently contains 20 questions. Each record
includes a question ID, question, reference answer, relevant chunk IDs, source,
and page numbers.

## Requirements

- Python 3.13.
- PostgreSQL with the pgvector extension and the schema expected by the
  retrievers.
- Documents already ingested into the database. This project does not include
  a document-ingestion command.
- A Gemini API key with access to the configured embedding and generation
  models.
- Docker Desktop on Windows if Windows Application Control blocks PyTorch or
  another native dependency.

The retrieval code expects `document_chunks` to provide `id`, `document_id`,
`content`, `page_number`, `embedding`, and `search_vector`, and joins it to
`documents` for document titles and source URLs. Use the compatible database
setup and migration from the Day 13 project, and ensure the vector dimension
matches the configured embedding dimension.

## Configuration

Create a local `.env` file in the project root:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
DATABASE_URL=postgresql://appuser:your-password@day9-postgre:5432/vectordb
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
```

Do not commit `.env` or share its contents. When running inside Docker on the
same network as PostgreSQL, use the database container or service name in
`DATABASE_URL` (for example `day9-postgre`), not `localhost`. The example
assumes the database is attached to `vector-database_default`; adjust the
hostname and Docker network if your setup differs.

The CrossEncoder model and candidate limits are configured in
`src/config.py`. Its current defaults rerank up to 20 candidates and return the
top five.

## Run the evaluation

Run from the project root so `evaluation/golden_dataset.json` resolves
correctly.

### Windows with Docker

Windows Application Control may block PyTorch DLLs. Run the evaluation in a
Linux container rather than attempting to bypass that policy. In PowerShell:

```powershell
cd "C:\path\to\agentic-ai\Day15\rag-evaluation"

docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  python:3.13-slim `
  sh -c "pip install --no-cache-dir -r requirements.txt && python -m evaluation.run_evaluation"
```

This command installs the requirements and runs the evaluator in a temporary
container. Model downloads and dependency installation can take time and use
significant disk space. Evaluation invokes Gemini for query rewriting,
generation, and answer scoring, so it makes external API requests and may
consume quota.

### Local Python environment

If native dependencies are allowed to load on your Windows system:

```powershell
cd "C:\path\to\agentic-ai\Day15\rag-evaluation"
python -m pip install -r requirements.txt
python -m evaluation.run_evaluation
```

Use the same Python interpreter for installing dependencies and running the
module. `python -m evaluation.run_evaluation` must be run from this project
directory.

## Evaluation dataset

`evaluation/golden_dataset.json` is a JSON array. Each entry has this shape:

```json
{
  "question_id": "example-001",
  "question": "What does the source document say about this topic?",
  "reference_answer": "Expected answer for evaluation context.",
  "relevant_chunk_ids": ["chunk-id-1"],
  "source": "Source document name",
  "page_numbers": [1]
}
```

Update the relevant chunk IDs to match records in the database. Recall and MRR
compare these expected IDs with the IDs returned by retrieval.

## Streaming API

The same project also exposes a FastAPI chat endpoint:

- `POST /chat/stream` accepts a question and an optional conversation ID.
- The response streams Server-Sent Events for answer tokens, citations,
  completion, or an error.
- Conversation history is held in process memory and is lost when the API
  process restarts.

Start the API from the project root with:

```powershell
python -m uvicorn src.api.main:app --reload
```

Then open `http://127.0.0.1:8000/docs`. On Windows systems where PyTorch DLLs
are blocked, run the API in Docker as well.

## Current implementation caveat

The current evaluator expects retrieved chunks to contain `id` and `context`
in `evaluation/run_evaluation.py`. The retrievers currently return `chunk_id`
and `content`. Align those field names before expecting a complete evaluation
run; otherwise the evaluator will fail after retrieval. The intended mapping
is `chunk_id` for the retrieved ID and `content` for the context text.