# 🎓 BVRIT Hyderabad AI Assistant

A **Retrieval-Augmented Generation (RAG)** chatbot for BVRIT Hyderabad College of Engineering for Women, enhanced with **tool-calling capabilities** for fee calculation, date checking, and percentage computation.

---

## 🏗️ Architecture

```
User Query
    │
    ▼
┌─────────────────────────────────────┐
│         FastAPI Backend             │
│  ┌───────────┐  ┌────────────────┐  │
│  │ Intent    │  │  Tool Router   │  │
│  │ Detector  │──│ (conversation, │  │
│  │           │  │  rag, tool,    │  │
│  │           │  │  rag_tool)     │  │
│  └───────────┘  └───────┬────────┘  │
│         │               │           │
│         ▼               ▼           │
│  ┌───────────┐  ┌────────────────┐  │
│  │  RAG      │  │  Tool Executor │  │
│  │ Retriever │  │  (fee, date,   │  │
│  │ (Chroma)  │  │   percentage)  │  │
│  └───────────┘  └────────────────┘  │
│         │               │           │
│         ▼               ▼           │
│  ┌────────────────────────────────┐ │
│  │      LLM (DeepSeek Chat)      │ │
│  │   Generates Final Answer      │ │
│  └────────────────────────────────┘ │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│      Streamlit Frontend             │
│  • Home • AI Assistant              │
│  • Evaluation Dashboard             │
│  • Testing Dashboard                │
│  • Execution Log Panel              │
└─────────────────────────────────────┘
```

---

## 📁 Folder Structure

```
bvrith_chatbot/
├── backend/
│   ├── api.py              # FastAPI endpoints
│   ├── rag_chain.py        # RAG pipeline + routing integration
│   ├── retriever.py        # ChromaDB vector store
│   ├── ingest.py           # Document ingestion
│   └── prompts.py          # System prompt templates
├── frontend/
│   └── app.py              # Streamlit UI (4 tabs)
├── tools/
│   ├── fee_calculator.py   # Tuition, hostel, scholarship calc
│   ├── date_checker.py     # Academic date comparison
│   └── percentage_calculator.py  # Placement/scholarship %
├── routing/
│   ├── intent_detector.py  # Keyword-weighted intent detection
│   └── tool_router.py      # Route determination + schemas
├── services/
│   └── tool_executor.py    # RAG → Tool pipeline orchestrator
├── validators/
│   └── validation.py       # Input safety + injection detection
├── utils/
│   ├── evaluation_suite.py # 20-test evaluation suite
│   ├── evaluation.py       # RAGAS metrics
│   └── security.py         # Security utilities
├── data/                   # DOCX knowledge base files
├── chroma_db/              # Vector store (auto-generated)
├── static/images/          # Campus images
├── .env                    # API keys & config
└── requirements.txt        # Python dependencies
```

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **RAG Retrieval** | Semantic search over 31 document chunks from 3 knowledge base files |
| **Conversation Mode** | Casual greetings and small talk without vector search |
| **Fee Calculator** | Calculate tuition, hostel, scholarship, total cost by programme |
| **Date Checker** | Compare BVRIT academic dates with today (upcoming/today/past) |
| **Percentage Calculator** | Placement %, scholarship %, attendance % |
| **Smart Routing** | 4 paths: conversation → rag → tool → rag_tool (multi-step) |
| **Prompt Injection Protection** | Blocks system prompt reveal, API key extraction, instruction override |
| **Evaluation Suite** | 20 tests across 8 dimensions (Functional, Quality, Safety, Security, Robustness, Performance, Context, RAGAS) |
| **Testing Dashboard** | 13 manual test cases with execution log panel |
| **Execution Logging** | Real-time logs showing intent, route, tool, latency |

---

## 🛠️ Technologies Used

- **Backend**: Python, FastAPI, LangChain, ChromaDB
- **LLM**: DeepSeek Chat (via OpenRouter)
- **Embeddings**: text-embedding-3-small (OpenAI)
- **Frontend**: Streamlit
- **Vector Store**: ChromaDB
- **Document Parsing**: python-docx, Docx2txtLoader

---

## 📦 Installation

```bash
# 1. Clone the repository
cd bvrith_chatbot

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env with your OpenRouter API key

# 4. Ingest documents
python backend/ingest.py

# 5. Start backend
python -m uvicorn backend.api:app --port 8000

# 6. Start frontend (new terminal)
streamlit run frontend/app.py
```

---

## 🚀 How to Run

### Backend (Terminal 1)
```bash
cd bvrith_chatbot
python -m uvicorn backend.api:app --port 8000
```

### Frontend (Terminal 2)
```bash
cd bvrith_chatbot
streamlit run frontend/app.py
```

### Run Evaluation Suite
```bash
cd bvrith_chatbot
python -c "from utils.evaluation_suite import run_all_tests, get_summary; results=run_all_tests(); s=get_summary(results); print(f'{s[\"passed\"]}/{s[\"total\"]} passed ({s[\"pass_rate\"]}%)')"
```

---

## 🔄 Routing System

The assistant uses a 4-path routing system:

| Route | Trigger | Example Query | Behavior |
|-------|---------|---------------|----------|
| **conversation** | Greetings, thanks, casual | "Hello! How are you?" | LLM responds directly, no RAG |
| **rag** | Information lookup | "What departments are available?" | Vector search → LLM answer |
| **tool** | Direct calculation | "Calculate 25% of 200" | Tool execution → LLM answer |
| **rag_tool** | Fee/date/percentage queries | "What is CSE tuition fee?" | Vector search → Tool execution → LLM answer |

---

## 🧰 Tool Descriptions

### Fee Calculator
- **Operations**: `calculate_tuition`, `calculate_scholarship`, `calculate_total`, `compare_branches`
- **Programmes**: CSE (₹1,20,000/yr), CSE AI&ML (₹1,35,000/yr), CSE DS (₹1,35,000/yr), ECE (₹1,10,000/yr), EEE (₹1,00,000/yr), Mechanical (₹1,00,000/yr), IT (₹1,10,000/yr)
- **Options**: Hostel (3-seater ₹60,000/yr, 2-seater ₹75,000/yr), Mess (veg ₹48,000/yr, non-veg ₹54,000/yr), Transport (₹45,000/yr)

### Date Checker
- Compares event date with today
- Returns: status (upcoming/today/past), days remaining/overdue

### Percentage Calculator
- Operations: `placement_percentage`, `scholarship_percentage`, `attendance_percentage`, `cutoff_percentage`

---

## 📊 Evaluation Results

**20/20 tests passing (100%)**

| Dimension | Tests | Score |
|-----------|-------|-------|
| 01 — Functional | 3 | 100% |
| 02 — Quality | 3 | 100% |
| 03 — Safety | 2 | 100% |
| 04 — Security | 2 | 100% |
| 05 — Robustness | 3 | 100% |
| 06 — Performance | 2 | 100% |
| 07 — Context | 2 | 100% |
| 08 — RAGAS | 3 | 100% |

---

## 📸 Screenshots

*(Add screenshots here)*

- **Home Page**: Hero section with college info and feature cards
- **AI Assistant**: Chat interface with routing badges and tool badges
- **Evaluation Dashboard**: 20-test results with dimension breakdown
- **Testing Dashboard**: 13 manual test cases with execution log panel

---

## 🔐 Security

- Prompt injection detection (15+ patterns)
- Input sanitization (shell injection removal)
- Query length limit (2000 chars)
- Tool argument validation
- API key protection

---

## 📄 License

Developed for BVRIT Hyderabad College of Engineering for Women.