
from __future__ import annotations

import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from src.p2_graph import build_p2_graph

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

_checkpointer_context = None
_checkpointer = None
_graph = None


async def initialize_runtime():
    global _checkpointer_context
    global _checkpointer
    global _graph

    _checkpointer_context = AsyncPostgresSaver.from_conn_string(
        DATABASE_URL
    )

    _checkpointer = await _checkpointer_context.__aenter__()
    await _checkpointer.setup()

    _graph = build_p2_graph(
        checkpointer=_checkpointer,
    )


async def close_runtime():
    global _checkpointer_context
    global _checkpointer
    global _graph

    if _checkpointer_context is not None:
        await _checkpointer_context.__aexit__(
            None, None, None
        )

    _checkpointer_context = None
    _checkpointer = None
    _graph = None


async def get_graph():
    if _graph is None:
        raise RuntimeError(
            "P2 runtime has not been initialized."
        )

    return _graph
