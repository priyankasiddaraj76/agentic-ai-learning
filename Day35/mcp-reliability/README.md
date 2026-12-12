# Day 35: MCP Workflow Reliability

This project extends the computational-biology MCP supervisor workflow with
reliability utilities and a PostgreSQL audit trail. It explores bounded retries
for transient failures, explicit outcomes for uncertain MCP calls, and
recording workflow and tool events alongside the existing approval-based
exception workflow.

## What it adds

- **Retry helper** (`src/p2_reliability.py`): `retry_async` applies a timeout,
  a configurable attempt limit, and exponential backoff to asynchronous
  operations. It retries connection errors, OS errors, and timeouts; other
  exceptions are propagated. It is a utility and is not automatically applied
  to every workflow call.
- **Audit trail** (`src/p2_audit.py`): inserts workflow and MCP tool-call
  events into PostgreSQL and can retrieve events chronologically by thread.
  Tool-call timeouts are recorded as `UNKNOWN`, since a write might have
  completed even when the caller did not receive an acknowledgement.
- **Workflow status fields** (`src/p2_state.py`): adds fields for workflow
  status, failure details, step limits, review limits, and agent outputs.
- **Audit schema** (`sql/day35_audit_trail.sql`): creates the audit-event table
  and indexes for thread, exception, and event-type lookups.

The workflow retains the Day 34 stages: triage, evidence-based investigation,
resolution proposal, dry-run preview, human approval, and then an approved MCP
write. The audit helper is designed to record tool-call starts and outcomes;
the retry helper should only be used around operations that are safe to retry.

## Reliability behavior

The graph audits both dry-run previews and approved MCP actions. MCP client
results are preserved in the workflow report, and audit events record the
start and outcome of each call. If the resolver proposes escalation, or the
workflow state contains a failure reason, the supervisor routes to the
escalation node and records a `WORKFLOW_ESCALATED` event.

`retry_async` remains an explicit utility; it is not automatically applied to
LLM or MCP calls. Only wrap operations that are safe to retry. In particular,
do not interpret an MCP timeout as proof that a write did not happen; reconcile
the audit trail and database state before retrying.

## Requirements and database setup

- Python 3.13 (the included Dockerfile uses `python:3.13-slim`)
- PostgreSQL with `pgvector` and a populated P1 reference corpus for the
  investigator
- A compatible `biology_exceptions` table and the support tables needed by the
  MCP action server
- PostgreSQL checkpoint tables for LangGraph
- A Google Gemini API key

Create the required tables using the SQL files as a starting point:

- `sql/day28_biology_exceptions_seed.sql` creates and seeds synthetic
  computational-biology exceptions; it does not create the P1 document corpus.
- `sql/schema.sql` creates action-idempotency and document-request tables and
  grants permissions to a writer role.
- `sql/day35_audit_trail.sql` creates the append-oriented audit event table.

> **Review schema compatibility before enabling writes.** The action server
> expects `public.biology_exceptions.id` and a `status` column that allows
> `ON_HOLD`. The included synthetic seed instead defines `exception_id` and a
> status constraint that excludes `ON_HOLD`. Adapt the seed and action SQL to
> the schema in your database. The SQL files also contain example role and
> grant names (`biology_mcp_writer` and `appuser`) and a placeholder writer
> password; review these and replace them for your environment before
> applying the scripts.

## Configure environment

Create a private `.env` file in this directory:

```dotenv
GOOGLE_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-2.5-flash

# P1 retrieval, LangGraph checkpointing, and audit events
DATABASE_URL=postgresql://APP_USER:PASSWORD@DATABASE_HOST:5432/vectordb

# Read-only exception MCP server
BIOLOGY_MCP_DATABASE_URL=postgresql://READ_ONLY_USER:PASSWORD@DATABASE_HOST:5432/vectordb

# Exception action MCP server
BIOLOGY_MCP_WRITE_DATABASE_URL=postgresql://WRITER_USER:PASSWORD@DATABASE_HOST:5432/vectordb

# P1 embedding defaults; dimension must match the indexed corpus
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
```

The `DATABASE_URL` account needs permissions for LangGraph checkpointing and
for inserting and reading audit events. Adapt the grants in
`sql/day35_audit_trail.sql` to the actual database role. Keep `.env` private;
it is ignored by Git.

## Install and run

From this directory, create a virtual environment and install the dependencies:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start a workflow with an exception ID and status that exist in your database:

```powershell
.\.venv\Scripts\python.exe -m src.run_p2 `
  --exception-id "105" `
  --exception-type "LOW_READ_QUALITY" `
  --status "INVESTIGATING"
```

If a proposal requires a write, the graph pauses for approval and prints the
thread ID. Resume the same thread with a decision:

```powershell
.\.venv\Scripts\python.exe -m src.resume_p2 `
  --thread-id "p2-105-PASTE-THE-PRINTED-UUID-HERE" `
  --decision approve `
  --reviewer-id "reviewer-001" `
  --comment "Reviewed the preview."
```

Supported decisions are `approve`, `reject`, and `request_changes`. Use the
same PostgreSQL checkpoint database and thread ID when resuming.

Run the test suite from this project directory:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

The retry tests use short timeouts and simulated transient failures. Audit
tests mock the database connection; graph tests use fake agents and an
in-memory checkpointer. The main integration path still requires compatible
database tables, credentials, and installed dependencies.

## Project layout

```text
src/
  p2_reliability.py                 Async retry and timeout helper
  p2_audit.py                       PostgreSQL workflow/tool audit helpers
  p2_state.py                       Shared workflow state and reliability fields
  p2_graph.py                       Supervisor graph and MCP action flow
  p2_agents.py                      Triage, investigation, resolution, routing
  p2_action_client.py               MCP action client and idempotency keys
  run_p2.py                         Start a checkpointed workflow
  resume_p2.py                      Resume a human review
  policy_lookup.py, retrieval.py,
  repository.py, db.py              P1 evidence retrieval
  biology_exceptions_mcp.py         Read-only exception MCP server
  biology_exception_actions_mcp.py  Write-action MCP server
sql/
  day28_biology_exceptions_seed.sql Synthetic exception records
  schema.sql                       MCP action support tables and grants
  day35_audit_trail.sql             Append-oriented audit event table
tests/
  test_p2_reliability.py            Retry success, timeout, and exhaustion
  test_p2_audit.py                  Audit insert behavior
  test_p2_graph.py                  Approval, rejection, and no-action flows
requirements.txt
Dockerfile
```