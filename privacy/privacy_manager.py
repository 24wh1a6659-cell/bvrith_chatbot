"""
privacy/privacy_manager.py — Privacy, Right to Be Forgotten & Memory Policy.

Exercise 5: Responsible Memory Management

This module implements:
  1. Clear-My-Data detection  — recognises user intent to delete their profile
  2. Right to Be Forgotten    — deletes all stored data for a user
  3. Auto Expiry              — removes profiles inactive for >= EXPIRY_DAYS days
  4. Data Minimization        — safeguards that block storage of sensitive content
  5. Privacy Notice text      — shown once per user on first interaction

Public API
----------
    is_clear_data_request(text)           → bool
    execute_clear_data(user_id)           → ClearDataResult
    cleanup_expired_profiles(days)        → CleanupResult
    run_startup_cleanup()                 → CleanupResult
    is_sensitive_content(text)            → bool (data minimization guard)

Design
------
- No new DB schema changes needed; uses existing memory/database helpers.
- All functions are safe to call even if the DB is unavailable.
- fetch_all_profiles() and bulk_delete_profiles() are added to database.py
  in Task 3; this module imports them via memory.database.
"""

import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import List, Optional

logger = logging.getLogger(__name__)

# ─── Configuration ────────────────────────────────────────────────────────────

EXPIRY_DAYS: int = 30   # Profiles unseen for this many days are auto-deleted.

# ─── Privacy Notice text (shown once on first interaction) ────────────────────

PRIVACY_NOTICE: str = (
    "**Privacy Notice**\n\n"
    "This assistant remembers your preferred branch, language, and response style "
    "to improve future conversations.\n\n"
    "Your information is stored securely and used only for personalisation.\n\n"
    "You can delete your data at any time by typing:\n"
    "**\"Clear my data\"**\n\n"
    "Inactive profiles are automatically removed after 30 days."
)

# ─── Data classes ─────────────────────────────────────────────────────────────

@dataclass
class ClearDataResult:
    """Result of a right-to-be-forgotten request."""
    success: bool = False
    user_id: str = ""
    message: str = ""
    details: List[str] = field(default_factory=list)


@dataclass
class CleanupResult:
    """Result of an auto-expiry cleanup run."""
    profiles_deleted: int = 0
    profiles_checked: int = 0
    execution_time_ms: float = 0.0
    deleted_user_ids: List[str] = field(default_factory=list)
    error: Optional[str] = None


# ─── Clear-My-Data intent detection ──────────────────────────────────────────

# Ordered from most specific to least specific so we avoid false positives.
_CLEAR_DATA_PATTERNS = [
    r"clear\s+my\s+data",
    r"clear\s+my\s+memory",
    r"delete\s+my\s+(?:profile|data|account|information|info)",
    r"forget\s+me",
    r"forget\s+my\s+(?:data|profile|information|info)",
    r"remove\s+my\s+(?:data|profile|information|info)",
    r"erase\s+my\s+(?:data|profile|information|info|memory)",
    r"wipe\s+my\s+(?:data|profile|memory)",
    r"reset\s+my\s+(?:profile|memory|data)",
    r"i\s+want\s+(?:to\s+)?(?:be\s+)?forgotten",
    r"right\s+to\s+be\s+forgotten",
    r"opt\s*out",
]

_COMPILED_CLEAR_PATTERNS = [re.compile(p, re.IGNORECASE) for p in _CLEAR_DATA_PATTERNS]


def is_clear_data_request(text: str) -> bool:
    """
    Detect whether the user is requesting deletion of their data.

    Supports all specified variations:
        "Clear my data", "Clear my memory", "Delete my profile",
        "Forget me", "Remove my data", and more.

    Args:
        text: Raw user message string.

    Returns:
        True if the message is a clear-data request, False otherwise.
    """
    if not text or not text.strip():
        return False

    for pattern in _COMPILED_CLEAR_PATTERNS:
        if pattern.search(text):
            logger.info(
                f"[Privacy] Clear-data intent detected in message: {text[:60]!r}"
            )
            return True
    return False


# ─── Right to Be Forgotten ────────────────────────────────────────────────────

def execute_clear_data(user_id: str) -> ClearDataResult:
    """
    Execute a complete data deletion for the given user.

    Deletes:
      1. The SQLite profile row (name, branch, language, preferences, topics,
         fee values, session summary, all timestamps).
      2. Returns a confirmation message.

    The active session reset (clearing conversation_history, messages, etc.)
    is performed by the caller (api.py / frontend) since those live in
    request/session scope, not in the database.

    Args:
        user_id: The user whose data should be erased.

    Returns:
        ClearDataResult with success flag, message, and details list.
    """
    result = ClearDataResult(user_id=user_id)
    details: List[str] = []

    try:
        from memory.database import delete_profile, fetch_profile

        # Check whether a profile exists before attempting deletion
        existing = fetch_profile(user_id)
        if existing:
            ok = delete_profile(user_id)
            if ok:
                details.append("Stored profile deleted from SQLite")
                details.append("Name, branch interest, language preference removed")
                details.append("Response style preferences removed")
                details.append("Prior topics list cleared")
                details.append("Fee values discussed cleared")
                details.append("Session summary cleared")
                logger.info(
                    f"[Privacy] Profile Deleted — user_id='{user_id}'"
                )
                logger.info(
                    f"[Privacy] Right to Be Forgotten executed for user_id='{user_id}'"
                )
            else:
                result.success = False
                result.message = "Profile deletion failed — please try again."
                result.details = ["Database deletion returned failure"]
                return result
        else:
            details.append("No stored profile found — nothing to delete")
            logger.info(
                f"[Privacy] Clear-data requested for '{user_id}' but no profile exists"
            )

        details.append("Session reset will be performed by the application")
        result.success = True
        result.details = details
        result.message = (
            "Your stored profile has been deleted successfully.\n\n"
            "The next conversation will start as a new user."
        )
        logger.info(f"[Privacy] Session Reset — user_id='{user_id}' data cleared")
        return result

    except Exception as exc:
        logger.error(f"[Privacy] execute_clear_data failed for '{user_id}': {exc}")
        result.success = False
        result.message = "An error occurred while deleting your data. Please try again."
        result.details = [f"Error: {exc}"]
        return result


# ─── Auto Expiry ─────────────────────────────────────────────────────────────

def cleanup_expired_profiles(days: int = EXPIRY_DAYS) -> CleanupResult:
    """
    Delete all user profiles whose last_seen timestamp is older than `days` days.

    This implements the automatic 30-day expiry policy.

    Args:
        days: Number of days after which an inactive profile is deleted.
              Defaults to EXPIRY_DAYS (30).

    Returns:
        CleanupResult with counts and timing.
    """
    result = CleanupResult()
    t_start = time.time()

    try:
        from memory.database import fetch_all_profiles, bulk_delete_profiles

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        cutoff_iso = cutoff.isoformat()

        all_profiles = fetch_all_profiles()
        result.profiles_checked = len(all_profiles)

        expired_ids: List[str] = []
        for row in all_profiles:
            last_seen_str = row.get("last_seen") or row.get("created_at") or ""
            if not last_seen_str:
                # No timestamp → treat as very old
                expired_ids.append(row["user_id"])
                continue
            try:
                # Parse ISO timestamp; handle both UTC-aware and naive
                ts = last_seen_str.rstrip("Z")
                last_seen_dt = datetime.fromisoformat(ts).replace(tzinfo=timezone.utc)
                if last_seen_dt < cutoff:
                    expired_ids.append(row["user_id"])
            except (ValueError, TypeError):
                # Unparseable timestamp — skip safely
                logger.warning(
                    f"[Privacy] Could not parse last_seen='{last_seen_str}' "
                    f"for user_id='{row.get('user_id')}' — skipping"
                )

        if expired_ids:
            bulk_delete_profiles(expired_ids)
            result.profiles_deleted = len(expired_ids)
            result.deleted_user_ids = expired_ids
            logger.info(
                f"[Privacy] Auto Cleanup Executed — "
                f"{len(expired_ids)} expired profile(s) removed "
                f"(cutoff: {days} days)"
            )
            logger.info(
                f"[Privacy] Expired Profiles Removed: {expired_ids}"
            )
        else:
            logger.info(
                f"[Privacy] Auto Cleanup Executed — "
                f"0 expired profiles found (checked {len(all_profiles)})"
            )

        result.execution_time_ms = (time.time() - t_start) * 1000
        return result

    except Exception as exc:
        result.error = str(exc)
        result.execution_time_ms = (time.time() - t_start) * 1000
        logger.error(f"[Privacy] cleanup_expired_profiles failed: {exc}")
        return result


def run_startup_cleanup() -> CleanupResult:
    """
    Run auto-expiry cleanup at application startup.

    Intended to be called once during the FastAPI lifespan startup handler.

    Returns:
        CleanupResult summary for logging.
    """
    logger.info("[Privacy] Running startup auto-cleanup of expired profiles…")
    result = cleanup_expired_profiles(days=EXPIRY_DAYS)
    logger.info(
        f"[Privacy] Startup cleanup complete — "
        f"checked={result.profiles_checked} deleted={result.profiles_deleted} "
        f"time={result.execution_time_ms:.1f}ms"
    )
    return result


# ─── Data Minimization ────────────────────────────────────────────────────────

# Patterns that flag potentially sensitive content that should NOT be stored.
# These are applied to user messages BEFORE any profile update is attempted.
_SENSITIVE_PATTERNS = [
    # Passwords and credentials
    r"(?:my\s+)?password\s+is\s+\S+",
    r"(?:my\s+)?pin\s+(?:is|:)\s*\d+",
    r"passwd\s*[:=]\s*\S+",
    # Payment / financial
    r"\b(?:credit|debit)\s+card\s+(?:number|no\.?|#)\s*[\d\s\-]{12,}",
    r"\b\d{4}[\s\-]\d{4}[\s\-]\d{4}[\s\-]\d{4}\b",   # card number pattern
    r"\bcvv\s*[:=]?\s*\d{3,4}\b",
    r"\bexpiry\s*[:=]?\s*\d{2}[/\-]\d{2,4}\b",
    # Government IDs
    r"\baadhar\b.{0,30}\d[\d\s]{10,}",
    r"\baadhaar\b.{0,30}\d[\d\s]{10,}",
    r"\baadhaar\b.*\d{4}\s*\d{4}\s*\d{4}",
    r"\bpan\s*(?:number|no\.?|card)?\s*[:\-]?\s*[A-Z]{5}\d{4}[A-Z]",
    r"\bpassport\s+number\s*[:\-]?\s*[A-Z0-9]{6,}",
    r"\bvoting\s+id\b",
    r"\bdriving\s+licen[sc]e\s+number\b",
    # Social security / national IDs
    r"\bssn\b",
    r"\bsocial\s+security\b",
    r"\bnational\s+id\b",
    # Bank account
    r"\baccount\s+number\s*[:\-]?\s*\d{8,}",
    r"\bifsc\s*[:\-]?\s*[A-Z]{4}0[A-Z0-9]{6}",
]

_COMPILED_SENSITIVE = [re.compile(p, re.IGNORECASE) for p in _SENSITIVE_PATTERNS]


def is_sensitive_content(text: str) -> bool:
    """
    Return True if the text contains sensitive personal information that
    should NOT be stored in the user profile.

    Checks for: passwords, payment card numbers, government IDs (Aadhaar,
    PAN, Passport), bank account details, and similar PII.

    Args:
        text: User message string.

    Returns:
        True if sensitive content is detected, False otherwise.
    """
    if not text or not text.strip():
        return False

    for pattern in _COMPILED_SENSITIVE:
        if pattern.search(text):
            logger.warning(
                f"[Privacy] Data minimization guard triggered — "
                f"sensitive content detected, profile update suppressed"
            )
            return True
    return False
