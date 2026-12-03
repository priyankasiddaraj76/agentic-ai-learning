# Day 25: Human-in-the-Loop Workflows with LangGraph

This project demonstrates pausing a LangGraph workflow for human review,
persisting the paused state in PostgreSQL, and resuming with an approval,
rejection, or edited input.

## Human review workflow

The primary example in `src.hitl_graph` proposes a GC-content calculation for
a DNA sequence:

1. Prepare an action containing the proposed tool and sequence.
2. Pause at a LangGraph interrupt and show the proposed action to a reviewer.
3. Resume with one of three decisions:
   - **Approve** the original sequence.
   - **Reject** the action without executing it.
   - **Edit** the sequence, then approve the edited value.
4. Execute the existing GC-content tool only after approval.

Edited sequences are uppercased and must be non-empty strings containing only
`A`, `C`, `G`, and `T`. The interrupt occurs before the side effect, so
resuming re-enters the review node and applies the supplied decision before
execution.

## Other examples

- `src.graph` runs a simple, in-memory RAG-style graph with mock retrieved
  content, evidence checking, generation, and an abstention branch. It does
  not use Gemini or PostgreSQL.
- `src.persistence_demo` demonstrates PostgreSQL checkpoints and resuming a
  long-running graph after interruption.
- `src.react_agent` demonstrates a Gemini agent with GC-content and
  reverse-complement tools, plus PostgreSQL-backed conversation state.

## Requirements and configuration

- Docker Desktop using Linux containers, or a compatible Python 3.13
  environment.
- PostgreSQL reachable from the application and permission to create the
  LangGraph checkpoint tables.
- A Gemini API key to run `src.react_agent`.

Create a local `.env` file in the project root:

```dotenv
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DB_NAME
GEMINI_API_KEY=your-gemini-api-key
LLM_MODEL=gemini-3.5-flash-lite
```

`LLM_MODEL` is optional; the agent defaults to
`gemini-3.5-flash-lite`. Keep `.env` private; it is excluded by `.gitignore`.
Inside a container, `localhost` refers to that container. If using the
`day9-postgre` database container, connect the application container to
`vector-database_default`; `day9-postgre` resolves on that Docker network.

## Build the Docker image

From the project directory in PowerShell:

```powershell
docker build -t day25-hitl .
```

The Dockerfile installs the project requirements and downloads spaCy's
`en_core_web_lg` model. The first build may take time and use substantial
disk space due to PyTorch and model dependencies.

## Run the human-in-the-loop demo

Start the workflow:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day25-hitl `
  python -m src.hitl_demo start
```

The program prints the proposed action and exits after saving the interrupt.
Resume it with **one** of these decisions, using the same database and
thread:

Approve the original sequence:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day25-hitl `
  python -m src.hitl_demo resume approve
```

Reject the action:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day25-hitl `
  python -m src.hitl_demo resume reject
```

Edit the sequence and approve it:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day25-hitl `
  python -m src.hitl_demo resume edit ACGTTAGC
```

Replace `vector-database_default` if PostgreSQL uses a different network, and
make sure `DATABASE_URL` uses a hostname reachable from that network. The
`--env-file .env` option passes the database URL into the container.

To inspect the stored state and pending interrupt before resuming, run the
same Docker command with `inspect` in place of `start`.

## Other run commands

Run the mock RAG graph without a database or API key:

```powershell
docker run --rm -it `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  day25-hitl `
  python -m src.graph
```

Run the PostgreSQL persistence demo:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day25-hitl `
  python -m src.persistence_demo start
```

Run the Gemini tool agent:

```powershell
docker run --rm -it `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  day25-hitl `
  python -m src.react_agent
```

## Tests

The focused HITL tests use an in-memory checkpointer and cover pause,
approval, rejection, and edited input. Install `pytest` in the active Python
environment if it is not already available, then run from the project root:

```powershell
python -m pip install pytest
python -m pytest tests/test_hitl_graph.py
```

## Persistence notes and limitations

- `PostgresSaver.setup()` initializes the checkpoint tables. The configured
  database user needs permission to create them.
- `src.hitl_demo` currently uses the fixed thread ID
  `hitl-gc-analysis-001`. Use a separate database or change the constant in
  `src/hitl_demo.py` before running independent review sessions; the current
  script does not honor its `HITL_THREAD_ID` environment-variable setting.
- Checkpoint state persists in PostgreSQL, not in the temporary application
  container. Removing a container started with `--rm` does not remove saved
  checkpoints.
- `src.graph` and `src.graph_nodes` use mock retrieval and extractive demo
  answers; they are learning examples rather than a production RAG pipeline.