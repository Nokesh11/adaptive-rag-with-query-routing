from langchain_core.documents import Document
from langchain_community.tools.tavily_search import TavilySearchResults
from backend.core.config import get_settings
from backend.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


def retrieve_from_web(query: str) -> list[Document]:
    """Search the web using Tavily and return results as Documents."""
    tool = TavilySearchResults(
        max_results=settings.web_search_results,
        tavily_api_key=settings.tavily_api_key,
        include_raw_content=True,
    )
    results = tool.invoke({"query": query})

    docs = []
    for r in results:
        doc = Document(
            page_content=r.get("content", r.get("raw_content", "")),
            metadata={
                "source": r.get("url", "web"),
                "title": r.get("title", ""),
                "score": r.get("score", 0.0),
                "source_type": "web_search",
            },
        )
        docs.append(doc)

    logger.info("web_retrieved", query=query[:60], count=len(docs))
    return docs
