import json
import logging

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.conversation.memory import memory
from src.conversation.query_rewritter import rewrite_followup
from src.conversation.streaming_generator import stream_answer
from src.conversation.citations import build_citations
from src.conversation.sse import create_sse_event

from src.advanced_retriever import advanced_search

from fastapi.middleware.cors import CORSMiddleware

logger = logging.getLogger(__name__)

app = FastAPI(title="Regulatory RAG Chat API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    conversation_id: str | None=None

@app.post("/chat/stream")
def chat_stream(request: ChatRequest):
    conversation_id = request.conversation_id

    if conversation_id:
        history = memory.get_history(conversation_id)
        if not history:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )
    else:
        conversation_id = memory.create_conversation()
        history= []

    original_question = request.question

    def event_generator():
        try:
            # 1. Rewrite follow-up question.
            standalone_question = rewrite_followup(original_question, history)

            # 2. Retrieve relevant chunks.
            chunks = advanced_search(standalone_question)

            if not chunks:
                answer = (
                    "I could not find relevant information "
                    "in the ingested regulatory documents."
                )

                yield create_sse_event("token", {"text": answer})

                memory.add_turn(conversation_id, original_question, answer)

                yield create_sse_event("citations", {"citations": []})

                yield create_sse_event("done", {"conversation_id": conversation_id})

                return

            # 3. Build citation metadata before generation.
            citations = build_citations(chunks)

            # 4. Stream Gemini answer.
            complete_answer = ""

            for token in stream_answer(original_question, chunks):
                complete_answer += token
                yield create_sse_event("token", {"text": token})

            # 5. Store conversation after generation.
            memory.add_turn(conversation_id, original_question, complete_answer)

            # 6. Send citations separately.
            yield create_sse_event("citations", {"citations": citations})

            # 7. Signal completion.
            yield create_sse_event("done", {"conversation_id": conversation_id})
        except Exception:
            logger.exception("Streaming chat failed")

            yield create_sse_event(
                "error",
                {"message": "Unable to generate an answer."}
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )
