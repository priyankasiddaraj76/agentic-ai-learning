from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from src.rag_pipeline import answer_question
from src.api.schemas import AskRequest

app = FastAPI(title="Computational Biology RAG API")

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