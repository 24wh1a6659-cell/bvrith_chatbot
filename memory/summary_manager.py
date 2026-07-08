"""
memory/summary_manager.py — Medium-Term Memory for BVRIT AI Assistant.

Implements conversation summarization so long conversations (20+ turns)
don't flood the LLM context window. After every 10 turns the oldest
messages are replaced by a concise summary that preserves:

  • User name
  • Branch of interest
  • Topics discussed
  • Important fee amounts
  • Important dates
  • User preferences
  • Unresolved questions

Public API
----------
    estimate_tokens(messages)        → int
    should_summarize(history, threshold=10) → bool
    generate_summary(history, backend_url)  → SummaryResult
    compress_history(history, summary, keep_recent=20) → List[Dict]

Design notes
------------
- This module is *frontend-only*; it does not touch the backend.
- Token counting uses the standard approximation: characters / 4.
- Summarization is done via a direct HTTP POST to the existing /chat
  endpoint with a specially-crafted summarisation prompt and an empty
  chat_history so it doesn't create a recursive memory loop.
- If the backend is unavailable the module falls back to a fast
  rule-based extractor so the application never hard-crashes.
"""

import os
import re
import logging
import requests
from dataclasses import dataclass, field
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

# ─── Configuration ────────────────────────────────────────────────────────────

# Number of *turns* (user+assistant pairs) before summarisation fires.
SUMMARY_THRESHOLD_TURNS = 10

# How many *messages* (individual entries) to keep verbatim after compression.
# 10 turns = 20 messages; keep the most recent 20 so the LLM always sees the
# last 10 complete turns in full detail.
KEEP_RECENT_MESSAGES = 20

# Backend URL — matches the Streamlit frontend default.
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


# ─── Data classes ─────────────────────────────────────────────────────────────

@dataclass
class SummaryResult:
    """
    Holds the outcome of a single summarisation operation.

    Attributes:
        summary_text    : The generated summary string.
        tokens_before   : Estimated token count of the full history before compression.
        tokens_after    : Estimated token count of compressed history (summary + recent).
        reduction_pct   : Percentage reduction in tokens (0–100).
        turn_count      : Number of turns that were summarised.
        success         : False if the LLM call failed and rule-based fallback was used.
        error           : Error message when success=False.
    """
    summary_text: str = ""
    tokens_before: int = 0
    tokens_after: int = 0
    reduction_pct: float = 0.0
    turn_count: int = 0
    success: bool = True
    error: str = ""


# ─── Token estimation ─────────────────────────────────────────────────────────

def estimate_tokens(messages: List[Dict]) -> int:
    """
    Estimate the number of LLM tokens consumed by a list of chat messages.

    Uses the widely-accepted heuristic: 1 token ≈ 4 characters.

    Args:
        messages: List of {"role": str, "content": str} dicts.

    Returns:
        Estimated token count (int).
    """
    total_chars = sum(len(m.get("content", "")) for m in messages)
    return max(1, total_chars // 4)


# ─── Trigger check ────────────────────────────────────────────────────────────

def should_summarize(history: List[Dict], threshold: int = SUMMARY_THRESHOLD_TURNS) -> bool:
    """
    Return True when the conversation is long enough to warrant summarisation.

    A "turn" is one user message + one assistant message = 2 entries in
    conversation_history.  The threshold is expressed in turns, so we compare
    against threshold * 2 messages.

    Args:
        history   : The full conversation_history list (role+content dicts).
        threshold : Number of turns before summarisation fires (default 10).

    Returns:
        bool — True if summarisation should run.
    """
    return len(history) >= threshold * 2


# ─── Rule-based fallback extractor ────────────────────────────────────────────

def _rule_based_summary(history: List[Dict]) -> str:
    """
    Lightweight keyword-extraction fallback used when the LLM is unavailable.

    Scans all messages for names, branches, fee amounts, dates and unresolved
    questions, then formats them into a readable summary paragraph.

    Args:
        history: Full conversation history.

    Returns:
        A plain-text summary string.
    """
    all_text = " ".join(m.get("content", "") for m in history)
    all_lower = all_text.lower()

    # ── Name detection ────────────────────────────────────────────────────────
    name = "Unknown"
    name_match = re.search(
        r"my name is ([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", all_text
    )
    if name_match:
        name = name_match.group(1)

    # ── Branch detection ──────────────────────────────────────────────────────
    branch_map = {
        "cse": "CSE",
        "computer science": "CSE",
        "ece": "ECE",
        "electronics": "ECE",
        "eee": "EEE",
        "electrical": "EEE",
        "mechanical": "Mechanical",
        "information technology": "IT",
        " it ": "IT",
        "ai&ml": "CSE (AI&ML)",
        "ai & ml": "CSE (AI&ML)",
        "data science": "CSE (Data Science)",
    }
    branch = "Not specified"
    for kw, label in branch_map.items():
        if kw in all_lower:
            branch = label
            break

    # ── Fee amounts ───────────────────────────────────────────────────────────
    fee_amounts = re.findall(r"₹\s?[\d,]+|Rs\.?\s?[\d,]+|[\d,]+ per year", all_text)
    fees_str = ", ".join(dict.fromkeys(fee_amounts[:5])) if fee_amounts else "None mentioned"

    # ── Topics covered ────────────────────────────────────────────────────────
    topic_keywords = {
        "admissions": ["admission", "apply", "eligibility", "eamcet"],
        "fees": ["fee", "tuition", "cost", "scholarship"],
        "hostel": ["hostel", "accommodation", "room", "mess"],
        "placements": ["placement", "job", "recruit", "package"],
        "departments": ["department", "branch", "cse", "ece"],
        "faculty": ["faculty", "professor", "teacher"],
        "facilities": ["library", "lab", "sports", "gym"],
        "dates": ["date", "deadline", "schedule", "orientation"],
        "events": ["event", "hackathon", "seminar", "fest"],
    }
    topics_found = [
        topic for topic, kws in topic_keywords.items()
        if any(kw in all_lower for kw in kws)
    ]
    topics_str = ", ".join(topics_found) if topics_found else "General queries"

    # ── Unresolved questions (user messages ending with "?") ──────────────────
    user_messages = [m["content"] for m in history if m.get("role") == "user"]
    unresolved = [q for q in user_messages[-3:] if q.strip().endswith("?")]
    unresolved_str = "; ".join(unresolved[:2]) if unresolved else "None"

    summary = (
        f"[Conversation Summary — {len(history) // 2} turns]\n"
        f"User name: {name}\n"
        f"Branch of interest: {branch}\n"
        f"Topics discussed: {topics_str}\n"
        f"Fee amounts mentioned: {fees_str}\n"
        f"Recent unresolved questions: {unresolved_str}\n"
        f"Note: This summary was generated by the rule-based fallback."
    )
    return summary


# ─── LLM-powered summarisation ────────────────────────────────────────────────

def _build_summary_prompt(history: List[Dict]) -> str:
    """
    Build the summarisation prompt that is sent to the LLM.

    The prompt is injected as the *user query* so it travels through the
    normal /chat endpoint without any routing confusion.  We explicitly ask
    for a structured plain-text output so it is easy to parse later.
    """
    # Format history as a readable transcript
    transcript_lines = []
    for msg in history:
        role_label = "User" if msg.get("role") == "user" else "Assistant"
        transcript_lines.append(f"{role_label}: {msg.get('content', '')}")
    transcript = "\n".join(transcript_lines)

    prompt = (
        "You are a memory manager for the BVRIT AI Assistant. "
        "Summarise the following conversation transcript into a concise structured summary. "
        "The summary will be prepended to future conversation history so the assistant "
        "can answer follow-up questions correctly.\n\n"
        "TRANSCRIPT:\n"
        f"{transcript}\n\n"
        "Write the summary in the following format — do NOT add any other text:\n\n"
        "[Conversation Summary]\n"
        "User name: <name or 'Not provided'>\n"
        "Branch of interest: <branch or 'Not specified'>\n"
        "Topics discussed: <comma-separated list>\n"
        "Fee amounts mentioned: <amounts or 'None'>\n"
        "Key dates mentioned: <dates or 'None'>\n"
        "User preferences: <any stated preferences or 'None'>\n"
        "Unresolved questions: <open questions or 'None'>\n"
        "Additional context: <any other facts needed for follow-up>\n"
    )
    return prompt


def generate_summary(
    history: List[Dict],
    backend_url: str = BACKEND_URL,
) -> SummaryResult:
    """
    Generate a concise summary of the conversation history.

    Attempts an LLM call via the /chat endpoint with an empty chat_history
    (to avoid recursive memory loops).  Falls back to the rule-based
    extractor if the request fails.

    Args:
        history     : Full conversation_history list to summarise.
        backend_url : URL of the FastAPI backend (default from env).

    Returns:
        SummaryResult dataclass with summary text and token statistics.
    """
    tokens_before = estimate_tokens(history)
    turn_count = len(history) // 2

    # ── Attempt LLM summarisation ─────────────────────────────────────────────
    summary_text = ""
    success = True
    error_msg = ""

    try:
        prompt = _build_summary_prompt(history)
        payload = {
            "query": prompt,
            # Empty history so this call does NOT consume the memory being summarised
            "chat_history": [],
            "top_k": 1,  # Minimal retrieval — we don't need RAG context here
        }
        response = requests.post(
            f"{backend_url}/chat",
            json=payload,
            timeout=60,
        )
        if response.ok:
            data = response.json()
            answer = data.get("answer", "").strip()
            # Accept the response only if it looks like a structured summary
            if "[Conversation Summary]" in answer or "User name:" in answer:
                summary_text = answer
            else:
                # LLM responded but didn't follow the format — prepend a header
                summary_text = f"[Conversation Summary]\n{answer}"
        else:
            raise ValueError(f"Backend returned HTTP {response.status_code}")

    except Exception as exc:
        logger.warning(f"[SummaryManager] LLM summarisation failed: {exc}. Using rule-based fallback.")
        success = False
        error_msg = str(exc)
        summary_text = _rule_based_summary(history)

    # ── Calculate token statistics ────────────────────────────────────────────
    # After compression the context will be: 1 summary message + KEEP_RECENT_MESSAGES
    summary_msg_tokens = estimate_tokens([{"role": "system", "content": summary_text}])
    recent_slice = history[-KEEP_RECENT_MESSAGES:]
    tokens_after = summary_msg_tokens + estimate_tokens(recent_slice)

    reduction_pct = round((1 - tokens_after / max(tokens_before, 1)) * 100, 1)
    # Clamp to [0, 100] — reduction can't be negative
    reduction_pct = max(0.0, min(100.0, reduction_pct))

    return SummaryResult(
        summary_text=summary_text,
        tokens_before=tokens_before,
        tokens_after=tokens_after,
        reduction_pct=reduction_pct,
        turn_count=turn_count,
        success=success,
        error=error_msg,
    )


# ─── History compression ──────────────────────────────────────────────────────

def compress_history(
    history: List[Dict],
    summary: SummaryResult,
    keep_recent: int = KEEP_RECENT_MESSAGES,
) -> List[Dict]:
    """
    Replace older messages with the generated summary while keeping the most
    recent messages verbatim.

    The compressed history layout:
        [system: <summary_text>] + history[-keep_recent:]

    This way the LLM always sees the structured summary of the past AND the
    full detail of the last N messages for reference resolution.

    Args:
        history      : Full conversation_history list.
        summary      : SummaryResult returned by generate_summary().
        keep_recent  : Number of recent messages to keep verbatim (default 20).

    Returns:
        Compressed history list ready to replace conversation_history in session state.
    """
    # Prepend summary as a system message so it is always visible to the LLM
    summary_message = {
        "role": "system",
        "content": summary.summary_text,
    }

    # Keep the most recent messages intact
    recent_messages = history[-keep_recent:] if len(history) > keep_recent else history

    compressed = [summary_message] + recent_messages

    logger.info(
        f"[SummaryManager] Compressed {len(history)} messages → {len(compressed)} "
        f"(tokens: {summary.tokens_before} → {summary.tokens_after}, "
        f"{summary.reduction_pct}% reduction)"
    )
    return compressed
