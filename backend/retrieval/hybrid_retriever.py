import asyncio
from langchain_core.documents import Document
from backend.retrieval.vector_retriever import retrieve_from_vectorstore
from backend.retrieval.web_retriever import retrieve_from_web
from backend.retrieval.reranker import rerank
from backend.core.config import get_settings
from backend.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


def _deduplicate(docs: list[Document]) -> list[Document]:
    seen: set[str] = set()
    unique = []
    for doc in docs:
        key = doc.page_content[:200]
        if key not in seen:
            seen.add(key)
            unique.append(doc)
    return unique


async def _fetch_all(query: str) -> tuple[list[Document], list[Document]]:
    loop = asyncio.get_event_loop()
    vector_task = loop.run_in_executor(None, retrieve_from_vectorstore, query)
    web_task = loop.run_in_executor(None, retrieve_from_web, query)
    return await asyncio.gather(vector_task, web_task)


def retrieve_hybrid(query: str) -> list[Document]:
    """Run vector + web search in parallel, deduplicate, then rerank."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Already in async context (e.g. FastAPI) — use thread pool
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                vector_future = pool.submit(retrieve_from_vectorstore, query)
                web_future = pool.submit(retrieve_from_web, query)
                vector_docs = vector_future.result()
                web_docs = web_future.result()
        else:
            vector_docs, web_docs = loop.run_until_complete(_fetch_all(query))
    except RuntimeError:
        vector_docs = retrieve_from_vectorstore(query)
        web_docs = retrieve_from_web(query)

    for doc in vector_docs:
        doc.metadata["source_type"] = "vectorstore"
    for doc in web_docs:
        doc.metadata.setdefault("source_type", "web_search")

    combined = _deduplicate(vector_docs + web_docs)
    reranked = rerank(query, combined, top_k=settings.top_k_results)

    logger.info(
        "hybrid_retrieved",
        vector_count=len(vector_docs),
        web_count=len(web_docs),
        after_dedup=len(combined),
        after_rerank=len(reranked),
    )
    return reranked
