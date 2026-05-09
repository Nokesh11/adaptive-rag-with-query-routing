from langchain_core.documents import Document
from backend.ingestion.vector_store import get_retriever
from backend.core.logging import get_logger

logger = get_logger(__name__)


def retrieve_from_vectorstore(query: str, k: int | None = None) -> list[Document]:
    """Semantic search with MMR to reduce redundancy."""
    retriever = get_retriever(search_type="mmr", k=k)
    docs = retriever.invoke(query)
    logger.info("vectorstore_retrieved", query=query[:60], count=len(docs))
    return docs
