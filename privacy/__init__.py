"""
privacy/ package for BVRIT AI Assistant — Exercise 5.

Provides responsible memory management:
  • Right to Be Forgotten  (clear-my-data command detection)
  • Auto Expiry            (30-day inactive profile cleanup)
  • Data Minimization      (sensitive-field safeguards)
  • Privacy Notice         (first-interaction display flag)
"""
from privacy.privacy_manager import (
    is_clear_data_request,
    execute_clear_data,
    cleanup_expired_profiles,
    run_startup_cleanup,
    is_sensitive_content,
    CleanupResult,
    ClearDataResult,
    EXPIRY_DAYS,
    PRIVACY_NOTICE,
)

__all__ = [
    "is_clear_data_request",
    "execute_clear_data",
    "cleanup_expired_profiles",
    "run_startup_cleanup",
    "is_sensitive_content",
    "CleanupResult",
    "ClearDataResult",
    "EXPIRY_DAYS",
    "PRIVACY_NOTICE",
]
