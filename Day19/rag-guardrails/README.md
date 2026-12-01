# Day 19: Guardrails for a RAG Application

This project adds input and output guardrails to a computational-biology
Retrieval-Augmented Generation (RAG) application. The guardrail modules cover
PII redaction, heuristic prompt-injection detection, topic-scope checking, and
structured answer and citation validation.

> **Status:** The guardrail components and focused unit tests are present, but
> the RAG pipeline and streaming API currently have an output-contract
> mismatch. See [Known integration issue](#known-integration-issue) before
> relying on the API.

## Guardrails

- **PII redaction:** Microsoft Presidio detects configured entity types in
  user questions, retrieved text, and generated answers. The current entity
  list includes names, email addresses, phone numbers, credit-card numbers,
  IBANs, IP addresses, locations, and dates/times.
- **Prompt-injection detection:** a regular-expression heuristic flags a set
  of suspicious phrases in retrieved document text. It is a warning signal,
  not a complete detector or a guarantee that unflagged content is safe.
- **Scope checking:** a keyword allowlist limits questions to the configured
  computational-biology and bioinformatics topics. This is a simple lexical
  check and may reject relevant wording or accept unrelated text containing
  an allowed term.
- **Output and citation validation:** a Pydantic model restricts answer
  fields, removes duplicate citation IDs, rejects citations not found among
  retrieved chunks, redacts PII from the answer, and removes citations from
  refusals.

## Request flow

The intended pipeline is:

1. Redact PII from the question.
2. Reject questions outside the configured topic allowlist.
3. Retrieve and rerank document chunks.
4. Redact PII in retrieved content and check it for prompt-injection
   patterns.
5. Ask Gemini whether the retrieved evidence supports an answer.
6. Generate an answer and validate its structure and citations.
7. Return the answer as a Server-Sent Events (SSE) stream.

The project also includes hybrid vector/full-text retrieval, reciprocal-rank
fusion, CrossEncoder reranking, Gemini embeddings and generation, and
Langfuse tracing.

## Project layout

```text
rag-guardrails/
  src/
    api/                 # FastAPI route and request/response schemas
    conversation/        # Prompt construction and answer generation
    guardrails/
      injection_detector.py
      output_validator.py
      pii_redactor.py
      scope_checker.py
    rag_pipeline.py      # RAG and guardrail orchestration
    ...
  tests/
    test_guardrails.py   # Focused guardrail tests
  Dockerfile
  requirements.txt
```

## Requirements and configuration

- Docker Desktop using Linux containers, or a compatible Linux environment.
- A Gemini API key.
- PostgreSQL with `pgvector` and the tables and columns expected by the
  retrievers.
- Langfuse project credentials if using the API startup instrumentation.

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

The configuration reads `EMBEDDING_DIMENSION` (singular). Make sure it
matches the PostgreSQL vector column and the embeddings already stored there.
For self-hosted Langfuse, use its base URL. From a Docker container,
`localhost` refers to that container; use a reachable service name on a shared
Docker network or `host.docker.internal` for a service published on the host.
Keep `.env` private; it is excluded by `.gitignore`.

## Build and run with Docker

The image installs the Python dependencies and downloads spaCy's
`en_core_web_lg` model. PyTorch, Sentence Transformers, and the language model
make the initial build relatively large and potentially slow. In PowerShell,
from the project directory:

```powershell
docker build -t day19-rag-guardrails .
```

Run the API on port 8009. This example assumes PostgreSQL is reachable on the
`vector-database_default` network and `.env` contains the necessary
configuration:

```powershell
docker run --rm -it `
  -p 8009:8000 `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day19-rag-guardrails `
  python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

If Langfuse is on another Docker network, ensure the API container can reach
it (for example through a host-published port and `host.docker.internal`).
The app validates Langfuse authentication during startup, so a connection or
credential error prevents the API from starting.

The FastAPI docs are available at
[`http://127.0.0.1:8009/docs`](http://127.0.0.1:8009/docs). The route is
`POST /ask/stream`; its request body is:

```json
{
  "question": "What does the document say about genome sequencing?"
}
```

`question` must contain 3–2,000 characters. The schema also accepts `top_k`
(default 5, range 1–10); the current pipeline uses its configured retrieval
limit rather than forwarding this request value.

## Run the focused tests

After installing project dependencies and the spaCy model in a supported
environment, run from the project root:

```powershell
python -m pytest tests/test_guardrails.py
```

The tests cover PII redaction, injection-pattern detection, scope checks,
valid and invalid citations, and rejection of an empty answer. They do not
test the complete RAG request path.

## Known integration issue

The current `src.rag_pipeline.answer_question` returns dictionaries or a
Pydantic model, while `src.api.main` iterates its result as if it were a
sequence of answer tokens. On the successful path, the pipeline also passes
the generator returned by `stream_answer` to `validate_answer`, which expects
a structured dictionary. As a result, the `/ask/stream` endpoint is not
currently a verified end-to-end workflow. Align the generation, validation,
and response contracts before using the endpoint.

Also, injection detection currently records suspicious document IDs but does
not block or otherwise alter the generated answer. Treat the detector as
advisory until enforcement behavior is implemented and tested.

## Limitations

- The topic allowlist and injection patterns are heuristic and can produce
  false positives or false negatives.
- PII detection depends on Presidio recognizers and the installed spaCy
  model; validate it against the kinds of text and languages used by your
  application.
- PII redaction and citation validation are not substitutes for access
  control, data minimization, or human review.
- The project reads from an existing PostgreSQL database; it does not provide
  a document-ingestion endpoint.
- Traces may contain questions, retrieved document content, and generated
  answers. Review privacy requirements and Langfuse access controls before
  sending sensitive content to an observability service.