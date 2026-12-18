import asyncio
import json
import os
import httpx
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from opentelemetry import trace
from src.telemetry import configure_telemetry
from src.telemetry_helpers import agent_span

app = FastAPI(title="P2 agent integration boundary")
tracer = configure_telemetry(app)
P1_URL = os.getenv("P1_BASE_URL", "http://localhost:8001")

class InvestigationRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=20000)

async def event_stream(prompt: str):
    with tracer.start_as_current_span("p2.workflow") as workflow_span:
        workflow_span.set_attribute("workflow.type", "biology_exception_investigation")

        with agent_span("supervisor"):
            await asyncio.sleep(0.03)
            yield f"event: progress\ndata: {json.dumps({'step': 'supervisor', 'status': 'completed'})}\n\n"

        with agent_span("triage"):
            await asyncio.sleep(0.03)
            yield f"event: progress\ndata: {json.dumps({'step': 'triage', 'status': 'completed'})}\n\n"

        with agent_span("investigator"):
            # Demonstrates P2 -> P1 trace propagation using instrumented HTTPX.
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{P1_URL}/ask/stream",
                    json={"prompt": f"Find relevant evidence for: {prompt}"},
                    timeout=60.0
                )
                response.raise_for_status()
            yield f"event: progress\ndata: {json.dumps({'step': 'investigator', 'p1_status': response.status_code})}\n\n"

        with agent_span("resolver"):
            await asyncio.sleep(0.03)
            yield f"event: result\ndata: {json.dumps({'status': 'investigation_demo_completed', 'note': 'Replace with your existing LangGraph result and approval events.'})}\n\n"

@app.post("/stream-analysis")
async def stream_analysis(request: InvestigationRequest):
    return StreamingResponse(
        event_stream(request.prompt),
        media_type="text/event-stream"
    )

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "p2-agent"}
