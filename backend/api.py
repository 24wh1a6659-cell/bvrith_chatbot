"""
FastAPI Backend API for BVRIT Hyderabad AI Assistant.

This module provides REST API endpoints for the chatbot,
including chat, ingestion, status, and evaluation endpoints.
"""

import os
import logging
from typing import Dict, List, Optional
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Import local modules
from backend.rag_chain import get_rag_pipeline, RAGPipeline, process_rag_query
from backend.ingest import run_ingestion_pipeline, get_vector_store_count
from backend.retriever import check_vector_store_status

# Configure logging FIRST so logger is available for subsequent imports
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Exercise 3: Long-term persistent memory
try:
    from memory.profile_manager import (
        get_profile_injection,
        process_message_updates,
        load_profile,
    )
    from memory.database import init_db as _init_memory_db
    PERSISTENT_MEMORY_AVAILABLE = True
    logger.info("[API] Persistent memory module loaded successfully")
except ImportError as _mem_import_err:
    PERSISTENT_MEMORY_AVAILABLE = False
    logger.warning(f"[API] Persistent memory not available: {_mem_import_err}")

# Exercise 4: Personalized responses
try:
    from backend.personalization import (
        build_personalized_system_prompt,
        get_personalization_context,
    )
    PERSONALIZATION_AVAILABLE = True
    logger.info("[API] Personalization module loaded successfully")
except ImportError as _pers_import_err:
    PERSONALIZATION_AVAILABLE = False
    logger.warning(f"[API] Personalization not available: {_pers_import_err}")

# Exercise 5: Privacy, Right to Be Forgotten & Memory Policy
try:
    from privacy.privacy_manager import (
        is_clear_data_request,
        execute_clear_data,
        run_startup_cleanup,
        is_sensitive_content,
        PRIVACY_NOTICE,
    )
    PRIVACY_AVAILABLE = True
    logger.info("[API] Privacy module loaded successfully")
except ImportError as _priv_import_err:
    PRIVACY_AVAILABLE = False
    logger.warning(f"[API] Privacy module not available: {_priv_import_err}")

# =============================================================================
# Configuration
# =============================================================================

API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
APP_NAME = os.getenv("APP_NAME", "BVRIT Hyderabad AI Assistant")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"


# =============================================================================
# Pydantic Models
# =============================================================================

class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    query: str = Field(..., min_length=1, max_length=2000, description="User query")
    chat_history: Optional[List[Dict[str, str]]] = Field(
        default=None,
        description="Previous chat messages for context"
    )
    top_k: Optional[int] = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of documents to retrieve"
    )
    user_id: Optional[str] = Field(
        default="default_user",
        description="User identifier for persistent memory (Exercise 3)"
    )


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    answer: str
    sources: List[str] = Field(default_factory=list)
    relevance_scores: List[float] = Field(default_factory=list)
    chunks_retrieved: int = 0
    citations: List[str] = Field(default_factory=list)
    is_from_knowledge_base: bool = True
    route: Optional[str] = Field(default=None, description="Routing path: conversation|rag|tool|rag_tool")
    tool_called: Optional[str] = Field(default=None, description="Name of tool called if any")
    tool_result: Optional[Dict] = Field(default=None, description="Tool execution result")
    execution_log: Optional[Dict] = Field(default=None, description="Detailed execution log for diagnostics")
    profile_loaded: bool = Field(default=False, description="True when a persistent profile was injected (Exercise 3)")
    profile_updated: bool = Field(default=False, description="True when the profile was updated from this message (Exercise 3)")
    personalization_applied: bool = Field(default=False, description="True when a personalized system prompt was used (Exercise 4)")
    personalization_context: Optional[Dict] = Field(default=None, description="Active personalization settings (Exercise 4)")
    data_cleared: bool = Field(default=False, description="True when this message triggered a right-to-be-forgotten deletion (Exercise 5)")
    privacy_notice_shown: bool = Field(default=False, description="True when this is the user's first interaction and the privacy notice is prepended (Exercise 5)")
    privacy_notice: Optional[str] = Field(default=None, description="Privacy notice text shown on first interaction (Exercise 5)")
    # ── Exercise 1: Observability ─────────────────────────────────────────
    obs_log: Optional[Dict] = Field(
        default=None,
        description="LLM observability log dict for this call (Exercise 1). "
                    "Contains timestamp, model, request_type, tokens, latency, cost, status."
    )


class IngestRequest(BaseModel):
    """Request model for ingestion endpoint."""
    force_reindex: bool = Field(
        default=False,
        description="Force reindexing even if vector store exists"
    )


class IngestResponse(BaseModel):
    """Response model for ingestion endpoint."""
    success: bool
    message: str
    chunks_count: int = 0
    document_count: int = 0


class StatusResponse(BaseModel):
    """Response model for status endpoint."""
    status: str
    vector_store_available: bool
    document_count: int
    chunks_count: int
    llm_model: str
    embedding_model: str
    top_k: int
    api_version: str


class EvaluationRequest(BaseModel):
    """Request model for evaluation endpoint."""
    question: str
    answer: str
    contexts: List[str]


class EvaluationResponse(BaseModel):
    """Response model for evaluation endpoint."""
    faithfulness: Optional[float] = None
    answer_relevancy: Optional[float] = None
    context_precision: Optional[float] = None
    context_recall: Optional[float] = None


# =============================================================================
# Application Lifecycle
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info(f"Starting {APP_NAME} v{APP_VERSION}")
    
    # Initialize the RAG pipeline on startup
    try:
        pipeline = get_rag_pipeline()
        status = pipeline.get_status()
        if status["vector_store_available"]:
            logger.info(
                f"Vector store loaded with {status['document_count']} documents"
            )
        else:
            logger.warning(
                "Vector store not available. "
                "Run ingestion first: python -m backend.ingest"
            )
    except Exception as e:
        logger.warning(f"Could not initialize RAG pipeline: {str(e)}")

    # Exercise 3: initialise persistent memory database
    if PERSISTENT_MEMORY_AVAILABLE:
        try:
            _init_memory_db()
            logger.info("[API] Persistent memory database initialised")
        except Exception as e:
            logger.warning(f"[API] Could not initialise memory database: {e}")

    # Exercise 5: run auto-expiry cleanup at startup
    if PRIVACY_AVAILABLE:
        try:
            cleanup_result = run_startup_cleanup()
            if cleanup_result.profiles_deleted > 0:
                logger.info(
                    f"[API] Auto Cleanup Executed — "
                    f"{cleanup_result.profiles_deleted} expired profile(s) removed "
                    f"in {cleanup_result.execution_time_ms:.1f}ms"
                )
        except Exception as e:
            logger.warning(f"[API] Startup privacy cleanup failed: {e}")
    
    yield
    
    logger.info(f"Shutting down {APP_NAME}")


# =============================================================================
# FastAPI Application
# =============================================================================

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="RAG-powered AI Assistant for BVRIT Hyderabad College of Engineering for Women",
    lifespan=lifespan,
)

# CORS middleware to allow Streamlit frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to your Streamlit app URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Static Files (Campus Images)
# =============================================================================

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
IMAGES_DIR = os.path.join(STATIC_DIR, "images")

# Mount static files for serving images
if os.path.exists(IMAGES_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    logger.info(f"Serving static files from {STATIC_DIR}")
else:
    logger.warning(f"Static directory not found: {STATIC_DIR}")


@app.get("/campus-images", tags=["Images"])
async def get_campus_images():
    """
    Get list of campus images extracted from the knowledge base.
    
    Returns:
        List of image URLs with filenames.
    """
    if not os.path.exists(IMAGES_DIR):
        return {"images": [], "count": 0}
    
    images = []
    for f in sorted(os.listdir(IMAGES_DIR)):
        if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
            size_kb = os.path.getsize(os.path.join(IMAGES_DIR, f)) / 1024
            images.append({
                "filename": f,
                "url": f"/static/images/{f}",
                "size_kb": round(size_kb, 1),
            })
    
    return {"images": images, "count": len(images)}


# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/", tags=["Health"])
async def root():
    """Root endpoint returning API information."""
    return {
        "name": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "description": "RAG-powered AI Assistant for BVRIT Hyderabad College of Engineering for Women",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": APP_VERSION,
    }


@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest):
    """
    Process a chat query through the RAG pipeline.
    
    Args:
        request: ChatRequest containing query and optional chat history.
    
    Returns:
        ChatResponse with answer, sources, and citations.
    """
    try:
        logger.info(f"Chat request: '{request.query[:50]}...' (top_k={request.top_k})")
        
        # Get the RAG pipeline
        pipeline = get_rag_pipeline()
        
        # Update top_k if different
        if request.top_k and request.top_k != pipeline.k:
            pipeline.update_retriever_k(request.top_k)

        # ── Exercise 3: Resolve user_id first ─────────────────────────────
        # user_id MUST be defined before any privacy or memory operations.
        user_id = request.user_id or "default_user"

        # ── Exercise 5: Clear-My-Data short-circuit ───────────────────────
        # Detect clear-data intent BEFORE building the pipeline.
        # If detected, delete the profile and return a confirmation immediately
        # without calling the LLM (saves latency + avoids injecting deleted data).
        data_cleared = False
        if PRIVACY_AVAILABLE:
            try:
                if is_clear_data_request(request.query):
                    clear_result = execute_clear_data(user_id)
                    data_cleared = clear_result.success
                    logger.info(f"[API] Profile Deleted — user_id='{user_id}' (right to be forgotten)")
                    logger.info(f"[API] Session Reset — clearing data for user_id='{user_id}'")
                    return ChatResponse(
                        answer=clear_result.message,
                        sources=[],
                        chunks_retrieved=0,
                        is_from_knowledge_base=False,
                        route="privacy",
                        profile_loaded=False,
                        profile_updated=False,
                        personalization_applied=False,
                        data_cleared=data_cleared,
                    )
            except Exception as priv_exc:
                logger.warning(f"[API] Clear-data check failed: {priv_exc}")
        # ──────────────────────────────────────────────────────────────────

        # ── Exercise 5: Privacy Notice (first interaction only) ───────────
        # Show the privacy notice on a user's FIRST interaction only.
        # We detect "first interaction" by checking whether a profile row
        # exists in SQLite yet.  If no row exists → brand-new user → show notice.
        privacy_notice_shown = False
        privacy_notice_text: Optional[str] = None
        if PRIVACY_AVAILABLE and PERSISTENT_MEMORY_AVAILABLE:
            try:
                from memory.database import fetch_profile as _fetch_profile
                existing_row = _fetch_profile(user_id)
                if existing_row is None:
                    # Brand-new user: first ever interaction
                    privacy_notice_shown = True
                    privacy_notice_text = PRIVACY_NOTICE
                    logger.info(f"[API] Privacy Notice Shown — user_id='{user_id}' (first interaction)")
            except Exception as pn_exc:
                logger.warning(f"[API] Privacy notice check failed: {pn_exc}")
        # ──────────────────────────────────────────────────────────────────

        # ── Exercise 3: Persistent Memory ─────────────────────────────────
        # Step 1: Load the user's persistent profile and build the injection
        # text that will be prepended to the system prompt.
        profile_injection = ""
        profile_loaded = False
        profile_updated = False

        if PERSISTENT_MEMORY_AVAILABLE:
            try:
                profile_injection = get_profile_injection(user_id)
                if profile_injection:
                    profile_loaded = True
                    logger.info(
                        f"[API] Persistent profile injected for user_id='{user_id}'"
                    )
            except Exception as mem_exc:
                logger.warning(f"[API] Could not load persistent profile: {mem_exc}")
        # ──────────────────────────────────────────────────────────────────

        # ── Exercise 4: Personalized Responses ────────────────────────────
        # Build a fully personalized system prompt from the stored profile.
        # This replaces the static prompt for users who have meaningful
        # preference data stored in SQLite.
        personalized_prompt = ""
        personalization_applied = False
        personalization_ctx: Optional[Dict] = None

        if PERSONALIZATION_AVAILABLE and PERSISTENT_MEMORY_AVAILABLE:
            try:
                profile = load_profile(user_id)
                personalized_prompt = build_personalized_system_prompt(profile)
                if personalized_prompt:
                    personalization_applied = True
                    personalization_ctx = get_personalization_context(profile)
                    logger.info(
                        f"[API] Personalization applied for user_id='{user_id}' "
                        f"name='{profile.name}' branch='{profile.branch_interest}' "
                        f"detail='{profile.detail_level}' format='{profile.preferred_response_format}'"
                    )
                    logger.info(f"[API] Profile Loaded — personalization active for '{user_id}'")
            except Exception as pers_exc:
                logger.warning(f"[API] Could not build personalized prompt: {pers_exc}")
        # ──────────────────────────────────────────────────────────────────
        
        # Process the query (profile injection + personalized prompt threaded through)
        response = pipeline.process_query(
            user_input=request.query,
            chat_history=request.chat_history,
            profile_injection=profile_injection,
            personalized_prompt=personalized_prompt,
        )

        # ── Exercise 3 + Exercise 5: Update profile from this message ─────
        # Run extraction AFTER generating the answer so it never blocks the
        # response.  Extract from the user query only (not the answer).
        # Exercise 5 data minimization: skip update if sensitive PII detected.
        if PERSISTENT_MEMORY_AVAILABLE:
            try:
                _safe_to_update = True
                if PRIVACY_AVAILABLE:
                    if is_sensitive_content(request.query):
                        _safe_to_update = False
                        logger.warning(
                            f"[API] Data minimization guard — profile update suppressed "
                            f"for user_id='{user_id}' (sensitive content detected)"
                        )
                if _safe_to_update:
                    update_result = process_message_updates(user_id, request.query)
                    if update_result.get("updated"):
                        profile_updated = True
                        logger.info(
                            f"[API] Profile updated for user_id='{user_id}' "
                            f"changes={list(update_result.get('changes', {}).keys())}"
                        )
            except Exception as upd_exc:
                logger.warning(f"[API] Could not update persistent profile: {upd_exc}")
        # ──────────────────────────────────────────────────────────────────

        return ChatResponse(
            answer=response.answer,
            sources=response.sources,
            relevance_scores=response.relevance_scores,
            chunks_retrieved=response.chunks_retrieved,
            citations=response.citations,
            is_from_knowledge_base=response.is_from_knowledge_base,
            route=response.route,
            tool_called=response.tool_called,
            tool_result=response.tool_result,
            profile_loaded=profile_loaded,
            profile_updated=profile_updated,
            personalization_applied=personalization_applied,
            personalization_context=personalization_ctx,
            data_cleared=data_cleared,
            privacy_notice_shown=privacy_notice_shown,
            privacy_notice=privacy_notice_text,
            obs_log=response.obs_log,
        )
        
    except Exception as e:
        logger.error(f"Error processing chat request: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing your request: {str(e)}"
        )


@app.post("/ingest", response_model=IngestResponse, tags=["Ingestion"])
async def ingest_documents(request: IngestRequest = IngestRequest()):
    """
    Ingest documents into the vector store.
    
    This endpoint loads DOCX files from the data directory,
    chunks them, generates embeddings, and stores them in ChromaDB.
    
    Args:
        request: IngestRequest with force_reindex option.
    
    Returns:
        IngestResponse with ingestion results.
    """
    try:
        logger.info(f"Starting document ingestion (force_reindex={request.force_reindex})")
        
        # Run the ingestion pipeline
        vector_store = run_ingestion_pipeline(force_reindex=request.force_reindex)
        
        # Get counts
        chunks_count = vector_store._collection.count()
        docx_files = []
        
        data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
        if os.path.exists(data_dir):
            docx_files = [
                f for f in os.listdir(data_dir) if f.endswith(".docx")
            ]
        
        return IngestResponse(
            success=True,
            message=f"Successfully ingested {chunks_count} chunks from {len(docx_files)} documents",
            chunks_count=chunks_count,
            document_count=len(docx_files),
        )
        
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error during ingestion: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to ingest documents: {str(e)}"
        )


@app.get("/status", response_model=StatusResponse, tags=["Status"])
async def get_status():
    """
    Get the current status of the RAG system.
    
    Returns:
        StatusResponse with vector store, model, and configuration info.
    """
    try:
        pipeline = get_rag_pipeline()
        status = pipeline.get_status()
        
        return StatusResponse(
            status="ready" if status["vector_store_available"] else "not_ready",
            vector_store_available=status["vector_store_available"],
            document_count=status["document_count"],
            chunks_count=status["document_count"],
            llm_model=status["llm_model"],
            embedding_model=status["embedding_model"],
            top_k=status["retriever_k"],
            api_version=APP_VERSION,
        )
        
    except Exception as e:
        logger.error(f"Error getting status: {str(e)}")
        return StatusResponse(
            status="error",
            vector_store_available=False,
            document_count=0,
            chunks_count=0,
            llm_model="unknown",
            embedding_model="unknown",
            top_k=5,
            api_version=APP_VERSION,
        )


@app.post("/evaluate", response_model=EvaluationResponse, tags=["Evaluation"])
async def evaluate_response(request: EvaluationRequest):
    """
    Evaluate a RAG response for quality metrics.
    
    This endpoint evaluates faithfulness, answer relevancy,
    context precision, and context recall.
    
    Args:
        request: EvaluationRequest with question, answer, and contexts.
    
    Returns:
        EvaluationResponse with quality scores.
    """
    try:
        # Simple rule-based evaluation for now
        # For production, integrate with RAGAS or similar framework
        
        # Faithfulness: Check if answer references the context
        faithfulness = 0.0
        if request.contexts:
            # Basic check: does the answer contain content from contexts?
            context_text = " ".join(request.contexts).lower()
            answer_sentences = request.answer.lower().split(". ")
            matching_sentences = sum(
                1 for s in answer_sentences 
                if any(word in context_text for word in s.split()[:5])
            )
            faithfulness = matching_sentences / max(len(answer_sentences), 1)
        
        # Answer Relevancy: Check if answer addresses the question
        question_words = set(request.question.lower().split())
        answer_words = set(request.answer.lower().split())
        common_words = question_words & answer_words
        answer_relevancy = len(common_words) / max(len(question_words), 1)
        
        # Context Precision: How precise is the retrieved context
        context_precision = 0.0
        if request.contexts and request.answer:
            # Check how much of the context is actually used
            context_text = " ".join(request.contexts)
            answer_keywords = set(request.answer.lower().split())
            context_keywords = set(context_text.lower().split())
            
            if context_keywords:
                context_precision = len(
                    answer_keywords & context_keywords
                ) / max(len(context_keywords), 1)
        
        # Context Recall: How much of relevant info was retrieved
        context_recall = context_precision  # Simplified for now
        
        return EvaluationResponse(
            faithfulness=round(faithfulness, 4),
            answer_relevancy=round(answer_relevancy, 4),
            context_precision=round(context_precision, 4),
            context_recall=round(context_recall, 4),
        )
        
    except Exception as e:
        logger.error(f"Error during evaluation: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Evaluation failed: {str(e)}"
        )


@app.get("/ingestion-status", tags=["Ingestion"])
async def get_ingestion_status():
    """
    Check if ingestion has been performed.
    
    Returns:
        Status of the ingestion process.
    """
    try:
        is_available, doc_count = check_vector_store_status()
        
        return {
            "ingestion_performed": is_available,
            "document_count": doc_count,
            "needs_ingestion": not is_available,
        }
        
    except Exception as e:
        logger.error(f"Error checking ingestion status: {str(e)}")
        return {
            "ingestion_performed": False,
            "document_count": 0,
            "needs_ingestion": True,
        }


@app.get("/privacy-status", tags=["Privacy"])
async def get_privacy_status(user_id: str = "default_user"):
    """
    Get the privacy and memory status for a user.

    Returns profile status, days until auto-expiry, and basic memory usage
    metadata.  Used by the frontend Memory Status card.

    Args:
        user_id: The user whose status to query (default: 'default_user').

    Returns:
        Dict with profile_exists, days_until_expiry, last_seen, memory_usage,
        privacy_enabled, expiry_days.
    """
    from datetime import datetime, timezone, timedelta

    response_data = {
        "user_id": user_id,
        "profile_exists": False,
        "profile_status": "No Profile",
        "last_seen": None,
        "days_until_expiry": None,
        "memory_usage": "0 fields",
        "privacy_enabled": True,
        "expiry_days": 30,
    }

    if not PERSISTENT_MEMORY_AVAILABLE:
        return response_data

    try:
        from memory.database import fetch_profile

        row = fetch_profile(user_id)
        if not row:
            return response_data

        response_data["profile_exists"] = True
        response_data["profile_status"] = "Active"

        # last_seen
        last_seen_str = row.get("last_seen") or row.get("updated_at") or ""
        if last_seen_str:
            response_data["last_seen"] = last_seen_str[:10]  # YYYY-MM-DD
            try:
                ts_clean = last_seen_str.rstrip("Z")
                last_seen_dt = datetime.fromisoformat(ts_clean).replace(tzinfo=timezone.utc)
                days_since = (datetime.now(timezone.utc) - last_seen_dt).days
                days_left = max(0, 30 - days_since)
                response_data["days_until_expiry"] = days_left
                if days_left <= 7:
                    response_data["profile_status"] = "Expiring Soon"
            except (ValueError, TypeError):
                pass

        # Count non-empty fields as a proxy for memory usage
        filled = 0
        check_fields = ["name", "branch_interest", "preferred_language",
                        "detail_level", "preferred_response_format",
                        "prior_topics", "important_fee_values", "last_session_summary"]
        for f in check_fields:
            val = row.get(f, "")
            if val and val not in ("", "[]", "English", "balanced", "prose"):
                filled += 1
        response_data["memory_usage"] = f"{filled}/{len(check_fields)} fields stored"

        logger.info(f"[API] Privacy status requested for user_id='{user_id}'")
        return response_data

    except Exception as e:
        logger.error(f"[API] get_privacy_status failed for '{user_id}': {e}")
        return response_data


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print(f"Starting {APP_NAME} API server...")
    print(f"Documentation: http://localhost:{API_PORT}/docs")
    print(f"Health check: http://localhost:{API_PORT}/health")
    
    uvicorn.run(
        "backend.api:app",
        host=API_HOST,
        port=API_PORT,
        reload=DEBUG,
        log_level="info",
    )