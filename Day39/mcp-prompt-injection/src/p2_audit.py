
import asyncio
import json
import os
from typing import Any

import psycopg
from dotenv import load_dotenv

from src.secret_sanitizer import redact_secrets

load_dotenv()


def _database_url() -> str:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is missing from .env")
    return database_url


def write_audit_event(
    *,
    thread_id: str,
    exception_id: str,
    event_type: str,
    component: str,
    actor: str | None = None,
    action: str | None = None,
    outcome: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Insert one immutable audit event."""

    query = """
        INSERT INTO public.p2_audit_events (
            thread_id,
            exception_id,
            event_type,
            component,
            actor,
            action,
            outcome,
            details
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb)
    """

    payload = json.dumps(
        redact_secrets(details or {}),
        default=str,
    )

    with psycopg.connect(_database_url()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    thread_id,
                    str(exception_id),
                    event_type,
                    component,
                    actor,
                    action,
                    outcome,
                    payload,
                ),
            )


async def audit_graph_event(
    state: dict[str, Any],
    *,
    event_type: str,
    component: str,
    outcome: str,
    actor: str = "P2_WORKFLOW",
    action: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Async wrapper for recording a graph event."""

    await asyncio.to_thread(
        write_audit_event,
        thread_id=state["thread_id"],
        exception_id=str(state["exception_id"]),
        event_type=event_type,
        component=component,
        actor=actor,
        action=action,
        outcome=outcome,
        details=details or {},
    )


def get_audit_events(
    thread_id: str,
) -> list[dict[str, Any]]:
    """Retrieve the chronological audit history for a thread."""

    query = """
        SELECT
            event_id,
            thread_id,
            exception_id,
            event_type,
            component,
            actor,
            action,
            outcome,
            details,
            created_at
        FROM public.p2_audit_events
        WHERE thread_id = %s
        ORDER BY created_at, event_id
    """

    with psycopg.connect(_database_url()) as conn:
        with conn.cursor() as cur:
            cur.execute(query, (thread_id,))
            rows = cur.fetchall()

    columns = [
        "event_id",
        "thread_id",
        "exception_id",
        "event_type",
        "component",
        "actor",
        "action",
        "outcome",
        "details",
        "created_at",
    ]

    return [
        dict(zip(columns, row))
        for row in rows
    ]


async def audited_mcp_call(
    *,
    client: Any,
    tool_name: str,
    arguments: dict[str, Any],
    thread_id: str,
    exception_id: str,
    timeout_seconds: float = 30,
) -> dict[str, Any]:
    """
    Record the start and outcome of an MCP tool call.

    A timeout is recorded as UNKNOWN because a database
    write may have succeeded without an acknowledgement.
    """

    await asyncio.to_thread(
        write_audit_event,
        thread_id=thread_id,
        exception_id=str(exception_id),
        event_type="TOOL_CALL_STARTED",
        component="MCP",
        actor="P2_WORKFLOW",
        action=tool_name,
        outcome="STARTED",
        details={"arguments": arguments},
    )

    try:
        result = await asyncio.wait_for(
            client.call_tool(tool_name, arguments),
            timeout=timeout_seconds,
        )

        if getattr(result, "is_error", False):
            raise RuntimeError(
                f"MCP tool {tool_name} returned an error"
            )

        structured = getattr(
            result,
            "structured_content",
            None,
        )

        if isinstance(result, dict):
            normalized = result
        elif structured is not None:
            normalized = structured
        else:
            normalized = {
                "content": [
                    getattr(item, "text", str(item))
                    for item in getattr(result, "content", [])
                ]
            }

        await asyncio.to_thread(
            write_audit_event,
            thread_id=thread_id,
            exception_id=str(exception_id),
            event_type="TOOL_CALL_SUCCEEDED",
            component="MCP",
            actor="P2_WORKFLOW",
            action=tool_name,
            outcome="SUCCESS",
            details={"result": normalized},
        )

        return normalized

    except asyncio.TimeoutError:
        await asyncio.to_thread(
            write_audit_event,
            thread_id=thread_id,
            exception_id=str(exception_id),
            event_type="TOOL_CALL_TIMEOUT",
            component="MCP",
            actor="P2_WORKFLOW",
            action=tool_name,
            outcome="UNKNOWN",
            details={
                "message": (
                    "No acknowledgement received before timeout. "
                    "The database operation may have completed."
                )
            },
        )

        raise

    except Exception as exc:
        await asyncio.to_thread(
            write_audit_event,
            thread_id=thread_id,
            exception_id=str(exception_id),
            event_type="TOOL_CALL_FAILED",
            component="MCP",
            actor="P2_WORKFLOW",
            action=tool_name,
            outcome="FAILED",
            details={"error": str(exc)},
        )

        raise
