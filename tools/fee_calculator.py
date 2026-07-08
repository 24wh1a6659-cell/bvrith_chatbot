"""
Fee Calculator Tool for BVRIT Hyderabad AI Assistant.

Purpose: Calculate BVRIT-related fees only (tuition, hostel, scholarships, total costs).
Must NOT be used for general math or non-BVRIT calculations.

Supported operations:
- calculate_total: total cost for years (tuition + hostel + other fees)
- calculate_scholarship: tuition after scholarship discount
- calculate_tuition: annual tuition by programme
"""

from typing import Dict, Any, Optional

# ─── Fee Data (Academic Year 2025-26) ──────────────────────────────────────────
TUITION_FEES = {
    "cse": 120000,
    "computer science": 120000,
    "computer science & engineering": 120000,
    "computer science and engineering": 120000,
    "cse (ai&ml)": 135000,
    "cse (ai and ml)": 135000,
    "cse (artificial intelligence & machine learning)": 135000,
    "cse (data science)": 135000,
    "cse (ds)": 135000,
    "ece": 110000,
    "electronics & communication": 110000,
    "electronics and communication engineering": 110000,
    "eee": 100000,
    "electrical & electronics": 100000,
    "electrical and electronics engineering": 100000,
    "mechanical": 100000,
    "mechanical engineering": 100000,
    "it": 110000,
    "information technology": 110000,
}

HOSTEL_FEES = {
    "3-seater": {"room": 60000, "mess_veg": 48000, "mess_nonveg": 54000},
    "2-seater": {"room": 75000, "mess_veg": 48000, "mess_nonveg": 54000},
    "3_seater": {"room": 60000, "mess_veg": 48000, "mess_nonveg": 54000},
    "2_seater": {"room": 75000, "mess_veg": 48000, "mess_nonveg": 54000},
}

OTHER_FEES = {
    "laboratory": 15000,
    "lab": 15000,
    "library": 8000,
    "examination": 10000,
    "exam": 10000,
    "student_activity": 3000,
    "activity": 3000,
    "caution_deposit": 10000,  # one-time
    "admission_processing": 5000,  # one-time
    "transport": 45000,  # optional
}

# ─── Tool Schema ──────────────────────────────────────────────────────────────
FEE_CALCULATOR_SCHEMA = {
    "name": "fee_calculator",
    "description": "Calculate BVRIT college fees including tuition, hostel, scholarships, and total costs. Use ONLY for BVRIT fee-related calculations. For ANY fee question (tuition, hostel, scholarship, total cost), first retrieve the fee data via RAG, then call this tool with the correct arguments. NEVER use this tool for general math, non-BVRIT calculations, or calculations unrelated to BVRIT fees.",
    "parameters": {
        "type": "object",
        "properties": {
            "operation": {
                "type": "string",
                "description": "Type of fee calculation to perform. Options: 'calculate_tuition' (get annual tuition by programme), 'calculate_scholarship' (apply scholarship discount to tuition), 'calculate_total' (total cost including tuition, hostel, other fees for N years), 'compare_branches' (compare fees across branches)",
                "enum": ["calculate_tuition", "calculate_scholarship", "calculate_total", "compare_branches"]
            },
            "programme": {
                "type": "string",
                "description": "BVRIT programme/branch name. Options: CSE, CSE (AI&ML), CSE (Data Science), ECE, EEE, Mechanical, IT. Accepts variations like 'computer science', 'electronics', 'mechanical engineering', etc."
            },
            "years": {
                "type": "integer",
                "description": "Number of academic years. Use 4 for B.Tech total cost, 1 for annual. Default 1.",
                "minimum": 1,
                "maximum": 10
            },
            "scholarship_percent": {
                "type": "number",
                "description": "Scholarship discount percentage (0-100). 0 means no scholarship, 100 means full waiver. Only applies to tuition fee, not hostel/mess/other fees.",
                "minimum": 0,
                "maximum": 100
            },
            "include_hostel": {
                "type": "boolean",
                "description": "Whether to include hostel fees in the total. Default false. Use '3-seater' room type for standard calculation.",
                "default": False
            },
            "hostel_room_type": {
                "type": "string",
                "description": "Hostel room type: '3-seater' (₹60,000/year) or '2-seater' (₹75,000/year). Default '3-seater'.",
                "enum": ["3-seater", "2-seater"],
                "default": "3-seater"
            },
            "mess_type": {
                "type": "string",
                "description": "Mess type: 'veg' (₹48,000/year) or 'nonveg' (₹54,000/year). Default 'veg'.",
                "enum": ["veg", "nonveg"],
                "default": "veg"
            },
            "include_other_fees": {
                "type": "boolean",
                "description": "Whether to include other fees (lab, library, exam, activity). Default false.",
                "default": False
            },
            "include_transport": {
                "type": "boolean",
                "description": "Whether to include transport fee (₹45,000/year). Default false.",
                "default": False
            }
        },
        "required": ["operation"]
    }
}


def validate_fee_args(args: Dict[str, Any]) -> str:
    """Validate fee calculator arguments. Returns error message or empty string."""
    years = args.get("years", 1)
    scholarship = args.get("scholarship_percent", 0)
    programme = args.get("programme", "")

    if years < 1:
        return "Years must be at least 1."
    if years > 10:
        return "Years cannot exceed 10."
    if scholarship < 0:
        return "Scholarship percentage cannot be negative."
    if scholarship > 100:
        return "Scholarship percentage cannot exceed 100."
    if programme and programme.lower() not in TUITION_FEES:
        similar = [k for k in TUITION_FEES if programme.lower() in k or k in programme.lower()]
        if similar:
            return f"Unknown programme '{programme}'. Did you mean one of: {', '.join(sorted(set(similar[:5])))}?"
        return f"Unknown programme '{programme}'. Valid options: CSE, ECE, EEE, Mechanical, IT, CSE (AI&ML), CSE (Data Science)."
    return ""


def calculate_tuition(programme: str) -> Dict[str, Any]:
    """Calculate annual tuition for a programme."""
    key = programme.lower()
    annual = TUITION_FEES.get(key, 0)
    if annual == 0:
        # Try partial match
        for k, v in TUITION_FEES.items():
            if key in k or k in key:
                annual = v
                break
    return {
        "programme": programme,
        "annual_tuition": annual,
        "four_year_total": annual * 4,
        "currency": "INR"
    }


def calculate_scholarship(programme: str, scholarship_percent: float) -> Dict[str, Any]:
    """Calculate tuition after scholarship discount."""
    tuition_data = calculate_tuition(programme)
    annual = tuition_data["annual_tuition"]
    discount = annual * (scholarship_percent / 100)
    after_scholarship = annual - discount
    return {
        "programme": programme,
        "annual_tuition": annual,
        "scholarship_percent": scholarship_percent,
        "scholarship_discount": round(discount, 2),
        "tuition_after_scholarship": round(after_scholarship, 2),
        "currency": "INR"
    }


def calculate_total(programme: str, years: int = 1, scholarship_percent: float = 0,
                    include_hostel: bool = False, hostel_room_type: str = "3-seater",
                    mess_type: str = "veg", include_other_fees: bool = False,
                    include_transport: bool = False) -> Dict[str, Any]:
    """Calculate total cost of attendance."""
    tuition_data = calculate_scholarship(programme, scholarship_percent)
    tuition_cost = tuition_data["tuition_after_scholarship"] * years

    breakdown = {
        "tuition": tuition_cost,
        "hostel": 0,
        "mess": 0,
        "lab_fee": 0,
        "library_fee": 0,
        "exam_fee": 0,
        "activity_fee": 0,
        "transport": 0,
        "one_time_fees": 0,
    }

    if include_hostel:
        room_key = hostel_room_type.lower().replace(" ", "_")
        hostel_info = HOSTEL_FEES.get(room_key, HOSTEL_FEES["3-seater"])
        breakdown["hostel"] = hostel_info["room"] * years
        mess_annual = hostel_info["mess_veg"] if mess_type == "veg" else hostel_info["mess_nonveg"]
        breakdown["mess"] = mess_annual * years

    if include_other_fees:
        breakdown["lab_fee"] = 15000 * years
        breakdown["library_fee"] = 8000 * years
        breakdown["exam_fee"] = 10000 * years
        breakdown["activity_fee"] = 3000 * years

    if include_transport:
        breakdown["transport"] = 45000 * years

    # One-time fees only once, not per year
    breakdown["one_time_fees"] = 10000 + 5000  # caution + admission

    total = sum(breakdown.values())
    breakdown["programme"] = programme
    breakdown["years"] = years
    breakdown["total_cost"] = round(total, 2)
    breakdown["currency"] = "INR"

    return breakdown


def execute(args: Dict[str, Any]) -> Dict[str, Any]:
    """Execute fee calculator with validated arguments."""
    # Validate
    error = validate_fee_args(args)
    if error:
        return {"error": error, "success": False}

    operation = args.get("operation", "calculate_tuition")
    programme = args.get("programme", "CSE")

    try:
        if operation == "calculate_tuition":
            result = calculate_tuition(programme)
        elif operation == "calculate_scholarship":
            result = calculate_scholarship(programme, args.get("scholarship_percent", 0))
        elif operation == "calculate_total":
            result = calculate_total(
                programme=programme,
                years=args.get("years", 1),
                scholarship_percent=args.get("scholarship_percent", 0),
                include_hostel=args.get("include_hostel", False),
                hostel_room_type=args.get("hostel_room_type", "3-seater"),
                mess_type=args.get("mess_type", "veg"),
                include_other_fees=args.get("include_other_fees", False),
                include_transport=args.get("include_transport", False),
            )
        else:
            return {"error": f"Unknown operation: {operation}", "success": False}

        result["success"] = True
        return result
    except Exception as e:
        return {"error": str(e), "success": False}