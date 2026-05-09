import os
import tempfile
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from backend.api.models import (
    ChatRequest, ChatResponse, IngestRequest, IngestResponse,
    DocumentInfo, DeleteRequest,
)
from backend.api.graph import run_query
from backend.ingestion.pipeline import ingest
from backend.ingestion.vector_store import list_sources, delete_documents_by_source, _is_memory_mode
from backend.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()

# In-memory route log store (replace with Redis/DB for production)
_route_logs: list[dict] = []


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        result = run_query(request.query, conversation_id=request.conversation_id)
        _route_logs.append({
            "query": request.query,
            **result,
        })
        return ChatResponse(**result)
    except Exception as e:
        logger.error("chat_error", error=str(e), query=request.query[:60])
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ingest/url", response_model=IngestResponse)
async def ingest_url(request: IngestRequest):
    if not request.url:
        raise HTTPException(status_code=400, detail="URL is required")
    try:
        result = ingest(request.url)
        return IngestResponse(**result)
    except Exception as e:
        logger.error("ingest_url_error", error=str(e), url=request.url)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ingest/file", response_model=IngestResponse)
async def ingest_file(file: UploadFile = File(...)):
    allowed = {".pdf", ".txt", ".md"}
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}. Allowed: {allowed}")

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = ingest(tmp_path)
        result["source"] = file.filename or result["source"]
        return IngestResponse(**result)
    except Exception as e:
        logger.error("ingest_file_error", error=str(e), filename=file.filename)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        os.unlink(tmp_path)


@router.get("/documents", response_model=list[DocumentInfo])
async def get_documents():
    sources = list_sources()
    return [DocumentInfo(**s) for s in sources]


@router.delete("/documents")
async def delete_document(request: DeleteRequest):
    try:
        delete_documents_by_source(request.source)
        return {"message": f"Deleted documents from source: {request.source}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/route-logs")
async def get_route_logs(limit: int = 50):
    return _route_logs[-limit:]


@router.get("/health")
async def health():
    return {"status": "ok", "demo_mode": _is_memory_mode()}
