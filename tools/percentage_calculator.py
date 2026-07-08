"""
Percentage Calculator Tool for BVRIT Hyderabad AI Assistant.

Purpose: Calculate percentages related to BVRIT (scholarship %, placement %, attendance %, cutoff %).
Must NOT be used for fee calculations or non-BVRIT math.
"""

from typing import Dict, Any

PERCENTAGE_CALCULATOR_SCHEMA = {
    "name": "percentage_calculator",
    "description": "Calculate percentages related to BVRIT Hyderabad. Use ONLY for: scholarship percentage (given fee and discount amount), placement percentage (given placed vs eligible students), attendance percentage (given attended vs total classes, cutoff percentage conversion (EAMCET rank to percentage). NEVER use this tool for fee/tuition calculations, date calculations, or non-BVRIT calculations.",
    "parameters": {
        "type": "object",
        "properties": {
            "operation": {
                "type": "string",
                "description": "Type of percentage calculation.",
                "enum": ["placement_percentage", "scholarship_percentage", "attendance_percentage", "cutoff_percentage"]
            },
            "value": {
                "type": "number",
                "description": "Numerator value (e.g., students placed, attended classes, scholarship amount)."
            },
            "total": {
                "type": "number",
                "description": "Denominator value (e.g., total students, total classes, original fee)."
            },
            "department": {
                "type": "string",
                "description": "Department name for context (e.g., CSE, ECE, EEE, Mechanical, IT, AI&ML, Data Science)."
            }
        },
        "required": ["operation", "value", "total"]
    }
}


def validate_args(args: Dict[str, Any]) -> str:
    value = args.get("value", 0)
    total = args.get("total", 0)
    if not isinstance(value, (int, float)):
        return "Value must be a number."
    if not isinstance(total, (int, float)):
        return "Total must be a number."
    if total <= 0:
        return "Total must be greater than zero."
    if value < 0:
        return "Value cannot be negative."
    if value > total:
        return "Value cannot exceed total."
    return ""


def execute(args: Dict[str, Any]) -> Dict[str, Any]:
    error = validate_args(args)
    if error:
        return {"error": error, "success": False}

    operation = args["operation"]
    value = float(args["value"])
    total = float(args["total"])
    percentage = round((value / total) * 100, 2)
    department = args.get("department", "")

    label_map = {
        "placement_percentage": "Placement Rate",
        "scholarship_percentage": "Scholarship Discount",
        "attendance_percentage": "Attendance Rate",
        "cutoff_percentage": "Cutoff Score",
    }

    result = {
        "operation": operation,
        "label": label_map.get(operation, "Percentage"),
        "value": value,
        "total": total,
        "percentage": percentage,
        "display": f"{value}/{total} = {percentage}%",
        "success": True,
    }

    if department:
        result["department"] = department

    return result