"""
Document retriever module for BVRIT Hyderabad AI Assistant.

This module handles semantic search over the ChromaDB vector store,
retrieving the most relevant document chunks for a given query.

Optimized for:
- Singleton vector store (loaded once, reused)
- Raw similarity search (no threshold filtering - OpenRouter embeddings
  don't return normalized relevance scores)
- Top-K = 3 for speed
"""

import os
import logging
from typing import List, Optional, Tuple
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

load_dotenv()

# =============================================================================
# Configuration
# =============================================================================

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
CHROMA_DB_PATH = os.path.join(BASE_DIR, os.getenv("CHROMA_DB_PATH", "chroma_db"))
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "bvrith_knowledge_base")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
TOP_K = int(os.getenv("TOP_K", "3"))

OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")


# =============================================================================
# Global singleton cache
# =============================================================================

_vector_store_cache: Optional[Chroma] = None


def load_vector_store() -> Optional[Chroma]:
    """Load ChromaDB once and cache it globally."""
    global _vector_store_cache

    if _vector_store_cache is not None:
        return _vector_store_cache

    if not Path(CHROMA_DB_PATH).exists():
        logger.warning(f"Vector store not found at {CHROMA_DB_PATH}")
        return None

    try:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY not found in environment")

        embeddings = OpenAIEmbeddings(
            model=EMBEDDING_MODEL,
            openai_api_key=api_key,
            openai_api_base=OPENROUTER_BASE_URL,
        )

        _vector_store_cache = Chroma(
            persist_directory=CHROMA_DB_PATH,
            embedding_function=embeddings,
            collection_name=COLLECTION_NAME,
        )

        count = _vector_store_cache._collection.count()
        logger.info(f"Vector store loaded (once): {count} documents")

        if count == 0:
            _vector_store_cache = None
            return None

        return _vector_store_cache

    except Exception as e:
        logger.error(f"Error loading vector store: {str(e)}")
        return None


def reset_vector_store_cache():
    """Force reload on next access (call after re-ingestion)."""
    global _vector_store_cache
    _vector_store_cache = None


# =============================================================================
# Retrieval
# =============================================================================

def retrieve_documents(query: str, k: int = TOP_K) -> List[Document]:
    """
    Retrieve top-k relevant chunks using raw similarity search.
    
    NOTE: We use similarity_search (not similarity_search_with_relevance_scores)
    because OpenRouter embeddings with ChromaDB return non-normalised scores
    that cannot be used as 0-1 relevance thresholds.
    
    Args:
        query: User question.
        k: Number of chunks to return (default 3).
    
    Returns:
        List of relevant Document objects with source metadata.
    """
    vector_store = load_vector_store()
    if vector_store is None:
        return []

    try:
        docs = vector_store.similarity_search(query=query, k=k)

        for doc in docs:
            source = doc.metadata.get("source", doc.metadata.get("source_file", "BVRIT Knowledge Base"))
            doc.metadata["retrieved"] = True

        logger.info(f"Retrieved {len(docs)} chunks for query (k={k})")
        return docs

    except Exception as e:
        logger.error(f"Retrieval error: {str(e)}")
        return []


def format_context(documents: List[Document]) -> str:
    """Format retrieved documents into a single context string with source markers."""
    if not documents:
        return ""

    parts = []
    for i, doc in enumerate(documents, 1):
        source = doc.metadata.get("source", doc.metadata.get("source_file", "Unknown"))
        content = doc.page_content.strip()
        parts.append(f"[Chunk {i} | Source: {source}]\n{content}")

    return "\n\n".join(parts)


def extract_sources(documents: List[Document]) -> List[str]:
    """Return unique source names from retrieved docs."""
    seen = set()
    sources = []
    for doc in documents:
        s = doc.metadata.get("source", doc.metadata.get("source_file", "Unknown"))
        if s not in seen:
            seen.add(s)
            sources.append(s)
    return sources


def check_vector_store_status() -> Tuple[bool, int]:
    """Return (available, document_count)."""
    vs = load_vector_store()
    if vs is None:
        return False, 0
    try:
        return True, vs._collection.count()
    except Exception:
        return False, 0


# =============================================================================
# Retriever Class
# =============================================================================

class BVRITRetriever:
    """Lightweight retriever that delegates to the singleton vector store."""

    def __init__(self, k: int = TOP_K):
        self.k = k

    def search(self, query: str, k: Optional[int] = None) -> List[Document]:
        return retrieve_documents(query, k or self.k)

    def get_context(self, query: str) -> str:
        return format_context(self.search(query))

    def get_status(self) -> Tuple[bool, int]:
        return check_vector_store_status()


# Singleton accessor
_global_retriever: Optional[BVRITRetriever] = None


def get_retriever() -> BVRITRetriever:
    global _global_retriever
    if _global_retriever is None:
        _global_retriever = BVRITRetriever()
    return _global_retriever