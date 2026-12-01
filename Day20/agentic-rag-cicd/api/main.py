from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from rag_core import engine

app = FastAPI(title="Day 20 RAG Evaluation Lab", version="1.0.0")

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    mode: str = "hybrid_rerank"
    top_k: int = 5

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/ask")
def ask(request: AskRequest):
    if request.mode not in {"dense", "hybrid", "hybrid_rerank"}:
        raise HTTPException(400, "mode must be dense, hybrid, or hybrid_rerank")
    docs = engine.retrieve(request.question, request.mode, request.top_k, max(20, request.top_k))
    answer = engine.answer(request.question, docs)

    # DAY 19 INTEGRATION POINT:
    # Call your actual Day 19 input guard before retrieval and output guard after
    # generation. Do not treat this placeholder as a security implementation.
    return {
        "question": request.question,
        "mode": request.mode,
        "answer": answer,
        "sources": [{"id": d["id"], "text": d["text"]} for d in docs],
        "guardrails": "TODO: connect Day 19 input/output guard functions"
    }
