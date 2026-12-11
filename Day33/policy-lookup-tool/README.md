# Day 33: Citation-Grounded Policy Lookup Tool

This project adds a LangChain tool to the existing PostgreSQL-backed RAG
retrieval pipeline and gives a LangGraph investigator a way to retrieve
supporting references while investigating computational-biology exceptions.
The lookup tool retrieves evidence; it does not change exception records or
create policy requirements.

## What it does

The `lookup_policy` tool:

1. Accepts a question and an optional result limit (`top_k`, from 1 to 10).
2. Uses the existing hybrid retriever to search a document corpus.
3. Combines vector and PostgreSQL full-text results using reciprocal rank
   fusion.
4. Returns non-empty evidence with its source, page, and chunk ID, or an
   explicit `no_evidence` result.

`InvestigatorAgent` uses this tool in a LangGraph tool-calling loop. The
investigator is instructed to distinguish retrieved facts from interpretation,
cite the returned metadata, and report when the corpus does not support an
answer. It does not update or resolve exceptions.

## Requirements

- Docker, or a compatible local Python environment
- PostgreSQL with the `pgvector` extension and the existing RAG document
  tables (`documents` and `document_chunks`)
- A populated document corpus with vector embeddings and full-text search
  vectors
- A Google Gemini API key
- Environment variables configured as described below

The lookup reads from the RAG corpus. The SQL files included here seed
synthetic exception examples and support separate exception-action examples;
they do not create or populate the RAG document corpus needed for lookup.

## Configure environment

Create a private `.env` file in this directory:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
DATABASE_URL=postgresql://READ_ONLY_USER:PASSWORD@DATABASE_HOST:5432/vectordb
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
```

Use the PostgreSQL hostname reachable from where the program runs. For Docker,
that is typically the database service name on the shared Docker network, not
`localhost`. Keep `.env` private and never commit API keys, passwords, or
connection strings.

The embedding settings shown are the defaults. The embedding dimension must
match the `document_chunks.embedding` column and the embeddings already stored
in the corpus.

The investigator's database access should be read-only. The policy lookup
queries `documents` and `document_chunks`; it does not need write access to
exception records.

## Run with Docker

Run these commands from this project directory in PowerShell. The example
assumes the PostgreSQL container is attached to the `vector-database_default`
network; use the actual network name for your setup.

```powershell
docker build -t policy-lookup-tool .

docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  policy-lookup-tool `
  python -m src.run_investigator
```

Rebuild the image after changing `requirements.txt` or the Dockerfile. The
bind mount makes the current project files available in the container; it
does not install Python dependencies into an already-built image.

## Run locally

From this directory, create and activate a virtual environment, install the
requirements, and run the investigator:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install -r requirements.txt
.\.venv312\Scripts\python.exe -m src.run_investigator
```

The sample invocation in `src/run_investigator.py` uses hard-coded exception
details. Edit those arguments to investigate a different case.

## Project files

```text
src/
  investigator_agent.py       LangGraph investigator
  policy_lookup.py            LangChain lookup tool and result normalization
  embeddings.py               Gemini retrieval-query embeddings
  retrieval.py                Vector, full-text, and hybrid retrieval
  repository.py               PostgreSQL document and chunk queries
  db.py                       PostgreSQL connection management
  run_investigator.py         Sample investigator entry point
sql/
  day28_biology_exceptions_seed.sql  Synthetic exception seed data
  schema.sql                        Separate exception-action support schema
Dockerfile
requirements.txt
```

Other MCP client and server scripts in `src/` are separate examples; they are
not part of the Day 33 policy-lookup execution path.

## Related database scripts

- `sql/day28_biology_exceptions_seed.sql` creates/upserts 200 deterministic,
  synthetic biology-exception records. It does not seed the policy document
  corpus.
- `sql/schema.sql` creates support tables and a writer role for separate
  exception-action examples. It is not required by the read-only investigator.
  Review and adapt its role/password and grants before running it as a database
  administrator.

The seed exception data is synthetic and contains no real participant data.