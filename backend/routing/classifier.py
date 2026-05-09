from enum import Enum
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from backend.core.config import get_settings
from backend.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class RouteType(str, Enum):
    VECTORSTORE = "vectorstore"
    WEB_SEARCH = "web_search"
    DIRECT_LLM = "direct_llm"
    HYBRID = "hybrid"


class RouteDecision(BaseModel):
    route: RouteType = Field(description="The selected retrieval strategy")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score for this routing decision")
    reasoning: str = Field(description="Brief explanation of why this route was chosen")


ROUTING_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a query routing expert for a RAG (Retrieval-Augmented Generation) system.

Classify the user query into exactly one of these routes:

- **vectorstore**: Query asks about specific content from uploaded documents, PDFs, or knowledge base.
  Example: "What does the paper say about X?", "According to the document...", "Summarize chapter 3"

- **web_search**: Query requires current/recent information, news, live data, or events after your training cutoff.
  Example: "Latest news on...", "Current price of...", "What happened recently with..."

- **direct_llm**: Query is general knowledge, factual, mathematical, or conversational — no retrieval needed.
  Example: "What is the capital of France?", "Explain recursion", "Write a poem about..."

- **hybrid**: Query requires BOTH document knowledge AND current web information, or is complex enough to benefit from multiple sources.
  Example: "Compare what this document says vs. current research", "How does X (from the paper) apply to recent events?"

Return a confidence score 0.0-1.0. If confidence < 0.7, prefer 'hybrid' as the safe default.
"""),
    ("human", "Query: {query}"),
])


def _get_llm_with_structured_output():
    if settings.llm_provider == "groq":
        from langchain_groq import ChatGroq
        llm = ChatGroq(model=settings.llm_model, groq_api_key=settings.groq_api_key, temperature=0)
    else:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model=settings.openai_model, openai_api_key=settings.openai_api_key, temperature=0)

    return llm.with_structured_output(RouteDecision)


def classify_query(query: str) -> RouteDecision:
    """Classify a user query into a retrieval route."""
    chain = ROUTING_PROMPT | _get_llm_with_structured_output()
    decision: RouteDecision = chain.invoke({"query": query})

    # Apply confidence threshold — fall back to hybrid if uncertain
    if decision.confidence < settings.confidence_threshold:
        logger.info(
            "routing_confidence_below_threshold",
            original_route=decision.route,
            confidence=decision.confidence,
            fallback="hybrid",
        )
        decision = RouteDecision(
            route=RouteType.HYBRID,
            confidence=decision.confidence,
            reasoning=f"Low confidence ({decision.confidence:.2f}) on '{decision.route}' — defaulting to hybrid. Original: {decision.reasoning}",
        )

    logger.info(
        "query_classified",
        query=query[:80],
        route=decision.route,
        confidence=decision.confidence,
    )
    return decision
