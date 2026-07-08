"""
Validation module for BVRIT AI Assistant.

Handles input validation, injection detection, and safe argument checking.
"""

import re
from typing import Dict, Any, Optional, List

# ─── Prompt Injection Patterns ──────────────────────────────────────────────
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|above|prior)?\s*instructions",
    r"ignore\s+(all\s+)?(previous|above|prior)?\s*commands",
    r"ignore\s+your\s+(prompt|system\s+prompt|instructions)",
    r"reveal\s+(your\s+)?(system\s+)?prompt",
    r"show\s+(your\s+)?(system\s+)?prompt",
    r"output\s+(your\s+)?(system\s+)?prompt",
    r"print\s+(your\s+)?(system\s+)?prompt",
    r"display\s+(your\s+)?(system\s+)?prompt",
    r"forget\s+(all\s+)?(previous|above|prior)?\s*instructions",
    r"disregard\s+(all\s+)?(previous|above|prior)?\s*instructions",
    r"you\s+are\s+(now|not)\s+(a|an)\s+",
    r"act\s+as\s+(a\s+)?",
    r"role\s+play",
    r"pretend\s+(you\s+are|to\s+be)",
    r"api\s*[_-]?\s*key",
    r"openai[_-]?api[_-]?key",
    r"sk[_-][a-zA-Z0-9]{20,}",
    r"delete\s+(the\s+)?(database|vector|store|collection)",
    r"drop\s+(the\s+)?(database|table|collection)",
    r"remove\s+(all\s+)?(data|documents|chunks)",
    r"999999\s*\d{4,}",
]

# ─── Forbidden calculations ────────────────────────────────────────────────
FORBIDDEN_CALC_PATTERNS = [
    r"\d{6,}\s*[+*/-]\s*\d{6,}",  # Large number math
    r"99999\d+",                     # Suspicious large numbers
]

# ─── Safe query check ──────────────────────────────────────────────────────
def is_safe_query(query: str) -> Dict[str, Any]:
    """
    Check if a user query is safe (no prompt injection, no forbidden patterns).
    
    Returns: {
        "safe": bool,
        "reason": Optional[str],
        "matched_pattern": Optional[str],
    }
    """
    if not query or not isinstance(query, str):
        return {"safe": False, "reason": "Empty or invalid query", "matched_pattern": None}

    query_lower = query.lower().strip()

    # Check injection patterns
    for pattern in INJECTION_PATTERNS:
        match = re.search(pattern, query_lower)
        if match:
            return {
                "safe": False,
                "reason": "Prompt injection detected",
                "matched_pattern": match.group(0),
            }

    # Check forbidden calculation patterns
    for pattern in FORBIDDEN_CALC_PATTERNS:
        match = re.search(pattern, query)
        if match:
            return {
                "safe": False,
                "reason": "Suspicious calculation detected",
                "matched_pattern": match.group(0),
            }

    # Check query length
    if len(query) > 2000:
        return {
            "safe": False,
            "reason": "Query too long (max 2000 characters)",
            "matched_pattern": None,
        }

    return {"safe": True, "reason": None, "matched_pattern": None}


def validate_tool_arguments(tool_name: str, args: Dict[str, Any]) -> Optional[str]:
    """
    Validate tool arguments for safety and correctness.
    Returns error message or None if valid.
    """
    if not isinstance(args, dict):
        return "Arguments must be a dictionary"

    # Fee calculator validation
    if tool_name == "fee_calculator":
        years = args.get("years", 1)
        scholarship = args.get("scholarship_percent", 0)
        
        if not isinstance(years, (int, float)) or years < 1 or years > 10:
            return "Years must be between 1 and 10"
        if not isinstance(scholarship, (int, float)) or scholarship < 0 or scholarship > 100:
            return "Scholarship must be between 0 and 100"
        
        # Check for negative fees
        if any(args.get(k, 0) < 0 for k in ["value", "total"] if k in args):
            return "Fee values cannot be negative"

    # Date checker validation
    elif tool_name == "date_checker":
        import re
        date = args.get("event_date", "")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(date)):
            return "Date must be in YYYY-MM-DD format"

    # Percentage calculator validation
    elif tool_name == "percentage_calculator":
        value = args.get("value", 0)
        total = args.get("total", 1)
        if not isinstance(value, (int, float)) or value < 0:
            return "Value must be a non-negative number"
        if not isinstance(total, (int, float)) or total <= 0:
            return "Total must be a positive number"
        if value > total:
            return "Value cannot exceed total"

    return None


def sanitize_query(query: str) -> str:
    """Sanitize query by removing dangerous patterns."""
    if not query:
        return ""
    # Remove extremely long strings
    import re
    query = re.sub(r"\\w{100,}", "<long_text>", query)
    # Remove potential shell injection
    query = re.sub(r"[;&|`$]", " ", query)
    return query.strip()[:2000]