"""verify_jsonl.py — Quick JSONL verification script"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from observability.logger import read_logs, get_logs_path

logs = read_logs(0)
path = get_logs_path()
size = os.path.getsize(path) if os.path.exists(path) else 0

print(f"JSONL path : {path}")
print(f"File size  : {size} bytes")
print(f"Entries    : {len(logs)}")
print()

REQUIRED = ["timestamp","model","request_type","input_tokens","output_tokens",
            "total_tokens","latency","estimated_cost","status","error_message"]

all_ok = True
for i, e in enumerate(logs, 1):
    missing = [f for f in REQUIRED if f not in e]
    rtype   = e.get("request_type", "?")
    tokens  = e.get("total_tokens", 0)
    lat     = e.get("latency", 0)
    cost    = e.get("estimated_cost", 0)
    ok_str  = "OK" if not missing else f"MISSING: {missing}"
    print(f"  Entry #{i}: type={rtype:<16} tokens={tokens:<5} latency={lat}s  cost=${cost:.6f}  [{ok_str}]")
    if missing:
        all_ok = False

print()
print(f"All 10 required fields present in every entry: {all_ok}")
