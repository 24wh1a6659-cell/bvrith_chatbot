"""
observability/logging_wrapper.py — Centralised LLM call wrapper.

Provides the single reusable function ``logged_llm_call()`` that every LLM
invocation in the project must go through.  It:

  1. Records the start timestamp
  2. Estimates input tokens from the message list
  3. Calls the underlying LLM
  4. Measures wall-clock latency
  5. Estimates output tokens from the response
  6. Calculates estimated USD cost
  7. Builds a LogEntry
  8. Writes the entry to logs/session_logs.jsonl
  9. Returns both the LLM response string and the LogEntry so callers can
     push the entry into st.session_state.logs

Public API
----------
    logged_llm_call(
        llm,
        messages,
        model,
        request_type,
        query_preview,
    ) -> Tuple[str, LogEntry]

Usage example
-------------
    from observability.logging_wrapper import logged_llm_call

    answer, log_entry = logged_llm_call(
        llm=self.llm,
        messages=messages,
        model=LLM_MODEL,
        request_type="RAG",
        query_preview=query[:100],
    )
"""

import logging
import time
from typing import List, Tuple, Any

from observability.logger import LogEntry, write_log_entry, utc_now
from observability.metrics import (
    estimate_input_tokens,
    estimate_output_tokens,
    calculate_cost,
    get_display_name,
)

logger = logging.getLogger(__name__)


def logged_llm_call(
    llm: Any,
    messages: List[Any],
    model: str,
    request_type: str = "RAG",
    query_preview: str = "",
) -> Tuple[str, LogEntry]:
    """
    Execute a single LLM call with full observability logging.

    This is the ONLY place ``llm.invoke(messages)`` should be called in the
    entire project.  All other code must go through this wrapper.

    Logging events emitted:
        [Observability] LLM Started  — before the call
        [Observability] LLM Finished — on success (latency, tokens, cost)
        [Observability] LLM Failed   — on exception (error message)

    Args:
        llm:          A LangChain ChatOpenAI (or compatible) instance.
        messages:     List of LangChain message objects to send to the LLM.
        model:        Model identifier string (e.g. "deepseek/deepseek-chat").
        request_type: Semantic type — one of:
                        "Chat" | "RAG" | "Tool Calling" |
                        "Memory Summary" | "Judge"
        query_preview: First ~100 chars of the user's query for log readability.

    Returns:
        A 2-tuple: (response_text: str, log_entry: LogEntry)

        On failure, response_text is an error fallback string and
        log_entry.status == "Failure".
    """
    timestamp = utc_now()
    display_model = get_display_name(model)

    # ── Estimate input tokens before the call ─────────────────────────────────
    input_tokens = estimate_input_tokens(messages)

    logger.info(
        f"[Observability] LLM Started — model={display_model} "
        f"type={request_type} est_input_tokens={input_tokens}"
    )

    entry = LogEntry(
        timestamp=timestamp,
        model=model,
        request_type=request_type,
        input_tokens=input_tokens,
        query_preview=query_preview[:100],
        status="Success",
    )

    t_start = time.perf_counter()

    try:
        # ── The actual LLM call ────────────────────────────────────────────────
        response = llm.invoke(messages)
        t_end = time.perf_counter()

        response_text: str = response.content if hasattr(response, "content") else str(response)

        # ── Post-call measurements ─────────────────────────────────────────────
        latency = t_end - t_start
        output_tokens = estimate_output_tokens(response_text)
        total_tokens = input_tokens + output_tokens
        cost = calculate_cost(model, input_tokens, output_tokens)

        entry.output_tokens = output_tokens
        entry.total_tokens = total_tokens
        entry.latency = latency
        entry.estimated_cost = cost
        entry.answer_preview = response_text[:100]

        logger.info(
            f"[Observability] LLM Finished — model={display_model} "
            f"type={request_type} "
            f"latency={latency:.2f}s "
            f"tokens={total_tokens}(in={input_tokens},out={output_tokens}) "
            f"cost=${cost:.6f}"
        )
        logger.info(f"[Observability] Latency: {latency:.3f}s")
        logger.info(f"[Observability] Token Count: {total_tokens}")
        logger.info(f"[Observability] Cost: ${cost:.6f}")

        # ── Persist to JSONL ───────────────────────────────────────────────────
        write_log_entry(entry)

        return response_text, entry

    except Exception as exc:
        t_end = time.perf_counter()
        latency = t_end - t_start

        entry.status = "Failure"
        entry.error_message = str(exc)
        entry.latency = latency

        logger.error(
            f"[Observability] LLM Failed — model={display_model} "
            f"type={request_type} "
            f"latency={latency:.2f}s "
            f"error={exc}"
        )

        # Still persist the failure so it appears in the dashboard
        write_log_entry(entry)

        # Return a safe fallback string instead of crashing
        fallback = "I encountered an error processing your request. Please try again."
        return fallback, entry
