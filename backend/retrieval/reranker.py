from langchain_core.documents import Document
from sentence_transformers import CrossEncoder
from backend.core.logging import get_logger

logger = get_logger(__name__)

_cross_encoder: CrossEncoder | None = None


def _get_cross_encoder() -> CrossEncoder:
    global _cross_encoder
    if _cross_encoder is None:
        _cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
    return _cross_encoder


def rerank(query: str, docs: list[Document], top_k: int = 5) -> list[Document]:
    """Re-rank documents using a cross-encoder model for higher precision."""
    if not docs:
        return docs

    encoder = _get_cross_encoder()
    pairs = [(query, doc.page_content) for doc in docs]
    scores = encoder.predict(pairs)

    scored = sorted(zip(scores, docs), key=lambda x: x[0], reverse=True)
    reranked = [doc for _, doc in scored[:top_k]]

    for i, (score, doc) in enumerate(scored[:top_k]):
        reranked[i].metadata["rerank_score"] = float(score)

    logger.info("reranked_documents", input=len(docs), output=len(reranked), top_score=float(scores.max()))
    return reranked
