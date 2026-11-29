# Day 14: Streaming RAG Chat

Day 14 combines a React chat interface with a FastAPI streaming backend. Users
ask questions about regulatory documents, receive answers as they are
generated, and see citations for the retrieved source passages.

## Project modules

```text
Day14/
  rag-chat-ui/       # React 19 frontend, built with Vite
  streaming-rag/     # FastAPI API and RAG pipeline
  README.md
```

### Frontend: `rag-chat-ui`

- React chat interface with streaming answer display.
- Displays source title, page number, and source link when available.
- Uses the Vite development server at `http://localhost:5173`.
- Sends requests to the backend at `http://127.0.0.1:8004` by default.

### Backend: `streaming-rag`

- `POST /chat/stream` rewrites follow-up questions using conversation history,
  retrieves relevant chunks with vector and full-text search, combines them
  with Reciprocal Rank Fusion, reranks the results, then streams a Gemini
  response.
- Streams Server-Sent Events (`token`, `citations`, `done`; `error` on
  generation failures).
- Stores conversation history in process memory, retaining the most recent
  six turns. Conversations are lost when the server restarts.
- Does not provide a PDF-ingestion endpoint. Ingest documents using the
  Day 13 RAG project before asking questions.

## Requirements

- Node.js and npm for the frontend.
- Docker Desktop for running the backend on Windows when local native Python
  dependencies are blocked by Windows Application Control.
- A running PostgreSQL database with pgvector and the Day 13 document/chunk
  schema and ingested documents.
- A Gemini API key with access to the configured models.

## Configuration

Create `streaming-rag\.env` (do not commit it) with the backend settings:

```dotenv
GEMINI_API_KEY=your-gemini-api-key
DATABASE_URL=postgresql://appuser:your-password@day9-postgre:5432/vectordb
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=768
```

Set the database hostname to the PostgreSQL container/service name when the
API runs in Docker on the same Docker network. The example uses
`day9-postgre` on `vector-database_default`; `localhost` inside the API
container refers to that container, not the Windows host. The database vector
dimension must match `EMBEDDING_DIMENSION`.

The frontend currently targets `http://127.0.0.1:8004` in
`rag-chat-ui/src/App.jsx`. If you publish the backend on another host port,
update `API_URL` there to match. The backend CORS configuration currently
allows the Vite origin `http://localhost:5173`.

## Run the application

Start PostgreSQL first and ensure it is connected to Docker network
`vector-database_default`. Then start the backend.

### 1. Start the streaming API

In PowerShell:

```powershell
cd "C:\path\to\agentic-ai\Day14\streaming-rag"

docker run --rm -it `
  -p 8004:8000 `
  --network vector-database_default `
  --mount "type=bind,source=$($PWD.Path),target=/app" `
  -w /app `
  --env-file .env `
  python:3.13-slim `
  sh -c "pip install --no-cache-dir -r requirements.txt && python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000"
```

Run this command from the `streaming-rag` directory so `.env` and
`requirements.txt` resolve correctly. The `-p 8004:8000` mapping exposes
container port 8000 on host port 8004, matching the frontend configuration.
If port 8004 is already occupied, choose a free host port and update
`API_URL` in the frontend to use it.

The command uses a temporary container (`--rm`) and installs dependencies each
time it starts. Initial installation and CrossEncoder model downloads may take
time and use significant disk space.

The API documentation is available at
[`http://127.0.0.1:8004/docs`](http://127.0.0.1:8004/docs).

### 2. Start the React frontend

Open another PowerShell terminal:

```powershell
cd "C:\path\to\agentic-ai\Day14\rag-chat-ui"
npm.cmd install
npm.cmd run dev
```

Open [`http://localhost:5173`](http://localhost:5173). If PowerShell blocks
`npm.ps1` due to its execution policy, use `npm.cmd` as shown; this does not
require changing the execution policy.

## Streaming API

Send a JSON request to `POST /chat/stream`:

```json
{
  "question": "What does the document say about record retention?",
  "conversation_id": null
}
```

`question` must contain 3–2000 characters. For a new conversation, omit
`conversation_id` or send `null`. The server returns a generated ID in the
`done` event; send that ID with later questions to provide conversation
context. An unknown or expired conversation ID returns a 404 response.

The response uses `text/event-stream`:

- `token`: a text fragment of the generated answer.
- `citations`: source records containing document, page, and URL details.
- `done`: signals completion and includes `conversation_id`.
- `error`: signals a generation or retrieval failure.

## Troubleshooting

- **`ModuleNotFoundError: No module named 'src'`**: run Uvicorn from the
  `streaming-rag` project directory, not from `src` or `src\api`.
- **Port is already allocated / connection refused**: use the host port from
  the Docker `-p HOST_PORT:8000` mapping in both the browser URL and frontend
  `API_URL`. The container must still be running.
- **Database host cannot be resolved**: connect the API container to the same
  Docker network as PostgreSQL and use the database container/service name in
  `DATABASE_URL`.
- **Windows blocks PyTorch or another native DLL**: run the backend in Docker
  rather than attempting to bypass Windows Application Control.
- **CORS errors**: serve the frontend from `http://localhost:5173`, which is
  the origin currently allowed by the backend.
- **No relevant documents found**: check that Day 13 ingestion completed and
  that the backend is connected to the same database.

## Development checks

From `rag-chat-ui`:

```powershell
npm.cmd run lint
npm.cmd run build
```

From `streaming-rag` in an environment with the backend dependencies installed:

```powershell
python -m compileall src
```