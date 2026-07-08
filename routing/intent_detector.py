"""
Intent Detection Module for BVRIT AI Assistant.

Analyzes user query to determine intent category.
Avoids unnecessary vector searches when the query is conversational.
"""

import re
from typing import Dict, List, Optional, Tuple

INTENT_CATEGORIES = [
    "conversation",
    "admissions",
    "departments",
    "fees",
    "scholarship",
    "hostel",
    "placements",
    "dates",
    "calculator",
    "events",
    "faculty",
    "facilities",
    "contact",
    "research",
]

# ─── Keyword-based intent detection ──────────────────────────────────────────

INTENT_KEYWORDS: Dict[str, List[str]] = {
    "conversation": [
        "hello", "hi", "hey", "thank", "thanks", "bye", "goodbye",
        "okay", "ok", "sure", "good morning", "good afternoon", "good evening",
        "how are you", "who are you", "what can you do", "help", "nice",
        "great", "awesome", "cool", "yes", "no", "please", "sorry",
    ],
    "admissions": [
        "admission", "apply", "application", "eligibility", "eamcet",
        "rank", "counselling", "seat", "admit", "entrance", "tsche",
        "intermediate", "cutoff", "management quota", "direct admission",
    ],
    "departments": [
        "department", "branch", "programme", "cse", "ece", "eee",
        "mechanical", "information technology", "it", "ai", "ml",
        "artificial intelligence", "machine learning", "data science",
        "b.tech", "btech", "undergraduate", "engineering",
    ],
    "fees": [
        "fee", "tuition", "cost", "price", "rupees", "rs", "₹",
        "afford", "expensive", "payment", "pay", "total cost",
        "annual fee", "semester fee", "total fee",
    ],
    "scholarship": [
        "scholarship", "concession", "discount", "founder",
        "merit", "ews", "sc", "st", "bc", "economically",
        "fee waiver", "tuition waiver", "reimbursement",
    ],
    "hostel": [
        "hostel", "accommodation", "room", "mess", "dining",
        "living", "stay", "boarding", "lodging", "dorm",
        "jasmine", "lotus", "orchid", "rose", "tulip",
        "library", "librar",
    ],
    "placements": [
        "placement", "job", "recruit", "company", "package",
        "lpa", "salary", "internship", "career", "employ",
        "tcs", "infosys", "wipro", "amazon", "microsoft",
        "placed", "recruiter", "training & placement", "tap",
    ],
    "dates": [
        "date", "deadline", "schedule", "calendar", "when",
        "upcoming", "last date", "commence", "orientation",
        "semester", "exam date", "counselling date",
    ],
    "calculator": [
        "calculate", "calc", "total cost", "how much",
        "what is the total", "percentage of", "percent",
    ],
    "events": [
        "event", "hackathon", "workshop", "seminar", "conference",
        "olympia", "sports", "cultural", "fest", "robocon",
        "hackit", "smart india",
    ],
    "faculty": [
        "faculty", "professor", "teacher", "hod", "head of",
        "principal", "dean", "dr.", "instructor", "staff",
    ],
    "facilities": [
        "library", "lab", "laboratory", "classroom", "sports",
        "gym", "ground", "court", "transport", "bus", "medical",
        "health", "counselling", "wi-fi", "internet",
    ],
    "contact": [
        "contact", "email", "phone", "call", "address",
        "location", "map", "website", "reach", "office",
    ],
    "research": [
        "research", "phd", "publication", "paper", "patent",
        "conference", "ieee", "journal", "innovation",
    ],
}

CONVERSATIONAL_PATTERNS = [
    r"^(hello|hi|hey|thanks|thank you|okay|ok|bye|goodbye)$",
    r"^(how are you|what's up|how's it going)$",
    r"^(who are you|what can you do|what is this)$",
    r"^(nice|great|awesome|cool|good|fine)$",
    r"^(yes|no|maybe|sure|okay)$",
    r"^(thank you|thanks|thank you so much|thanks a lot)$",
    r"^(help|help me|i need help)$",
]


def detect_intent(query: str, chat_history: List[Dict] = None) -> Dict[str, any]:
    """
    Detect intent of a user query.

    Returns: {
        "intent": str (e.g., "fees", "placements", "conversation", "admissions"),
        "sub_intent": Optional[str],
        "keywords": List[str],
        "needs_rag": bool,
        "needs_tool": Optional[str],
        "conversation_ref": Optional[str]
    }
    """
    if not query or not query.strip():
        return {
            "intent": "conversation",
            "sub_intent": None,
            "keywords": [],
            "needs_rag": False,
            "needs_tool": None,
            "conversation_ref": None,
        }

    query_lower = query.lower().strip()

    # Check for conversational patterns
    for pattern in CONVERSATIONAL_PATTERNS:
        if re.match(pattern, query_lower):
            return {
                "intent": "conversation",
                "sub_intent": None,
                "keywords": [],
                "needs_rag": False,
                "needs_tool": None,
                "conversation_ref": None,
            }

    # Check for conversation reference (e.g., "four years" referring to previous fee question)
    ref_phrases = ["it", "that", "this", "those", "the first", "the second",
                   "the previous", "as mentioned", "as you said", "the same",
                   "tell me more", "more details", "elaborate", "explain further"]
    has_ref = any(phrase in query_lower for phrase in ref_phrases)
    conversation_ref = None
    if has_ref and chat_history and len(chat_history) > 0:
        conversation_ref = chat_history[-1].get("content", "") if isinstance(chat_history[-1], dict) else ""

    # Score each intent with weighted priority
    # Fee-related terms should have HIGHER weight
    intent_weights = {
        "fees": 3,        # Fee questions are critical
        "scholarship": 3,
        "hostel": 2,
        "admissions": 2,
        "dates": 2,
        "placements": 2,
        "departments": 1,
        "events": 1,
        "faculty": 1,
        "facilities": 1,
        "contact": 1,
        "research": 1,
        "calculator": 2,
        "conversation": 0.5,
    }
    
    scores = {}
    for intent, keywords in INTENT_KEYWORDS.items():
        weight = intent_weights.get(intent, 1)
        score = sum(1 for kw in keywords if kw in query_lower) * weight
        if intent == "fees":
            # Check for explicit fee-related terms to boost score
            if re.search(r'\bfee[s]?\b|\btuition\b|\bcost\b|\b₹\b|\brs\b|\bpric', query_lower):
                score += 5
            if re.search(r'\btotal\b.*\bcost\b|\bfee\b.*\bdetail|\bhow much\b.*\bfee', query_lower):
                score += 3
        if score > 0:
            scores[intent] = score
    
    # Determine primary intent
    primary_intent = "conversation"
    max_score = 0
    for intent, score in scores.items():
        if score > max_score:
            max_score = score
            primary_intent = intent

    # If fee and department both match, fee wins if both scores are > 0
    if primary_intent == "departments" and scores.get("fees", 0) > 0:
        primary_intent = "fees"

    # Sub-intent detection
    sub_intent = None
    if primary_intent == "fees":
        if "scholarship" in query_lower or any(w in query_lower for w in ["discount", "concession"]):
            sub_intent = "scholarship_calc"
        elif "total" in query_lower or "four year" in query_lower or "include" in query_lower:
            sub_intent = "total_cost"
        elif "hostel" in query_lower:
            sub_intent = "hostel_cost"
        elif "transport" in query_lower:
            sub_intent = "transport"
        else:
            sub_intent = "tuition"
    elif primary_intent == "placements":
        if "percentage" in query_lower or "rate" in query_lower or "%" in query_lower:
            sub_intent = "placement_percentage"
        elif "highest" in query_lower or "average" in query_lower:
            sub_intent = "placement_stats"
        else:
            sub_intent = "general"
    elif primary_intent == "dates":
        sub_intent = "date_check"

    # Determine if RAG is needed
    needs_rag = primary_intent not in ["conversation"]

    # Determine if a tool is needed
    needs_tool = None
    if primary_intent == "fees":
        needs_tool = "fee_calculator"
    elif primary_intent == "dates":
        needs_tool = "date_checker"
    elif sub_intent in ["placement_percentage", "scholarship_percentage"]:
        needs_tool = "percentage_calculator"
    elif "percentage" in query_lower or "%" in query_lower:
        needs_tool = "percentage_calculator"

    # Get matched keywords for logging
    matched_keywords = list(set(
        kw for intent, keywords in INTENT_KEYWORDS.items()
        for kw in keywords if kw in query_lower
    ))

    return {
        "intent": primary_intent,
        "sub_intent": sub_intent,
        "keywords": matched_keywords[:10],
        "needs_rag": needs_rag,
        "needs_tool": needs_tool,
        "conversation_ref": conversation_ref,
    }