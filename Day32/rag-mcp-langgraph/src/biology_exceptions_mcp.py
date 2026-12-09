
import json
import os

import psycopg
from dotenv import load_dotenv
from fastmcp import FastMCP


# Load environment variables from project root .env
load_dotenv()

DATABASE_URL = os.getenv("BIOLOGY_MCP_DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "BIOLOGY_MCP_DATABASE_URL is missing from .env"
    )


mcp = FastMCP("Computational Biology Exceptions MCP")


def get_connection():
    """
    Create a PostgreSQL connection that defaults to read-only mode.
    """
    return psycopg.connect(
        DATABASE_URL,
        options="-c default_transaction_read_only=on"
    )


@mcp.tool
def get_exception(exception_id: str) -> str:
    """
    Retrieve one exception record by its ID.

    Supports rows whose identifier column is named either
    'id' or 'exception_id'.
    """

    query = """
        SELECT to_jsonb(e)
        FROM public.biology_exceptions AS e
        WHERE
            COALESCE(to_jsonb(e)->>'id', '') = %s
            OR
            COALESCE(to_jsonb(e)->>'exception_id', '') = %s
        LIMIT 1;
    """

    with get_connection() as conn:
        row = conn.execute(
            query,
            (exception_id, exception_id)
        ).fetchone()

    if row is None:
        return json.dumps({
            "found": False,
            "message": "No matching exception found",
            "exception_id": exception_id
        }, indent=2)

    return json.dumps({
        "found": True,
        "exception": row[0]
    }, indent=2, default=str)


@mcp.tool
def search_transactions(
    query: str = "",
    status: str = "",
    severity: str = "",
    exception_type: str = "",
    limit: int = 10
) -> str:
    """
    Search existing computational biology exception records.

    The tool name is retained from the Day 30 exercise.
    This implementation searches biology_exceptions.

    Filters are optional. Results are returned as JSON.
    """

    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100")

    sql = """
        SELECT to_jsonb(e)
        FROM public.biology_exceptions AS e
        WHERE
            (%s = ''
                OR to_jsonb(e)::text ILIKE %s)
            AND
            (%s = ''
                OR COALESCE(to_jsonb(e)->>'status', '') ILIKE %s)
            AND
            (%s = ''
                OR COALESCE(to_jsonb(e)->>'severity', '') ILIKE %s)
            AND
            (%s = ''
                OR COALESCE(to_jsonb(e)->>'exception_type', '') ILIKE %s)
        LIMIT %s;
    """

    search_pattern = f"%{query}%"

    with get_connection() as conn:
        rows = conn.execute(
            sql,
            (
                query, search_pattern,
                status, status,
                severity, severity,
                exception_type, exception_type,
                limit
            )
        ).fetchall()

    records = [row[0] for row in rows]

    return json.dumps({
        "count": len(records),
        "filters": {
            "query": query,
            "status": status,
            "severity": severity,
            "exception_type": exception_type
        },
        "results": records
    }, indent=2, default=str)


if __name__ == "__main__":
    mcp.run(transport="stdio")
