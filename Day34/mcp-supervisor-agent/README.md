# Day 34: MCP Supervisor Agent

This project builds on the Day 33 policy-lookup workflow and the earlier
MCP read/write examples. A deterministic supervisor coordinates specialist
agents that triage a computational-biology exception, investigate it using
retrieved P1 references, and propose a resolution. Database changes go through
an MCP action server and are executed only after a human approves a dry-run
preview.

## What it does

The main workflow is implemented in `src/p2_graph.py`:

1. **Triage** classifies an exception and estimates its severity.
2. **Investigation** retrieves relevant reference evidence from the P1 corpus
   and reports findings, possible causes, checks, citations, and limitations.
3. **Resolution** proposes `place_hold`, `request_documents`,
   `close_exception`, or `no_action`. Application checks prevent proposing
   closure unless the record is `RESOLVED` and the investigation evidence is
   not insufficient.
4. **Approval preview** calls the write MCP tool in dry-run mode. It does not
   change the database.
5. **Human review** pauses the graph for `approve`, `reject`, or
   `request_changes`. LangGraph persists the paused state in PostgreSQL.
6. **Execution** invokes the write tool only after approval. Rejection or
   `no_action` does not perform a write.
7. **Final report** summarizes triage, investigation, P1 citations, the
   proposal, human review, and execution result.

The supervisor routes between these stages deterministically, so an LLM cannot
skip the required review before a write. Action requests use idempotency keys
to make retries of the same logical action safe.

## Requirements

- Python 3.13 (the included Dockerfile uses `python:3.13-slim`)
- PostgreSQL with `pgvector` and the P1 document corpus tables populated for
  reference lookup
- A `biology_exceptions` table containing the exception to investigate
- PostgreSQL support tables and permissions for LangGraph checkpoints and MCP
  actions
- A Google Gemini API key

The exception seed in `sql/day28_biology_exceptions_seed.sql` contains
synthetic records. It does not populate the P1 reference corpus.

> **Check database compatibility before enabling writes.** The action server
> expects `public.biology_exceptions.id` and a `status` column that permits
> `ON_HOLD`; the included synthetic seed instead defines `exception_id` and a
> status constraint that does not include `ON_HOLD`. The action support schema
> also grants access to a table with an `id` column. Review and adapt the seed,
> schema, and action SQL to your database before running write actions. Do not
> assume the included seed is directly compatible with the write server.
>
> The current action-argument builder also sends `document_names` to
> `request_documents` (the server expects `documents`) and `reason` to
> `close_exception` (the server expects `resolution_note`). Align these
> arguments before using those two actions; `place_hold` uses the matching
> argument names.

## Configure environment

Create a private `.env` file in this directory:

```dotenv
GOOGLE_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-2.5-flash

# Used by P1 retrieval and LangGraph PostgreSQL checkpointing.
DATABASE_URL=postgresql://USER:PASSWORD@DATABASE_HOST:5432/vectordb

# Read-only connection used by the standalone biology-exceptions MCP server.
BIOLOGY_MCP_DATABASE_URL=postgresql://READ_ONLY_USER:PASSWORD@DATABASE_HOST:5432/vectordb

# Writer connection used by the exception-actions MCP server.
BIOLOGY_MCP_WRITE_DATABASE_URL=postgresql://WRITER_USER:PASSWORD@DATABASE_HOST:5432/vectordb

# Defaults used by the P1 embedding implementation.
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
```

The embedding dimension must match the P1 corpus schema and stored embeddings.
Use separate least-privilege database users where practical: the read-only MCP
server explicitly opens read-only transactions, while the action server needs
the grants required by its selected actions. The workflow's `DATABASE_URL`
also needs the permissions required to create LangGraph checkpoint tables on
the first run. Keep `.env` private; it is ignored by Git.

## Run the supervisor workflow

From this directory, create a virtual environment and install dependencies:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start a workflow with a real exception ID from your database:

```powershell
.\.venv\Scripts\python.exe -m src.run_p2 `
  --exception-id "105" `
  --exception-type "LOW_READ_QUALITY" `
  --status "INVESTIGATING"
```

The default exception ID, type, status, and observations in `run_p2.py` are
demonstration inputs; pass values that match your database and case. When a
write action is proposed, the process prints the approval payload and pauses.
Copy the printed thread ID, then resume with a human decision:

```powershell
.\.venv\Scripts\python.exe -m src.resume_p2 `
  --thread-id "p2-105-PASTE-THE-PRINTED-UUID-HERE" `
  --decision approve `
  --reviewer-id "reviewer-001" `
  --comment "Reviewed the preview."
```

Use `reject` or `request_changes` instead of `approve` as appropriate. A
revision request returns the workflow to the resolver; the next proposal
requires another review. The same PostgreSQL checkpoint database and thread ID
must be used when resuming.

To run the tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The workflow tests use in-memory checkpointing and fake agents/action clients;
they do not call Gemini or modify a database.

## Other examples

These are separate entry points and are not required to run the supervisor:

- `python -m src.run_investigator` — standalone P1 evidence investigation.
- `python -m src.run_mcp_langgraph_agent` — connects to the read-only
  exceptions MCP server, discovers tools, and runs a LangGraph agent.
- `python -m src.mcp_exception_actions_client` — discovers the write tools and
  sends dry-run previews.

Run them from this directory after configuring the relevant environment
variables and database access. The last example is preview-only as currently
written.

## Project layout

```text
src/
  p2_agents.py                       Triage, investigator, resolver, supervisor
  p2_state.py                        Shared LangGraph workflow state
  p2_graph.py                        Supervisor graph, approval, execution, report
  p2_action_client.py                MCP client and idempotent action arguments
  run_p2.py                          Start and checkpoint a P2 workflow
  resume_p2.py                       Resume a paused human review
  policy_lookup.py                   P1 reference lookup integration
  retrieval.py, repository.py, db.py P1 PostgreSQL retrieval
  biology_exceptions_mcp.py          Read-only exception MCP server
  biology_exception_actions_mcp.py   Exception write-action MCP server
  investigator_agent.py              Standalone P1 investigator example
  mcp_langgraph_agent.py             Read-only MCP/LangGraph example
sql/
  day28_biology_exceptions_seed.sql  Synthetic exception records
  schema.sql                         Action idempotency and document-request tables
tests/
  test_p2_graph.py                   Approval, rejection, and no-action tests
Dockerfile
requirements.txt
```

`sql/schema.sql` contains a placeholder password for the writer role. Review
and replace it, along with its grants and table assumptions, before applying
the script to any database.