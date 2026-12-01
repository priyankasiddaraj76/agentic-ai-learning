from pydantic import BaseModel, Field

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=10)

class Citation(BaseModel):
    document_id: str
    title: str
    page_number: int
    chunk_id: str

class AskResponse(BaseModel):
    question: str
    answer: str
    citations: list[Citation]

class IngestResponse(BaseModel):
    status: str
    document_id: str | None=None
    chunks_created: int=0
    reason: str | None=None