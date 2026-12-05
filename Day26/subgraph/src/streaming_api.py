
import os
import json
import logging
import uuid

from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from src.streaming_graph import build_streaming_graph


logger = logging.getLogger(__name__)

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing")


# ---------------------------------------
# Request model
# ---------------------------------------

class AnalysisRequest(BaseModel):
    sequence: str = Field(min_length=1, max_length=100000)


# ---------------------------------------
# Application lifespan
# ---------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    async with AsyncPostgresSaver.from_conn_string(
        DATABASE_URL
    ) as checkpointer:

        await checkpointer.setup()

        app.state.graph = build_streaming_graph(checkpointer)

        print("Streaming graph initialized.")

        yield

        print("Streaming API shutting down.")


app = FastAPI(
    title="Computational Biology Streaming API",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"]
)


# ---------------------------------------
# SSE event formatter
# ---------------------------------------

def format_sse(event_name: str, data: dict):

    return (
        f"event: {event_name}\n"
        f"data: {json.dumps(data)}\n\n"
    )


# ---------------------------------------
# Streaming endpoint
# ---------------------------------------

@app.post("/stream-analysis")
async def stream_analysis(request: AnalysisRequest):

    graph = app.state.graph

    # Generate a unique thread for this analysis.
    thread_id = str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    async def event_generator():

        yield format_sse(
            "started",
            {"thread_id": thread_id}
        )

        try:

            async for chunk in graph.astream(
                {"sequence": request.sequence},
                config=config,
                stream_mode="updates",
                subgraphs=True,
                version="v2"
            ):

                if chunk["type"] != "updates":
                    continue

                namespace = chunk["ns"]

                graph_path = (
                    "parent"
                    if not namespace
                    else "/".join(
                        item.split(":")[0]
                        for item in namespace
                    )
                )

                for node_name, update in chunk["data"].items():

                    # Send only selected fields.
                    # Avoid streaming the entire graph state.
                    safe_fields = {
                        key: value
                        for key, value in update.items()
                        if key in {
                            "validation_status",
                            "gc_content",
                            "summary",
                            "final_answer"
                        }
                    }

                    yield format_sse(
                        "progress",
                        {
                            "graph": graph_path,
                            "node": node_name,
                            "updated_fields": safe_fields
                        }
                    )

            yield format_sse(
                "done",
                {"status": "completed"}
            )

        except Exception as exc:

            # In production, log the detailed exception
            # privately rather than sending it to clients.
            logger.exception("Streaming analysis failed")

            yield format_sse(
                "error",
                {"message": "Analysis could not be completed."}
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "computational-biology-streaming-api"
    }
