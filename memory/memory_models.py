"""
memory/memory_models.py — Data models for long-term persistent memory.

Defines the UserProfile dataclass that maps directly to the SQLite
user_profiles table, plus helper functions to extract profile updates
from plain-text user messages without an LLM call.

Extraction is purely regex/keyword-based so it works offline, is fast,
and adds zero extra API calls.
"""

import json
import re
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


# ─── UserProfile dataclass ────────────────────────────────────────────────────

@dataclass
class UserProfile:
    """
    Represents one row in the user_profiles SQLite table.

    All fields have sensible defaults so a new profile can be created
    with only user_id.  Lists (prior_topics, important_fee_values) are
    kept as Python lists in memory and serialised to JSON strings on
    database write.
    """
    user_id: str = "default_user"

    # Identity
    name: str = ""

    # Academic preferences
    branch_interest: str = ""
    preferred_language: str = "English"
    detail_level: str = "balanced"           # concise | balanced | detailed
    preferred_response_format: str = "prose" # prose | bullet | table

    # Accumulated knowledge (stored as JSON lists in SQLite)
    prior_topics: List[str] = field(default_factory=list)
    important_fee_values: List[str] = field(default_factory=list)

    # Cross-session summary from Exercise 2
    last_session_summary: str = ""

    # Timestamps (ISO-8601 strings)
    created_at: str = ""
    updated_at: str = ""
    last_seen: str = ""

    # ── Serialisation helpers ─────────────────────────────────────────────────

    def to_db_row(self) -> Dict:
        """Convert to a flat dict suitable for SQLite insertion/update."""
        now = datetime.utcnow().isoformat()
        return {
            "user_id": self.user_id,
            "name": self.name,
            "branch_interest": self.branch_interest,
            "preferred_language": self.preferred_language,
            "detail_level": self.detail_level,
            "preferred_response_format": self.preferred_response_format,
            "prior_topics": json.dumps(self.prior_topics),
            "important_fee_values": json.dumps(self.important_fee_values),
            "last_session_summary": self.last_session_summary,
            "created_at": self.created_at or now,
            "updated_at": now,
            "last_seen": now,
        }

    @classmethod
    def from_db_row(cls, row: Dict) -> "UserProfile":
        """Reconstruct a UserProfile from a SQLite row dictionary."""
        def _load_list(value: str) -> List[str]:
            if not value:
                return []
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, list) else []
            except (json.JSONDecodeError, TypeError):
                return []

        return cls(
            user_id=row.get("user_id", "default_user"),
            name=row.get("name", ""),
            branch_interest=row.get("branch_interest", ""),
            preferred_language=row.get("preferred_language", "English"),
            detail_level=row.get("detail_level", "balanced"),
            preferred_response_format=row.get("preferred_response_format", "prose"),
            prior_topics=_load_list(row.get("prior_topics")),
            important_fee_values=_load_list(row.get("important_fee_values")),
            last_session_summary=row.get("last_session_summary", ""),
            created_at=row.get("created_at", ""),
            updated_at=row.get("updated_at", ""),
            last_seen=row.get("last_seen", ""),
        )

    def to_display_dict(self) -> Dict:
        """Return a human-readable dict for the UI profile card."""
        return {
            "Name": self.name or "Not provided",
            "Branch": self.branch_interest or "Not specified",
            "Language": self.preferred_language,
            "Response Style": self.detail_level.capitalize(),
            "Format": self.preferred_response_format.capitalize(),
            "Topics Discussed": ", ".join(self.prior_topics[-5:]) if self.prior_topics else "None yet",
            "Last Seen": self.last_seen[:10] if self.last_seen else "Unknown",
        }

    def add_topic(self, topic: str) -> None:
        """Add a topic to prior_topics if not already present."""
        if topic and topic.lower() not in [t.lower() for t in self.prior_topics]:
            self.prior_topics.append(topic)
            logger.debug(f"[Profile] Added topic '{topic}' for user '{self.user_id}'")

    def add_fee_value(self, value: str) -> None:
        """Add a fee amount to important_fee_values if not a duplicate."""
        if value and value not in self.important_fee_values:
            self.important_fee_values.append(value)
            logger.debug(f"[Profile] Added fee value '{value}' for user '{self.user_id}'")


# ─── Profile extraction from user messages ───────────────────────────────────

# Branch keyword → canonical label mapping (order matters: longer matches first)
_BRANCH_MAP = [
    ("computer science and engineering", "CSE"),
    ("computer science", "CSE"),
    ("cse ai", "CSE (AI&ML)"),
    ("cse ai&ml", "CSE (AI&ML)"),
    ("cse aiml", "CSE (AI&ML)"),
    ("ai and ml", "CSE (AI&ML)"),
    ("ai & ml", "CSE (AI&ML)"),
    ("artificial intelligence", "CSE (AI&ML)"),
    ("machine learning", "CSE (AI&ML)"),
    ("cse data science", "CSE (Data Science)"),
    ("data science", "CSE (Data Science)"),
    ("electronics and communication", "ECE"),
    ("electronics", "ECE"),
    ("ece", "ECE"),
    ("electrical and electronics", "EEE"),
    ("electrical", "EEE"),
    ("eee", "EEE"),
    ("mechanical engineering", "Mechanical"),
    ("mechanical", "Mechanical"),
    ("information technology", "IT"),
    (" it ", "IT"),
    ("cse", "CSE"),
]

# Preference keyword → (field, value) pairs
_DETAIL_LEVEL_MAP = {
    "detailed": "detailed",
    "in detail": "detailed",
    "elaborate": "detailed",
    "comprehensive": "detailed",
    "concise": "concise",
    "brief": "concise",
    "short": "concise",
    "summary": "concise",
    "balanced": "balanced",
}

_FORMAT_MAP = {
    "bullet": "bullet",
    "bullet points": "bullet",
    "list": "bullet",
    "table": "table",
    "prose": "prose",
    "paragraph": "prose",
}

_LANGUAGE_MAP = {
    "english": "English",
    "hindi": "Hindi",
    "telugu": "Telugu",
    "tamil": "Tamil",
    "kannada": "Kannada",
}

# Topic areas to track from the conversation
_TOPIC_KEYWORDS = {
    "fees": ["fee", "tuition", "cost", "scholarship", "rupees", "₹"],
    "admissions": ["admission", "apply", "eligibility", "eamcet", "rank"],
    "hostel": ["hostel", "accommodation", "room", "mess", "boarding"],
    "placements": ["placement", "job", "recruit", "company", "package", "lpa"],
    "departments": ["department", "branch", "b.tech", "btech", "programme"],
    "faculty": ["faculty", "professor", "teacher", "hod", "staff"],
    "facilities": ["library", "lab", "sports", "gym", "campus"],
    "events": ["event", "hackathon", "seminar", "fest", "workshop"],
    "dates": ["date", "schedule", "deadline", "calendar", "when"],
    "scholarships": ["scholarship", "merit", "ews", "founder", "concession"],
}

# Fee amount regex — captures ₹ and Rs amounts
_FEE_RE = re.compile(r"(?:₹|Rs\.?)\s*[\d,]+(?:\.\d+)?|\b[\d,]+\s*(?:per year|annually|lakh|lakhs)\b", re.IGNORECASE)


def extract_profile_updates(text: str) -> Dict[str, any]:
    """
    Scan a user message and return a dict of detected profile field updates.

    This is a pure extraction function — it does NOT write to the DB.
    The caller (ProfileManager) decides which detected values to persist.

    Detects:
        name             : "My name is X"
        branch_interest  : "I am interested in CSE / ECE / …"
        preferred_language
        detail_level
        preferred_response_format
        topics           : list of topic strings detected in the message
        fee_values       : list of fee amounts detected in the message

    Args:
        text: A single user message string.

    Returns:
        Dict with any of the above keys set when a value is detected.
        Empty dict if nothing was found.
    """
    if not text or not text.strip():
        return {}

    updates: Dict[str, any] = {}
    lower = text.lower().strip()

    # ── Name extraction ───────────────────────────────────────────────────────
    # Patterns are matched case-insensitively; captured name is title-cased.
    # We intentionally exclude 'i am interested/looking/…' patterns to avoid
    # false positives where "I am interested in CSE" → name="Interested In".
    name_patterns = [
        r"my name is ([A-Za-z][a-z]+(?:\s[A-Za-z][a-z]+)?)",
        r"call me ([A-Za-z][a-z]+(?:\s[A-Za-z][a-z]+)?)",
        r"i'm ([A-Za-z][a-z]+(?:\s[A-Za-z][a-z]+)?)",
        r"this is ([A-Za-z][a-z]+(?:\s[A-Za-z][a-z]+)?)",
        # "I am X" — only match if X is a short standalone name (no "in", "from", etc.)
        r"i am ([A-Za-z][a-z]+)(?:\.|$|\s*,)",
    ]
    _stop = {
        "a", "an", "the", "interested", "looking", "asking", "planning",
        "going", "trying", "from", "bvrit", "student", "engineer",
        "in", "at", "on", "for", "of", "and", "or", "but", "not",
        "just", "really", "very", "now", "here", "there", "also",
        "currently", "currently", "happy", "glad", "sorry", "sure",
    }
    for pattern in name_patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            candidate = m.group(1).strip().title()
            if candidate.lower() not in _stop and len(candidate) >= 2:
                updates["name"] = candidate
                logger.debug(f"[Extractor] Detected name: '{candidate}'")
                break

    # ── Branch extraction ─────────────────────────────────────────────────────
    # Check "interested in X", "studying X", "joining X", "want X branch" etc.
    branch_context_patterns = [
        r"interested in\s+([\w\s&().]+?)(?:\s+branch|\s+at|\s+programme|\.|\?|$)",
        r"studying\s+([\w\s&().]+?)(?:\s+at|\.|\?|$)",
        r"joining\s+([\w\s&().]+?)(?:\s+at|\.|\?|$)",
        r"want(?:ed)? to (?:study|pursue|join)\s+([\w\s&().]+?)(?:\s+at|\.|\?|$)",
        r"i(?:'m| am) a\s+([\w\s&().]+?) student",
        r"my branch is\s+([\w\s&().]+?)(?:\s+at|\.|\?|$)",
        r"opted for\s+([\w\s&().]+?)(?:\s+at|\.|\?|$)",
    ]
    detected_branch = None
    for pattern in branch_context_patterns:
        m = re.search(pattern, lower)
        if m:
            candidate_text = " " + m.group(1).strip() + " "
            for kw, label in _BRANCH_MAP:
                if kw in candidate_text.lower():
                    detected_branch = label
                    break
        if detected_branch:
            break

    # Fallback: bare keyword scan only if strong indicators present
    if not detected_branch:
        strong_indicators = ["b.tech", "btech", "branch", "department", "programme",
                             "interested", "studying", "want to join"]
        if any(ind in lower for ind in strong_indicators):
            for kw, label in _BRANCH_MAP:
                if kw in lower:
                    detected_branch = label
                    break

    if detected_branch:
        updates["branch_interest"] = detected_branch
        logger.debug(f"[Extractor] Detected branch: '{detected_branch}'")

    # ── Language preference ───────────────────────────────────────────────────
    lang_patterns = [
        r"(?:in|prefer|prefer(?:red)?\s+)?(?:answer|respond|reply|explain)\s+in\s+(\w+)",
        r"(?:i prefer|i want|please use|use)\s+(\w+)(?:\s+language)?",
        r"(\w+)\s+(?:language|medium)",
    ]
    for pattern in lang_patterns:
        m = re.search(pattern, lower)
        if m:
            candidate = m.group(1).lower()
            if candidate in _LANGUAGE_MAP:
                updates["preferred_language"] = _LANGUAGE_MAP[candidate]
                logger.debug(f"[Extractor] Detected language: '{_LANGUAGE_MAP[candidate]}'")
                break

    # ── Detail level ──────────────────────────────────────────────────────────
    for kw, level in _DETAIL_LEVEL_MAP.items():
        if kw in lower:
            # Check it's in a preference context, not just a random use of the word
            context_words = ["prefer", "want", "like", "give", "provide", "please", "answer"]
            if any(cw in lower for cw in context_words):
                updates["detail_level"] = level
                logger.debug(f"[Extractor] Detected detail level: '{level}'")
                break

    # ── Response format ───────────────────────────────────────────────────────
    for kw, fmt in _FORMAT_MAP.items():
        if kw in lower:
            updates["preferred_response_format"] = fmt
            logger.debug(f"[Extractor] Detected format: '{fmt}'")
            break

    # ── Topic detection ───────────────────────────────────────────────────────
    detected_topics: List[str] = []
    for topic, keywords in _TOPIC_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            detected_topics.append(topic)
    if detected_topics:
        updates["topics"] = detected_topics

    # ── Fee amount extraction ─────────────────────────────────────────────────
    fee_matches = _FEE_RE.findall(text)
    if fee_matches:
        updates["fee_values"] = [v.strip() for v in fee_matches]

    return updates


def build_profile_injection(profile: "UserProfile") -> str:
    """
    Build the system message text that injects a user's profile into the
    LLM conversation history at the start of every session.

    Args:
        profile: A loaded UserProfile.

    Returns:
        A formatted string to be used as a system message.
    """
    parts = ["[Persistent User Profile — retrieved from long-term memory]"]

    if profile.name:
        parts.append(f"User Name: {profile.name}")
    if profile.branch_interest:
        parts.append(f"Interested Branch: {profile.branch_interest}")
    if profile.preferred_language:
        parts.append(f"Language: {profile.preferred_language}")
    if profile.detail_level:
        parts.append(f"Response Style: {profile.detail_level.capitalize()}")
    if profile.preferred_response_format:
        parts.append(f"Response Format: {profile.preferred_response_format.capitalize()}")
    if profile.prior_topics:
        topics_str = "\n".join(f"  - {t.capitalize()}" for t in profile.prior_topics[-8:])
        parts.append(f"Previous Topics Discussed:\n{topics_str}")
    if profile.important_fee_values:
        fees_str = ", ".join(profile.important_fee_values[-5:])
        parts.append(f"Fee Values Discussed: {fees_str}")
    if profile.last_session_summary:
        parts.append(f"Last Session Summary:\n{profile.last_session_summary[:500]}")

    parts.append(
        "\nUse this profile to personalise responses: address the user by name if known, "
        "answer in their preferred language and style, and refer to prior topics naturally."
    )

    return "\n".join(parts)
