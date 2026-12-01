from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from src.rag_pipeline import answer_question
from src.api.schemas import AskRequest

# Add the instrumentation initialization to the application's startup lifecycle
from contextlib import asynccontextmanager
from src.instrumentation import initialize_instrumentation

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_instrumentation()
    yield

app = FastAPI(title="Computational Biology RAG API", lifespan=lifespan)

@app.post("/ask/stream")
async def ask_stream(request: AskRequest):
    async def generate():

        for token in answer_question(request.question):
            yield f"data: {token}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )