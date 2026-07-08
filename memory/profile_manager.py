"""
memory/profile_manager.py — High-level persistent memory operations.

This module is the single entry point the rest of the application uses
for all long-term memory work.  It sits on top of:

    memory.database       — raw SQLite CRUD (insert/update/fetch)
    memory.memory_models  — UserProfile dataclass + extraction helpers

Public API
----------
    load_profile(user_id)                    → UserProfile
    save_profile(profile)                    → bool
    process_message_updates(user_id, text)   → Dict[str, Any]
    get_profile_injection(user_id)           → str
    get_profile_display(user_id)             → Dict  (for UI card)
    profile_exists(user_id)                  → bool
    reset_profile(user_id)                   → bool

Design decisions
----------------
- All public functions are safe to call even if the database is
  unavailable; they catch exceptions and return sensible defaults so
  the chat never crashes because of the memory layer.
- update logic merges detected values onto the stored profile rather
  than replacing it, so partial updates accumulate correctly.
- topic and fee-value lists grow monotonically (deduplication in
  UserProfile.add_topic / add_fee_value).
"""

import logging
from datetime import datetime
from typing import Any, Dict, Optional

from memory.database import (
    fetch_profile,
    insert_profile,
    update_profile,
    upsert_profile,
    touch_last_seen,
    delete_profile,
)
from memory.memory_models import (
    UserProfile,
    extract_profile_updates,
    build_profile_injection,
)

logger = logging.getLogger(__name__)

# ─── Helpers ─────────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.utcnow().isoformat()


# ─── Load / Save ─────────────────────────────────────────────────────────────

def load_profile(user_id: str = "default_user") -> UserProfile:
    """
    Load a user profile from SQLite.

    If no profile exists for user_id a blank UserProfile is returned
    (NOT written to the DB yet — that happens on the first update).

    Args:
        user_id: Unique identifier (default 'default_user').

    Returns:
        UserProfile instance, possibly empty if user is new.
    """
    try:
        row = fetch_profile(user_id)
        if row:
            profile = UserProfile.from_db_row(row)
            logger.info(
                f"[ProfileManager] Profile Loaded — user_id='{user_id}' "
                f"name='{profile.name}' branch='{profile.branch_interest}'"
            )
            # Refresh last_seen without a full rewrite
            touch_last_seen(user_id)
            return profile

        logger.info(f"[ProfileManager] No existing profile — returning blank for user_id='{user_id}'")
        return UserProfile(user_id=user_id)

    except Exception as exc:
        logger.error(f"[ProfileManager] load_profile failed for '{user_id}': {exc}")
        return UserProfile(user_id=user_id)


def save_profile(profile: UserProfile) -> bool:
    """
    Persist a UserProfile to SQLite using upsert semantics.

    Args:
        profile: A UserProfile instance (modified or new).

    Returns:
        True on success, False on failure.
    """
    try:
        row = profile.to_db_row()
        ok = upsert_profile(row)
        if ok:
            logger.info(
                f"[ProfileManager] Profile saved — user_id='{profile.user_id}' "
                f"name='{profile.name}' branch='{profile.branch_interest}'"
            )
        return ok
    except Exception as exc:
        logger.error(f"[ProfileManager] save_profile failed for '{profile.user_id}': {exc}")
        return False


# ─── Profile existence check ─────────────────────────────────────────────────

def profile_exists(user_id: str = "default_user") -> bool:
    """
    Return True if a profile row exists in the DB for user_id.

    Used by the frontend to decide whether to show the memory card.
    """
    try:
        row = fetch_profile(user_id)
        return row is not None
    except Exception:
        return False


# ─── Incremental update from a user message ──────────────────────────────────

def process_message_updates(
    user_id: str,
    text: str,
) -> Dict[str, Any]:
    """
    Extract profile information from a single user message and persist any
    detected updates to SQLite.

    Flow:
        1. Call extract_profile_updates() to detect name/branch/language/…
        2. Load the current profile from DB (or create a blank one).
        3. Merge detected values onto the profile (lists grow; scalars overwrite).
        4. Persist the updated profile.
        5. Return a summary dict of what changed (for logging / API response).

    Args:
        user_id: Target user.
        text:    The raw user message text.

    Returns:
        Dict with keys:
            updated   (bool)      — True if anything changed
            changes   (dict)      — field → new value for every changed field
            profile   (UserProfile) — the current profile after updates
    """
    result: Dict[str, Any] = {"updated": False, "changes": {}, "profile": None}

    try:
        # ── 1. Extract detections from the message ────────────────────────
        detections = extract_profile_updates(text)
        if not detections:
            # Nothing actionable — still load and return the profile
            profile = load_profile(user_id)
            result["profile"] = profile
            return result

        logger.info(
            f"[ProfileManager] Detections from message for '{user_id}': {detections}"
        )

        # ── 2. Load current profile ───────────────────────────────────────
        profile = load_profile(user_id)
        is_new = not profile_exists(user_id)

        # ── 3. Merge detections onto the profile ─────────────────────────
        changes: Dict[str, Any] = {}

        # Scalar fields: only overwrite when the new value differs
        _scalar_fields = {
            "name": "name",
            "branch_interest": "branch_interest",
            "preferred_language": "preferred_language",
            "detail_level": "detail_level",
            "preferred_response_format": "preferred_response_format",
        }
        for detection_key, profile_attr in _scalar_fields.items():
            if detection_key in detections:
                new_val = detections[detection_key]
                old_val = getattr(profile, profile_attr, "")
                if new_val != old_val:
                    setattr(profile, profile_attr, new_val)
                    changes[profile_attr] = new_val

        # List fields: accumulate without duplicates
        for topic in detections.get("topics", []):
            before = list(profile.prior_topics)
            profile.add_topic(topic)
            if profile.prior_topics != before:
                changes.setdefault("prior_topics", profile.prior_topics)

        for fee_val in detections.get("fee_values", []):
            before = list(profile.important_fee_values)
            profile.add_fee_value(fee_val)
            if profile.important_fee_values != before:
                changes.setdefault("important_fee_values", profile.important_fee_values)

        if not changes:
            result["profile"] = profile
            return result   # nothing new to write

        # ── 4. Persist ────────────────────────────────────────────────────
        if is_new:
            # First time we have real data — write a full row
            profile.created_at = _now()
            ok = save_profile(profile)
            logger.info(
                f"[ProfileManager] Profile Created — first write for user_id='{user_id}'"
            )
        else:
            # Incremental update — only overwrite the columns that changed
            db_fields: Dict[str, Any] = {}
            import json

            for field_name, val in changes.items():
                if isinstance(val, list):
                    db_fields[field_name] = json.dumps(val)
                else:
                    db_fields[field_name] = val

            ok = update_profile(user_id, db_fields)
            logger.info(
                f"[ProfileManager] Profile Updated — user_id='{user_id}' "
                f"changes={list(changes.keys())}"
            )

        # ── 5. Return summary ─────────────────────────────────────────────
        result["updated"] = ok
        result["changes"] = changes
        result["profile"] = profile

        logger.info(
            f"[ProfileManager] Memory Injection ready — "
            f"profile has name='{profile.name}' branch='{profile.branch_interest}'"
        )
        return result

    except Exception as exc:
        logger.error(
            f"[ProfileManager] process_message_updates failed for '{user_id}': {exc}"
        )
        result["profile"] = UserProfile(user_id=user_id)
        return result


# ─── Session-start profile injection ─────────────────────────────────────────

def get_profile_injection(user_id: str = "default_user") -> str:
    """
    Build the system-message text that injects the stored profile into the
    LLM's context at the start of every session.

    Returns an empty string if no meaningful profile data exists yet, so
    the injection is a no-op for brand-new users.

    Args:
        user_id: Target user.

    Returns:
        Formatted string for use as a system message, or '' if profile is empty.
    """
    try:
        profile = load_profile(user_id)

        # Only inject if we have at least a name or branch
        has_data = bool(profile.name or profile.branch_interest or profile.prior_topics)
        if not has_data:
            logger.debug(
                f"[ProfileManager] No meaningful data to inject for user_id='{user_id}'"
            )
            return ""

        injection = build_profile_injection(profile)
        logger.info(
            f"[ProfileManager] Memory Injection — injecting profile for user_id='{user_id}'"
        )
        return injection

    except Exception as exc:
        logger.error(f"[ProfileManager] get_profile_injection failed: {exc}")
        return ""


# ─── UI display dict ─────────────────────────────────────────────────────────

def get_profile_display(user_id: str = "default_user") -> Optional[Dict]:
    """
    Return a human-readable dict for the sidebar profile card.

    Returns None if the profile is empty / does not exist, so the UI can
    show the card only when there is actual data to display.

    Args:
        user_id: Target user.

    Returns:
        Dict with display-friendly keys, or None.
    """
    try:
        row = fetch_profile(user_id)
        if not row:
            return None

        profile = UserProfile.from_db_row(row)

        # Only return data if we have something meaningful
        if not profile.name and not profile.branch_interest and not profile.prior_topics:
            return None

        return profile.to_display_dict()

    except Exception as exc:
        logger.error(f"[ProfileManager] get_profile_display failed: {exc}")
        return None


# ─── Reset / delete ───────────────────────────────────────────────────────────

def reset_profile(user_id: str = "default_user") -> bool:
    """
    Delete a user's persistent profile from SQLite.

    Provided for the 'Clear Chat' action in the frontend so users can
    start completely fresh, including long-term memory.

    Args:
        user_id: Target user.

    Returns:
        True on success, False on failure.
    """
    try:
        ok = delete_profile(user_id)
        if ok:
            logger.info(f"[ProfileManager] Profile reset (deleted) for user_id='{user_id}'")
        return ok
    except Exception as exc:
        logger.error(f"[ProfileManager] reset_profile failed for '{user_id}': {exc}")
        return False


# ─── Session update helper (called by backend after each turn) ───────────────

def update_session_summary(user_id: str, summary_text: str) -> bool:
    """
    Store the latest conversation summary (from Exercise 2) into the
    persistent profile so it survives session restarts.

    Args:
        user_id:      Target user.
        summary_text: The summary string from SummaryManager.

    Returns:
        True on success, False on failure.
    """
    if not summary_text:
        return True

    try:
        ok = update_profile(user_id, {"last_session_summary": summary_text})
        if ok:
            logger.info(
                f"[ProfileManager] Session summary saved to persistent profile "
                f"for user_id='{user_id}' ({len(summary_text)} chars)"
            )
        return ok
    except Exception as exc:
        logger.error(
            f"[ProfileManager] update_session_summary failed for '{user_id}': {exc}"
        )
        return False
