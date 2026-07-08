"""
memory/database.py — SQLite persistence layer for long-term user memory.

Responsibilities:
  • Open / create the SQLite database at memory/user_memory.db
  • Create the user_profiles table if it does not exist
  • Provide parameterised CRUD helpers (insert, select, update, upsert)
  • Log every database read/write for full traceability
  • Handle errors safely so the rest of the app never crashes due to DB issues

Design decisions:
  • Row-factory is set to sqlite3.Row so callers receive dict-like objects.
  • All SQL uses named parameters (:field) to prevent injection.
  • The module is imported once; callers use the module-level helper
    functions rather than managing connections themselves.
  • Thread safety is handled via check_same_thread=False (FastAPI runs in
    async context with a thread-pool executor; each call obtains its own
    short-lived connection).
"""

import os
import sqlite3
import logging
from contextlib import contextmanager
from datetime import datetime
from typing import Dict, Optional

logger = logging.getLogger(__name__)

# ─── Configuration ────────────────────────────────────────────────────────────

# Resolve path relative to this file so the DB lands in memory/user_memory.db
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(_THIS_DIR, "user_memory.db")

# ─── DDL ─────────────────────────────────────────────────────────────────────

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id                  TEXT PRIMARY KEY,
    name                     TEXT    DEFAULT '',
    branch_interest          TEXT    DEFAULT '',
    preferred_language       TEXT    DEFAULT 'English',
    detail_level             TEXT    DEFAULT 'balanced',
    preferred_response_format TEXT   DEFAULT 'prose',
    prior_topics             TEXT    DEFAULT '[]',
    important_fee_values     TEXT    DEFAULT '[]',
    last_session_summary     TEXT    DEFAULT '',
    created_at               TEXT    DEFAULT '',
    updated_at               TEXT    DEFAULT '',
    last_seen                TEXT    DEFAULT ''
);
"""

# ─── Connection helper ────────────────────────────────────────────────────────

@contextmanager
def _get_connection():
    """
    Context manager that opens a SQLite connection, yields it, commits on
    clean exit, rolls back on exception, and always closes the connection.

    Using check_same_thread=False is safe here because each call obtains
    its own connection; we do not share a single connection across threads.
    """
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row          # enables dict-style access
        conn.execute("PRAGMA journal_mode=WAL;") # better concurrent read/write
        yield conn
        conn.commit()
        logger.debug(f"[Database] Transaction committed on {DB_PATH}")
    except sqlite3.Error as exc:
        if conn:
            conn.rollback()
        logger.error(f"[Database] SQLite error — rolled back: {exc}")
        raise
    finally:
        if conn:
            conn.close()


# ─── Initialisation ───────────────────────────────────────────────────────────

def init_db() -> None:
    """
    Create the database file and user_profiles table if they do not already
    exist.  Safe to call multiple times — uses CREATE TABLE IF NOT EXISTS.

    Logs 'Profile Created' at table-creation time so the log stream reflects
    first-time setup vs. subsequent calls.
    """
    is_new = not os.path.exists(DB_PATH)
    try:
        with _get_connection() as conn:
            conn.execute(_CREATE_TABLE_SQL)
        if is_new:
            logger.info(f"[Database] New database created at {DB_PATH}")
            logger.info("[Database] Profile Created — user_profiles table initialised")
        else:
            logger.debug(f"[Database] Database already exists at {DB_PATH}")
    except sqlite3.Error as exc:
        logger.error(f"[Database] Failed to initialise database: {exc}")
        raise


# ─── Read ─────────────────────────────────────────────────────────────────────

def fetch_profile(user_id: str) -> Optional[Dict]:
    """
    Retrieve a user profile row by user_id.

    Args:
        user_id: Unique identifier for the user (e.g. 'default_user').

    Returns:
        A plain dict containing all column values, or None if not found.
    """
    try:
        with _get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM user_profiles WHERE user_id = :user_id",
                {"user_id": user_id},
            )
            row = cursor.fetchone()
        if row:
            logger.info(f"[Database] Database Read — profile fetched for user_id='{user_id}'")
            logger.info(f"[Database] Profile Loaded — user_id='{user_id}'")
            return dict(row)
        logger.debug(f"[Database] No profile found for user_id='{user_id}'")
        return None
    except sqlite3.Error as exc:
        logger.error(f"[Database] fetch_profile failed for '{user_id}': {exc}")
        return None


# ─── Write ────────────────────────────────────────────────────────────────────

def insert_profile(row: Dict) -> bool:
    """
    Insert a brand-new user profile row.

    Args:
        row: Dict produced by UserProfile.to_db_row().

    Returns:
        True on success, False on failure.
    """
    sql = """
    INSERT INTO user_profiles (
        user_id, name, branch_interest, preferred_language,
        detail_level, preferred_response_format,
        prior_topics, important_fee_values, last_session_summary,
        created_at, updated_at, last_seen
    ) VALUES (
        :user_id, :name, :branch_interest, :preferred_language,
        :detail_level, :preferred_response_format,
        :prior_topics, :important_fee_values, :last_session_summary,
        :created_at, :updated_at, :last_seen
    )
    """
    try:
        with _get_connection() as conn:
            conn.execute(sql, row)
        logger.info(f"[Database] Database Write — profile inserted for user_id='{row.get('user_id')}'")
        logger.info(f"[Database] Profile Created — new profile for user_id='{row.get('user_id')}'")
        return True
    except sqlite3.IntegrityError:
        # Already exists — caller should use upsert_profile instead
        logger.warning(f"[Database] insert_profile: user_id='{row.get('user_id')}' already exists")
        return False
    except sqlite3.Error as exc:
        logger.error(f"[Database] insert_profile failed: {exc}")
        return False


def update_profile(user_id: str, fields: Dict) -> bool:
    """
    Update specific columns on an existing profile.

    Only the keys present in `fields` are updated; the rest are untouched.
    Always refreshes `updated_at` and `last_seen` timestamps.

    Args:
        user_id: Target user.
        fields:  Dict of column_name → new_value pairs to update.

    Returns:
        True on success, False on failure.
    """
    if not fields:
        return True  # nothing to do

    # Always touch timestamps
    now = datetime.utcnow().isoformat()
    fields = dict(fields)          # shallow copy — don't mutate caller's dict
    fields["updated_at"] = now
    fields["last_seen"] = now

    set_clauses = ", ".join(f"{col} = :{col}" for col in fields)
    fields["_user_id"] = user_id

    sql = f"UPDATE user_profiles SET {set_clauses} WHERE user_id = :_user_id"

    try:
        with _get_connection() as conn:
            conn.execute(sql, fields)
        logger.info(f"[Database] Database Write — profile updated for user_id='{user_id}' fields={list(fields.keys())}")
        logger.info(f"[Database] Profile Updated — user_id='{user_id}'")
        return True
    except sqlite3.Error as exc:
        logger.error(f"[Database] update_profile failed for '{user_id}': {exc}")
        return False


def upsert_profile(row: Dict) -> bool:
    """
    Insert a new profile or replace an existing one entirely.

    Uses INSERT OR REPLACE so the whole row is written atomically.
    Preferred over insert_profile + update_profile when the caller
    already has a full serialised UserProfile ready.

    Args:
        row: Dict produced by UserProfile.to_db_row().

    Returns:
        True on success, False on failure.
    """
    sql = """
    INSERT OR REPLACE INTO user_profiles (
        user_id, name, branch_interest, preferred_language,
        detail_level, preferred_response_format,
        prior_topics, important_fee_values, last_session_summary,
        created_at, updated_at, last_seen
    ) VALUES (
        :user_id, :name, :branch_interest, :preferred_language,
        :detail_level, :preferred_response_format,
        :prior_topics, :important_fee_values, :last_session_summary,
        :created_at, :updated_at, :last_seen
    )
    """
    try:
        with _get_connection() as conn:
            conn.execute(sql, row)
        logger.info(f"[Database] Database Write — upsert profile for user_id='{row.get('user_id')}'")
        return True
    except sqlite3.Error as exc:
        logger.error(f"[Database] upsert_profile failed: {exc}")
        return False


def touch_last_seen(user_id: str) -> bool:
    """
    Update only the last_seen timestamp for a user.

    Lightweight alternative to a full update — called at session start
    to record that the user opened the app.

    Args:
        user_id: Target user.

    Returns:
        True on success, False if the user does not exist or on DB error.
    """
    now = datetime.utcnow().isoformat()
    try:
        with _get_connection() as conn:
            cursor = conn.execute(
                "UPDATE user_profiles SET last_seen = :now WHERE user_id = :uid",
                {"now": now, "uid": user_id},
            )
        if cursor.rowcount == 0:
            logger.debug(f"[Database] touch_last_seen: no row for user_id='{user_id}'")
            return False
        logger.debug(f"[Database] Touched last_seen for user_id='{user_id}'")
        return True
    except sqlite3.Error as exc:
        logger.error(f"[Database] touch_last_seen failed for '{user_id}': {exc}")
        return False


def delete_profile(user_id: str) -> bool:
    """
    Remove a user profile from the database.

    Provided for completeness / testing purposes.  Not called by the main
    application flow.

    Args:
        user_id: Target user.

    Returns:
        True on success, False on failure.
    """
    try:
        with _get_connection() as conn:
            conn.execute(
                "DELETE FROM user_profiles WHERE user_id = :uid",
                {"uid": user_id},
            )
        logger.info(f"[Database] Profile deleted for user_id='{user_id}'")
        return True
    except sqlite3.Error as exc:
        logger.error(f"[Database] delete_profile failed for '{user_id}': {exc}")
        return False


# ─── Bulk helpers (used by privacy auto-expiry) ───────────────────────────────

def fetch_all_profiles() -> list:
    """
    Return a list of dicts for every row in user_profiles.

    Used by privacy_manager.cleanup_expired_profiles() to find and delete
    profiles that have not been active for >= EXPIRY_DAYS days.

    Returns:
        List of plain dicts (one per profile row), or [] on error.
    """
    try:
        with _get_connection() as conn:
            cursor = conn.execute("SELECT * FROM user_profiles")
            rows = cursor.fetchall()
        result = [dict(r) for r in rows]
        logger.info(f"[Database] Database Read — fetch_all_profiles returned {len(result)} rows")
        return result
    except sqlite3.Error as exc:
        logger.error(f"[Database] fetch_all_profiles failed: {exc}")
        return []


def bulk_delete_profiles(user_ids: list) -> int:
    """
    Delete multiple user profile rows in a single transaction.

    Used by privacy_manager.cleanup_expired_profiles() for efficient batch
    deletion of expired profiles.

    Args:
        user_ids: List of user_id strings to delete.

    Returns:
        Number of rows actually deleted, or 0 on error.
    """
    if not user_ids:
        return 0
    placeholders = ",".join(["?" for _ in user_ids])
    sql = f"DELETE FROM user_profiles WHERE user_id IN ({placeholders})"
    try:
        with _get_connection() as conn:
            cursor = conn.execute(sql, user_ids)
            deleted = cursor.rowcount
        logger.info(
            f"[Database] Database Write — bulk_delete_profiles removed "
            f"{deleted} of {len(user_ids)} requested profiles"
        )
        return deleted
    except sqlite3.Error as exc:
        logger.error(f"[Database] bulk_delete_profiles failed: {exc}")
        return 0


# ─── Module-level initialisation ─────────────────────────────────────────────
# Initialise the DB as soon as this module is imported so that callers
# can always assume the table exists.
try:
    init_db()
except Exception as _init_exc:
    logger.error(f"[Database] Could not initialise DB on import: {_init_exc}")
