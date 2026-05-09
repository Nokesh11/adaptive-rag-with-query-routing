from pathlib import Path
from backend.ingestion.loader import load_document
from backend.ingestion.chunker import chunk_documents
from backend.ingestion.vector_store import add_documents
from backend.core.logging import get_logger

logger = get_logger(__name__)


def ingest(source: str) -> dict:
    """Full ingestion pipeline: load → chunk → embed → store."""
    logger.info("ingestion_started", source=source)

    docs = load_document(source)
    source_name = Path(source).name if not source.startswith("http") else source
    chunks = chunk_documents(docs, source_name=source_name)
    ids = add_documents(chunks)

    result = {
        "source": source_name,
        "pages_loaded": len(docs),
        "chunks_stored": len(chunks),
        "document_ids": ids,
    }
    logger.info("ingestion_complete", **result)
    return result
