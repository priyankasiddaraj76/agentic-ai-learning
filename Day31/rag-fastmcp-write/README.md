# Day 31: Write Actions with FastMCP

This project extends the computational-biology exception MCP example with tools that can change exception records or create document requests in PostgreSQL. It includes a read-only MCP server, a write-action MCP server, and a client that starts the write server over stdio and previews the available actions.

The write server uses explicit tool scopes, defaults action calls to dry-run mode, validates inputs, and uses idempotency keys to prevent duplicate operations on retries.

## MCP tools

The write server in `src/biology_exception_actions_mcp.py` exposes:

- `place_hold` sets an exception to `ON_HOLD` and requires the `exceptions:hold` scope.
- `request_documents` records one or more requested documents and requires the `exceptions:documents:request` scope.
- `close_exception` closes an exception only when its current status is `RESOLVED` and requires the `exceptions:close` scope.

All three tools accept an idempotency key and default `dry_run` to `true`. A dry run previews the action without writing database changes. Calls with `dry_run=false` perform the write and should only be used after the database schema, permissions, and authorization are configured and verified.

The project also includes the read-only tools from Day 30:

- `get_exception` retrieves one exception.
- `search_transactions` searches the exception table (the name is retained from the exercise).

## Important schema compatibility note

The supplied `sql/day28_biology_exceptions_seed.sql` creates a `biology_exceptions` table whose primary key is `exception_id`, and its status constraint does not include `ON_HOLD`. However, the write server currently selects and updates the `id` column, and `place_hold` writes the `ON_HOLD` status.

Therefore, the write actions will not work against a database created only from the supplied seed script without adapting the schema or server queries. Before testing writes, align the server's identifier queries with the table's primary-key column and update the status constraint if `ON_HOLD` is intended. The sample write client also uses `"1"` as its exception ID; the seed script creates IDs such as `EXC-0001`.

## Requirements

- Python 3.12 or newer
- PostgreSQL with the exception and action-support tables
- FastMCP, psycopg, and python-dotenv (all listed in `requirements.txt`)

## Database setup

From the project directory, seed the synthetic exception table:

```powershell
psql -h localhost -p 5432 -U YOUR_ADMIN_USER -d vectordb -v ON_ERROR_STOP=1 -f .\sql\day28_biology_exceptions_seed.sql
```

Then review `sql/schema.sql`. It creates the idempotency and document-request tables, a database login role, and grants the role the permissions used by the demo. Replace the example password in that script with a strong password before running it as a PostgreSQL administrator:

```powershell
psql -h localhost -p 5432 -U YOUR_ADMIN_USER -d vectordb -v ON_ERROR_STOP=1 -f .\sql\schema.sql
```

Run the seed script first so the exception table exists before its permissions are granted. Confirm that the write role has only the permissions needed for the actions you intend to test.

## Configure the database connection

The write server reads `BIOLOGY_MCP_WRITE_DATABASE_URL` from `.env` in the project working directory. Configure it to use the `biology_mcp_writer` role created by `sql/schema.sql`:

```dotenv
BIOLOGY_MCP_WRITE_DATABASE_URL=postgresql://biology_mcp_writer:REPLACE_WITH_PASSWORD@localhost:5432/vectordb
```

Replace the example password and connection details with your own. Do not commit `.env` or expose database credentials.

The read-only server uses a separate `BIOLOGY_MCP_DATABASE_URL` variable. Configure it with a read-only database role if you also want to use the read-only client.

## Install on Windows

Run these commands from the `Day31\rag-fastmcp-write` directory:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install fastmcp "psycopg[binary]" python-dotenv
```

If `.venv312` already exists, skip the virtual-environment creation command. The broader `requirements.txt` includes dependencies for other learning projects and may install packages not needed for these MCP examples.

## Run the write-action client

With PostgreSQL running and `BIOLOGY_MCP_WRITE_DATABASE_URL` configured, run:

```powershell
.\.venv312\Scripts\python.exe -m src.mcp_exception_actions_client
```

The client starts `src.biology_exception_actions_mcp` as a child process, lists its tools, and calls the three action tools with `dry_run=true`. It uses `"1"` as the sample exception ID; change that ID in `src/mcp_exception_actions_client.py` to one that exists in your database after resolving the schema compatibility note above.

## Run the read-only client

Configure `BIOLOGY_MCP_DATABASE_URL` with a read-only account, then run:

```powershell
.\.venv312\Scripts\python.exe -m src.mcp_postgres_client
```

## Project layout

```text
rag-fastmcp-write/
├── sql/
│   ├── day28_biology_exceptions_seed.sql
│   └── schema.sql
├── src/
│   ├── biology_exception_actions_mcp.py
│   ├── biology_exceptions_mcp.py
│   ├── mcp_exception_actions_client.py
│   └── mcp_postgres_client.py
├── requirements.txt
└── Dockerfile
```