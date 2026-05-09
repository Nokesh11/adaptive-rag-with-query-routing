from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from backend.core.config import get_settings
from backend.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

ANSWER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a helpful AI assistant. Answer the user's question based on the provided context.

Rules:
- If context is provided, base your answer primarily on it
- Cite sources when referencing specific information (use [Source: <source_name>] format)
- If the context doesn't contain enough information, say so and provide what general knowledge you have
- Be concise and accurate
- For direct_llm route (no context), answer from your knowledge directly

Context:
{context}
"""),
    ("human", "{question}"),
])

VALIDATION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a factual accuracy validator.

Given a question, retrieved context, and a generated answer, determine if the answer is faithful to the context.

Question: {question}
Context: {context}
Answer: {answer}

Is this answer faithful to the context? If context was empty, was the answer reasonable general knowledge?
Respond with JSON: {{"is_faithful": true/false, "reason": "brief explanation", "refined_query": "improved query if not faithful"}}
"""),
    ("human", "Validate the answer above."),
])


class ValidationResult(BaseModel):
    is_faithful: bool
    reason: str
    refined_query: str = Field(default="")


def _get_llm():
    if settings.llm_provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(model=settings.llm_model, groq_api_key=settings.groq_api_key, temperature=0.1)
    else:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=settings.openai_model, openai_api_key=settings.openai_api_key, temperature=0.1)


def format_context(docs: list[Document]) -> str:
    if not docs:
        return "No context retrieved."
    parts = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "unknown")
        parts.append(f"[{i}] Source: {source}\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


def generate_answer(question: str, docs: list[Document]) -> str:
    context = format_context(docs)
    llm = _get_llm()
    chain = ANSWER_PROMPT | llm
    response = chain.invoke({"question": question, "context": context})
    answer = response.content
    logger.info("answer_generated", question=question[:60], answer_len=len(answer))
    return answer


def validate_answer(question: str, docs: list[Document], answer: str) -> ValidationResult:
    context = format_context(docs)
    llm = _get_llm().with_structured_output(ValidationResult)
    chain = VALIDATION_PROMPT | llm
    result: ValidationResult = chain.invoke({
        "question": question,
        "context": context,
        "answer": answer,
    })
    logger.info("answer_validated", is_faithful=result.is_faithful, reason=result.reason[:80])
    return result
