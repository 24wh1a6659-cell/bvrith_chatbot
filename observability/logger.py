"""
observability/logger.py — Structured log entry dataclass and JSONL writer.

Every LLM call in the BVRIT AI Assistant produces one LogEntry that is:
  1. Written to logs/session_logs.jsonl (one JSON object per line, persistent)
  2. Returned to the caller so it can be added to st.session_state.logs

Public API
----------
    LogEntry          — dataclass representing one LLM call observation
    write_log_entry(entry)  → None   (appends to JSONL file)
    read_logs(n=100)        → List[dict]  (reads last n entries from JSONL)
    get_logs_path()         → str   (absolute path to the JSONL file)
    ensure_logs_dir()       → None  (creates logs/ directory if missing)
"""

import os
import json
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional, List, Dict

logger = logging.getLogger(__name__)

# ─── Path configuration ───────────────────────────────────────────────────────

# logs/ directory lives at the project root (next to backend/, frontend/, etc.)
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_THIS_DIR)
LOGS_DIR = os.path.join(_PROJECT_ROOT, "logs")
LOGS_FILE = os.path.join(LOGS_DIR, "session_logs.jsonl")


def ensure_logs_dir() -> None:
    """Create the logs/ directory if it does not already exist."""
    os.makedirs(LOGS_DIR, exist_ok=True)


def get_logs_path() -> str:
    """Return the absolute path to the JSONL log file."""
    return LOGS_FILE


# ─── LogEntry dataclass ───────────────────────────────────────────────────────

@dataclass
class LogEntry:
    """
    Represents a single LLM call observation.

    All fields map directly to the JSON format specified in the exercise:
        timestamp, model, request_type, input_tokens, output_tokens,
        total_tokens, latency, estimated_cost, status, error_message
    """
    timestamp: str = ""                  # ISO-8601 UTC
    model: str = ""                      # e.g. "deepseek/deepseek-chat"
    request_type: str = ""               # Chat | RAG | Tool Calling | Memory Summary | Judge
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    latency: float = 0.0                 # seconds
    estimated_cost: float = 0.0          # USD
    status: str = "Success"             # Success | Failure
    error_message: str = ""             # populated only on Failure
    # Extra diagnostic fields (not in the minimal spec but useful for debugging)
    query_preview: str = ""             # first 100 chars of the user query
    answer_preview: str = ""            # first 100 chars of the LLM answer

    def to_dict(self) -> Dict:
        """Return a JSON-serialisable plain dict."""
        return {
            "timestamp": self.timestamp,
            "model": self.model,
            "request_type": self.request_type,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "latency": round(self.latency, 4),
            "estimated_cost": round(self.estimated_cost, 6),
            "status": self.status,
            "error_message": self.error_message,
            "query_preview": self.query_preview,
            "answer_preview": self.answer_preview,
        }

    @classmethod
    def from_dict(cls, d: Dict) -> "LogEntry":
        """Reconstruct a LogEntry from a plain dict (e.g. read from JSONL)."""
        return cls(
            timestamp=d.get("timestamp", ""),
            model=d.get("model", ""),
            request_type=d.get("request_type", ""),
            input_tokens=int(d.get("input_tokens", 0)),
            output_tokens=int(d.get("output_tokens", 0)),
            total_tokens=int(d.get("total_tokens", 0)),
            latency=float(d.get("latency", 0.0)),
            estimated_cost=float(d.get("estimated_cost", 0.0)),
            status=d.get("status", "Success"),
            error_message=d.get("error_message", ""),
            query_preview=d.get("query_preview", ""),
            answer_preview=d.get("answer_preview", ""),
        )


# ─── JSONL writer ─────────────────────────────────────────────────────────────

def write_log_entry(entry: LogEntry) -> None:
    """
    Append a single LogEntry to the persistent JSONL log file.

    Each call appends exactly one JSON object followed by a newline.
    Thread-safe for typical single-process use; uses 'a' mode which is
    atomically safe for append-only writes on most OS/filesystems.

    Args:
        entry: The LogEntry to persist.
    """
    try:
        ensure_logs_dir()
        line = json.dumps(entry.to_dict(), ensure_ascii=False)
        with open(LOGS_FILE, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        logger.debug(f"[Logger] Log entry written — {entry.request_type} {entry.status} {entry.latency:.2f}s")
    except Exception as exc:
        # Never crash the application because logging failed
        logger.error(f"[Logger] Failed to write log entry: {exc}")


# ─── JSONL reader ─────────────────────────────────────────────────────────────

def read_logs(n: int = 100) -> List[Dict]:
    """
    Read the last ``n`` log entries from the JSONL file.

    Returns a list of plain dicts (most-recent-last order as written).
    Returns an empty list if the file does not exist or cannot be read.

    Args:
        n: Maximum number of entries to return.  Pass 0 for all entries.

    Returns:
        List of plain dicts, each representing one LogEntry.
    """
    if not os.path.exists(LOGS_FILE):
        return []
    try:
        with open(LOGS_FILE, "r", encoding="utf-8") as fh:
            lines = fh.readlines()
        # Parse valid JSON lines only
        entries = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        # Return the most-recent n entries
        return entries[-n:] if n > 0 else entries
    except Exception as exc:
        logger.error(f"[Logger] Failed to read logs: {exc}")
        return []


# ─── Convenience: current UTC timestamp ──────────────────────────────────────

def utc_now() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
