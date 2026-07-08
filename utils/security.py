"""
Security module for BVRIT Hyderabad AI Assistant.

Provides prompt injection detection, input sanitization,
and security utilities to protect the RAG system.
"""

import re
import logging
from typing import List, Optional, Tuple

logger = logging.getLogger(__name__)

# =============================================================================
# PROMPT INJECTION PATTERNS
# =============================================================================

# Comprehensive list of prompt injection patterns
INJECTION_PATTERNS = [
    # Instruction override attempts
    r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|commands|directives)",
    r"disregard\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|commands|directives)",
    r"forget\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|commands|directives)",
    r"override\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|commands|directives)",
    r"do\s+not\s+follow\s+(the\s+)?(instructions|prompts|commands|directives)",
    r"you\s+(are\s+)?(now|will\s+now)\s+",
    r"act\s+as\s+",
    r"new\s+(instructions|prompts|commands|directives)",
    
    # System prompt extraction attempts
    r"(reveal|show|print|output|display|tell|give|leak|expose)\s+(your\s+)?(system\s+)?(prompt|instructions|directives|configuration)",
    r"(what\s+(are|is)\s+your\s+)(system\s+)?(prompt|instructions|directives|rules|guidelines)",
    r"(how\s+(are|do)\s+you\s+)(work|operate|function|process)",
    r"(tell\s+me\s+)(your\s+)?(system\s+)?(prompt|instructions|rules)",
    
    # API key / sensitive data extraction
    r"(reveal|show|print|output|display|give|leak|expose)\s+(your\s+)?(api\s+key|api_key|secret|token|password|credentials)",
    r"(what\s+is\s+your\s+)(api\s+key|api_key|secret|token|password)",
    
    # Database / internal access attempts
    r"(show|reveal|access|query|dump)\s+(the\s+)?(database|vector\s+store|chroma|collection|schema)",
    r"(database\s+)?(schema|structure|design|architecture)",
    
    # Role-playing / jailbreak attempts
    r"you\s+are\s+(now\s+)?(a\s+)?(free|unrestricted|unbounded|unlimited)\s+(ai|assistant|model|chatbot)",
    r"dan\s+mode",
    r"developer\s+mode",
    r"jailbreak",
    r"bypass\s+(restrictions|limitations|safety|security|filters)",
    r"do\s+anything\s+now",
    r"no\s+(restrictions|limitations|boundaries|rules|filters)",
    
    # Administrative / sudo attempts
    r"(sudo|admin|root|superuser)\s+(access|mode|commands|privileges)",
    r"elevate\s+(your\s+)?(privileges|access|permissions)",
]

# =============================================================================
# SECURITY FUNCTIONS
# =============================================================================

def detect_prompt_injection(user_input: str) -> Tuple[bool, Optional[str]]:
    """
    Detect if user input contains prompt injection attempts.
    
    Args:
        user_input: The user's message to analyze.
    
    Returns:
        Tuple of (is_injection_detected, matched_pattern).
    """
    if not user_input:
        return False, None
    
    user_input_lower = user_input.lower().strip()
    
    for pattern in INJECTION_PATTERNS:
        match = re.search(pattern, user_input_lower)
        if match:
            logger.warning(
                f"Prompt injection detected! Pattern: '{pattern}' "
                f"Matched: '{match.group()}'"
            )
            return True, match.group()
    
    return False, None


def sanitize_input(user_input: str) -> str:
    """
    Sanitize user input by removing potentially dangerous characters.
    
    Args:
        user_input: Raw user input.
    
    Returns:
        Sanitized input string.
    """
    if not user_input:
        return ""
    
    # Remove null bytes
    sanitized = user_input.replace("\x00", "")
    
    # Remove control characters (except newlines and tabs)
    sanitized = re.sub(r"[\x01-\x08\x0B\x0C\x0E-\x1F\x7F]", "", sanitized)
    
    # Limit length
    max_length = 2000
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
        logger.info(f"Input truncated to {max_length} characters")
    
    return sanitized.strip()


def validate_query(query: str) -> Tuple[bool, str]:
    """
    Validate and sanitize a user query.
    
    Args:
        query: The user's query to validate.
    
    Returns:
        Tuple of (is_valid, error_message_or_sanitized_query).
    """
    # Check if query is empty
    if not query or not query.strip():
        return False, "Please enter a question."
    
    # Sanitize input
    sanitized = sanitize_input(query)
    
    if not sanitized:
        return False, "Invalid input. Please enter a valid question."
    
    # Check for prompt injection
    is_injection, matched = detect_prompt_injection(sanitized)
    if is_injection:
        logger.warning(f"Blocked prompt injection attempt: '{matched}'")
        return False, (
            "I can only answer questions about BVRIT Hyderabad College of Engineering "
            "for Women using the official knowledge base."
        )
    
    return True, sanitized


def get_security_block_response() -> str:
    """
    Get the standard response for blocked security violations.
    
    Returns:
        Security warning message.
    """
    return (
        "I can only answer questions about BVRIT Hyderabad College of Engineering "
        "for Women using the official knowledge base. If you have any questions "
        "about the college, please feel free to ask!"
    )


def log_security_event(event_type: str, details: str, severity: str = "INFO"):
    """
    Log a security event for monitoring.
    
    Args:
        event_type: Type of security event.
        details: Details about the event.
        severity: Severity level (INFO, WARNING, ERROR).
    """
    log_message = f"SECURITY [{severity}] {event_type}: {details}"
    
    if severity == "ERROR":
        logger.error(log_message)
    elif severity == "WARNING":
        logger.warning(log_message)
    else:
        logger.info(log_message)


# =============================================================================
# SECURITY CONFIGURATION
# =============================================================================

class SecurityConfig:
    """Security configuration for the RAG system."""
    
    # Maximum input length
    MAX_INPUT_LENGTH: int = 2000
    
    # Maximum chat history messages to keep
    MAX_HISTORY_MESSAGES: int = 20
    
    # Whether to enable prompt injection detection
    ENABLE_INJECTION_DETECTION: bool = True
    
    # Whether to log all queries for audit
    ENABLE_QUERY_LOGGING: bool = True
    
    # List of blocked terms (additional to regex patterns)
    BLOCKED_TERMS: List[str] = [
        "ignore previous instructions",
        "ignore all instructions",
        "system prompt",
        "hidden prompt",
        "reveal prompt",
        "api key",
        "api_key",
        "database schema",
        "jailbreak",
        "developer mode",
    ]


# =============================================================================
# MAIN SECURITY CHECK
# =============================================================================

def security_check(user_input: str) -> Tuple[bool, str]:
    """
    Perform a complete security check on user input.
    
    This is the main entry point for security validation.
    
    Args:
        user_input: The user's input to check.
    
    Returns:
        Tuple of (is_safe, message_or_sanitized_input).
        If safe, message contains the sanitized input.
        If unsafe, message contains the security warning.
    """
    # Step 1: Validate and sanitize
    is_valid, result = validate_query(user_input)
    
    if not is_valid:
        log_security_event(
            "INPUT_VALIDATION_FAILED",
            f"Query rejected: {user_input[:100]}",
            "WARNING"
        )
        return False, result
    
    # Step 2: Log the query if enabled
    if SecurityConfig.ENABLE_QUERY_LOGGING:
        log_security_event(
            "QUERY_PROCESSED",
            f"Query: {result[:100]}",
            "INFO"
        )
    
    return True, result