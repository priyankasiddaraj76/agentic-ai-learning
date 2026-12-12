# Day 41: BioOps P2 Workflow UI

Day 41 adds a web interface for running and reviewing the computational-biology
P2 exception workflow. A React application submits exceptions to a FastAPI
backend, displays LangGraph progress as Server-Sent Events (SSE), and provides
run history and human-review controls.

## Features

- Start a workflow with an exception ID, type, status, and observations.
- Follow workflow-step updates as they stream from the API.
- Submit an approval decision (`approve`, `reject`, or `request_changes`) for
  a workflow that is waiting for human review.
- Browse prior runs and inspect their audit-event timelines.
- Keep database writes behind the workflow's dry-run and approval steps.

## Architecture

```text
React + Vite UI
    | REST requests and SSE streams
    v
FastAPI (src/p2_api.py)
    | LangGraph workflow
    +-- PostgreSQL checkpointer and audit history
    +-- Gemini-backed agents
    +-- MCP tools for external data and write actions
```

| Path | Responsibility |
| --- | --- |
| `src/p2_api.py` | Start/resume runs, stream progress, and expose run history |
| `src/p2_api_runtime.py` | Initialize the PostgreSQL checkpointer and workflow graph |
| `src/p2_event_stream.py` | Convert graph updates into UI-safe SSE events |
| `src/p2_history.py` | Read run history and audit events |
| `frontend/p2-ui/` | React/Vite user interface |
| `tests/` | API-model and event-stream tests |

## Requirements and configuration

- Python 3.13 is the version used by the included Dockerfile.
- Docker Desktop, Node.js, and npm.
- A PostgreSQL database reachable from the API, with the audit schema required
  by the workflow.
- A Google Gemini API key.
- The MCP tool server modules and database configuration required by the
  underlying P2 workflow.

Create a local `.env` file in the project root. Do not commit credentials.

```dotenv
DATABASE_URL=postgresql://user:password@database-host:5432/database
GOOGLE_API_KEY=your-google-api-key
GEMINI_MODEL=gemini-2.5-flash
```

`GEMINI_MODEL` is optional. When running the API in Docker, the database host
in `DATABASE_URL` must be reachable from the container (for example, the
database service name on a shared Docker network, not `localhost`).

The action client expects the write MCP server module
`src.biology_exception_actions_mcp`. Provide that server and any environment
variables it requires from the existing P2/MCP setup before using live
write-action workflows.

## Start the backend

The Dockerfile installs the Python dependencies but does not copy the source
tree into the image. Build the image from the project root, then mount the
project into the container:

```powershell
docker build -t p2-api .
docker run --rm -it `
  --network vector-database_default `
  -p 8000:8000 `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  p2-api `
  python -m uvicorn src.p2_api:app --host 0.0.0.0 --port 8000 --reload
```

Replace `vector-database_default` with the Docker network that can reach your
PostgreSQL service. The `--reload` option is intended for development.

You can also run the API in an approved local Python environment:

```powershell
python -m uvicorn src.p2_api:app --reload --host 127.0.0.1 --port 8000
```

Open the API documentation at <http://localhost:8000/docs>.

## Start the frontend

The frontend dependencies are split between `frontend/` and
`frontend/p2-ui/`, so install in both directories. From the project root:

```powershell
Set-Location .\frontend
npm.cmd install
Set-Location .\p2-ui
npm.cmd install
npm.cmd run dev
```

Open <http://localhost:5173>. The API client defaults to
`http://localhost:8000`; set `VITE_API_BASE_URL` in the frontend environment
if the backend uses another address.

To create a production frontend build:

```powershell
npm.cmd run build
```

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/p2/runs` | Start a run and stream progress events |
| `POST` | `/api/p2/runs/{thread_id}/decision` | Submit an approval decision and stream resumed progress |
| `GET` | `/api/p2/runs?limit=50` | List recent runs |
| `GET` | `/api/p2/runs/{thread_id}` | Get a run's audit events |

Start a run with JSON such as:

```json
{
  "exception_id": "105",
  "exception_type": "LOW_READ_QUALITY",
  "exception_status": "INVESTIGATING",
  "observations": "Read quality score is below the configured threshold."
}
```

The decision endpoint accepts `approve`, `reject`, or `request_changes`.
Requests for changes must include an `edited_action`. All decisions require a
`reviewer_id`.

## Example output

The run endpoint responds with an SSE stream. The following excerpt shows the
verified event shape for a started run and a completed triage step; IDs and
workflow details are illustrative:

```text
event: run_started
data: {"thread_id": "demo-105", "exception_id": "105"}

event: step_update
data: {"event_type": "step_update", "node": "triage", "status": "completed", "summary": "Exception triage completed.", "metadata": {"langgraph_node": "triage"}}
```

When the workflow reaches a write action, it emits an `approval_required`
event containing the proposed action and allowed decisions:

```text
event: approval_required
data: {"thread_id": "demo-105", "interrupts": [{"type": "write_action_approval", "exception_id": "105", "proposed_action": {"action": "place_hold", "reason": "Investigate the quality issue."}, "allowed_decisions": ["approve", "reject", "request_changes"], "message": "Review the proposed database action. The actual write will occur only if approved."}]}
```

In the UI, these events appear in the live run timeline. The workflow status
changes to `AWAITING_APPROVAL`, and decision controls are shown. Once resumed,
the stream ends with `run_finished` or `run_error`.

## Tests

From the project root:

```powershell
python -m pytest -q
```

To run the event-stream tests alone:

```powershell
python -m pytest -q tests/test_p2_event_stream.py
```

From `frontend/p2-ui/`, validate the frontend build with:

```powershell
npm.cmd run build
```

## Development and security notes

- On Windows, Application Control may block native Python extensions such as
  `ormsgpack`. If so, use an approved Python/Docker environment or ask your
  administrator for guidance; do not bypass the machine policy.
- The development CORS policy allows `http://localhost:5173`. Configure an
  explicit trusted origin before deployment.
- The UI currently sends a demo reviewer ID, and the decision endpoint accepts
  `reviewer_id` from the request body. Production use requires authentication
  and server-side reviewer identity.
- The API nests the action proposal under `proposed_action` in its approval
  interrupt, while the current UI expects proposal fields at the top level.
  Align this payload mapping before relying on the UI to display or edit the
  proposed action.
- The API streams summarized workflow metadata rather than raw tool output.
  Keep external tool content untrusted and maintain least-privilege database
  permissions.