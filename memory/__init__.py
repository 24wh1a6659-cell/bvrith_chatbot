"""
memory/ package for BVRIT AI Assistant.

Provides:
  • Medium-term memory via conversation summarization (Exercise 2)
  • Long-term persistent memory via SQLite user profiles (Exercise 3)
"""

# ── Exercise 2: Medium-term memory (conversation summarisation) ──────────────
from memory.summary_manager import (
    SummaryResult,
    estimate_tokens,
    should_summarize,
    generate_summary,
    compress_history,
)

# ── Exercise 3: Long-term persistent memory ───────────────────────────────────
from memory.memory_models import (
    UserProfile,
    extract_profile_updates,
    build_profile_injection,
)

from memory.database import (
    init_db,
    fetch_profile,
    insert_profile,
    update_profile,
    upsert_profile,
    touch_last_seen,
    delete_profile,
    fetch_all_profiles,
    bulk_delete_profiles,
)

from memory.profile_manager import (
    load_profile,
    save_profile,
    profile_exists,
    process_message_updates,
    get_profile_injection,
    get_profile_display,
    reset_profile,
    update_session_summary,
)

__all__ = [
    # Exercise 2
    "SummaryResult",
    "estimate_tokens",
    "should_summarize",
    "generate_summary",
    "compress_history",
    # Exercise 3 — models
    "UserProfile",
    "extract_profile_updates",
    "build_profile_injection",
    # Exercise 3 — database
    "init_db",
    "fetch_profile",
    "insert_profile",
    "update_profile",
    "upsert_profile",
    "touch_last_seen",
    "delete_profile",
    "fetch_all_profiles",
    "bulk_delete_profiles",
    # Exercise 3 — profile manager
    "load_profile",
    "save_profile",
    "profile_exists",
    "process_message_updates",
    "get_profile_injection",
    "get_profile_display",
    "reset_profile",
    "update_session_summary",
]
