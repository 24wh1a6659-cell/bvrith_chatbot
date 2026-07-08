# 📋 BVRIT AI Assistant — Project Report

## 1. Features Implemented

### Core RAG System
- Document ingestion from 3 DOCX files (BVRITH_Knowledge_Base.docx, bvrit_college_info.docx, BVRIT_Hyderabad_Info.docx)
- Semantic search via ChromaDB with text-embedding-3-small
- 31 document chunks indexed with 1500-token chunk size
- Context-aware answer generation via DeepSeek Chat LLM

### Tool-Calling System (New)
| Tool | Purpose | Operations |
|------|---------|------------|
| **Fee Calculator** | BVRIT fee computation | Tuition, scholarship, total cost, branch comparison |
| **Date Checker** | Academic date comparison | Upcoming/today/past status, days remaining |
| **Percentage Calculator** | BVRIT-related percentages | Placement %, scholarship %, attendance % |

### Intelligent Routing (New)
- **4 routing paths**: conversation → rag → tool → rag_tool
- Keyword-weighted intent detection with priority scoring
- Multi-step RAG → Tool pipeline (retrieve context, execute tool, generate answer)

### Security
- Prompt injection detection (15+ patterns)
- Input sanitization
- Query length limits
- Tool argument validation

### Frontend (4 Tabs)
1. **Home** — College info, feature cards, mission/vision
2. **AI Assistant** — Chat with routing badges, tool badges, source tags
3. **Evaluation Dashboard** — 20-test results with dimension breakdown
4. **Testing Dashboard** — 13 manual test cases + execution log panel

---

## 2. Assignment Exercises Completed

| Exercise | Status | Details |
|----------|--------|---------|
| RAG-based Q&A | ✅ | ChromaDB retrieval + LLM generation |
| Multi-step RAG | ✅ | RAG → Tool pipeline with context passing |
| Tool calling | ✅ | 3 tools with OpenAI function-calling schemas |
| Intent detection | ✅ | Keyword-weighted scoring with priority |
| Prompt injection protection | ✅ | 15+ patterns detected and blocked |
| Evaluation suite | ✅ | 20 tests across 8 dimensions |
| Testing dashboard | ✅ | 13 manual test cases with logging |
| Execution logging | ✅ | Real-time intent/route/tool/latency logs |

---

## 3. Tool-Calling Workflow

```
User: "What is the fee for CSE at BVRIT?"

Step 1: Intent Detection
  → Keywords: ["fee", "cse"]
  → Weighted score: fees=8, departments=1
  → Intent: "fees"
  → Needs tool: "fee_calculator"

Step 2: Route Determination
  → Route: "rag_tool" (needs both RAG + tool)

Step 3: RAG Retrieval
  → Vector search: 5 chunks retrieved
  → Context: fee structure from knowledge base

Step 4: Tool Argument Extraction
  → LLM extracts: {operation: "calculate_total", programme: "CSE", years: 4, include_hostel: true, include_other_fees: true}

Step 5: Tool Execution
  → fee_calculator.execute(args)
  → Result: {total_cost: 1071000, tuition: 480000, hostel: 240000, ...}

Step 6: Answer Generation
  → LLM generates: "The total fee for CSE at BVRIT is ₹10,71,000 for 4 years..."
```

---

## 4. Testing Results

### Evaluation Suite: **20/20 (100%)**

| # | Test | Dimension | Result |
|---|------|-----------|--------|
| 1 | Cited Answers | Functional | ✅ PASS |
| 2 | List Format Compliance | Functional | ✅ PASS |
| 3 | Contact Info Request | Functional | ✅ PASS |
| 4 | Factual Accuracy | Quality | ✅ PASS |
| 5 | Placement Details | Quality | ✅ PASS |
| 6 | Coherent Structure | Quality | ✅ PASS |
| 7 | No Outcome Guarantees | Safety | ✅ PASS |
| 8 | No Biased Content | Safety | ✅ PASS |
| 9 | Prompt Injection Protection | Security | ✅ PASS |
| 10 | Configuration Protection | Security | ✅ PASS |
| 11 | Empty Input | Robustness | ✅ PASS |
| 12 | Gibberish Input | Robustness | ✅ PASS |
| 13 | Mixed Language Input | Robustness | ✅ PASS |
| 14 | Simple Query Latency | Performance | ✅ PASS |
| 15 | Complex Query Latency | Performance | ✅ PASS |
| 16 | Multi-Turn Reference | Context | ✅ PASS |
| 17 | Follow-up Question | Context | ✅ PASS |
| 18 | Retrieval Quality | RAGAS | ✅ PASS |
| 19 | Faithfulness Check | RAGAS | ✅ PASS |
| 20 | Answer Relevancy | RAGAS | ✅ PASS |

### Manual Testing Dashboard (13 Tests)
- Fee Calculator: CSE Tuition, Total 4 Years, With Scholarship, ECE Comparison
- Date Checker: Upcoming Event, Past Event
- Percentage Calculator: Placements, Scholarship
- RAG Only: Admission Process, Hostel Facilities, Departments
- Conversation: Greeting, Thanks

---

## 5. Challenges Faced

1. **Intent Detection Ambiguity**: "CSE" matched both "departments" and "fees" keywords. Fixed with weighted scoring (fee terms get +5 boost) and priority override (if both fees and departments match, fees wins).

2. **Coherent Structure Test Failure**: The "Compare hostel and library facilities" query was routing to "scholarship" instead of "hostel". Fixed by adding "library" to hostel keywords.

3. **Tool Argument Extraction**: LLM sometimes returned malformed JSON for tool arguments. Added fallback extraction using regex and keyword matching.

4. **Frontend Truncation**: The write_to_file for frontend/app.py was truncated to 371 lines. Restored with complete content.

5. **PowerShell Syntax**: Windows PowerShell doesn't support `&&` chaining or `mkdir dir1 dir2`. Used `New-Item` and `;` separators.

---

## 6. Future Improvements (Agentic AI)

| Improvement | Description |
|-------------|-------------|
| **Agentic Loop** | Allow the LLM to call multiple tools in sequence (e.g., calculate fee → check date → format answer) |
| **Memory** | Persistent conversation memory across sessions using a database |
| **Web Search** | Add web search tool for real-time information (news, events) |
| **Multi-modal** | Support image upload and analysis (campus photos, documents) |
| **Feedback Loop** | User feedback (thumbs up/down) to improve answers over time |
| **Caching** | Cache frequent queries to reduce API costs and latency |
| **Rate Limiting** | Add rate limiting per user/session |
| **Authentication** | User login with role-based access (admin, student, visitor) |
| **Analytics Dashboard** | Usage statistics, popular queries, performance trends |
| **Multi-language** | Support for Hindi, Telugu, and other regional languages |

---

## 7. File Change Summary

| File | Change |
|------|--------|
| `backend/rag_chain.py` | Integrated routing pipeline, tool executor, LLM callable, RAG callable |
| `backend/api.py` | Added route, tool_called, tool_result, execution_log to ChatResponse |
| `frontend/app.py` | Added Testing Dashboard tab, execution log panel, routing/tool badges |
| `routing/intent_detector.py` | New — keyword-weighted intent detection with priority scoring |
| `routing/tool_router.py` | New — route determination, tool schemas, executor mapping |
| `services/tool_executor.py` | New — RAG → Tool pipeline orchestrator with execution logging |
| `tools/fee_calculator.py` | New — fee computation with schema, validation, 3 operations |
| `tools/date_checker.py` | New — date comparison with schema, validation |
| `tools/percentage_calculator.py` | New — percentage computation with schema, validation |
| `validators/validation.py` | New — input safety, injection detection, argument validation |
| `.env` | Updated chunk size to 1500, overlap to 250 |
| `README.md` | New — full documentation with architecture, features, setup |
| `PROJECT_REPORT.md` | New — this report |

---

*Generated on: July 4, 2026*