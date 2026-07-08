"""
observability/metrics.py — Token estimation and cost calculation.

Provides lightweight, dependency-free helpers for estimating token counts
and computing the estimated USD cost of each LLM call.

Pricing reference (OpenRouter, July 2026 — update as needed):
    deepseek/deepseek-chat:
        Input  : $0.14 per 1M tokens  → $0.00000014 per token
        Output : $0.28 per 1M tokens  → $0.00000028 per token

    deepseek/deepseek-chat-v3-0324 (alias used in some env configs):
        Same pricing as above.

    Fallback (unknown model):
        $0.50 per 1M input, $1.50 per 1M output  (conservative estimate)

Public API
----------
    estimate_input_tokens(messages)   → int
    estimate_output_tokens(text)      → int
    calculate_cost(model, input_tok, output_tok) → float (USD)
    MODEL_DISPLAY_NAMES               → Dict[str, str]
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

# ─── Model pricing table ──────────────────────────────────────────────────────
# Prices in USD per 1,000,000 tokens (per-million, not per-token).

_PRICING: Dict[str, Dict[str, float]] = {
    # DeepSeek V3 / deepseek-chat
    "deepseek/deepseek-chat": {
        "input_per_million": 0.14,
        "output_per_million": 0.28,
    },
    "deepseek/deepseek-chat-v3-0324": {
        "input_per_million": 0.14,
        "output_per_million": 0.28,
    },
    "deepseek-chat": {
        "input_per_million": 0.14,
        "output_per_million": 0.28,
    },
    # GPT-4o mini (if switched)
    "openai/gpt-4o-mini": {
        "input_per_million": 0.15,
        "output_per_million": 0.60,
    },
    # Claude 3 Haiku (if switched)
    "anthropic/claude-3-haiku": {
        "input_per_million": 0.25,
        "output_per_million": 1.25,
    },
}

# Fallback pricing for unknown models
_DEFAULT_PRICING = {
    "input_per_million": 0.50,
    "output_per_million": 1.50,
}

# Human-readable model display names shown in the Observability tab
MODEL_DISPLAY_NAMES: Dict[str, str] = {
    "deepseek/deepseek-chat": "DeepSeek V3",
    "deepseek/deepseek-chat-v3-0324": "DeepSeek V3 (0324)",
    "deepseek-chat": "DeepSeek Chat",
    "openai/gpt-4o-mini": "GPT-4o Mini",
    "anthropic/claude-3-haiku": "Claude 3 Haiku",
}


def get_display_name(model: str) -> str:
    """
    Return a human-friendly display name for a model identifier.

    Falls back to the raw model string if not found in the lookup table.
    """
    return MODEL_DISPLAY_NAMES.get(model, model)


# ─── Token estimation ─────────────────────────────────────────────────────────

def estimate_input_tokens(messages: List[Dict]) -> int:
    """
    Estimate the number of input tokens for a list of chat messages.

    Uses the standard heuristic: 1 token ≈ 4 characters.
    Adds a small overhead per message (role label + formatting): +4 tokens/msg.

    Args:
        messages: List of LangChain message objects or {"role", "content"} dicts.
                  Works with both because we access .content (attribute) or
                  ["content"] (dict key).

    Returns:
        Estimated integer token count.
    """
    total = 0
    for msg in messages:
        # Support both LangChain message objects (have .content) and plain dicts
        if hasattr(msg, "content"):
            text = msg.content or ""
        else:
            text = msg.get("content", "")
        total += max(1, len(text) // 4) + 4   # +4 per message for role overhead
    return max(1, total)


def estimate_output_tokens(text: str) -> int:
    """
    Estimate the number of output tokens from a response string.

    Args:
        text: The LLM's response string.

    Returns:
        Estimated integer token count (minimum 1).
    """
    if not text:
        return 1
    return max(1, len(text) // 4)


# ─── Cost calculation ─────────────────────────────────────────────────────────

def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """
    Calculate the estimated USD cost of a single LLM call.

    Uses the pricing table above.  Falls back to conservative default
    pricing for unknown models so the log is never empty.

    Args:
        model:         The model identifier string (e.g. "deepseek/deepseek-chat").
        input_tokens:  Number of input tokens estimated.
        output_tokens: Number of output tokens estimated.

    Returns:
        Estimated cost in USD (float, usually very small).
    """
    pricing = _PRICING.get(model, _DEFAULT_PRICING)
    input_cost  = (input_tokens  / 1_000_000) * pricing["input_per_million"]
    output_cost = (output_tokens / 1_000_000) * pricing["output_per_million"]
    total = input_cost + output_cost
    logger.debug(
        f"[Metrics] model={model} in={input_tokens} out={output_tokens} "
        f"cost=${total:.6f}"
    )
    return total


# ─── Request type inference ───────────────────────────────────────────────────

def infer_request_type(
    query: str,
    system_override: str = "",
    tool_result: dict = None,
    context: str = "",
    explicit_type: str = "",
) -> str:
    """
    Infer the semantic request type from the call parameters.

    Priority order:
      1. explicit_type (passed directly by caller — most precise)
      2. Presence of tool_result → "Tool Calling"
      3. system_override contains summarisation marker → "Memory Summary"
      4. context is non-empty → "RAG"
      5. system_override is set (conversation) → "Chat"
      6. Fallback → "RAG"

    Args:
        query:          User query string.
        system_override: system_override argument passed to LLMCallable.
        tool_result:    tool_result dict (non-None for tool calling paths).
        context:        Retrieved RAG context string.
        explicit_type:  Caller-supplied type string (takes precedence).

    Returns:
        One of: "Chat", "RAG", "Tool Calling", "Memory Summary", "Judge"
    """
    if explicit_type:
        return explicit_type

    # Summarisation prompt: query starts with "You are a memory manager"
    if query and ("memory manager" in query.lower() or "[conversation summary]" in query.lower()):
        return "Memory Summary"

    # Tool calling path
    if tool_result is not None:
        return "Tool Calling"

    # RAG path — context retrieved
    if context and context.strip() and context != "No specific context retrieved.":
        return "RAG"

    # Pure conversation path
    if system_override:
        return "Chat"

    # Default
    return "RAG"
