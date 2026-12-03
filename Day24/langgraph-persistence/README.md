# Day 24: LangGraph Persistence

This project demonstrates LangGraph state graphs, PostgreSQL-backed
checkpoints, resume behavior, and a tool-using Gemini agent.

## Project examples

- **`src.graph`** — a simple, in-memory RAG-style graph with retrieve,
  evidence-check, generate, and abstain nodes. Retrieval uses sample content;
  no database or Gemini call is made.
- **`src.persistence_demo`** — a PostgreSQL-checkpointed graph with a
  30-second work node. It can start a run or resume an interrupted run using
  the same LangGraph thread ID.
- **`src.react_agent`** — a Gemini tool-calling agent with PostgreSQL
  checkpointing. It exposes GC-content and reverse-complement tools and prints
  the saved state and checkpoint history.

## Requirements and configuration

- Docker Desktop using Linux containers, or a compatible Python 3.13
  environment.
- PostgreSQL reachable from the application, with permission to create the
  LangGraph checkpoint tables.
- A Gemini API key to run the tool-using agent.

Create a local `.env` in the project root:

```dotenv
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DB_NAME
GEMINI_API_KEY=your-gemini-api-key
LLM_MODEL=gemini-3.5-flash-lite
```

`LLM_MODEL` is optional; the agent defaults to
`gemini-3.5-flash-lite`. Keep `.env` private; it is excluded by `.gitignore`.
Inside a container, `localhost` means that container. If using the existing
`day9-postgre` database container, connect the application container to
`vector-database_default`; the hostname `day9-postgre` is resolvable on that
network.

## Build the Docker image

From the project directory in PowerShell:

```powershell
docker build -t langgraph .
```

The image installs the requirements and downloads spaCy's
`en_core_web_lg` model. The first build can take time and use significant
disk space due to PyTorch and model dependencies.

## Demonstrate PostgreSQL checkpoint and resume

The demo uses the fixed thread ID `crash-recovery-demo-001`. `start` runs a
prepare node followed by a 30-second operation. To demonstrate recovery,
interrupt the operation with Ctrl+C, then run `resume` with the same database
and thread ID. LangGraph can resume from the last saved node checkpoint; work
inside a node that did not finish may need to run again.

Run the start command:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  langgraph `
  python -m src.persistence_demo start
```

To resume an interrupted run, use the same command with `resume`:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  langgraph `
  python -m src.persistence_demo resume
```

The Docker network must be the one attached to the database container. If your
PostgreSQL service uses a different network or hostname, update
`DATABASE_URL` and `--network` accordingly.

## Run the graph without persistence

The sample RAG graph uses in-memory state and mock retrieved content:

```powershell
docker run --rm -it `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  langgraph `
  python -m src.graph
```

It routes to answer generation when retrieved content is present, otherwise
to the abstention node. This graph is a learning example, not connected to the
project's PostgreSQL retriever.

## Run the persistent Gemini tool agent

The agent connects to PostgreSQL for checkpointing and calls Gemini. Its
example question asks Gemini to calculate GC content:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  langgraph `
  python -m src.react_agent
```

To continue a conversation, call `run_agent` with the same `thread_id` and a
new question. Checkpoint state is stored in PostgreSQL and can be inspected
through the LangGraph state/history methods used in the example.

## Checkpoint behavior and operational notes

- `PostgresSaver.setup()` initializes the checkpointer tables. The database
  user needs the appropriate schema permissions.
- Reusing a thread ID accesses its saved conversation/checkpoint history.
  Choose distinct IDs for independent sessions.
- Checkpoints preserve graph state between node executions; they do not
  automatically snapshot Python process memory in the middle of a running
  node.
- The database is persistent outside the `--rm` application container, so
  removing the application container does not delete checkpoints.
- The persistence demo intentionally waits 30 seconds to make it possible to
  interrupt and observe resume behavior.