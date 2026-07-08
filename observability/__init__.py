"""
observability/ — LLM call observability package for BVRIT AI Assistant.

Exercise 1 (Day 5, Session 3): Centralised LLM logging wrapper.

Every raw LLM call in the project goes through ``logged_llm_call()``.
Logs are written to logs/session_logs.jsonl and available via read_logs().
"""

from observability.logging_wrapper import logged_llm_call
from observability.logger import (
    LogEntry,
    write_log_entry,
    read_logs,
    get_logs_path,
    ensure_logs_dir,
    utc_now,
)
from observability.metrics import (
    estimate_input_tokens,
    estimate_output_tokens,
    calculate_cost,
    infer_request_type,
    get_display_name,
    MODEL_DISPLAY_NAMES,
)

__all__ = [
    # Core wrapper
    "logged_llm_call",
    # Logger helpers
    "LogEntry",
    "write_log_entry",
    "read_logs",
    "get_logs_path",
    "ensure_logs_dir",
    "utc_now",
    # Metrics helpers
    "estimate_input_tokens",
    "estimate_output_tokens",
    "calculate_cost",
    "infer_request_type",
    "get_display_name",
    "MODEL_DISPLAY_NAMES",
]
