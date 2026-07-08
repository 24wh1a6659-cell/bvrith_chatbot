"""
Date Checker Tool for BVRIT Hyderabad AI Assistant.

Purpose: Compare BVRIT academic dates with today's date.
Returns whether an event is upcoming, today, or past, plus days remaining/overdue.

Must NOT be used for non-date calculations or non-BVRIT dates.
"""

from typing import Dict, Any
from datetime import datetime, date

# ─── Tool Schema ──────────────────────────────────────────────────────────────
DATE_CHECKER_SCHEMA = {
    "name": "date_checker",
    "description": "Compare a BVRIT academic event date with today's date to determine if it's upcoming, today, or past. Use ONLY for BVRIT admission dates, counselling dates, semester exams, orientation, and other academic events. Retrieve the date via RAG first, then call this tool. NEVER use for non-BVRIT dates or non-date calculations.",
    "parameters": {
        "type": "object",
        "properties": {
            "event_name": {
                "type": "string",
                "description": "Name of the BVRIT academic event being checked (e.g., 'TS EAMCET 2025 Exam', 'Orientation Programme', 'Classes Commence', 'Last Date for Late Admission', 'Mid-Semester Exam 1')."
            },
            "event_date": {
                "type": "string",
                "description": "Date of the event in YYYY-MM-DD format (e.g., '2025-08-19' for 19 August 2025)."
            },
            "check_date": {
                "type": "string",
                "description": "Reference date in YYYY-MM-DD format. Defaults to today's date. Use when checking against a specific date rather than today."
            }
        },
        "required": ["event_name", "event_date"]
    }
}


def parse_date(date_str: str) -> date:
    """Parse a date string in YYYY-MM-DD format."""
    try:
        parts = date_str.split("-")
        year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
        return date(year, month, day)
    except (ValueError, IndexError):
        raise ValueError(f"Invalid date format: '{date_str}'. Use YYYY-MM-DD format.")


def validate_args(args: Dict[str, Any]) -> str:
    """Validate date checker arguments."""
    event_date = args.get("event_date", "")
    if not event_date:
        return "event_date is required."
    try:
        parse_date(event_date)
    except ValueError as e:
        return str(e)
    if args.get("check_date"):
        try:
            parse_date(args["check_date"])
        except ValueError as e:
            return str(e)
    event_name = args.get("event_name", "")
    if not event_name:
        return "event_name is required."
    return ""


def execute(args: Dict[str, Any]) -> Dict[str, Any]:
    """Execute date checker with validated arguments."""
    error = validate_args(args)
    if error:
        return {"error": error, "success": False}

    event_name = args["event_name"]
    event_date = parse_date(args["event_date"])
    check_date_str = args.get("check_date")
    check = parse_date(check_date_str) if check_date_str else date.today()

    diff = (event_date - check).days

    if diff > 0:
        status = "Upcoming"
        days_remaining = diff
        days_overdue = 0
    elif diff == 0:
        status = "Today"
        days_remaining = 0
        days_overdue = 0
    else:
        status = "Past"
        days_remaining = 0
        days_overdue = abs(diff)

    return {
        "event_name": event_name,
        "event_date": event_date.isoformat(),
        "check_date": check.isoformat(),
        "status": status,
        "days_remaining": days_remaining,
        "days_overdue": days_overdue,
        "is_upcoming": status == "Upcoming" or status == "Today",
        "success": True
    }