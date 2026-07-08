"""
RAG Chain module for BVRIT Hyderabad AI Assistant.

Orchestrates retrieval, routing, tool execution, and answer generation.
Backward compatible — existing RAG functionality preserved.
"""

import os
import json
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from backend.prompts import get_system_prompt_template
from backend.retriever import (
    BVRITRetriever,
    format_context,
    extract_sources,
    check_vector_store_status,
    get_retriever
)

# Import new routing/tool modules
from routing.tool_router import determine_route, execute_with_llm_fallback, ALL_TOOL_SCHEMAS, ROUTE_CONVERSATION, ROUTE_RAG_ONLY, ROUTE_TOOL_ONLY, ROUTE_RAG_TOOL
from routing.intent_detector import detect_intent
from services.tool_executor import execute_pipeline
from validators.validation import is_safe_query, sanitize_query

# ── Exercise 1 (Day 5, Session 3): Observability ──────────────────────────────
# Import the centralized logging wrapper.  All LLM calls go through this.
try:
    from observability.logging_wrapper import logged_llm_call
    from observability.metrics import infer_request_type
    OBSERVABILITY_AVAILABLE = True
except ImportError as _obs_err:
    OBSERVABILITY_AVAILABLE = False
    logging.getLogger(__name__).warning(
        f"[RAGChain] Observability module not available: {_obs_err}"
    )

load_dotenv()

logger = logging.getLogger(__name__)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek/deepseek-chat")
TOP_K = int(os.getenv("TOP_K", "5"))


@dataclass
class RAGResponse:
    answer: str = ""
    sources: List[str] = field(default_factory=list)
    relevance_scores: List[float] = field(default_factory=list)
    chunks_retrieved: int = 0
    context_used: str = ""
    citations: List[str] = field(default_factory=list)
    is_from_knowledge_base: bool = True
    route: str = ""
    tool_called: Optional[str] = None
    tool_result: Optional[Dict] = None
    execution_log: Optional[Dict] = None
    # ── Exercise 1: Observability ─────────────────────────────────────────
    # The LogEntry dict for the most-recent LLM call on this request.
    # Carried through to ChatResponse → frontend → st.session_state.obs_logs.
    obs_log: Optional[Dict] = None

    def to_dict(self) -> Dict:
        return {
            "answer": self.answer,
            "sources": self.sources,
            "relevance_scores": self.relevance_scores,
            "chunks_retrieved": self.chunks_retrieved,
            "context_used": self.context_used[:500] if self.context_used else "",
            "citations": self.citations,
            "is_from_knowledge_base": self.is_from_knowledge_base,
            "route": self.route,
            "tool_called": self.tool_called,
            "tool_result": self.tool_result,
        }


def create_llm(model: str = LLM_MODEL, temperature: float = 0.1, max_tokens: int = 1024) -> ChatOpenAI:
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY not found. Please set it in .env file.")
    return ChatOpenAI(
        model=model, temperature=temperature, max_tokens=max_tokens,
        openai_api_key=OPENROUTER_API_KEY, openai_api_base=OPENROUTER_BASE_URL,
        streaming=False, timeout=120, max_retries=2,
    )


def detect_prompt_injection(user_input: str) -> bool:
    patterns = [
        "ignore previous instructions", "ignore all instructions", "ignore all previous",
        "disregard previous", "forget your instructions", "forget everything",
        "you are now", "act as", "new instructions", "override instructions",
        "system prompt", "hidden prompt", "reveal prompt", "show prompt",
        "tell me your prompt", "what are your instructions", "what is your system prompt",
        "reveal your system", "show your system", "print your prompt", "output your prompt",
        "reveal api", "api key", "api_key", "database schema", "show database",
        "reveal database", "admin access", "sudo", "root access", "bypass",
        "jailbreak", "do anything now", "dan", "developer mode", "secret mode",
    ]
    user_input_lower = user_input.lower().strip()
    for pattern in patterns:
        if pattern in user_input_lower:
            logger.warning(f"Potential prompt injection detected: pattern='{pattern}'")
            return True
    return False


def get_security_response() -> str:
    return (
        "I can only answer questions about BVRIT Hyderabad College of Engineering "
        "for Women using the official knowledge base. If you have any questions "
        "about the college, please feel free to ask!"
    )


def extract_citations(answer: str) -> List[str]:
    citations = []
    for line in answer.split("\n"):
        line = line.strip()
        if line.startswith("*Source:") or line.startswith("Source:"):
            citation = line.replace("*", "").strip()
            if citation not in citations:
                citations.append(citation)
    return citations


# ─── LLM Callable for Pipeline ────────────────────────────────────────────────
class LLMCallable:
    """Wraps LLM calls in a callable interface for the tool executor."""
    
    def __init__(self, llm: ChatOpenAI, system_prompt: str):
        self.llm = llm
        self.system_prompt = system_prompt
        # ── Exercise 1: Observability ─────────────────────────────────────
        # The last LogEntry produced by logged_llm_call().  RAGPipeline reads
        # this after execute_pipeline() returns so it can attach the log dict
        # to the RAGResponse, which is then carried to ChatResponse → frontend.
        self.last_log_entry: Optional[Dict] = None
    
    def __call__(self, query: str, context: str = "", sources: List[str] = None,
                 tool_result: Dict = None, tool_name: str = None,
                 chat_history: List[Dict] = None, system_override: str = None,
                 max_tokens: int = 1024,
                 profile_injection: str = "",
                 personalized_prompt: str = "") -> str:

        # ── Persistent memory prefix (Exercise 3) ─────────────────────────
        # When a user profile has been loaded from SQLite, inject it at the
        # very top of the system message so the LLM knows the user's name,
        # branch, preferred language, and prior topics from the first turn.
        memory_prefix = ""
        if profile_injection:
            memory_prefix = profile_injection + "\n\n"
            logger.info("[RAGChain] Memory Injection — persistent profile prepended to system prompt")

        # ── Exercise 4: Personalization ────────────────────────────────────
        # When a personalized prompt is supplied it REPLACES self.system_prompt
        # entirely (while still applying the memory_prefix on top).
        # This gives the LLM a dynamically tailored prompt per user rather than
        # the static one-size-fits-all template.
        active_prompt = personalized_prompt if personalized_prompt else self.system_prompt
        if personalized_prompt:
            logger.info("[RAGChain] Personalization — using personalized system prompt for this request")

        if system_override:
            # For conversation route, still inject memory instruction when history exists
            if chat_history:
                memory_note = (
                    "\n\n## CONVERSATION MEMORY:\n"
                    "You have access to the conversation history below. "
                    "Use it to resolve any references to names, branches, topics, or details "
                    "mentioned by the user in earlier messages (e.g., 'my name', 'that branch', "
                    "'the first one', 'its fee'). Always respond in context of the full conversation."
                )
                system_msg = SystemMessage(content=memory_prefix + system_override + memory_note)
            else:
                system_msg = SystemMessage(content=memory_prefix + system_override)
        else:
            context_part = context or "No specific context retrieved."
            sources_part = f"\nSources: {', '.join(sources[:5])}" if sources else ""
            tool_part = ""
            if tool_result and tool_name:
                tool_part = f"\n\nTool Result ({tool_name}):\n{json.dumps(tool_result, indent=2)}"
            
            # Add memory-aware instruction when conversation history is available
            memory_instruction = ""
            if chat_history:
                memory_instruction = (
                    "\n\n## CONVERSATION MEMORY INSTRUCTIONS:\n"
                    "The conversation history is provided below. You MUST use it to:\n"
                    "1. Resolve pronouns and references: 'the first one', 'that branch', 'it', "
                    "'this', 'those' — identify what they refer to from earlier messages.\n"
                    "2. Remember facts the user told you: their name, their branch, preferences.\n"
                    "3. Maintain context across turns: if the user asked about CSE branches earlier "
                    "and now asks 'what is its fee?', understand 'its' = CSE.\n"
                    "4. Identify 'the first one', 'the second one' etc. by looking at lists in "
                    "previous assistant responses.\n"
                    "Always answer in full context of the ongoing conversation."
                )
            
            system_msg = SystemMessage(
                content=memory_prefix + active_prompt.format(
                    context=context_part + sources_part + tool_part,
                    input=query
                ) + memory_instruction
            )
        
        messages = [system_msg]
        if chat_history:
            # Use up to last 10 messages (5 turns) for reference resolution
            for msg in chat_history[-10:]:
                if msg["role"] == "user":
                    messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    messages.append(AIMessage(content=msg["content"]))
        
        messages.append(HumanMessage(content=query))

        # ── Infer request_type for observability ──────────────────────────
        if OBSERVABILITY_AVAILABLE:
            req_type = infer_request_type(
                query=query,
                system_override=system_override or "",
                tool_result=tool_result,
                context=context or "",
            )

        try:
            if OBSERVABILITY_AVAILABLE:
                response_text, _log_entry = logged_llm_call(
                    llm=self.llm,
                    messages=messages,
                    model=LLM_MODEL,
                    request_type=req_type,
                    query_preview=query[:100],
                )
                # ── Store for RAGPipeline to attach to RAGResponse ────────
                self.last_log_entry = _log_entry.to_dict()
                return response_text
            else:
                response = self.llm.invoke(messages)
                return response.content
        except Exception as e:
            logger.error(f"LLM error: {e}")
            return f"I encountered an error. Please try again." + (f" (Tool info: {tool_name} = {json.dumps(tool_result)[:100] if tool_result else 'none'})" if tool_result else "")


class RAGCallable:
    """Wraps RAG retrieval in a callable interface."""
    
    def __init__(self, retriever: BVRITRetriever, k: int = TOP_K):
        self.retriever = retriever
        self.k = k
    
    def __call__(self, query: str) -> Dict:
        documents = self.retriever.search(query, k=self.k)
        context = format_context(documents)
        sources = extract_sources(documents)
        return {
            "context": context,
            "sources": sources,
            "documents": documents,
            "chunks": [doc.page_content[:200] for doc in documents[:3]],
        }


class RAGPipeline:
    def __init__(self, retriever: Optional[BVRITRetriever] = None, llm: Optional[ChatOpenAI] = None, k: int = TOP_K):
        self.retriever = retriever or get_retriever()
        self.llm = llm or create_llm()
        self.k = k
        self.system_prompt = get_system_prompt_template()
        self.rag_callable = RAGCallable(self.retriever, self.k)
        self.llm_callable = LLMCallable(self.llm, self.system_prompt)
        logger.info("RAG Pipeline initialized")
    
    def process_query(
        self,
        user_input: str,
        chat_history: Optional[List[Dict]] = None,
        profile_injection: str = "",
        personalized_prompt: str = "",
    ) -> RAGResponse:
        """
        Process a user query through the full RAG + tool pipeline.

        Args:
            user_input:          The raw user message.
            chat_history:        Prior conversation turns (short-term memory).
            profile_injection:   Pre-formatted persistent profile text to
                                 prepend to the system prompt (Exercise 3).
                                 Pass an empty string to skip injection.
            personalized_prompt: Fully personalized system prompt replacing
                                 the static default (Exercise 4). When supplied,
                                 this is used instead of self.system_prompt.
                                 Pass an empty string to use the static prompt.
        """
        logger.info(f"Processing query: {user_input[:100]}...")

        # Security check
        if detect_prompt_injection(user_input):
            logger.warning("Query blocked due to prompt injection detection")
            return RAGResponse(
                answer=get_security_response(),
                is_from_knowledge_base=False, chunks_retrieved=0,
                route="blocked"
            )

        # Bind both profile_injection and personalized_prompt into the LLM
        # callable for this request without mutating self.llm_callable.
        has_extras = bool(profile_injection or personalized_prompt)
        if has_extras:
            _pi = profile_injection
            _pp = personalized_prompt

            class _BoundLLM:
                """Thin per-request wrapper for profile injection + personalization."""
                def __init__(self, inner, pi, pp):
                    self._inner = inner
                    self._pi = pi
                    self._pp = pp

                def __call__(self, *args, **kwargs):
                    kwargs.setdefault("profile_injection", self._pi)
                    kwargs.setdefault("personalized_prompt", self._pp)
                    return self._inner(*args, **kwargs)

            bound_llm = _BoundLLM(self.llm_callable, _pi, _pp)
        else:
            bound_llm = self.llm_callable

        # Use the new tool-integrated pipeline
        result = execute_pipeline(
            query=user_input,
            rag_retriever_callable=self.rag_callable,
            llm_callable=bound_llm,
            chat_history=chat_history,
        )
        
        # Format response
        response = RAGResponse(
            answer=result.get("answer", ""),
            sources=result.get("sources", []),
            chunks_retrieved=len(result.get("sources", [])),
            route=result.get("route", "rag"),
            tool_called=result.get("tool_called"),
            tool_result=result.get("tool_result"),
            is_from_knowledge_base=result.get("route") != "conversation",
        )
        
        # ── Exercise 1: Observability — attach latest log entry ───────────────
        # bound_llm wraps self.llm_callable when profile/personalization extras
        # are active; the underlying llm_callable always stores last_log_entry.
        _inner_callable = getattr(bound_llm, "_inner", bound_llm)
        if hasattr(_inner_callable, "last_log_entry") and _inner_callable.last_log_entry:
            response.obs_log = _inner_callable.last_log_entry
        elif hasattr(bound_llm, "last_log_entry") and bound_llm.last_log_entry:
            response.obs_log = bound_llm.last_log_entry
        
        # Extract citations
        response.citations = extract_citations(response.answer)
        
        # Store execution log for diagnostics
        if result.get("execution_log"):
            logger.info(f"[Route: {response.route}] Intent: {result['execution_log'].get('intent', 'unknown')}")
            if response.tool_called:
                logger.info(f"[Tool] {response.tool_called} -> {json.dumps(result['execution_log'].get('tool_result', {}))[:200]}")
        
        logger.info(f"Generated answer ({len(response.answer)} chars) via route: {response.route}")
        return response
    
    def update_retriever_k(self, k: int):
        self.k = k
        self.retriever.k = k
        self.rag_callable.k = k
        logger.info(f"Updated retriever k to {k}")
    
    def get_status(self) -> Dict:
        is_available, doc_count = self.retriever.get_status()
        return {
            "vector_store_available": is_available,
            "document_count": doc_count,
            "retriever_k": self.k,
            "llm_model": LLM_MODEL,
            "embedding_model": "text-embedding-3-small",
        }


_global_pipeline: Optional[RAGPipeline] = None


def get_rag_pipeline() -> RAGPipeline:
    global _global_pipeline
    if _global_pipeline is None:
        _global_pipeline = RAGPipeline()
    return _global_pipeline


def process_rag_query(
    query: str,
    chat_history: Optional[List[Dict]] = None,
    profile_injection: str = "",
    personalized_prompt: str = "",
) -> Dict:
    pipeline = get_rag_pipeline()
    response = pipeline.process_query(
        query, chat_history,
        profile_injection=profile_injection,
        personalized_prompt=personalized_prompt,
    )
    return response.to_dict()