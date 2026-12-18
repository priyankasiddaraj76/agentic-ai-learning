import asyncio
import json
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from opentelemetry import trace
from src.telemetry import configure_telemetry

app = FastAPI(title="P1 RAG integration boundary")
tracer = configure_telemetry(app)

class AskRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=20000)

async def event_stream(prompt: str):
    with tracer.start_as_current_span("p1.answer_generation") as span:
        span.set_attribute("p1.mode", "demo")
        # Replace this demonstration response with the real RAG pipeline.
        chunks = [
            "P1 received the question: ",
            prompt,
            ". Replace this demonstration with retrieved evidence and citations."
        ]
        for chunk in chunks:
            yield f"event: token\ndata: {json.dumps({'text': chunk})}\n\n"
            await asyncio.sleep(0.05)
        yield f"event: done\ndata: {json.dumps({'status': 'completed'})}\n\n"

@app.post("/ask/stream")
async def ask_stream(request: AskRequest):
    return StreamingResponse(
        event_stream(request.prompt),
        media_type="text/event-stream"
    )

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "p1-rag"}
