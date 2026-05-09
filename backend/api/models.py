from pydantic import BaseModel, Field
from typing import Any


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = None


class SourceInfo(BaseModel):
    source: str
    title: str
    source_type: str
    page: int | None = None


class RouteLogEntry(BaseModel):
    step: str
    route: str | None = None
    confidence: float | None = None
    reasoning: str | None = None
    is_faithful: bool | None = None
    reason: str | None = None
    refined_query: str | None = None
    retry: int | None = None


class ChatResponse(BaseModel):
    answer: str
    route: str
    confidence: float
    sources: list[SourceInfo]
    route_log: list[dict[str, Any]]
    conversation_id: str
    retries: int


class IngestRequest(BaseModel):
    url: str | None = None


class IngestResponse(BaseModel):
    source: str
    pages_loaded: int
    chunks_stored: int


class DocumentInfo(BaseModel):
    source: str
    chunk_count: int


class DeleteRequest(BaseModel):
    source: str
