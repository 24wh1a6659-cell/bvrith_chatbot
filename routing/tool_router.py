"""
Tool Router Module for BVRIT AI Assistant.

Handles OpenAI function calling for tool selection and execution.
Routes queries through: Conversation, RAG Only, Tool Only, RAG → Tool chains.
"""

from typing import Dict, List, Optional, Any, Callable
from tools.fee_calculator import FEE_CALCULATOR_SCHEMA, execute as execute_fee
from tools.date_checker import DATE_CHECKER_SCHEMA, execute as execute_date
from tools.percentage_calculator import PERCENTAGE_CALCULATOR_SCHEMA, execute as execute_percentage
from routing.intent_detector import detect_intent

# ─── All tool schemas for OpenAI function calling ────────────────────────────
ALL_TOOL_SCHEMAS = [
    FEE_CALCULATOR_SCHEMA,
    DATE_CHECKER_SCHEMA,
    PERCENTAGE_CALCULATOR_SCHEMA,
]

TOOL_EXECUTORS: Dict[str, Callable] = {
    "fee_calculator": execute_fee,
    "date_checker": execute_date,
    "percentage_calculator": execute_percentage,
}

# ─── Route types ─────────────────────────────────────────────────────────────
ROUTE_CONVERSATION = "conversation"
ROUTE_RAG_ONLY = "rag"
ROUTE_TOOL_ONLY = "tool"
ROUTE_RAG_TOOL = "rag_tool"  # Multi-step: RAG → Tool


def determine_route(query: str, chat_history: List[Dict] = None) -> Dict[str, Any]:
    """
    Determine the routing path for a query based on intent detection.

    Returns: {
        "route": str (conversation | rag | tool | rag_tool),
        "intent": Dict,
        "needs_rag": bool,
        "needs_tool": Optional[str],
    }
    """
    detection = detect_intent(query, chat_history)
    intent = detection["intent"]

    # Path A: Pure conversation — no RAG, no tool
    if intent == "conversation" and not detection.get("conversation_ref"):
        return {
            "route": ROUTE_CONVERSATION,
            "intent": detection,
            "needs_rag": False,
            "needs_tool": None,
        }

    needs_tool = detection.get("needs_tool")
    needs_rag = detection.get("needs_rag")

    # Path B: RAG only — information lookup
    if needs_rag and not needs_tool:
        return {
            "route": ROUTE_RAG_ONLY,
            "intent": detection,
            "needs_rag": True,
            "needs_tool": None,
        }

    # Path C & D: Tool only or RAG → Tool
    if needs_tool:
        if needs_rag:
            return {
                "route": ROUTE_RAG_TOOL,
                "intent": detection,
                "needs_rag": True,
                "needs_tool": needs_tool,
            }
        else:
            return {
                "route": ROUTE_TOOL_ONLY,
                "intent": detection,
                "needs_rag": False,
                "needs_tool": needs_tool,
            }

    # Fallback: RAG only
    return {
        "route": ROUTE_RAG_ONLY,
        "intent": detection,
        "needs_rag": True,
        "needs_tool": None,
    }


def get_function_call_prompt(context: str, query: str, chat_history: List[Dict] = None) -> str:
    """
    Build a system prompt for the LLM to decide which tool to call.
    Used for OpenAI function calling.
    """
    route_info = determine_route(query, chat_history)
    intent = route_info["intent"]

    prompt_parts = [f"User Query: {query}"]
    prompt_parts.append(f"Detected Intent: {intent.get('intent', 'unknown')}")
    prompt_parts.append(f"Route: {route_info['route']}")

    if intent.get("conversation_ref"):
        prompt_parts.append(f"Reference to previous context: {intent['conversation_ref']}")

    if context:
        prompt_parts.append(f"\nRetrieved Context:\n{context[:2000]}")

    prompt_parts.append(
        "\nBased on the query, intent, and context above, decide which tool to call. "
        "If the query requires a calculation (fee, date, percentage), call the appropriate tool. "
        "If it's a simple information request, respond directly using the retrieved context. "
        "If it's a greeting or casual conversation, respond conversationally without calling any tool."
    )

    return "\n\n".join(prompt_parts)


def execute_with_llm_fallback(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a tool with the given arguments. Returns result or error.
    """
    executor = TOOL_EXECUTORS.get(tool_name)
    if not executor:
        return {"error": f"Unknown tool: {tool_name}", "success": False}

    try:
        result = executor(arguments)
        return result
    except Exception as e:
        return {"error": f"Tool execution error: {str(e)}", "success": False}