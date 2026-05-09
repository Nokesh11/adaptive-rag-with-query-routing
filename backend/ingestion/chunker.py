from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.core.logging import get_logger

logger = get_logger(__name__)

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=512,
    chunk_overlap=50,
    separators=["\n\n", "\n", ". ", " ", ""],
)


def chunk_documents(docs: list[Document], source_name: str = "") -> list[Document]:
    chunks = _splitter.split_documents(docs)

    for i, chunk in enumerate(chunks):
        chunk.metadata.setdefault("source", source_name)
        chunk.metadata["chunk_id"] = i
        chunk.metadata["chunk_total"] = len(chunks)

    logger.info("chunked_documents", source=source_name, input_docs=len(docs), output_chunks=len(chunks))
    return chunks
