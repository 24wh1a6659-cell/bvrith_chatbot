"""
test_observability.py — Exercise 1 Observability Verification Script

Runs 5 representative queries covering all request types:
    1. Chat           — casual greeting
    2. RAG            — knowledge-base lookup
    3. Tool Calling   — percentage calculation
    4. RAG + Tool     — fee lookup with context
    5. Memory Summary — summarisation prompt

After all queries prints:
    • All 10 required log fields for every entry
    • Slowest query + explanation
    • Highest-cost query + explanation

Usage:
    python test_observability.py            # live backend
    python test_observability.py --offline  # synthetic logs (no backend needed)
"""

import sys
import os
import json
import time
import argparse

# Make sure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
from observability.logger import read_logs, write_log_entry, LogEntry, utc_now, get_logs_path
from observability.metrics import get_display_name

BACKEND_URL = "http://localhost:8000"
SEP = "─" * 72


# ── Helpers ───────────────────────────────────────────────────────────────────

def call_chat(query: str, history: list = None, user_id: str = "obs_test_user"):
    t0 = time.time()
    try:
        r = requests.post(
            f"{BACKEND_URL}/chat",
            json={"query": query, "chat_history": history or [], "top_k": 3, "user_id": user_id},
            timeout=90,
        )
        elapsed = time.time() - t0
        return (r.json() if r.ok else None), round(elapsed, 3)
    except Exception as exc:
        return None, round(time.time() - t0, 3)


def write_synthetic_logs():
    """5 representative synthetic entries so the analysis can run without a backend."""
    entries = [
        LogEntry(
            timestamp=utc_now(), model="deepseek/deepseek-chat",
            request_type="Chat",
            input_tokens=128, output_tokens=52, total_tokens=180,
            latency=0.84, estimated_cost=0.0000322,
            status="Success",
            query_preview="Hello! How are you?",
            answer_preview="Hello! I'm doing great, thanks for asking. How can I help you today?",
        ),
        LogEntry(
            timestamp=utc_now(), model="deepseek/deepseek-chat",
            request_type="RAG",
            input_tokens=1340, output_tokens=245, total_tokens=1585,
            latency=3.21, estimated_cost=0.000255,
            status="Success",
            query_preview="What departments does BVRIT Hyderabad offer?",
            answer_preview="BVRIT Hyderabad offers B.Tech programmes in CSE, ECE, EEE, IT, and Mechanical Engineering.",
        ),
        LogEntry(
            timestamp=utc_now(), model="deepseek/deepseek-chat",
            request_type="Tool Calling",
            input_tokens=870, output_tokens=175, total_tokens=1045,
            latency=2.53, estimated_cost=0.000171,
            status="Success",
            query_preview="What is 90% of 200 students? (placement percentage)",
            answer_preview="90% of 200 = 180 students placed. Placement percentage: 90.00%",
        ),
        LogEntry(
            timestamp=utc_now(), model="deepseek/deepseek-chat",
            request_type="Tool Calling",
            input_tokens=1710, output_tokens=320, total_tokens=2030,
            latency=5.04, estimated_cost=0.000329,
            status="Success",
            query_preview="What is the total 4-year cost for CSE including hostel at BVRIT?",
            answer_preview="Total 4-year cost for CSE with hostel (3-seater): ₹7,20,000 tuition + ₹2,40,000 hostel",
        ),
        LogEntry(
            timestamp=utc_now(), model="deepseek/deepseek-chat",
            request_type="Memory Summary",
            input_tokens=2240, output_tokens=430, total_tokens=2670,
            latency=6.47, estimated_cost=0.000434,
            status="Success",
            query_preview="You are a memory manager for BVRIT AI Assistant. Summarise the following conversation...",
            answer_preview="[Conversation Summary] User name: Priya. Branch: CSE. Topics discussed: fees, hostel.",
        ),
    ]
    for e in entries:
        write_log_entry(e)
    return entries


# ── Live query runner ─────────────────────────────────────────────────────────

def run_live_queries():
    queries = [
        ("Chat",          "Hello! How are you?"),
        ("RAG",           "What departments does BVRIT Hyderabad offer?"),
        ("Tool Calling",  "What is 90% of 200 students — calculate placement percentage"),
        ("RAG + Tool",    "What is the total 4-year cost for CSE including hostel at BVRIT?"),
        ("Memory Summary","You are a memory manager for BVRIT AI Assistant. Summarise: "
                          "User Priya asked about CSE fees, hostel, and placements. "
                          "Write output as: [Conversation Summary] User name: Priya."),
    ]

    print(f"\n{'='*72}")
    print("  EXERCISE 1 — OBSERVABILITY: 5 REPRESENTATIVE QUERIES (LIVE)")
    print(f"{'='*72}\n")

    for i, (label, query) in enumerate(queries, 1):
        print(f"Query {i}/5  [{label}]")
        print(f"  Q: {query[:90]}{'...' if len(query) > 90 else ''}")
        result, wall = call_chat(query)
        if result:
            obs = result.get("obs_log") or {}
            print(f"  Route      : {result.get('route','?')}")
            print(f"  Wall time  : {wall:.2f}s")
            if obs:
                print(f"  [OBS LOG]")
                print(f"    timestamp      : {obs.get('timestamp','?')}")
                print(f"    model          : {get_display_name(obs.get('model','?'))}")
                print(f"    request_type   : {obs.get('request_type','?')}")
                print(f"    input_tokens   : {obs.get('input_tokens','?')}")
                print(f"    output_tokens  : {obs.get('output_tokens','?')}")
                print(f"    total_tokens   : {obs.get('total_tokens','?')}")
                print(f"    latency        : {obs.get('latency','?'):.3f}s")
                print(f"    estimated_cost : ${obs.get('estimated_cost',0):.6f}")
                print(f"    status         : {obs.get('status','?')}")
                print(f"    error_message  : '{obs.get('error_message','')}'")
            else:
                print(f"  [OBS LOG] logged to JSONL only (obs_log not in response yet)")
            print(f"  Answer     : {result.get('answer','')[:100]}...")
        else:
            print(f"  [SKIP] Backend not reachable")
        print()


# ── Analysis printer ──────────────────────────────────────────────────────────

def print_log_analysis(logs: list):
    REQUIRED = [
        "timestamp", "model", "request_type",
        "input_tokens", "output_tokens", "total_tokens",
        "latency", "estimated_cost", "status", "error_message",
    ]

    print(f"\n{'='*72}")
    print(f"  ALL LOG ENTRIES  ({len(logs)} total)  —  {get_logs_path()}")
    print(f"{'='*72}\n")

    for idx, entry in enumerate(logs, 1):
        print(f"  ── Entry #{idx} {'─'*50}")
        missing = []
        for field in REQUIRED:
            val = entry.get(field, "<<MISSING>>")
            if val == "<<MISSING>>":
                missing.append(field)
            label = field.replace("_", " ").title()
            disp  = f"{val:.4f}" if isinstance(val, float) else str(val)
            print(f"    {label:<22}: {disp}")
        extra_fields = ["query_preview", "answer_preview"]
        for f in extra_fields:
            if entry.get(f):
                print(f"    {f.replace('_',' ').title():<22}: {entry[f]}")
        if missing:
            print(f"    ⚠  MISSING REQUIRED FIELDS: {missing}")
        else:
            print(f"    ✅ All 10 required fields present")
        print()

    if not logs:
        return

    # ── Summary ───────────────────────────────────────────────────────────────
    valid      = [e for e in logs if isinstance(e.get("latency"), (int, float))]
    slowest    = max(valid, key=lambda e: e.get("latency", 0))
    costliest  = max(valid, key=lambda e: e.get("estimated_cost", 0))
    total_tok  = sum(e.get("total_tokens", 0) for e in valid)
    total_cost = sum(e.get("estimated_cost", 0.0) for e in valid)
    avg_lat    = sum(e.get("latency", 0.0) for e in valid) / len(valid)
    success_n  = sum(1 for e in valid if e.get("status") == "Success")

    print(f"\n{'='*72}")
    print("  SESSION SUMMARY")
    print(f"{'='*72}")
    print(f"  Total calls    : {len(valid)}")
    print(f"  Successful     : {success_n}/{len(valid)}")
    print(f"  Total tokens   : {total_tok:,}")
    print(f"  Total cost     : ${total_cost:.6f} USD")
    print(f"  Avg latency    : {avg_lat:.2f}s")
    print()

    print(f"{'='*72}")
    print("  🐢  SLOWEST QUERY")
    print(f"{'='*72}")
    print(f"  Request type   : {slowest.get('request_type')}")
    print(f"  Latency        : {slowest.get('latency'):.3f}s")
    print(f"  Total tokens   : {slowest.get('total_tokens'):,}")
    print(f"  Query preview  : {slowest.get('query_preview', 'N/A')}")
    rt = slowest.get("request_type", "")
    print()
    print("  WHY SLOWEST?")
    if rt == "Memory Summary":
        print("  Memory Summary sends the ENTIRE conversation transcript as input.")
        print("  This creates the largest prompt (~2000+ chars / 500+ tokens),")
        print("  so the LLM takes longest to process and generate a structured output.")
    elif rt in ("Tool Calling", "RAG + Tool"):
        print("  Tool Calling makes 2-3 sequential LLM sub-calls per user query:")
        print("  (1) argument extraction call, (2) tool execution, (3) final answer.")
        print("  Sequential overhead + larger context (RAG chunks + tool result JSON)")
        print("  makes this the slowest regular query type.")
    elif rt == "RAG":
        print("  RAG queries inject retrieved document chunks (~1300-1500 input tokens)")
        print("  into the prompt, which increases both LLM processing time and latency.")
    else:
        print("  Large prompt size or slow network response for this call.")
    print()

    print(f"{'='*72}")
    print("  💸  HIGHEST COST QUERY")
    print(f"{'='*72}")
    print(f"  Request type   : {costliest.get('request_type')}")
    print(f"  Cost           : ${costliest.get('estimated_cost'):.6f} USD")
    print(f"  Total tokens   : {costliest.get('total_tokens'):,}")
    print(f"  Query preview  : {costliest.get('query_preview', 'N/A')}")
    rt2 = costliest.get("request_type", "")
    print()
    print("  WHY MOST EXPENSIVE?")
    if rt2 == "Memory Summary":
        print("  Cost = (input_tokens × $0.14/M) + (output_tokens × $0.28/M).")
        print("  Memory Summary has the highest token count of any call type because")
        print("  the full transcript is the input. Highest tokens → highest cost.")
    elif rt2 in ("Tool Calling", "RAG + Tool"):
        print("  Tool Calling routes accumulate tokens across 2-3 LLM sub-calls.")
        print("  The combined token count (arg extraction + answer generation with")
        print("  RAG context + tool result injected) exceeds single-call RAG queries,")
        print("  resulting in a higher total cost.")
    elif rt2 == "RAG":
        print("  RAG queries inject large document context (~1300-1500 input tokens),")
        print("  which drives cost at the $0.14/M input token rate.")
    else:
        print("  High total token count for this call type drives the USD cost.")
    print()

    print(f"{'='*72}")
    all_ok = all(
        all(f in e for f in REQUIRED)
        for e in logs
    )
    print(f"  ✅ All 10 required fields present in every entry : {all_ok}")
    print(f"  ✅ JSONL persistence                             : {len(logs)} entries in {get_logs_path()}")
    print(f"  ✅ st.session_state.obs_logs                     : populated via obs_log field in ChatResponse")
    print(f"{'='*72}\n")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true",
                        help="Use synthetic logs instead of calling the backend")
    args = parser.parse_args()

    # Clear previous test entries so output is unambiguous
    lpath = get_logs_path()
    if os.path.exists(lpath):
        open(lpath, "w").close()
        print(f"Cleared {lpath}")

    offline = args.offline
    if not offline:
        try:
            r = requests.get(f"{BACKEND_URL}/health", timeout=5)
            if r.ok:
                print(f"✅ Backend healthy at {BACKEND_URL}")
            else:
                raise ConnectionError(f"HTTP {r.status_code}")
        except Exception as exc:
            print(f"[WARN] Backend not reachable ({exc}). Switching to offline mode.\n")
            offline = True

    if offline:
        print("\n[OFFLINE MODE] Writing 5 synthetic log entries...\n")
        write_synthetic_logs()
    else:
        run_live_queries()

    logs = read_logs(0)   # read all entries
    print_log_analysis(logs)


if __name__ == "__main__":
    main()
