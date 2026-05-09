from pathlib import Path
from langchain_core.documents import Document
from langchain_community.document_loaders import PyMuPDFLoader, WebBaseLoader, TextLoader
from backend.core.logging import get_logger

logger = get_logger(__name__)


def load_pdf(file_path: str) -> list[Document]:
    loader = PyMuPDFLoader(file_path)
    docs = loader.load()
    logger.info("loaded_pdf", path=file_path, pages=len(docs))
    return docs


def load_url(url: str) -> list[Document]:
    loader = WebBaseLoader(url)
    docs = loader.load()
    logger.info("loaded_url", url=url, chunks=len(docs))
    return docs


def load_text(file_path: str) -> list[Document]:
    loader = TextLoader(file_path, encoding="utf-8")
    docs = loader.load()
    logger.info("loaded_text", path=file_path, chunks=len(docs))
    return docs


def load_document(source: str) -> list[Document]:
    """Auto-detect source type and load."""
    if source.startswith("http://") or source.startswith("https://"):
        return load_url(source)

    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"Document not found: {source}")

    match path.suffix.lower():
        case ".pdf":
            return load_pdf(source)
        case ".txt" | ".md":
            return load_text(source)
        case _:
            raise ValueError(f"Unsupported file type: {path.suffix}")
