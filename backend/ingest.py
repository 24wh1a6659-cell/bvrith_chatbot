"""
Document ingestion module for BVRIT Hyderabad AI Assistant.

This module handles loading DOCX documents, splitting them into chunks,
generating embeddings using OpenAI's text-embedding-3-small model via OpenRouter,
and storing them in ChromaDB for semantic retrieval.
"""

import os
import logging
from typing import List, Optional
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# =============================================================================
# Configuration
# =============================================================================

# Path to the directory containing DOCX knowledge base files
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

# ChromaDB persistent directory
CHROMA_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    os.getenv("CHROMA_DB_PATH", "./chroma_db")
)

# Chunking parameters
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))

# Collection name
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "bvrith_knowledge_base")

# Embedding model
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

# OpenRouter base URL for embeddings
OPENROUTER_BASE_URL = os.getenv(
    "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
)


# =============================================================================
# Document Loading Functions
# =============================================================================

def get_docx_files(data_dir: Optional[str] = None) -> List[str]:
    """
    Get all DOCX files from the data directory.
    
    Args:
        data_dir: Path to the data directory. Defaults to DATA_DIR.
    
    Returns:
        List of paths to DOCX files.
    """
    if data_dir is None:
        data_dir = DATA_DIR
    
    data_path = Path(data_dir)
    if not data_path.exists():
        logger.warning(f"Data directory not found: {data_dir}")
        return []
    
    docx_files = list(data_path.glob("*.docx"))
    logger.info(f"Found {len(docx_files)} DOCX files in {data_dir}")
    
    return [str(f) for f in docx_files]


def load_documents(file_paths: List[str]) -> List[Document]:
    """
    Load documents from a list of file paths using Docx2txtLoader.
    
    Args:
        file_paths: List of paths to DOCX files.
    
    Returns:
        List of loaded Document objects.
    """
    documents = []
    
    for file_path in file_paths:
        try:
            logger.info(f"Loading document: {file_path}")
            loader = Docx2txtLoader(file_path)
            docs = loader.load()
            
            # Add metadata
            for doc in docs:
                filename = Path(file_path).name
                doc.metadata["source_file"] = filename
                doc.metadata["source"] = filename.replace(".docx", "")
                
            documents.extend(docs)
            logger.info(f"Loaded {len(docs)} pages from {file_path}")
            
        except Exception as e:
            logger.error(f"Error loading {file_path}: {str(e)}")
    
    logger.info(f"Total documents loaded: {len(documents)}")
    return documents


# =============================================================================
# Text Splitting Functions
# =============================================================================

def split_documents(
    documents: List[Document],
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP
) -> List[Document]:
    """
    Split documents into chunks using RecursiveCharacterTextSplitter.
    
    Args:
        documents: List of Document objects to split.
        chunk_size: Maximum chunk size in characters.
        chunk_overlap: Overlap between chunks in characters.
    
    Returns:
        List of chunked Document objects with metadata.
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
    )
    
    chunks = text_splitter.split_documents(documents)
    logger.info(f"Split {len(documents)} documents into {len(chunks)} chunks")
    
    # Add chunk index metadata
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = i
        chunk.metadata["chunk_size"] = len(chunk.page_content)
    
    return chunks


# =============================================================================
# Embedding and Vector Store Functions
# =============================================================================

def create_embeddings(
    model_name: str = EMBEDDING_MODEL,
    api_key: Optional[str] = None
) -> OpenAIEmbeddings:
    """
    Create OpenAI embeddings instance configured for OpenRouter.
    
    Args:
        model_name: Name of the embedding model to use.
        api_key: API key for OpenRouter or OpenAI.
    
    Returns:
        Configured OpenAIEmbeddings instance.
    """
    if api_key is None:
        api_key = os.getenv("OPENROUTER_API_KEY")
    
    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY not found. Please set it in .env file."
        )
    
    embeddings = OpenAIEmbeddings(
        model=model_name,
        openai_api_key=api_key,
        openai_api_base=OPENROUTER_BASE_URL,
    )
    
    return embeddings


def create_vector_store(
    chunks: List[Document],
    embeddings: OpenAIEmbeddings,
    persist_directory: str = CHROMA_DB_PATH,
    collection_name: str = COLLECTION_NAME
) -> Chroma:
    """
    Create and persist a ChromaDB vector store from document chunks.
    
    Args:
        chunks: List of Document chunks to embed and store.
        embeddings: OpenAIEmbeddings instance for generating embeddings.
        persist_directory: Directory to persist the vector store.
        collection_name: Name of the ChromaDB collection.
    
    Returns:
        Persisted Chroma vector store instance.
    """
    # Ensure the persist directory exists
    Path(persist_directory).mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Creating vector store in {persist_directory}")
    logger.info(f"Collection name: {collection_name}")
    logger.info(f"Number of chunks to embed: {len(chunks)}")
    
    # Create vector store from documents
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_directory,
        collection_name=collection_name,
    )
    
    # Persist the database
    vector_store.persist()
    logger.info(f"Vector store persisted with {vector_store._collection.count()} documents")
    
    return vector_store


# =============================================================================
# Main Ingestion Pipeline
# =============================================================================

def run_ingestion_pipeline(
    data_dir: Optional[str] = None,
    persist_directory: Optional[str] = None,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
    force_reindex: bool = False
) -> Chroma:
    """
    Run the complete document ingestion pipeline.
    
    Steps:
    1. Load DOCX files from data directory
    2. Split documents into chunks
    3. Generate embeddings
    4. Store in ChromaDB
    
    Args:
        data_dir: Path to data directory with DOCX files.
        persist_directory: Path to persist ChromaDB.
        chunk_size: Size of text chunks.
        chunk_overlap: Overlap between chunks.
        force_reindex: If True, reindex even if vector store exists.
    
    Returns:
        Chroma vector store instance.
    """
    if data_dir is None:
        data_dir = DATA_DIR
    if persist_directory is None:
        persist_directory = CHROMA_DB_PATH
    if chunk_size is None:
        chunk_size = CHUNK_SIZE
    if chunk_overlap is None:
        chunk_overlap = CHUNK_OVERLAP
    
    # Check if vector store already exists and reindexing is not forced
    if not force_reindex and Path(persist_directory).exists():
        existing_files = list(Path(persist_directory).glob("*"))
        if existing_files:
            logger.info(
                f"Vector store already exists at {persist_directory}. "
                "Loading existing store."
            )
            embeddings = create_embeddings()
            vector_store = Chroma(
                persist_directory=persist_directory,
                embedding_function=embeddings,
                collection_name=COLLECTION_NAME,
            )
            return vector_store
    
    logger.info("=" * 60)
    logger.info("Starting Document Ingestion Pipeline")
    logger.info("=" * 60)
    
    # Step 1: Get DOCX files
    docx_files = get_docx_files(data_dir)
    if not docx_files:
        logger.warning("No DOCX files found. Please add documents to the data folder.")
        raise FileNotFoundError(
            f"No DOCX files found in {data_dir}. "
            "Please add your college knowledge base documents."
        )
    
    # Step 2: Load documents
    documents = load_documents(docx_files)
    
    # Step 3: Split into chunks
    chunks = split_documents(documents, chunk_size, chunk_overlap)
    
    # Step 4: Create embeddings
    embeddings = create_embeddings()
    
    # Step 5: Create and persist vector store
    vector_store = create_vector_store(
        chunks=chunks,
        embeddings=embeddings,
        persist_directory=persist_directory,
        collection_name=COLLECTION_NAME,
    )
    
    logger.info("=" * 60)
    logger.info("Document Ingestion Complete")
    logger.info(f"Total chunks stored: {len(chunks)}")
    logger.info("=" * 60)
    
    return vector_store


def get_vector_store_count(persist_directory: Optional[str] = None) -> int:
    """
    Get the number of documents in the vector store.
    
    Args:
        persist_directory: Path to the ChromaDB directory.
    
    Returns:
        Number of documents in the collection.
    """
    if persist_directory is None:
        persist_directory = CHROMA_DB_PATH
    
    try:
        if Path(persist_directory).exists():
            embeddings = create_embeddings()
            vector_store = Chroma(
                persist_directory=persist_directory,
                embedding_function=embeddings,
                collection_name=COLLECTION_NAME,
            )
            return vector_store._collection.count()
    except Exception as e:
        logger.error(f"Error getting vector store count: {str(e)}")
    
    return 0


# =============================================================================
# Entry Point
# =============================================================================

if __name__ == "__main__":
    """Run ingestion when executed directly."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Ingest knowledge base documents into ChromaDB"
    )
    parser.add_argument(
        "--force", "-f",
        action="store_true",
        help="Force reindexing even if vector store exists"
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default=DATA_DIR,
        help=f"Path to data directory (default: {DATA_DIR})"
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=CHUNK_SIZE,
        help=f"Chunk size in characters (default: {CHUNK_SIZE})"
    )
    
    args = parser.parse_args()
    
    try:
        vector_store = run_ingestion_pipeline(
            data_dir=args.data_dir,
            force_reindex=args.force,
            chunk_size=args.chunk_size,
        )
        count = vector_store._collection.count()
        print(f"\n✅ Ingestion complete! Vector store contains {count} document chunks.")
        print(f"📁 Stored at: {CHROMA_DB_PATH}")
        
    except Exception as e:
        print(f"\n❌ Ingestion failed: {str(e)}")
        print("\nPlease ensure:")
        print("  1. OPENROUTER_API_KEY is set in .env file")
        print("  2. DOCX files are present in the data/ directory")
        print("  3. All dependencies are installed: pip install -r requirements.txt")