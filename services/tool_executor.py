"""
Tool Executor Service for BVRIT AI Assistant.

Orchestrates the RAG → Tool pipeline:
1. Retrieve context from vector store
2. Execute tool if needed
3. Format final answer
"""

import logging
import json
import time
from typing import Dict, List, Optional, Any
from routing.tool_router import determine_route, execute_with_llm_fallback, ALL_TOOL_SCHEMAS, ROUTE_CONVERSATION, ROUTE_RAG_ONLY, ROUTE_TOOL_ONLY, ROUTE_RAG_TOOL
from routing.intent_detector import detect_intent

logger = logging.getLogger(__name__)


class ExecutionLog:
    """Represents a single execution log entry."""
    def __init__(self):
        self.query = ""
        self.intent = ""
        self.route = ""
        self.needs_rag = False
        self.needs_tool = None
        self.tool_name = None
        self.tool_arguments = None
        self.tool_result = None
        self.retrieved_chunks = []
        self.answer = ""
        self.execution_time_ms = 0
        self.error = None

    def to_dict(self) -> Dict:
        return {
            "query": self.query,
            "intent": self.intent,
            "route": self.route,
            "needs_rag": self.needs_rag,
            "needs_tool": self.needs_tool,
            "tool_name": self.tool_name,
            "tool_arguments": self.tool_arguments,
            "tool_result": self.tool_result,
            "retrieved_chunks": self.retrieved_chunks[:3],
            "answer_preview": self.answer[:200] if self.answer else "",
            "execution_time_ms": round(self.execution_time_ms, 1),
            "error": self.error,
        }


def execute_pipeline(
    query: str,
    rag_retriever_callable,
    llm_callable,
    chat_history: Optional[List[Dict]] = None,
) -> Dict[str, Any]:
    """
    Execute the full RAG + Tool pipeline.

    Args:
        query: User's question
        rag_retriever_callable: Function that retrieves context from vector store
        llm_callable: Function that generates LLM response
        chat_history: Previous conversation history

    Returns: {
        "answer": str,
        "sources": List[str],
        "route": str,
        "tool_called": Optional[str],
        "tool_result": Optional[Dict],
        "execution_log": Dict,
    }
    """
    log = ExecutionLog()
    log.query = query
    start_time = time.time()

    try:
        # Step 1: Detect intent and determine route
        route_info = determine_route(query, chat_history)
        log.intent = route_info["intent"].get("intent", "unknown")
        log.route = route_info["route"]
        log.needs_rag = route_info["needs_rag"]
        log.needs_tool = route_info.get("needs_tool")

        logger.info(f"[Router] Query: '{query[:80]}...' → Intent: {log.intent} → Route: {log.route}")

        # Path A: Pure conversation
        if log.route == ROUTE_CONVERSATION:
            answer = llm_callable(
                query=query,
                system_override="You are BVRIT AI Assistant, a helpful chatbot for BVRIT Hyderabad College. Respond conversationally and briefly.",
                chat_history=chat_history,
            )
            log.answer = answer
            log.execution_time_ms = (time.time() - start_time) * 1000
            return {
                "answer": answer,
                "sources": [],
                "route": ROUTE_CONVERSATION,
                "tool_called": None,
                "tool_result": None,
                "execution_log": log.to_dict(),
            }

        # Step 2: Retrieve context if needed (RAG)
        context = ""
        sources = []
        if route_info["needs_rag"]:
            rag_result = rag_retriever_callable(query)
            if rag_result:
                context = rag_result.get("context", "")
                sources = rag_result.get("sources", [])
                log.retrieved_chunks = rag_result.get("chunks", [])
            logger.info(f"[RAG] Retrieved {len(sources)} sources.")

        # Path B: RAG only (no tool needed)
        if log.route == ROUTE_RAG_ONLY:
            answer = llm_callable(
                query=query,
                context=context,
                sources=sources,
                chat_history=chat_history,
            )
            log.answer = answer
            log.execution_time_ms = (time.time() - start_time) * 1000
            return {
                "answer": answer,
                "sources": sources,
                "route": ROUTE_RAG_ONLY,
                "tool_called": None,
                "tool_result": None,
                "execution_log": log.to_dict(),
            }

        # Path C & D: Tool execution (with or without RAG)
        if log.route in [ROUTE_TOOL_ONLY, ROUTE_RAG_TOOL]:
            # Use LLM to determine tool arguments from query + context
            tool_name = log.needs_tool
            log.tool_name = tool_name

            # Build prompt for tool argument extraction
            arg_prompt = f"""
Query: {query}
Context: {context[:1500] if context else 'No context retrieved'}

The intent is '{log.intent}' and we need to call the '{tool_name}' tool.

Extract the relevant parameters for this tool call from the query and context.
Return ONLY a JSON object with the tool parameters. Do NOT include any other text.

For fee_calculator, extract:
- operation (calculate_tuition, calculate_scholarship, calculate_total)
- programme (CSE, ECE, EEE, Mechanical, IT, etc.)
- years (default 1 or 4 for total)
- scholarship_percent (if mentioned, 0-100)
- include_hostel (true/false)
- include_other_fees (true/false)

For date_checker, extract:
- event_name
- event_date (in YYYY-MM-DD format)

For percentage_calculator, extract:
- operation (placement_percentage, scholarship_percentage)
- value (the number)
- total (the denominator)
"""
            try:
                llm_response = llm_callable(
                    query=query,
                    system_override=arg_prompt,
                    chat_history=chat_history,
                    max_tokens=500,
                )

                # Try to parse arguments from LLM response
                arguments = {}
                cleaned = llm_response.strip().strip("`").strip()
                if cleaned.startswith("{"):
                    arguments = json.loads(cleaned)
                else:
                    # Try to find JSON in the response
                    import re as regex
                    json_match = regex.search(r'\{.*\}', cleaned, regex.DOTALL)
                    if json_match:
                        arguments = json.loads(json_match.group())
                    else:
                        # Fallback: use simple extraction
                        arguments = _extract_simple_args(query, context, tool_name)

                log.tool_arguments = arguments
                logger.info(f"[Tool] Calling '{tool_name}' with args: {arguments}")

                # Execute the tool
                tool_result = execute_with_llm_fallback(tool_name, arguments)
                log.tool_result = tool_result

                if not tool_result.get("success"):
                    logger.warning(f"[Tool] '{tool_name}' returned error: {tool_result.get('error')}")

                # Generate final answer with tool result
                answer = llm_callable(
                    query=query,
                    context=context,
                    sources=sources,
                    tool_result=tool_result,
                    tool_name=tool_name,
                    chat_history=chat_history,
                )
                log.answer = answer

            except json.JSONDecodeError as e:
                logger.error(f"[Tool] JSON parse error: {e}")
                # Fallback: respond with RAG context only
                answer = llm_callable(
                    query=query,
                    context=context,
                    sources=sources,
                    chat_history=chat_history,
                )
                log.answer = answer
                log.error = f"Tool argument parsing error: {e}"

            log.execution_time_ms = (time.time() - start_time) * 1000
            return {
                "answer": answer,
                "sources": sources,
                "route": log.route,
                "tool_called": tool_name,
                "tool_result": tool_result if log.tool_result else None,
                "execution_log": log.to_dict(),
            }

    except Exception as e:
        logger.error(f"[Pipeline] Error: {e}", exc_info=True)
        log.error = str(e)
        log.execution_time_ms = (time.time() - start_time) * 1000
        return {
            "answer": f"I encountered an error processing your request. Please try rephrasing your question.",
            "sources": [],
            "route": "error",
            "tool_called": None,
            "tool_result": None,
            "execution_log": log.to_dict(),
        }


def _extract_simple_args(query: str, context: str, tool_name: str) -> Dict:
    """Fallback: simple keyword-based argument extraction."""
    q = query.lower()
    args = {"operation": "calculate_total"}

    if tool_name == "fee_calculator":
        # Detect programme
        programmes = {
            "cse": "CSE", "computer science": "CSE",
            "ece": "ECE", "electronics": "ECE",
            "eee": "EEE", "electrical": "EEE",
            "mechanical": "Mechanical", "it": "IT",
            "ai": "CSE (AI&ML)", "data science": "CSE (Data Science)",
        }
        for key, prog in programmes.items():
            if key in q:
                args["programme"] = prog
                break
        if "programme" not in args:
            args["programme"] = "CSE"

        args["include_hostel"] = "hostel" in q
        args["include_other_fees"] = "other" in q or "all" in q or "total" in q
        args["years"] = 4 if any(w in q for w in ["four", "4 year", "total", "b.tech"]) else 1

        # Scholarship
        import re
        match = re.search(r'(\d+)\s*%', q)
        if match:
            args["scholarship_percent"] = float(match.group(1))
            args["operation"] = "calculate_scholarship"
        elif "scholarship" in q:
            args["scholarship_percent"] = 0
            args["operation"] = "calculate_scholarship"
        else:
            args["operation"] = "calculate_total"

    elif tool_name == "date_checker":
        import re
        date_match = re.search(r'(\d{1,2})\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*(\d{4})?', q)
        if date_match:
            # Simple extraction — would need full month mapping
            args["event_name"] = query
            args["event_date"] = "2025-08-01"

    elif tool_name == "percentage_calculator":
        import re
        nums = re.findall(r'\d+', q)
        if len(nums) >= 2:
            args["value"] = float(nums[0])
            args["total"] = float(nums[1])
        args["operation"] = "placement_percentage" if "placement" in q else "scholarship_percentage"

    return args