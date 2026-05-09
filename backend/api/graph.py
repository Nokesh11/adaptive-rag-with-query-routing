"""
LangGraph-based Adaptive RAG orchestration graph.

Flow:
  classify_query → route_decision → [vector_retrieve | web_search | direct_llm | hybrid_retrieve]
                                            ↓
                                     merge_context
                                            ↓
                                     generate_answer
                                            ↓
                                     validate_answer  ← Self-RAG loop (max 2 retries)
                                            ↓
                                     return_response
"""

import uuid
from typing import Annotated, TypedDict, Literal
from langchain_core.documents import Document
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

from backend.routing.classifier import classify_query, RouteDecision, RouteType
from backend.retrieval.vector_retriever import retrieve_from_vectorstore
from backend.retrieval.web_retriever import retrieve_from_web
from backend.retrieval.hybrid_retriever import retrieve_hybrid
from backend.generation.generator import generate_answer, validate_answer
from backend.core.logging import get_logger

logger = get_logger(__name__)

MAX_RETRIES = 2


class GraphState(TypedDict):
    # Conversation
    messages: Annotated[list[BaseMessage], add_messages]
    query: str
    conversation_id: str

    # Routing
    route_decision: RouteDecision | None
    route_log: list[dict]

    # Retrieval
    retrieved_docs: list[Document]

    # Generation
    answer: str
    retry_count: int
    is_valid: bool

    # Metadata for the API response
    sources: list[dict]


# ─── Node implementations ────────────────────────────────────────────────────

def node_classify(state: GraphState) -> dict:
    query = state["query"]
    decision = classify_query(query)
    log_entry = {
        "step": "classify",
        "route": decision.route,
        "confidence": decision.confidence,
        "reasoning": decision.reasoning,
    }
    return {
        "route_decision": decision,
        "route_log": state.get("route_log", []) + [log_entry],
    }


def node_vector_retrieve(state: GraphState) -> dict:
    query = state["query"]
    # On retry, augment query with context from the validation
    if state.get("retry_count", 0) > 0 and state.get("route_decision"):
        refined = _get_refined_query(state)
        query = refined if refined else query

    docs = retrieve_from_vectorstore(query)
    return {"retrieved_docs": docs}


def node_web_search(state: GraphState) -> dict:
    query = state["query"]
    if state.get("retry_count", 0) > 0:
        refined = _get_refined_query(state)
        query = refined if refined else query
    docs = retrieve_from_web(query)
    return {"retrieved_docs": docs}


def node_direct_llm(state: GraphState) -> dict:
    # No retrieval for direct LLM route
    return {"retrieved_docs": []}


def node_hybrid_retrieve(state: GraphState) -> dict:
    query = state["query"]
    if state.get("retry_count", 0) > 0:
        refined = _get_refined_query(state)
        query = refined if refined else query
    docs = retrieve_hybrid(query)
    return {"retrieved_docs": docs}


def node_generate(state: GraphState) -> dict:
    answer = generate_answer(state["query"], state["retrieved_docs"])
    sources = _extract_sources(state["retrieved_docs"])
    return {"answer": answer, "sources": sources}


def node_validate(state: GraphState) -> dict:
    # Skip validation for direct_llm — no context to check faithfulness against
    if state.get("route_decision") and state["route_decision"].route == RouteType.DIRECT_LLM:
        return {
            "is_valid": True,
            "retry_count": 0,
            "route_log": state.get("route_log", []) + [{"step": "validate", "retry": 0, "is_faithful": True, "reason": "Direct LLM — no context to validate against"}],
        }

    result = validate_answer(state["query"], state["retrieved_docs"], state["answer"])
    retry_count = state.get("retry_count", 0)

    log_entry = {
        "step": "validate",
        "retry": retry_count,
        "is_faithful": result.is_faithful,
        "reason": result.reason,
    }
    if not result.is_faithful and result.refined_query:
        log_entry["refined_query"] = result.refined_query

    return {
        "is_valid": result.is_faithful,
        "retry_count": retry_count + (0 if result.is_faithful else 1),
        "route_log": state.get("route_log", []) + [log_entry],
        # Store refined query in the query field for retry
        "query": result.refined_query if (not result.is_faithful and result.refined_query) else state["query"],
    }


def node_respond(state: GraphState) -> dict:
    ai_msg = AIMessage(content=state["answer"])
    return {"messages": [ai_msg]}


# ─── Conditional routing ─────────────────────────────────────────────────────

def route_after_classify(state: GraphState) -> Literal["vector_retrieve", "web_search", "direct_llm", "hybrid_retrieve"]:
    route = state["route_decision"].route
    mapping = {
        RouteType.VECTORSTORE: "vector_retrieve",
        RouteType.WEB_SEARCH: "web_search",
        RouteType.DIRECT_LLM: "direct_llm",
        RouteType.HYBRID: "hybrid_retrieve",
    }
    return mapping[route]


def route_after_validate(state: GraphState) -> Literal["generate", "respond"]:
    if state["is_valid"] or state.get("retry_count", 0) >= MAX_RETRIES:
        return "respond"
    # Re-route through the same retrieval strategy with refined query
    route = state["route_decision"].route
    mapping = {
        RouteType.VECTORSTORE: "vector_retrieve",
        RouteType.WEB_SEARCH: "web_search",
        RouteType.DIRECT_LLM: "direct_llm",
        RouteType.HYBRID: "hybrid_retrieve",
    }
    return mapping.get(route, "respond")


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _get_refined_query(state: GraphState) -> str:
    logs = state.get("route_log", [])
    for entry in reversed(logs):
        if entry.get("step") == "validate" and entry.get("refined_query"):
            return entry["refined_query"]
    return ""


def _extract_sources(docs: list[Document]) -> list[dict]:
    sources = []
    seen = set()
    for doc in docs:
        src = doc.metadata.get("source", "unknown")
        if src not in seen:
            seen.add(src)
            sources.append({
                "source": src,
                "title": doc.metadata.get("title", src),
                "source_type": doc.metadata.get("source_type", "vectorstore"),
                "page": doc.metadata.get("page", None),
            })
    return sources


# ─── Build the graph ─────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph = StateGraph(GraphState)

    graph.add_node("classify", node_classify)
    graph.add_node("vector_retrieve", node_vector_retrieve)
    graph.add_node("web_search", node_web_search)
    graph.add_node("direct_llm", node_direct_llm)
    graph.add_node("hybrid_retrieve", node_hybrid_retrieve)
    graph.add_node("generate", node_generate)
    graph.add_node("validate", node_validate)
    graph.add_node("respond", node_respond)

    graph.set_entry_point("classify")

    graph.add_conditional_edges("classify", route_after_classify)

    for retrieval_node in ["vector_retrieve", "web_search", "direct_llm", "hybrid_retrieve"]:
        graph.add_edge(retrieval_node, "generate")

    graph.add_edge("generate", "validate")

    graph.add_conditional_edges(
        "validate",
        route_after_validate,
        {
            "respond": "respond",
            "generate": "generate",
            "vector_retrieve": "vector_retrieve",
            "web_search": "web_search",
            "direct_llm": "direct_llm",
            "hybrid_retrieve": "hybrid_retrieve",
        },
    )

    graph.add_edge("respond", END)
    return graph


_compiled_graph = None


def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph().compile()
    return _compiled_graph


def run_query(query: str, conversation_id: str | None = None) -> dict:
    """Main entry point: run a query through the adaptive RAG graph."""
    graph = get_graph()
    conversation_id = conversation_id or str(uuid.uuid4())

    initial_state: GraphState = {
        "messages": [HumanMessage(content=query)],
        "query": query,
        "conversation_id": conversation_id,
        "route_decision": None,
        "route_log": [],
        "retrieved_docs": [],
        "answer": "",
        "retry_count": 0,
        "is_valid": False,
        "sources": [],
    }

    final_state = graph.invoke(initial_state)

    return {
        "answer": final_state["answer"],
        "route": final_state["route_decision"].route if final_state["route_decision"] else "unknown",
        "confidence": final_state["route_decision"].confidence if final_state["route_decision"] else 0.0,
        "sources": final_state["sources"],
        "route_log": final_state["route_log"],
        "conversation_id": conversation_id,
        "retries": final_state.get("retry_count", 0),
    }
