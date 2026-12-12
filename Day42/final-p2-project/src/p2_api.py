
from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from langgraph.types import Command

from src.p2_event_stream import (
    encode_sse,
    graph_event_to_ui_event,
)
from src.p2_history import (
    get_run_history,
    get_run_details,
)

# Integration point:
# Reuse the exact graph/checkpointer factory from run_p2.py.
from src.p2_api_runtime import get_graph

from contextlib import asynccontextmanager
from src.p2_api_runtime import initialize_runtime, close_runtime

@asynccontextmanager
async def lifespan(app):
    await initialize_runtime()
    yield
    await close_runtime()

app = FastAPI(
    title="Computational Biology P2 API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class StartRunRequest(BaseModel):
    exception_id: str
    exception_type: str
    exception_status: str
    observations: str


class DecisionRequest(BaseModel):
    decision: str
    reviewer_id: str
    comment: str = ""
    edited_action: dict[str, Any] | None = None


@app.post("/api/p2/runs")
async def start_run(request: StartRunRequest):
    thread_id = str(uuid.uuid4())

    initial_state = {
        "thread_id": thread_id,
        "exception_id": request.exception_id,
        "exception_type": request.exception_type,
        "exception_status": request.exception_status,
        "observations": request.observations,
        "workflow_status": "RUNNING",
        "step_count": 0,
        "agent_call_count": 0,
        "tool_call_count": 0,
        "review_count": 0,
        "max_steps": 20,
        "max_review_count": 3,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "estimated_cost_usd": 0.0,
    }

    config = {
        "configurable": {
            "thread_id": thread_id,
        },
        "recursion_limit": 50,
    }

    async def event_generator():
        graph = await get_graph()

        yield encode_sse("run_started", {
            "thread_id": thread_id,
            "exception_id": request.exception_id,
        })

        try:
            async for event in graph.astream(
                initial_state,
                config=config,
                stream_mode="updates",
                version="v2",
            ):
                ui_event = graph_event_to_ui_event(event)

                if ui_event:
                    yield encode_sse(
                        ui_event["event_type"],
                        ui_event,
                    )

                # LangGraph may emit an interrupt event
                # in the v2 stream. Handle it explicitly
                # in your installed version's event schema.

            snapshot = await graph.aget_state(config)

            if snapshot.interrupts:
                interrupt_payload = [
                    item.value for item in snapshot.interrupts
                ]

                yield encode_sse("approval_required", {
                    "thread_id": thread_id,
                    "interrupts": interrupt_payload,
                })
            else:
                yield encode_sse("run_finished", {
                    "thread_id": thread_id,
                    "status": snapshot.values.get(
                        "workflow_status", "COMPLETED"
                    ),
                })

        except Exception as exc:
            yield encode_sse("run_error", {
                "thread_id": thread_id,
                "message": "Workflow execution failed.",
                "error_type": type(exc).__name__,
            })

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/p2/runs/{thread_id}/decision")
async def submit_decision(
    thread_id: str,
    request: DecisionRequest,
):
    if request.decision not in {
        "approve",
        "reject",
        "request_changes",
    }:
        raise HTTPException(
            status_code=400,
            detail="Unsupported decision.",
        )

    if request.decision == "request_changes":
        if not request.edited_action:
            raise HTTPException(
                status_code=400,
                detail="Edited action is required.",
            )

    graph = await get_graph()

    config = {
        "configurable": {
            "thread_id": thread_id,
        },
        "recursion_limit": 50,
    }

    snapshot = await graph.aget_state(config)

    if not snapshot.interrupts:
        raise HTTPException(
            status_code=409,
            detail="This run is not waiting for approval.",
        )

    # The reviewer identity must come from an authenticated
    # session/token in production, not from this request body.
    resume_payload = {
        "decision": request.decision,
        "reviewer_id": request.reviewer_id,
        "comment": request.comment,
        "edited_action": request.edited_action,
    }

    async def event_generator():
        yield encode_sse("decision_received", {
            "thread_id": thread_id,
            "decision": request.decision,
        })

        try:
            async for event in graph.astream(
                Command(resume=resume_payload),
                config=config,
                stream_mode="updates",
                version="v2",
            ):
                ui_event = graph_event_to_ui_event(event)

                if ui_event:
                    yield encode_sse(
                        ui_event["event_type"],
                        ui_event,
                    )

            final_snapshot = await graph.aget_state(config)

            if final_snapshot.interrupts:
                yield encode_sse("approval_required", {
                    "thread_id": thread_id,
                    "interrupts": [
                        item.value
                        for item in final_snapshot.interrupts
                    ],
                })
            else:
                yield encode_sse("run_finished", {
                    "thread_id": thread_id,
                    "status": final_snapshot.values.get(
                        "workflow_status", "COMPLETED"
                    ),
                })

        except Exception as exc:
            yield encode_sse("run_error", {
                "thread_id": thread_id,
                "message": "Could not resume workflow.",
                "error_type": type(exc).__name__,
            })

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/api/p2/runs")
async def list_runs(limit: int = 50):
    return get_run_history(limit=limit)


@app.get("/api/p2/runs/{thread_id}")
async def run_details(thread_id: str):
    events = get_run_details(thread_id)

    if not events:
        raise HTTPException(
            status_code=404,
            detail="Run not found.",
        )

    return {
        "thread_id": thread_id,
        "events": events,
    }
