from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from backend.core.config import get_settings
from backend.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

_embeddings: OpenAIEmbeddings | None = None
_vector_store: Chroma | None = None


def _get_embeddings() -> OpenAIEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = OpenAIEmbeddings(
            model=settings.embedding_model,
            openai_api_key=settings.openai_api_key,
        )
    return _embeddings


def _is_memory_mode() -> bool:
    return settings.chroma_persist_dir.lower() in ("memory", "", "none")


def get_vector_store() -> Chroma:
    global _vector_store
    if _vector_store is None:
        kwargs: dict = {
            "collection_name": settings.chroma_collection_name,
            "embedding_function": _get_embeddings(),
        }
        if not _is_memory_mode():
            kwargs["persist_directory"] = settings.chroma_persist_dir
        _vector_store = Chroma(**kwargs)
        if _is_memory_mode():
            logger.info("chroma_mode", mode="in-memory (demo)")
        else:
            logger.info("chroma_mode", mode="persistent", path=settings.chroma_persist_dir)
    return _vector_store


def add_documents(chunks: list[Document]) -> list[str]:
    store = get_vector_store()
    ids = store.add_documents(chunks)
    logger.info("added_to_vector_store", count=len(chunks), ids_sample=ids[:3])
    return ids


def delete_documents_by_source(source: str) -> None:
    store = get_vector_store()
    results = store.get(where={"source": source})
    if results["ids"]:
        store.delete(ids=results["ids"])
        logger.info("deleted_from_vector_store", source=source, count=len(results["ids"]))


def list_sources() -> list[dict]:
    store = get_vector_store()
    results = store.get()
    sources: dict[str, int] = {}
    for meta in results.get("metadatas", []):
        src = meta.get("source", "unknown")
        sources[src] = sources.get(src, 0) + 1
    return [{"source": k, "chunk_count": v} for k, v in sources.items()]


def get_retriever(search_type: str = "mmr", k: int | None = None):
    store = get_vector_store()
    k = k or settings.top_k_results
    return store.as_retriever(
        search_type=search_type,
        search_kwargs={"k": k, "fetch_k": k * 3} if search_type == "mmr" else {"k": k},
    )
