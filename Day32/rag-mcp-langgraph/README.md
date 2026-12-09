# Day 32: LangGraph Agent with PostgreSQL MCP

This project connects a LangGraph agent to a PostgreSQL-backed Model Context Protocol (MCP) server. The agent discovers the server's tools, can call one directly for an MCP smoke test, and then uses Gemini to answer a question by invoking those tools as needed.

The agent is configured to use read-only database tools. Separate MCP clients and a write-action server are also included; those examples are described below.

## What the LangGraph demo does

`src/run_mcp_langgraph_agent.py` runs the end-to-end example:

1. Starts `src/biology_exceptions_mcp.py` over stdio through `MCPAdapter`.
2. Discovers the `get_exception` and `search_transactions` tools.
3. Directly searches for `LOW_READ_QUALITY` records as an MCP connectivity check.
4. Builds a LangGraph loop that lets Gemini call the discovered tools.
5. Asks the agent to retrieve and summarize up to five matching exceptions.

The PostgreSQL server sets `default_transaction_read_only=on` on its database connections. The agent's model is read from `GEMINI_MODEL` and defaults to `gemini-2.5-flash`.

## Requirements

- Python 3.12 or newer
- PostgreSQL
- A Google Gemini API key
- Dependencies from `requirements.txt`

The supplied seed data is synthetic; it does not contain real participant data.

## Set up the database

From this project directory, seed the `vectordb` database (adjust connection parameters for your environment):

```powershell
psql -h localhost -p 5432 -U YOUR_ADMIN_USER -d vectordb -v ON_ERROR_STOP=1 -f .\sql\day28_biology_exceptions_seed.sql
```

The script creates `public.biology_exceptions` and seeds 200 deterministic records with IDs such as `EXC-0001`.

For read-only access, create or use a PostgreSQL role that has only `CONNECT` on the database, `USAGE` on the `public` schema, and `SELECT` on `public.biology_exceptions`. Do not use the write role from `sql\schema.sql` for the LangGraph demo.

## Configure environment variables

Create a private `.env` file in the project directory:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
BIOLOGY_MCP_DATABASE_URL=postgresql://YOUR_READ_ONLY_USER:YOUR_PASSWORD@localhost:5432/vectordb
```

Replace the example values with your own. Keep `.env` private and never commit API keys, passwords, or connection strings.

## Install and run on Windows

Run these commands from `Day32\rag-mcp-langgraph`:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install -r requirements.txt
.\.venv312\Scripts\python.exe -m src.run_mcp_langgraph_agent
```

If `.venv312` already exists, skip the first command. The requirements file includes packages for other learning examples in addition to this demo.

## Other MCP examples

The project also includes standalone clients:

- `src\mcp_postgres_client.py` connects to the read-only server, lists tools, retrieves an exception, and searches for open records. Its sample lookup uses `"1"`; change it to a seeded ID such as `"EXC-0001"` to retrieve a row.
- `src\mcp_exception_actions_client.py` previews the write-action tools with `dry_run=True`. The action server exposes `place_hold`, `request_documents`, and `close_exception`. These tools have scope requirements and default to dry-run mode; configure and verify the corresponding authorization before enabling actual writes.

### Write-action database compatibility

The supplied seed schema defines `exception_id` as the primary key and does not allow the `ON_HOLD` status. However, the write-action server queries an `id` column and its `place_hold` action sets `ON_HOLD`. Consequently, those actions are not compatible with a database created only from the supplied seed script. Align the schema and server queries before attempting writes.

`sql\schema.sql` creates the support tables and a `biology_mcp_writer` login with a placeholder password. Review and adapt it before running as a database administrator; use a strong password and grant only the permissions the intended actions require. The write-action example is separate from the read-only LangGraph demo.

## Project layout

```text
rag-mcp-langgraph/
├── sql/
│   ├── day28_biology_exceptions_seed.sql
│   └── schema.sql
├── src/
│   ├── biology_exceptions_mcp.py
│   ├── biology_exception_actions_mcp.py
│   ├── mcp_exception_actions_client.py
│   ├── mcp_langgraph_agent.py
│   ├── mcp_postgres_client.py
│   └── run_mcp_langgraph_agent.py
├── requirements.txt
└── Dockerfile
```