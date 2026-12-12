
from __future__ import annotations

import os
from typing import Any

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

from src.p2_audit import get_audit_events

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]


def get_run_history(limit: int = 50) -> list[dict[str, Any]]:
    if not 1 <= limit <= 200:
        raise ValueError("limit must be between 1 and 200")

    query = """
        SELECT
            a.thread_id,
            a.exception_id,
            MIN(a.created_at) AS started_at,
            MAX(a.created_at) AS last_activity_at,
            COUNT(*) AS event_count,
            (
                SELECT e.outcome
                FROM public.p2_audit_events e
                WHERE e.thread_id = a.thread_id
                ORDER BY e.created_at DESC
                LIMIT 1
            ) AS latest_outcome
        FROM public.p2_audit_events a
        GROUP BY a.thread_id, a.exception_id
        ORDER BY MAX(a.created_at) DESC
        LIMIT %s
    """

    with psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row,
    ) as conn:
        rows = conn.execute(query, (limit,)).fetchall()

    return [
        {
            **row,
            "started_at": (
                row["started_at"].isoformat()
                if row["started_at"] else None
            ),
            "last_activity_at": (
                row["last_activity_at"].isoformat()
                if row["last_activity_at"] else None
            ),
            "status": row["latest_outcome"] or "UNKNOWN",
        }
        for row in rows
    ]


def get_run_details(thread_id: str) -> list[dict[str, Any]]:
    # Reuse the existing Day35 audit reader.
    return get_audit_events(thread_id=thread_id)
