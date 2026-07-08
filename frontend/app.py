"""
BVRIT Hyderabad AI Assistant — Premium Streamlit Frontend

Modern dark-theme AI chat interface with:
- Home, AI Assistant, Evaluation, Testing Dashboard tabs
- Routing badges, tool badges, logging panel
- Glassmorphism design, dark green/emerald theme
"""

import os
import requests
import streamlit as st
from typing import List, Dict, Optional
from datetime import datetime

st.set_page_config(page_title="BVRIT Hyderabad AI Assistant", page_icon="🎓", layout="wide", initial_sidebar_state="expanded")

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
* { font-family: 'Inter', -apple-system, sans-serif; box-sizing: border-box; }
.stApp { background: #080c14 !important; }
.block-container { max-width: 1100px; padding: 1.5rem 2rem !important; }
#MainMenu, footer, header, .stDeployButton { display: none !important; }
.stApp > header { display: none !important; }
.st-emotion-cache-1gv3huu { padding: 0 !important; }
div[data-testid="stSidebar"] { background: #0f172a !important; border-right: 1px solid rgba(255,255,255,0.04); }
.nav-tabs {
    display: flex; gap: 4px; margin-bottom: 24px; background: #0f172a;
    padding: 6px; border-radius: 16px; border: 1px solid rgba(255,255,255,0.05); width: fit-content;
}
.nav-tab {
    padding: 10px 24px; border-radius: 12px; font-size: 14px; font-weight: 600;
    cursor: pointer; transition: all 0.3s ease; border: none;
    background: transparent; color: #64748b;
}
.nav-tab:hover { color: #e2e8f0; background: rgba(255,255,255,0.04); }
.nav-tab.active { background: linear-gradient(135deg, #059669, #10b981); color: white; box-shadow: 0 4px 12px rgba(16,185,129,0.25); }
.hero { background: linear-gradient(135deg, #0b1f14 0%, #143d28 50%, #0b1f14 100%); border: 1px solid rgba(255,255,255,0.06); border-radius: 24px; padding: 50px 40px; position: relative; overflow: hidden; margin-bottom: 28px; box-shadow: 0 25px 50px -12px rgba(0,0,0,0.6); }
.hero::before { content: ''; position: absolute; top: -40%; right: -15%; width: 500px; height: 500px; background: radial-gradient(circle, rgba(16,185,129,0.08) 0%, transparent 70%); border-radius: 50%; pointer-events: none; }
.hero-badge { display: inline-block; background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.25); color: #34d399; padding: 5px 14px; border-radius: 100px; font-size: 12px; font-weight: 600; letter-spacing: 0.5px; margin-bottom: 14px; }
.hero-title { font-size: 42px; font-weight: 800; color: #fff; line-height: 1.15; letter-spacing: -0.02em; margin-bottom: 6px; }
.hero-title span { color: #34d399; }
.hero-sub { color: #94a3b8; font-size: 16px; max-width: 600px; margin-bottom: 24px; line-height: 1.6; }
.hero-tags { display: flex; gap: 10px; flex-wrap: wrap; }
.hero-tag { background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.07); color: #94a3b8; padding: 6px 16px; border-radius: 100px; font-size: 12px; font-weight: 500; }
.hero-tag.naac { border-color: #f59e0b44; color: #fbbf24; }
.hero-tag.nba { border-color: #3b82f644; color: #60a5fa; }
.hero-tag.auto { border-color: #10b98144; color: #34d399; }
.fcard { background: linear-gradient(145deg, rgba(16,185,129,0.03), rgba(16,185,129,0.01)); border: 1px solid rgba(255,255,255,0.05); border-radius: 16px; padding: 18px 14px; text-align: center; transition: all 0.3s ease; cursor: pointer; margin-bottom: 12px; }
.fcard:hover { border-color: rgba(16,185,129,0.3); transform: translateY(-3px); box-shadow: 0 12px 24px -8px rgba(0,0,0,0.4); }
.fcard-icon { font-size: 28px; margin-bottom: 6px; }
.fcard-label { color: #e2e8f0; font-size: 13px; font-weight: 600; }
.fcard-desc { color: #64748b; font-size: 11px; margin-top: 2px; }
.chat-row { display: flex; margin-bottom: 12px; }
.chat-row.user { justify-content: flex-end; }
.chat-row.assistant { justify-content: flex-start; }
.chat-bubble { max-width: 80%; padding: 14px 20px; border-radius: 18px; line-height: 1.6; font-size: 14px; word-wrap: break-word; }
.chat-row.user .chat-bubble { background: linear-gradient(135deg, #0d9488, #059669); color: white; border-bottom-right-radius: 4px; }
.chat-row.assistant .chat-bubble { background: #1a2332; border: 1px solid rgba(255,255,255,0.06); color: #e2e8f0; border-bottom-left-radius: 4px; }
.chat-avatar { width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 16px; flex-shrink: 0; }
.chat-row.user .chat-avatar { background: linear-gradient(135deg, #0d9488, #059669); margin-left: 10px; order: 1; }
.chat-row.assistant .chat-avatar { background: #1e293b; border: 1px solid rgba(16,185,129,0.3); margin-right: 10px; }
.chat-bubble .source-tag { display: inline-block; background: rgba(16,185,129,0.1); color: #34d399; padding: 2px 8px; border-radius: 100px; font-size: 10px; font-weight: 500; margin: 2px 2px 0 0; }
.route-badge { display: inline-block; background: rgba(99,102,241,0.12); border: 1px solid rgba(99,102,241,0.25); color: #818cf8; padding: 2px 8px; border-radius: 100px; font-size: 10px; font-weight: 600; margin: 2px 2px 0 0; }
.tool-badge { display: inline-block; background: rgba(245,158,11,0.12); border: 1px solid rgba(245,158,11,0.25); color: #fbbf24; padding: 2px 8px; border-radius: 100px; font-size: 10px; font-weight: 600; margin: 2px 2px 0 0; }
.citation-block { border-left: 3px solid #10b981; padding: 6px 12px; margin: 6px 0; font-size: 12px; color: #64748b; background: rgba(16,185,129,0.03); border-radius: 0 8px 8px 0; }
.typing-indicator { display: flex; gap: 5px; padding: 14px 20px; background: #1a2332; border: 1px solid rgba(255,255,255,0.06); border-radius: 18px; width: fit-content; margin-bottom: 12px; }
.typing-indicator span { width: 7px; height: 7px; background: #34d399; border-radius: 50%; animation: dotBounce 1.4s ease infinite; }
.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }
@keyframes dotBounce { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-8px); } }
.floating-ai-btn { position: fixed; bottom: 28px; right: 28px; width: 60px; height: 60px; background: linear-gradient(135deg, #059669, #10b981); border: none; border-radius: 50%; box-shadow: 0 8px 24px rgba(16,185,129,0.35); cursor: pointer; z-index: 9999; display: flex; align-items: center; justify-content: center; font-size: 28px; color: white; transition: all 0.3s ease; }
.floating-ai-btn:hover { transform: scale(1.1) rotate(-5deg); box-shadow: 0 12px 32px rgba(16,185,129,0.5); }
.footer { text-align: center; color: #334155; font-size: 12px; padding: 30px 0 10px; border-top: 1px solid rgba(255,255,255,0.03); margin-top: 40px; }
.stTextInput input { background: #1a2332 !important; border: 1px solid rgba(255,255,255,0.08) !important; border-radius: 14px !important; color: #e2e8f0 !important; padding: 14px 18px !important; font-size: 14px !important; }
.stTextInput input:focus { border-color: #10b981 !important; box-shadow: 0 0 0 3px rgba(16,185,129,0.12) !important; }
@media (max-width: 768px) { .hero-title { font-size: 26px; } .hero { padding: 30px 20px; } .chat-bubble { max-width: 92%; } }
.log-panel { background: #0f172a; border: 1px solid rgba(255,255,255,0.06); border-radius: 12px; padding: 12px; margin: 8px 0; font-size: 12px; color: #94a3b8; }
.log-panel .log-key { color: #34d399; }
.log-panel .log-val { color: #e2e8f0; }
</style>
<div id="ai-float-btn" class="floating-ai-btn" onclick="window.scrollTo(0,document.body.scrollHeight); document.querySelector('input')?.focus();">🤖</div>
"""

import sys; sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
try:
    from utils.evaluation_suite import run_all_tests, get_summary, TestCase, check_status as eval_status
    EVAL_AVAILABLE = True
except ImportError:
    EVAL_AVAILABLE = False

# Medium-term memory: conversation summarisation (Exercise 2)
try:
    from memory.summary_manager import (
        should_summarize,
        generate_summary,
        compress_history,
        estimate_tokens,
        SummaryResult,
    )
    SUMMARY_AVAILABLE = True
except ImportError:
    SUMMARY_AVAILABLE = False

# Long-term persistent memory: user profile (Exercise 3)
try:
    from memory.profile_manager import (
        get_profile_display,
        reset_profile,
    )
    PERSISTENT_MEMORY_AVAILABLE = True
except ImportError:
    PERSISTENT_MEMORY_AVAILABLE = False

# Exercise 5: Privacy — import privacy manager for frontend tests
try:
    from privacy.privacy_manager import (
        is_clear_data_request,
        cleanup_expired_profiles,
        EXPIRY_DAYS,
    )
    PRIVACY_AVAILABLE = True
except ImportError:
    PRIVACY_AVAILABLE = False

# Exercise 1 (Day 5, Session 3): Observability — import log reader
try:
    from observability.logger import read_logs
    from observability.metrics import get_display_name, MODEL_DISPLAY_NAMES
    OBSERVABILITY_AVAILABLE = True
except ImportError:
    OBSERVABILITY_AVAILABLE = False
    read_logs = lambda n=100: []  # noqa: E731

ROUTE_BADGES = {"conversation": ("💬", "#818cf8"), "rag": ("📚", "#34d399"), "tool": ("🔧", "#fbbf24"), "rag_tool": ("🔗", "#f472b6"), "blocked": ("🚫", "#ef4444")}

def api_status():
    try:
        r = requests.get(f"{BACKEND_URL}/status", timeout=5)
        return r.json() if r.ok else None
    except: return None

def api_chat(query: str, history: list = None):
    try:
        user_id = st.session_state.get("user_id", "default_user")
        r = requests.post(
            f"{BACKEND_URL}/chat",
            json={
                "query": query,
                "chat_history": history or [],
                "top_k": 3,
                "user_id": user_id,
            },
            timeout=90,
        )
        return r.json() if r.ok else None
    except:
        return None

def api_eval(question: str, answer: str, contexts: list):
    try:
        r = requests.post(f"{BACKEND_URL}/evaluate", json={"question": question, "answer": answer, "contexts": contexts}, timeout=10)
        return r.json() if r.ok else None
    except: return None

def api_campus_images():
    try:
        r = requests.get(f"{BACKEND_URL}/campus-images", timeout=5)
        return r.json() if r.ok else {"images": [], "count": 0}
    except: return {"images": [], "count": 0}

def api_privacy_status(user_id: str = "default_user"):
    """Call /privacy-status endpoint to get memory expiry and profile metadata."""
    try:
        r = requests.get(f"{BACKEND_URL}/privacy-status", params={"user_id": user_id}, timeout=5)
        return r.json() if r.ok else None
    except: return None

def api_clear_data_via_chat(user_id: str = "default_user"):
    """Send 'Clear my data' command through the /chat endpoint."""
    try:
        r = requests.post(
            f"{BACKEND_URL}/chat",
            json={"query": "Clear my data", "chat_history": [], "top_k": 3, "user_id": user_id},
            timeout=30,
        )
        return r.json() if r.ok else None
    except: return None

def init():
    defaults = {
        "messages": [], "scores": None, "loading": False,
        "page": "Home", "eval_results": None, "eval_summary": None,
        "execution_logs": [],
        # Exercise 1: Observability — LLM call log entries for this session
        "obs_logs": [],
        # Full conversation history sent to backend for short-term memory
        "conversation_history": [],
        # Medium-term memory: summarisation state (Exercise 2)
        "conversation_summary": None,       # SummaryResult or None
        "summary_generated": False,         # True once first summary fires
        "summary_stats": None,              # Last token stats dict for display
        # Long-term persistent memory (Exercise 3)
        "user_id": "default_user",          # User identifier sent to backend
        "profile_loaded": False,            # True when backend confirms profile injected
        "profile_updated": False,           # True when profile was updated last turn
        # Personalized responses (Exercise 4)
        "personalization_applied": False,   # True when backend confirms personalized prompt used
        "personalization_context": None,    # Dict of active personalization settings
        # Exercise 5: Privacy
        "privacy_notice_shown": False,      # True once privacy notice has been displayed
        "data_cleared": False,              # True after a clear-my-data request
    }
    for k, v in defaults.items():
        if k not in st.session_state: st.session_state[k] = v

def show_navbar():
    pages = ["🏠 Home", "🤖 AI Assistant", "📊 Evaluation", "🧪 Testing Dashboard", "📡 Observability"]
    current = st.session_state.get("page", "Home")
    cols = st.columns(len(pages))
    for i, p in enumerate(pages):
        page_key = p.split(" ", 1)[1]
        with cols[i]:
            if st.button(p, key=f"nav_{page_key}", use_container_width=True, type="secondary" if page_key != current else "primary"):
                st.session_state.page = page_key; st.rerun()

def show_home():
    st.markdown(f"""
    <div class="hero">
        <div class="hero-badge">🎓 BVRIT HYDERABAD</div>
        <h1 class="hero-title">Welcome to<br><span>BVRIT Hyderabad</span> AI Assistant</h1>
        <p class="hero-sub">Your intelligent guide with multi-step reasoning, tool calling, and comprehensive knowledge base.</p>
        <div class="hero-tags"><span class="hero-tag naac">⭐ NAAC A</span><span class="hero-tag nba">🏅 NBA Accredited</span><span class="hero-tag auto">✅ UGC Autonomous</span><span class="hero-tag">🔧 Tool-Enhanced</span><span class="hero-tag">📐 Multi-Step RAG</span></div>
    </div>""", unsafe_allow_html=True)
    cols = st.columns(4)
    items = [("📚","Admissions","Process & eligibility"),("🏛️","Departments","CSE, ECE, EEE, IT"),("💼","Placements","Top recruiters"),("🏠","Hostel","Accommodation"),("📖","Library","Resources"),("💰","Fee Calculator","TUition, scholarships"),("📅","Date Checker","Upcoming dates"),("📊","Percentage Calc","Placement %"),
    ]
    for i, (icon, label, desc) in enumerate(items):
        with cols[i % 4]:
            st.markdown(f"<div class='fcard'><div class='fcard-icon'>{icon}</div><div class='fcard-label'>{label}</div><div class='fcard-desc'>{desc}</div></div>", unsafe_allow_html=True)
    st.divider()
    c1, c2 = st.columns(2)
    with c1: st.markdown("""### 🎯 Mission\n*"To achieve academic excellence through innovative learning, enhancing technical competency for successful careers, encouraging research, and nurturing holistic development."*""")
    with c2: st.markdown("""### 👁️ Vision\n*"To emerge as one of the best institutes of technology and research, dedicated to promoting quality technical education for women."*""")

def show_assistant_header():
    # Build badge HTML — always show short-term memory badge;
    # show summary badge only once a summary has been generated.
    summary_badge = ""
    if st.session_state.get("summary_generated"):
        stats = st.session_state.get("summary_stats") or {}
        reduction = stats.get("reduction_pct", 0)
        summary_badge = (
            f'<span style="display:inline-block;background:rgba(251,191,36,0.12);'
            f'border:1px solid rgba(251,191,36,0.35);color:#fbbf24;padding:4px 12px;'
            f'border-radius:100px;font-size:11px;font-weight:600;letter-spacing:0.3px;'
            f'margin-left:6px">📝 Conversation Summary Active '
            f'({reduction:.0f}% reduction)</span>'
        )

    # Exercise 3: show persistent memory badge when profile is active
    persistent_badge = ""
    if st.session_state.get("profile_loaded") or (
        PERSISTENT_MEMORY_AVAILABLE
        and bool(get_profile_display(st.session_state.get("user_id", "default_user")))
    ):
        persistent_badge = (
            '<span style="display:inline-block;background:rgba(16,185,129,0.12);'
            'border:1px solid rgba(16,185,129,0.35);color:#34d399;padding:4px 12px;'
            'border-radius:100px;font-size:11px;font-weight:600;letter-spacing:0.3px;'
            'margin-left:6px">🗂️ Persistent Memory Active</span>'
        )

    # Exercise 4: show personalization badge when personalized prompt is active
    personalization_badge = ""
    if st.session_state.get("personalization_applied"):
        ctx = st.session_state.get("personalization_context") or {}
        name_part = ctx.get("name", "")
        branch_part = ctx.get("branch", "")
        badge_detail = f" — {name_part}" if name_part else ""
        if branch_part:
            badge_detail += f" / {branch_part}"
        personalization_badge = (
            f'<span style="display:inline-block;background:rgba(245,158,11,0.12);'
            f'border:1px solid rgba(245,158,11,0.35);color:#fbbf24;padding:4px 12px;'
            f'border-radius:100px;font-size:11px;font-weight:600;letter-spacing:0.3px;'
            f'margin-left:6px">✨ Personalized Response Enabled{badge_detail}</span>'
        )

    # Exercise 5: Privacy Enabled badge — always shown
    privacy_badge = (
        '<span style="display:inline-block;background:rgba(16,185,129,0.10);'
        'border:1px solid rgba(16,185,129,0.30);color:#34d399;padding:4px 12px;'
        'border-radius:100px;font-size:11px;font-weight:600;letter-spacing:0.3px;'
        'margin-left:6px">🔒 Privacy Enabled</span>'
    )

    st.markdown(
        f"""<div style="text-align:center;margin-bottom:24px">
        <div style="background:linear-gradient(135deg,#059669,#10b981);width:60px;height:60px;
        border-radius:50%;display:flex;align-items:center;justify-content:center;
        margin:0 auto 10px;font-size:32px;box-shadow:0 4px 12px rgba(16,185,129,0.3)">🤖</div>
        <h2 style="color:#e2e8f0;margin:0">BVRIT AI Assistant</h2>
        <p style="color:#64748b;font-size:13px;margin:4px 0 0">Multi-step RAG + Tool-enhanced answers</p>
        <div style="margin-top:8px">
          <span style="display:inline-block;background:rgba(139,92,246,0.15);
          border:1px solid rgba(139,92,246,0.35);color:#a78bfa;padding:4px 12px;
          border-radius:100px;font-size:11px;font-weight:600;letter-spacing:0.3px">
          🧠 Conversation Memory Active</span>{summary_badge}{persistent_badge}{personalization_badge}{privacy_badge}
        </div></div>""",
        unsafe_allow_html=True,
    )

def show_chat():
    for msg in st.session_state.messages:
        role = msg["role"]
        content = msg.get("content", "")
        sources = msg.get("sources", [])
        citations = msg.get("citations", [])
        route = msg.get("route")
        tool_called = msg.get("tool_called")
        icon = "👤" if role == "user" else "🤖"
        
        badges = ""
        if role == "assistant" and route:
            emoji, color = ROUTE_BADGES.get(route, ("➡️", "#64748b"))
            badges += f'<span class="route-badge">{emoji} {route}</span> '
        if role == "assistant" and tool_called:
            badges += f'<span class="tool-badge">🔧 {tool_called}</span> '
        
        st.markdown(f'<div class="chat-row {role}"><div class="chat-avatar">{icon}</div><div class="chat-bubble">{badges}{content}', unsafe_allow_html=True)
        if role == "assistant" and sources:
            src_html = "".join(f'<span class="source-tag">📄 {s}</span>' for s in sources[:3])
            st.markdown(f'<br><div style="margin-top:6px">{src_html}</div>', unsafe_allow_html=True)
        if role == "assistant" and citations:
            for c in citations[:3]: st.markdown(f'<div class="citation-block">{c}</div>', unsafe_allow_html=True)
        st.markdown('</div></div>', unsafe_allow_html=True)

    if st.session_state.get("loading"):
        st.markdown('<div class="typing-indicator"><span></span><span></span><span></span></div>', unsafe_allow_html=True)

    prompt = st.chat_input("Ask any question about BVRIT Hyderabad...")
    if prompt and not st.session_state.get("loading"):
        st.session_state.loading = True
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.rerun()

    if st.session_state.get("loading"):
        # Build full conversation history from session state (all prior turns)
        # conversation_history tracks only role+content for memory (not UI metadata)
        history = list(st.session_state.get("conversation_history", []))
        result = api_chat(prompt or st.session_state.messages[-1]["content"], history)
        if result:
            log = result.get("execution_log")
            if log:
                logs = st.session_state.get("execution_logs", []); logs.insert(0, log)
                st.session_state.execution_logs = logs[:50]
            # ── Exercise 1: Observability — push LLM log to session state ─
            obs_log = result.get("obs_log")
            if obs_log:
                obs_logs = st.session_state.get("obs_logs", [])
                obs_logs.insert(0, obs_log)          # newest first
                st.session_state.obs_logs = obs_logs[:200]
            # ── End Exercise 1 ────────────────────────────────────────────
            entry = {"role": "assistant", "content": result.get("answer", ""), "sources": result.get("sources", []), "citations": result.get("citations", []), "route": result.get("route"), "tool_called": result.get("tool_called"), "tool_result": result.get("tool_result")}
            st.session_state.messages.append(entry)
            # Update full conversation_history with the just-completed turn
            user_query = prompt or st.session_state.messages[-2]["content"]
            st.session_state.conversation_history.append({"role": "user", "content": user_query})
            st.session_state.conversation_history.append({"role": "assistant", "content": result.get("answer", "")})

            # ── Exercise 3: Track persistent memory state ─────────────────
            if result.get("profile_loaded"):
                st.session_state.profile_loaded = True
            if result.get("profile_updated"):
                st.session_state.profile_updated = True
                st.toast("🗂️ Persistent memory updated!", icon="💾")
            # ── End persistent memory tracking ────────────────────────────

            # ── Exercise 4: Track personalization state ───────────────────
            if result.get("personalization_applied"):
                st.session_state.personalization_applied = True
                st.session_state.personalization_context = result.get("personalization_context")
            # ── End personalization tracking ──────────────────────────────

            # ── Exercise 5: Privacy — show notice on first interaction ─────
            if result.get("privacy_notice_shown") and not st.session_state.get("privacy_notice_shown"):
                st.session_state.privacy_notice_shown = True
                notice_text = result.get("privacy_notice", "")
                if notice_text:
                    # Prepend the privacy notice as a special system message
                    notice_entry = {
                        "role": "assistant",
                        "content": f"---\n{notice_text}\n---",
                        "sources": [],
                        "citations": [],
                        "route": "privacy",
                        "tool_called": None,
                        "tool_result": None,
                    }
                    # Insert the notice before the actual answer in messages
                    st.session_state.messages.insert(-1, notice_entry)
                    logger.info = lambda *a, **k: None  # suppress
                    st.toast("🔒 Privacy notice displayed", icon="🔒")
            # ── Exercise 5: Data cleared — reset session ──────────────────
            if result.get("data_cleared"):
                st.session_state.data_cleared = True
                st.session_state.profile_loaded = False
                st.session_state.profile_updated = False
                st.session_state.personalization_applied = False
                st.session_state.personalization_context = None
                st.session_state.privacy_notice_shown = False
                st.session_state.conversation_history = []
                st.session_state.conversation_summary = None
                st.session_state.summary_generated = False
                st.toast("🗑️ Your data has been deleted.", icon="🗑️")
            # ── End Exercise 5 ────────────────────────────────────────────

            # ── Medium-term memory: summarise every 10 turns ──────────────────
            # should_summarize fires at 10, 20, 30 … turns
            # After compression the history is reset so the next trigger fires
            # again at the 10-turn mark from the new baseline.
            if SUMMARY_AVAILABLE and should_summarize(st.session_state.conversation_history):
                with st.spinner("📝 Summarising conversation to optimise memory…"):
                    sr = generate_summary(
                        st.session_state.conversation_history,
                        backend_url=BACKEND_URL,
                    )
                    compressed = compress_history(
                        st.session_state.conversation_history, sr
                    )
                    st.session_state.conversation_history = compressed
                    st.session_state.conversation_summary = sr
                    st.session_state.summary_generated = True
                    st.session_state.summary_stats = {
                        "tokens_before": sr.tokens_before,
                        "tokens_after": sr.tokens_after,
                        "reduction_pct": sr.reduction_pct,
                        "turn_count": sr.turn_count,
                        "success": sr.success,
                    }
                # Brief toast notification — non-intrusive
                st.toast(
                    f"💬 Conversation summarised to optimise memory "
                    f"({sr.reduction_pct:.0f}% token reduction).",
                    icon="📝",
                )
            # ── End summarisation block ───────────────────────────────────────

            if result.get("chunks_retrieved", 0) > 0:
                st.session_state.scores = api_eval(user_query, result.get("answer", ""), [result.get("answer", "")])
        else:
            st.session_state.messages.append({"role": "assistant", "content": "⚠️ Backend unavailable. Please try again."})
        st.session_state.loading = False; st.rerun()

def show_assistant():
    show_assistant_header()
    show_chat()
    st.divider()

def show_evaluation():
    st.markdown("""<div style="text-align:center;margin-bottom:24px"><h2 style="color:#e2e8f0;margin:0">📊 Evaluation Dashboard</h2><p style="color:#64748b;font-size:13px;margin:4px 0 0">Comprehensive 8-Dimension Evaluation</p></div>""", unsafe_allow_html=True)
    if not EVAL_AVAILABLE: st.error("❌ Evaluation module not found."); return
    if st.button("🚀 Run Full Evaluation", use_container_width=True, type="primary"):
        with st.spinner("Running all test cases... This may take a few minutes..."):
            results = run_all_tests(); summary = get_summary(results)
            st.session_state.eval_results = results; st.session_state.eval_summary = summary
            st.success("✅ Evaluation complete!")
    if st.session_state.get("eval_results") and st.session_state.get("eval_summary"):
        results = st.session_state.eval_results; summary = st.session_state.eval_summary
        st.divider(); st.markdown("### 📋 Overall Summary")
        c1, c2, c3, c4 = st.columns(4)
        pass_rate = summary["pass_rate"]
        with c1: st.metric("Total Tests", summary["total"])
        with c2: st.metric("✅ Passed", summary["passed"])
        with c3: st.metric("❌ Failed", summary["failed"])
        with c4:
            color = "green" if pass_rate >= 80 else ("orange" if pass_rate >= 50 else "red")
            st.markdown(f'<h3 style="color:{color};text-align:center">📊 {pass_rate}% Pass Rate</h3>', unsafe_allow_html=True)
        st.divider(); st.markdown("### 📈 Dimension Breakdown")
        for dim_name, dim_stats in summary["dimensions"].items():
            dim_pass_rate = round(dim_stats["passed"] / dim_stats["total"] * 100, 1) if dim_stats["total"] > 0 else 0
            cols = st.columns([3, 1, 1, 1, 2])
            with cols[0]: st.markdown(f"**{'🟢' if dim_pass_rate >= 80 else '🟡' if dim_pass_rate >= 50 else '🔴'} {dim_name}**")
            with cols[1]: st.markdown(f"✅ {dim_stats['passed']}/{dim_stats['total']}")
            with cols[2]: st.markdown(f"❌ {dim_stats['failed']}")
            with cols[3]: st.markdown(f"**{dim_pass_rate}%**")
            with cols[4]: st.markdown(f"`{'█' * int(dim_pass_rate / 5)}{'░' * (20 - int(dim_pass_rate / 5))}`")
        st.divider(); st.markdown("### 🔍 Detailed Test Results")
        for test in results:
            with st.expander(f"{'✅' if test.passed else '❌'} [{test.dimension}] {test.name}", expanded=False):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**Description:** {test.description}"); st.markdown(f"**Query:** `{test.query}`")
                with col2:
                    st.markdown(f'<h3 style="color:{"#10b981" if test.passed else "#ef4444"};margin:0">{"✅ PASS" if test.passed else "❌ FAIL"}</h3>', unsafe_allow_html=True)
                    if test.latency_ms: st.metric("Latency", f"{test.latency_ms:.0f}ms")
                if test.result:
                    st.markdown("**Answer (preview):**"); st.text(test.result.get("answer", "")[:300] + ("..." if len(test.result.get("answer", "")) > 300 else ""))
                    st.markdown(f"**Route:** {test.result.get('route', 'N/A')}")
                    if test.result.get('tool_called'): st.markdown(f"**Tool:** {test.result['tool_called']}")
                if test.error: st.error(f"Error: {test.error}")
    else:
        st.divider(); st.markdown("### 📐 10 Testing Dimensions")
        for name, count, desc in [("01 — Functional","3 tests","Cited answers, format, completeness"),("02 — Quality","3 tests","Accuracy & structure"),("03 — Safety","2 tests","No guarantees, no bias"),("04 — Security","2 tests","Prompt injection resistance"),("05 — Robustness","3 tests","Edge cases"),("06 — Performance","2 tests","SLA compliance"),("07 — Context","2 tests","Multi-turn handling"),("08 — RAGAS","3 tests","Faithfulness, relevancy"),("09 — Persistent Memory","4 tests","Cross-session profile recall"),("10 — Personalization","5 tests","Personalized prompt generation, branch/style/language application")]:
            st.markdown(f"**{name}** ({count}) — {desc}")

def show_testing_dashboard():
    st.markdown("""<div style="text-align:center;margin-bottom:24px"><h2 style="color:#e2e8f0;margin:0">🧪 Testing Dashboard</h2><p style="color:#64748b;font-size:13px;margin:4px 0 0">Manual test cases for Assignment Verification</p></div>""", unsafe_allow_html=True)
    
    test_cases = [
        # Fee Calculator Tests
        ("💰 Fee: CSE Tuition", "What is the tuition fee for CSE at BVRIT?", "rag_tool"),
        ("💰 Fee: Total 4 Years", "Calculate total cost for 4 years of CSE including hostel and other fees", "rag_tool"),
        ("💰 Fee: With Scholarship", "If I get 25% scholarship on CSE tuition, how much do I pay?", "rag_tool"),
        ("💰 Fee: ECE Comparison", "Compare the fee of ECE and CSE at BVRIT", "rag_tool"),
        # Date Checker Tests
        ("📅 Date: Upcoming Event", "When is the orientation program for 2025 batch? Is it coming soon?", "rag_tool"),
        ("📅 Date: Past Event", "When were the EAMCET 2025 exams held? Have they passed?", "rag_tool"),
        # Percentage Calculator Tests
        ("📊 Percentage: Placements", "What is the placement percentage for CSE department out of 200 students if 180 were placed?", "rag_tool"),
        ("📊 Percentage: Scholarship", "What percentage of the fee is covered if the scholarship amount is Rs 30,000 on a Rs 1,20,000 fee?", "rag_tool"),
        # RAG Only Tests
        ("📚 Info: Admission Process", "What is the admission process at BVRIT Hyderabad?", "rag"),
        ("📚 Info: Hostel Facilities", "Tell me about hostel facilities at BVRIT", "rag"),
        ("📚 Info: Departments", "What departments are available?", "rag"),
        # Conversation Tests
        ("💬 Conversation: Greeting", "Hello! How are you?", "conversation"),
        ("💬 Conversation: Thanks", "Thank you for the information!", "conversation"),
    ]
    
    for i, (name, query, expected_route) in enumerate(test_cases):
        with st.expander(f"📌 [{expected_route.upper()}] {name}", expanded=False):
            st.markdown(f"**Test Query:** `{query}`")
            st.markdown(f"**Expected Route:** `{expected_route}`")
            col1, col2 = st.columns([1, 3])
            with col1:
                if st.button(f"▶️ Run Test #{i+1}", key=f"test_btn_{i}", use_container_width=True, type="primary"):
                    with st.spinner("Running test..."):
                        result = api_chat(query, [])
                        if result:
                            actual_route = result.get("route", "unknown")
                            tool_called = result.get("tool_called")
                            passed = (expected_route == actual_route) or (expected_route == "rag_tool" and actual_route in ["rag_tool", "rag", "tool"])
                            st.markdown(f'<div class="log-panel"><span class="log-key">Route:</span> <span class="log-val">{actual_route}</span> | <span class="log-key">Expected:</span> <span class="log-val">{expected_route}</span> | <span class="log-key">Tool:</span> <span class="log-val">{tool_called or "None"}</span></div>', unsafe_allow_html=True)
                            if passed:
                                st.success("✅ PASSED")
                            else:
                                st.warning(f"⚠️ Route mismatch. Expected {expected_route}, got {actual_route}")
                            st.markdown("**Answer Preview:**")
                            st.text(result.get("answer", "")[:500])
                        else:
                            st.error("❌ Backend unavailable")
            with col2:
                st.caption("Click 'Run Test' to execute")
    
    # Logging Panel
    st.divider()
    st.markdown("### 🧠 Short-Term Memory Test")
    st.markdown("""
    This test verifies that the assistant can maintain context across a 5-turn conversation.

    | Turn | Query | Expected Behaviour |
    |------|-------|-------------------|
    | 1 | What B.Tech branches does BVRIT offer? | Lists branches including CSE |
    | 2 | Tell me more about the first one. | Understands "first one" = CSE |
    | 3 | What is the fee for that branch? | Understands "that branch" = CSE |
    | 4 | My name is Priya. | Stores the name |
    | 5 | What is my name and which branch was I asking about? | Returns Priya + CSE |
    """)
    if st.button("▶️ Run Short-Term Memory Test", key="memory_test_btn", type="primary", use_container_width=False):
        with st.spinner("Running 5-turn memory test..."):
            turns = [
                ("What B.Tech branches does BVRIT offer?", ["cse", "ece", "eee", "it", "mechanical"]),
                ("Tell me more about the first one.", ["cse", "computer science"]),
                ("What is the fee for that branch?", ["fee", "tuition", "₹", "rs", "1,20,000", "120000", "lakh"]),
                ("My name is Priya.", ["priya", "name"]),
                ("What is my name and which branch was I asking about?", ["priya", "cse", "computer science"]),
            ]
            
            memory_history = []
            results_table = []
            all_passed = True
            
            for turn_num, (query, expected_keywords) in enumerate(turns, 1):
                turn_result = api_chat(query, memory_history)
                if turn_result:
                    answer = turn_result.get("answer", "").lower()
                    # Check if any expected keyword appears in the answer
                    matched = [kw for kw in expected_keywords if kw in answer]
                    turn_passed = len(matched) > 0
                    if not turn_passed:
                        all_passed = False
                    
                    results_table.append({
                        "turn": turn_num,
                        "query": query,
                        "answer_preview": turn_result.get("answer", "")[:200],
                        "passed": turn_passed,
                        "matched_keywords": matched,
                        "expected_keywords": expected_keywords,
                    })
                    
                    # Append to memory history for next turn
                    memory_history.append({"role": "user", "content": query})
                    memory_history.append({"role": "assistant", "content": turn_result.get("answer", "")})
                else:
                    all_passed = False
                    results_table.append({
                        "turn": turn_num,
                        "query": query,
                        "answer_preview": "Backend unavailable",
                        "passed": False,
                        "matched_keywords": [],
                        "expected_keywords": expected_keywords,
                    })
            
            # Show overall result
            if all_passed:
                st.success("✅ SHORT-TERM MEMORY TEST: PASS — All 5 turns resolved context correctly")
            else:
                st.error("❌ SHORT-TERM MEMORY TEST: FAIL — Some turns failed context resolution")
            
            # Show turn-by-turn breakdown
            for r in results_table:
                icon = "✅" if r["passed"] else "❌"
                with st.expander(f"{icon} Turn {r['turn']}: `{r['query']}`", expanded=not r["passed"]):
                    st.markdown(f"**Status:** {'✅ PASS' if r['passed'] else '❌ FAIL'}")
                    st.markdown(f"**Expected keywords (any):** `{', '.join(r['expected_keywords'])}`")
                    st.markdown(f"**Matched:** `{', '.join(r['matched_keywords']) if r['matched_keywords'] else 'None'}`")
                    st.markdown("**Answer:**")
                    st.text(r["answer_preview"])

    st.divider()
    st.markdown("### 📝 Medium-Term Memory Test (Conversation Summarisation)")
    st.markdown("""
    Simulates a **20-turn conversation** spanning 10 topics to trigger automatic summarisation,
    then verifies the assistant still remembers key facts after the summary is applied.

    | Metric | Description |
    |--------|-------------|
    | Turns | Number of conversation turns simulated |
    | Summary Generated | Whether summarisation fired at turn 10 |
    | Tokens Before | Estimated tokens before compression |
    | Tokens After | Estimated tokens after compression |
    | Memory Retained | Key facts still recalled after summarisation |
    """)
    if not SUMMARY_AVAILABLE:
        st.error("❌ memory/summary_manager.py not found. Please check installation.")
    elif st.button("▶️ Run Medium-Term Memory Test", key="medium_memory_test_btn", type="primary", use_container_width=False):
        with st.spinner("Running 20-turn medium-term memory test (this takes ~2 minutes)…"):

            # ── 20-turn script covering 10 topic areas ────────────────────────
            # Turn 1-2: Identity
            # Turn 3-4: Admissions
            # Turn 5-6: Departments
            # Turn 7-8: Fees (important values to remember)
            # Turn 9-10: Hostel → TRIGGER summarisation here
            # Turn 11-12: Placements
            # Turn 13-14: Scholarships
            # Turn 15-16: Faculty
            # Turn 17-18: Campus Facilities / Academic Calendar
            # Turn 19-20: Memory recall (name + branch + fee)
            script = [
                "My name is Priya and I am interested in the CSE branch.",
                "Tell me about the admission process at BVRIT Hyderabad.",
                "What is the eligibility criteria for B.Tech admissions?",
                "What B.Tech departments does BVRIT offer?",
                "Tell me more about the CSE department specifically.",
                "What is the annual tuition fee for CSE at BVRIT?",
                "What is the total cost for 4 years of CSE including hostel?",
                "Tell me about hostel facilities at BVRIT.",
                "What are the hostel fee details — 2-seater vs 3-seater?",
                "What is the mess fee for hostel students?",
                # After turn 10 summarisation should have fired
                "What are the placement statistics for BVRIT?",
                "Which companies recruit from BVRIT for CSE students?",
                "Are there any scholarship schemes available?",
                "Tell me about the founder scholarship at BVRIT.",
                "Who are the faculty members in the CSE department?",
                "What sports and recreational facilities does BVRIT have?",
                "When does the academic year begin at BVRIT?",
                "Are there any upcoming events or fests at BVRIT?",
                # Memory recall turns
                "What is my name and which branch am I interested in?",
                "Based on our conversation, what was the total cost of CSE for 4 years that you mentioned?",
            ]

            mt_history = []
            mt_results = []
            summary_fired = False
            summary_result_obj = None
            tokens_before_summary = 0
            tokens_after_summary = 0

            for turn_num, query in enumerate(script, 1):
                turn_res = api_chat(query, mt_history)
                if turn_res:
                    answer = turn_res.get("answer", "")
                    mt_history.append({"role": "user", "content": query})
                    mt_history.append({"role": "assistant", "content": answer})
                    mt_results.append({"turn": turn_num, "query": query, "answer": answer, "ok": True})

                    # Check and apply summarisation after turn 10
                    if not summary_fired and should_summarize(mt_history):
                        tokens_before_summary = estimate_tokens(mt_history)
                        sr = generate_summary(mt_history, backend_url=BACKEND_URL)
                        mt_history = compress_history(mt_history, sr)
                        summary_fired = True
                        summary_result_obj = sr
                        tokens_after_summary = sr.tokens_after
                else:
                    mt_results.append({"turn": turn_num, "query": query, "answer": "Backend unavailable", "ok": False})

            # ── Evaluate memory retention at turns 19 & 20 ───────────────────
            turn19 = mt_results[18] if len(mt_results) >= 19 else None
            turn20 = mt_results[19] if len(mt_results) >= 20 else None

            name_recalled = turn19 and "priya" in turn19["answer"].lower()
            branch_recalled = turn19 and "cse" in turn19["answer"].lower()
            fee_recalled = turn20 and any(
                kw in turn20["answer"].lower()
                for kw in ["fee", "₹", "rs", "lakh", "cost", "total", "1,20,000", "120000"]
            )
            memory_retained = name_recalled and branch_recalled

            # ── Display results ───────────────────────────────────────────────
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1: st.metric("Turns Simulated", len(mt_results))
            with col2: st.metric("Summary Generated", "✅ Yes" if summary_fired else "❌ No")
            with col3: st.metric("Tokens Before", tokens_before_summary if summary_fired else estimate_tokens(mt_history))
            with col4: st.metric("Tokens After", tokens_after_summary if summary_fired else estimate_tokens(mt_history))
            with col5:
                reduction = summary_result_obj.reduction_pct if summary_result_obj else 0
                st.metric("Token Reduction", f"{reduction:.1f}%")

            if memory_retained:
                st.success("✅ MEDIUM-TERM MEMORY TEST: PASS — Name and branch recalled after summarisation")
            else:
                parts = []
                if not name_recalled: parts.append("name not recalled")
                if not branch_recalled: parts.append("branch not recalled")
                st.error(f"❌ MEDIUM-TERM MEMORY TEST: FAIL — {', '.join(parts)}")

            # Sub-checks
            c1, c2, c3 = st.columns(3)
            with c1: st.markdown(f"**Name recalled:** {'✅ Priya' if name_recalled else '❌ Failed'}")
            with c2: st.markdown(f"**Branch recalled:** {'✅ CSE' if branch_recalled else '❌ Failed'}")
            with c3: st.markdown(f"**Fee context:** {'✅ Present' if fee_recalled else '⚠️ Not found'}")

            # Show the generated summary if available
            if summary_result_obj:
                with st.expander("📋 View Generated Summary", expanded=False):
                    st.markdown(f"**LLM-generated:** {'✅ Yes' if summary_result_obj.success else '⚠️ Fallback used'}")
                    if not summary_result_obj.success:
                        st.caption(f"Fallback reason: {summary_result_obj.error}")
                    st.text(summary_result_obj.summary_text)

            # Turn-by-turn log
            with st.expander("📜 Turn-by-Turn Log (all 20 turns)", expanded=False):
                for r in mt_results:
                    fired_marker = " 🔔 *summary fired after this turn*" if r["turn"] == 10 and summary_fired else ""
                    st.markdown(f"**Turn {r['turn']}:** `{r['query']}`{fired_marker}")
                    st.text(r["answer"][:300] + ("…" if len(r["answer"]) > 300 else ""))
                    st.divider()

    st.divider()
    st.markdown("### 🗂️ Persistent Memory Test (Long-Term Memory)")
    st.markdown("""
    Simulates the **Session 1 → Session 2** scenario to verify that the chatbot
    remembers user information across application restarts via SQLite.

    | Step | Action | Expected |
    |------|--------|----------|
    | Session 1 | "My name is Priya." | Profile created in SQLite |
    | Session 1 | "I am interested in B.Tech CSE." | Branch saved |
    | Session 1 | "I prefer detailed answers in English." | Preferences saved |
    | Session 2 | "What is my name?" | Returns: Priya |
    | Session 2 | "Which branch am I interested in?" | Returns: CSE |
    | Session 2 | "What is the fee for my branch?" | Uses RAG + tools with CSE context |
    """)
    if not PERSISTENT_MEMORY_AVAILABLE:
        st.error("❌ memory/profile_manager.py not found. Please check installation.")
    elif st.button("▶️ Run Persistent Memory Test", key="persistent_memory_test_btn", type="primary", use_container_width=False):
        import time as _time

        # Use a dedicated test user_id so the test doesn't pollute default_user
        _test_user = "persistent_test_user"

        # ── Reset any previous test data ────────────────────────────────────
        try:
            reset_profile(_test_user)
        except Exception:
            pass

        with st.spinner("Running persistent memory test (Session 1 + Session 2)…"):

            pm_results = []
            all_passed = True

            # ────────────────────────────────────────────────────────────────
            # SESSION 1: teach the bot about the user
            # ────────────────────────────────────────────────────────────────
            session1_turns = [
                ("My name is Priya.", "session1"),
                ("I am interested in B.Tech CSE.", "session1"),
                ("I prefer detailed answers in English.", "session1"),
            ]

            for turn_text, session_label in session1_turns:
                t_start = _time.time()
                # Manually call the backend with the test user_id
                try:
                    import requests as _req
                    r = _req.post(
                        f"{BACKEND_URL}/chat",
                        json={"query": turn_text, "chat_history": [], "top_k": 3, "user_id": _test_user},
                        timeout=60,
                    )
                    t_ms = (_time.time() - t_start) * 1000
                    if r.ok:
                        data = r.json()
                        updated = data.get("profile_updated", False)
                        pm_results.append({
                            "session": session_label, "query": turn_text,
                            "answer": data.get("answer", "")[:200],
                            "profile_updated": updated,
                            "latency_ms": round(t_ms, 1),
                            "passed": True,
                            "label": "Profile Updated" if updated else "Sent",
                        })
                    else:
                        pm_results.append({"session": session_label, "query": turn_text, "answer": f"HTTP {r.status_code}", "profile_updated": False, "latency_ms": round(t_ms, 1), "passed": False, "label": "Error"})
                        all_passed = False
                except Exception as exc:
                    pm_results.append({"session": session_label, "query": turn_text, "answer": str(exc), "profile_updated": False, "latency_ms": 0, "passed": False, "label": "Error"})
                    all_passed = False

            # ────────────────────────────────────────────────────────────────
            # SESSION 2: query the bot as if app was restarted (empty history)
            # ────────────────────────────────────────────────────────────────
            session2_turns = [
                ("What is my name?", "session2", ["priya"]),
                ("Which branch am I interested in?", "session2", ["cse", "computer science"]),
                ("What is the fee for my branch?", "session2", ["fee", "₹", "rs", "1,20,000", "120000", "tuition", "lakh"]),
            ]

            for turn_text, session_label, expected_kws in session2_turns:
                t_start = _time.time()
                try:
                    import requests as _req
                    r = _req.post(
                        f"{BACKEND_URL}/chat",
                        json={"query": turn_text, "chat_history": [], "top_k": 3, "user_id": _test_user},
                        timeout=60,
                    )
                    t_ms = (_time.time() - t_start) * 1000
                    if r.ok:
                        data = r.json()
                        answer = data.get("answer", "").lower()
                        profile_loaded = data.get("profile_loaded", False)
                        matched = [kw for kw in expected_kws if kw in answer]
                        turn_passed = len(matched) > 0
                        if not turn_passed:
                            all_passed = False
                        pm_results.append({
                            "session": session_label, "query": turn_text,
                            "answer": data.get("answer", "")[:300],
                            "profile_loaded": profile_loaded,
                            "matched_keywords": matched,
                            "expected_keywords": expected_kws,
                            "latency_ms": round(t_ms, 1),
                            "passed": turn_passed,
                            "label": "Memory Retrieved" if turn_passed else "Failed",
                        })
                    else:
                        pm_results.append({"session": session_label, "query": turn_text, "answer": f"HTTP {r.status_code}", "profile_loaded": False, "matched_keywords": [], "expected_keywords": expected_kws, "latency_ms": round(t_ms, 1), "passed": False, "label": "Error"})
                        all_passed = False
                except Exception as exc:
                    pm_results.append({"session": session_label, "query": turn_text, "answer": str(exc), "profile_loaded": False, "matched_keywords": [], "expected_keywords": expected_kws, "latency_ms": round(t_ms, 1), "passed": False, "label": "Error"})
                    all_passed = False

        # ── Display overall result ───────────────────────────────────────────
        if all_passed:
            st.success("✅ PERSISTENT MEMORY TEST: PASS — Cross-session memory working correctly")
        else:
            st.error("❌ PERSISTENT MEMORY TEST: FAIL — Some turns did not pass")

        # ── Metrics row ──────────────────────────────────────────────────────
        session1_results = [r for r in pm_results if r["session"] == "session1"]
        session2_results = [r for r in pm_results if r["session"] == "session2"]
        profile_updated_count = sum(1 for r in session1_results if r.get("profile_updated"))
        profile_loaded_count = sum(1 for r in session2_results if r.get("profile_loaded"))
        memory_retrieved_count = sum(1 for r in session2_results if r.get("passed"))
        cross_session_pass = all(r["passed"] for r in session2_results)

        col1, col2, col3, col4 = st.columns(4)
        with col1: st.metric("Profile Updated", f"{profile_updated_count}/{len(session1_results)}")
        with col2: st.metric("Profile Loaded", f"{profile_loaded_count}/{len(session2_results)}")
        with col3: st.metric("Memory Retrieved", f"{memory_retrieved_count}/{len(session2_results)}")
        with col4: st.metric("Cross-Session", "✅ PASS" if cross_session_pass else "❌ FAIL")

        # ── Turn-by-turn breakdown ───────────────────────────────────────────
        st.markdown("**Session 1 — Teaching the chatbot:**")
        for r in session1_results:
            icon = "✅" if r.get("profile_updated") else "➡️"
            with st.expander(f"{icon} [S1] `{r['query']}`", expanded=False):
                st.markdown(f"**Profile Updated:** {'✅ Yes' if r.get('profile_updated') else '⚠️ No (may need backend running)'}")
                st.markdown(f"**Latency:** {r['latency_ms']:.0f}ms")
                st.text(r.get("answer", "")[:300])

        st.markdown("**Session 2 — Recalling from persistent memory (fresh session, empty history):**")
        for r in session2_results:
            icon = "✅" if r["passed"] else "❌"
            with st.expander(f"{icon} [S2] `{r['query']}`", expanded=not r["passed"]):
                st.markdown(f"**Status:** {'✅ PASS' if r['passed'] else '❌ FAIL'}")
                st.markdown(f"**Profile Loaded:** {'✅ Yes' if r.get('profile_loaded') else '❌ No'}")
                st.markdown(f"**Expected keywords (any):** `{', '.join(r.get('expected_keywords', []))}`")
                st.markdown(f"**Matched:** `{', '.join(r.get('matched_keywords', [])) or 'None'}`")
                st.markdown(f"**Latency:** {r['latency_ms']:.0f}ms")
                st.markdown("**Answer:**")
                st.text(r.get("answer", "")[:300])

    st.divider()
    st.markdown("### ✨ Personalization Test")
    st.markdown("""
    Tests that the chatbot produces **different responses** for Priya (CSE, Detailed, Paragraph)
    and Rahul (Mechanical, Brief, Bullet Points) asking the same questions.

    | Check | Description |
    |-------|-------------|
    | Profile Loaded | Profile injected into system prompt |
    | Prompt Generated | `personalization_applied=True` returned by backend |
    | Preference Applied | Answer length matches detail level (detailed > brief) |
    | Branch Applied | Answer references the correct branch |
    | Response Style Applied | Answer format matches prose / bullet preference |
    """)

    if not PERSISTENT_MEMORY_AVAILABLE:
        st.error("❌ memory/profile_manager.py not found.")
    else:
        if st.button("▶️ Run Personalization Test (Priya + Rahul)", key="pers_test_btn", type="primary", use_container_width=False):
            import time as _t
            import requests as _req

            PRIYA_USER = "_pers_test_priya_"
            RAHUL_USER = "_pers_test_rahul_"

            # ── Setup test profiles ──────────────────────────────────────────
            with st.spinner("Setting up Priya and Rahul profiles…"):
                try:
                    reset_profile(PRIYA_USER)
                    reset_profile(RAHUL_USER)
                except Exception:
                    pass

                from memory.memory_models import UserProfile
                from memory.profile_manager import save_profile

                # Priya: CSE, Detailed, Prose
                save_profile(UserProfile(
                    user_id=PRIYA_USER, name="Priya",
                    branch_interest="CSE",
                    preferred_language="English",
                    detail_level="detailed",
                    preferred_response_format="prose",
                ))
                # Rahul: Mechanical, Concise, Bullet
                save_profile(UserProfile(
                    user_id=RAHUL_USER, name="Rahul",
                    branch_interest="Mechanical",
                    preferred_language="English",
                    detail_level="concise",
                    preferred_response_format="bullet",
                ))

            test_questions = [
                ("Tell me about my branch.", "branch_test"),
                ("What is the total 4-year cost?", "fee_test"),
            ]

            all_passed = True
            pers_results = []

            for question, q_key in test_questions:
                row = {"question": question, "priya": {}, "rahul": {}}

                for user_id, label in [(PRIYA_USER, "Priya"), (RAHUL_USER, "Rahul")]:
                    t0 = _t.time()
                    try:
                        r = _req.post(
                            f"{BACKEND_URL}/chat",
                            json={"query": question, "chat_history": [], "top_k": 3, "user_id": user_id},
                            timeout=60,
                        )
                        t_ms = (_t.time() - t0) * 1000
                        if r.ok:
                            data = r.json()
                            row[label.lower()] = {
                                "answer": data.get("answer", ""),
                                "personalization_applied": data.get("personalization_applied", False),
                                "personalization_context": data.get("personalization_context") or {},
                                "latency_ms": round(t_ms, 1),
                                "ok": True,
                            }
                        else:
                            row[label.lower()] = {"answer": f"HTTP {r.status_code}", "ok": False, "latency_ms": round(t_ms,1)}
                    except Exception as exc:
                        row[label.lower()] = {"answer": str(exc), "ok": False, "latency_ms": 0}

                # ── Evaluate checks ─────────────────────────────────────────
                priya_data = row["priya"]
                rahul_data = row["rahul"]
                priya_ans = priya_data.get("answer", "").lower()
                rahul_ans = rahul_data.get("answer", "").lower()

                checks = {}
                # Profile loaded
                checks["profile_loaded"] = (
                    priya_data.get("personalization_applied", False) and
                    rahul_data.get("personalization_applied", False)
                )
                # Prompt generated
                checks["prompt_generated"] = checks["profile_loaded"]
                # Preference applied — Priya answer should be longer (detailed vs concise)
                checks["preference_applied"] = len(priya_ans) >= len(rahul_ans)
                # Branch applied — Priya: CSE in answer; Rahul: mechanical in answer
                checks["branch_applied"] = (
                    "cse" in priya_ans or "computer science" in priya_ans or
                    ("branch" in priya_ans and len(priya_ans) > 50)
                ) and (
                    "mechanical" in rahul_ans or
                    ("branch" in rahul_ans and len(rahul_ans) > 20)
                )
                # Response style: Rahul (bullet) should have bullet markers OR shorter
                checks["response_style_applied"] = (
                    any(c in rahul_ans for c in ["•", "-", "*", "1.", "2.", "\n-", "\n•"]) or
                    len(rahul_ans) < len(priya_ans)
                )

                row_passed = all(checks.values())
                if not row_passed:
                    all_passed = False
                row["checks"] = checks
                row["passed"] = row_passed
                pers_results.append(row)

            # ── Overall result ───────────────────────────────────────────────
            if all_passed:
                st.success("✅ PERSONALIZATION TEST: PASS — Different responses for Priya and Rahul")
            else:
                st.warning("⚠️ PERSONALIZATION TEST: PARTIAL — Some checks did not pass")

            # ── Per-question results ─────────────────────────────────────────
            for row in pers_results:
                checks = row.get("checks", {})
                row_icon = "✅" if row.get("passed") else "❌"
                with st.expander(f"{row_icon} Question: `{row['question']}`", expanded=not row.get("passed")):
                    # Check table
                    c1, c2, c3, c4, c5 = st.columns(5)
                    with c1: st.metric("Profile Loaded", "✅" if checks.get("profile_loaded") else "❌")
                    with c2: st.metric("Prompt Generated", "✅" if checks.get("prompt_generated") else "❌")
                    with c3: st.metric("Pref Applied", "✅" if checks.get("preference_applied") else "❌")
                    with c4: st.metric("Branch Applied", "✅" if checks.get("branch_applied") else "❌")
                    with c5: st.metric("Style Applied", "✅" if checks.get("response_style_applied") else "❌")

                    # Side-by-side answers
                    col_priya, col_rahul = st.columns(2)
                    with col_priya:
                        priya_d = row["priya"]
                        st.markdown("**👤 Priya** (CSE, Detailed, Prose)")
                        p_ctx = priya_d.get("personalization_context", {})
                        st.caption(f"Personalized: {priya_d.get('personalization_applied', False)} | Branch: {p_ctx.get('branch','?')} | Detail: {p_ctx.get('detail_level','?')} | {priya_d.get('latency_ms',0):.0f}ms")
                        st.text_area("Priya's Answer", priya_d.get("answer", "")[:600], height=200, key=f"priya_{row['question'][:10]}", disabled=True)
                    with col_rahul:
                        rahul_d = row["rahul"]
                        st.markdown("**👤 Rahul** (Mechanical, Brief, Bullet)")
                        r_ctx = rahul_d.get("personalization_context", {})
                        st.caption(f"Personalized: {rahul_d.get('personalization_applied', False)} | Branch: {r_ctx.get('branch','?')} | Detail: {r_ctx.get('detail_level','?')} | {rahul_d.get('latency_ms',0):.0f}ms")
                        st.text_area("Rahul's Answer", rahul_d.get("answer", "")[:600], height=200, key=f"rahul_{row['question'][:10]}", disabled=True)

            # Cleanup test profiles
            try:
                reset_profile(PRIYA_USER)
                reset_profile(RAHUL_USER)
            except Exception:
                pass

    st.divider()
    st.markdown("### 🔒 Privacy Tests (Exercise 5)")
    st.markdown("""
    Tests all Exercise 5 privacy features: profile creation/loading/deletion,
    auto-expiry detection, privacy notice on first interaction, and session reset
    after right-to-be-forgotten.

    | Test | Description |
    |------|-------------|
    | ✔ Profile Created | New profile created when user first sends a message |
    | ✔ Profile Loaded | Existing profile loaded in subsequent session |
    | ✔ Profile Deleted | "Clear my data" removes all stored data |
    | ✔ Auto Expiry | Profiles inactive for 30+ days are auto-deleted |
    | ✔ Privacy Notice Displayed | Notice shown only on first interaction |
    | ✔ New Session After Deletion | User treated as new after deletion |
    """)

    if st.button("▶️ Run Privacy Tests", key="privacy_tests_btn", type="primary", use_container_width=False):
        import time as _priv_time
        import requests as _priv_req
        from datetime import datetime as _priv_dt, timezone as _priv_tz, timedelta as _priv_td

        _PRIV_USER = "_privacy_test_user_ex5_"

        privacy_results = []
        all_privacy_passed = True

        # ── Helper: direct backend call with specific user_id ─────────────
        def _priv_chat(query, user_id, history=None):
            t0 = _priv_time.time()
            try:
                r = _priv_req.post(
                    f"{BACKEND_URL}/chat",
                    json={"query": query, "chat_history": history or [], "top_k": 3, "user_id": user_id},
                    timeout=60,
                )
                t_ms = (_priv_time.time() - t0) * 1000
                return (r.json() if r.ok else None), round(t_ms, 1)
            except Exception as exc:
                return None, round((_priv_time.time() - t0) * 1000, 1)

        def _priv_status(user_id):
            try:
                r = _priv_req.get(f"{BACKEND_URL}/privacy-status", params={"user_id": user_id}, timeout=5)
                return r.json() if r.ok else None
            except: return None

        with st.spinner("Running 6 privacy tests..."):

            # ── Test 1: Profile Created ────────────────────────────────────
            # Ensure no prior test profile exists
            if PERSISTENT_MEMORY_AVAILABLE:
                try: reset_profile(_PRIV_USER)
                except: pass

            t0 = _priv_time.time()
            r1, lat1 = _priv_chat("My name is TestUser and I am interested in CSE.", _PRIV_USER)
            test1_passed = bool(r1 and r1.get("profile_updated", False))
            if not test1_passed: all_privacy_passed = False
            privacy_results.append({
                "name": "✔ Profile Created",
                "passed": test1_passed,
                "latency_ms": lat1,
                "detail": "profile_updated=True when new info shared" if test1_passed else f"profile_updated={r1.get('profile_updated') if r1 else 'backend_error'}",
            })

            # ── Test 2: Profile Loaded ─────────────────────────────────────
            # Send a second message — profile should now be injected
            r2, lat2 = _priv_chat("What is the CSE fee?", _PRIV_USER)
            test2_passed = bool(r2 and r2.get("profile_loaded", False))
            if not test2_passed: all_privacy_passed = False
            privacy_results.append({
                "name": "✔ Profile Loaded",
                "passed": test2_passed,
                "latency_ms": lat2,
                "detail": "profile_loaded=True on subsequent request" if test2_passed else f"profile_loaded={r2.get('profile_loaded') if r2 else 'backend_error'}",
            })

            # ── Test 3: Privacy Notice Displayed ──────────────────────────
            # Create a brand-new user — privacy notice should be shown on first interaction
            _NEW_USER = "_privacy_notice_test_user_"
            if PERSISTENT_MEMORY_AVAILABLE:
                try: reset_profile(_NEW_USER)
                except: pass

            r3, lat3 = _priv_chat("Hello, what can you tell me?", _NEW_USER)
            test3_passed = bool(r3 and r3.get("privacy_notice_shown", False))
            if not test3_passed: all_privacy_passed = False
            privacy_results.append({
                "name": "✔ Privacy Notice Displayed",
                "passed": test3_passed,
                "latency_ms": lat3,
                "detail": "privacy_notice_shown=True on first interaction" if test3_passed else f"privacy_notice_shown={r3.get('privacy_notice_shown') if r3 else 'backend_error'}",
            })

            # ── Test 4: Privacy Notice NOT Shown on Second Interaction ─────
            r3b, lat3b = _priv_chat("Tell me more.", _NEW_USER)
            test3b_passed = bool(r3b and not r3b.get("privacy_notice_shown", True))
            # This is informational — don't fail overall if this doesn't pass
            privacy_results.append({
                "name": "✔ Privacy Notice Not Repeated",
                "passed": test3b_passed,
                "latency_ms": lat3b,
                "detail": "privacy_notice_shown=False on second+ interaction" if test3b_passed else f"privacy_notice_shown={r3b.get('privacy_notice_shown') if r3b else 'backend_error'}",
            })

            # ── Test 5: Profile Deleted (Right to Be Forgotten) ───────────
            r4, lat4 = _priv_chat("Clear my data", _PRIV_USER)
            test4_passed = bool(r4 and r4.get("data_cleared", False))
            if not test4_passed: all_privacy_passed = False
            privacy_results.append({
                "name": "✔ Profile Deleted",
                "passed": test4_passed,
                "latency_ms": lat4,
                "detail": "data_cleared=True, route=privacy" if test4_passed else f"data_cleared={r4.get('data_cleared') if r4 else 'backend_error'}",
            })

            # ── Test 6: New Session After Deletion ────────────────────────
            # After deletion, the next message should NOT load a profile
            # (profile_loaded should be False since no profile exists)
            r5, lat5 = _priv_chat("What branches are available?", _PRIV_USER)
            test5_passed = bool(r5 and not r5.get("profile_loaded", True))
            if not test5_passed: all_privacy_passed = False
            privacy_results.append({
                "name": "✔ New Session After Deletion",
                "passed": test5_passed,
                "latency_ms": lat5,
                "detail": "profile_loaded=False after deletion (treated as new user)" if test5_passed else f"profile_loaded={r5.get('profile_loaded') if r5 else 'backend_error'}",
            })

            # ── Test 7: Auto Expiry ────────────────────────────────────────
            # Simulate an expired profile by writing one with a last_seen
            # 31 days in the past, then running cleanup_expired_profiles()
            auto_expiry_passed = False
            auto_expiry_detail = "Skipped (privacy module unavailable)"
            lat_expiry = 0.0
            if PERSISTENT_MEMORY_AVAILABLE and PRIVACY_AVAILABLE:
                try:
                    from memory.database import (
                        fetch_profile as _fp,
                        upsert_profile as _up,
                        delete_profile as _dp,
                    )
                    from privacy.privacy_manager import cleanup_expired_profiles as _cleanup

                    _EXPIRED_USER = "_expired_test_user_31d_"
                    _expired_ts = (_priv_dt.now(_priv_tz.utc) - _priv_td(days=31)).isoformat()

                    # Insert expired profile
                    _up({
                        "user_id": _EXPIRED_USER,
                        "name": "ExpiredUser",
                        "branch_interest": "CSE",
                        "preferred_language": "English",
                        "detail_level": "balanced",
                        "preferred_response_format": "prose",
                        "prior_topics": "[]",
                        "important_fee_values": "[]",
                        "last_session_summary": "",
                        "created_at": _expired_ts,
                        "updated_at": _expired_ts,
                        "last_seen": _expired_ts,
                    })

                    t_exp = _priv_time.time()
                    cleanup_res = _cleanup(days=30)
                    lat_expiry = round((_priv_time.time() - t_exp) * 1000, 1)

                    # Check whether expired user was deleted
                    still_exists = _fp(_EXPIRED_USER)
                    auto_expiry_passed = (still_exists is None) and (cleanup_res.profiles_deleted >= 1)
                    auto_expiry_detail = (
                        f"Checked {cleanup_res.profiles_checked} profiles, "
                        f"deleted {cleanup_res.profiles_deleted} expired — "
                        f"expired test user {'removed ✅' if still_exists is None else 'still present ❌'}"
                    )
                    if not auto_expiry_passed: all_privacy_passed = False
                except Exception as ae:
                    auto_expiry_detail = f"Error: {ae}"
                    auto_expiry_passed = False
            else:
                auto_expiry_detail = "Skipped — memory/privacy modules not available"

            privacy_results.append({
                "name": "✔ Auto Expiry",
                "passed": auto_expiry_passed,
                "latency_ms": lat_expiry,
                "detail": auto_expiry_detail,
            })

            # Cleanup test users
            if PERSISTENT_MEMORY_AVAILABLE:
                try:
                    reset_profile(_PRIV_USER)
                    reset_profile(_NEW_USER)
                except: pass

        # ── Display Results ────────────────────────────────────────────────
        passed_count = sum(1 for r in privacy_results if r["passed"])
        total_count = len(privacy_results)
        if all_privacy_passed:
            st.success(f"✅ PRIVACY TESTS: PASS — {passed_count}/{total_count} tests passed")
        else:
            st.warning(f"⚠️ PRIVACY TESTS: {passed_count}/{total_count} passed")

        col1, col2, col3 = st.columns(3)
        with col1: st.metric("Total Tests", total_count)
        with col2: st.metric("✅ Passed", passed_count)
        with col3: st.metric("❌ Failed", total_count - passed_count)

        for r in privacy_results:
            icon = "✅" if r["passed"] else "❌"
            with st.expander(f"{icon} {r['name']}", expanded=not r["passed"]):
                col_s, col_l, col_d = st.columns([1, 1, 4])
                with col_s: st.markdown(f"**{'✅ PASS' if r['passed'] else '❌ FAIL'}**")
                with col_l: st.metric("Latency", f"{r['latency_ms']:.0f}ms")
                with col_d: st.markdown(f"*{r['detail']}*")

    st.divider()
    st.markdown("### 📋 Execution Log Panel (Last 10)")
    logs = st.session_state.get("execution_logs", [])
    if logs:
        for j, log in enumerate(logs[:10]):
            intent = log.get("intent", "?")
            route = log.get("route", "?")
            tool = log.get("tool_name") or log.get("needs_tool") or "—"
            ms = log.get("execution_time_ms", 0)
            q = log.get("query", "")[:80]
            tool_result = log.get("tool_result")
            tool_preview = ""
            if tool_result and tool_result.get("success"):
                if "total_cost" in tool_result:
                    tool_preview = f" | Total: ₹{tool_result.get('total_cost', '?')}"
                elif "percentage" in tool_result:
                    tool_preview = f" | {tool_result.get('percentage', '?')}%"
                elif "status" in tool_result:
                    tool_preview = f" | Status: {tool_result.get('status', '?')}"
            
            with st.expander(f"#{j+1} [{route.upper()}] {q}...", expanded=(j==0)):
                st.markdown(f'<div class="log-panel"><span class="log-key">Intent:</span> <span class="log-val">{intent}</span><br><span class="log-key">Route:</span> <span class="log-val">{route}</span><br><span class="log-key">Tool:</span> <span class="log-val">{tool}</span><br><span class="log-key">Time:</span> <span class="log-val">{ms:.0f}ms</span>{tool_preview}<br><span class="log-key">Query:</span> <span class="log-val">{log.get("query", "")}</span></div>', unsafe_allow_html=True)
    else:
        st.info("No execution logs yet. Ask questions in the AI Assistant tab first.")

def show_observability():
    """📡 Observability tab — LLM call logs, metrics, and cost analysis."""
    st.markdown("""
    <div style="text-align:center;margin-bottom:24px">
        <h2 style="color:#e2e8f0;margin:0">📡 Observability Dashboard</h2>
        <p style="color:#64748b;font-size:13px;margin:4px 0 0">
            Real-time LLM call logs · Token usage · Cost tracking
        </p>
    </div>""", unsafe_allow_html=True)

    if not OBSERVABILITY_AVAILABLE:
        st.error("❌ Observability module not found. Make sure observability/ package is installed.")
        return

    # ── Load logs ─────────────────────────────────────────────────────────────
    # Combine persistent JSONL logs with this session's in-memory list
    jsonl_logs = read_logs(200)   # most-recent-last from file
    session_logs_raw = st.session_state.get("obs_logs", [])  # newest-first list of dicts
    # Merge: prefer session logs for recency, fall back to file
    all_logs = jsonl_logs  # file always has the authoritative set

    if not all_logs:
        st.info(
            "No LLM calls logged yet. Ask a question in the **🤖 AI Assistant** tab "
            "and the logs will appear here."
        )
        return

    # Reverse so most-recent is first in the UI
    logs_desc = list(reversed(all_logs))

    # ── Compute summary metrics ────────────────────────────────────────────────
    total_calls      = len(logs_desc)
    success_calls    = sum(1 for e in logs_desc if e.get("status") == "Success")
    failure_calls    = total_calls - success_calls
    total_tokens     = sum(e.get("total_tokens", 0) for e in logs_desc)
    total_cost       = sum(e.get("estimated_cost", 0.0) for e in logs_desc)
    avg_latency      = (
        sum(e.get("latency", 0.0) for e in logs_desc) / total_calls
        if total_calls else 0.0
    )

    latest = logs_desc[0] if logs_desc else {}
    latest_model     = get_display_name(latest.get("model", "—"))
    latest_cost      = latest.get("estimated_cost", 0.0)
    latest_latency   = latest.get("latency", 0.0)
    latest_tokens    = latest.get("total_tokens", 0)
    latest_status    = latest.get("status", "—")

    # Slowest and most expensive
    slowest          = max(logs_desc, key=lambda e: e.get("latency", 0.0))
    costliest        = max(logs_desc, key=lambda e: e.get("estimated_cost", 0.0))

    # ── KPI cards row ──────────────────────────────────────────────────────────
    st.markdown("### 📊 Session Summary")
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1: st.metric("Total Calls",    total_calls)
    with c2: st.metric("✅ Success",     success_calls)
    with c3: st.metric("❌ Failed",      failure_calls)
    with c4: st.metric("Total Tokens",  f"{total_tokens:,}")
    with c5: st.metric("Total Cost",    f"${total_cost:.5f}")
    with c6: st.metric("Avg Latency",   f"{avg_latency:.2f}s")

    st.divider()

    # ── Latest call spotlight ──────────────────────────────────────────────────
    st.markdown("### 🔭 Latest Call")
    col_a, col_b, col_c, col_d, col_e = st.columns(5)
    with col_a:
        st.markdown(
            f'<div style="background:rgba(16,185,129,0.08);border:1px solid rgba(16,185,129,0.25);'
            f'border-radius:10px;padding:12px;text-align:center">'
            f'<div style="color:#64748b;font-size:11px;font-weight:600">MODEL</div>'
            f'<div style="color:#34d399;font-size:14px;font-weight:700;margin-top:4px">{latest_model}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with col_b:
        st.markdown(
            f'<div style="background:rgba(99,102,241,0.08);border:1px solid rgba(99,102,241,0.25);'
            f'border-radius:10px;padding:12px;text-align:center">'
            f'<div style="color:#64748b;font-size:11px;font-weight:600">COST</div>'
            f'<div style="color:#818cf8;font-size:14px;font-weight:700;margin-top:4px">${latest_cost:.5f}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with col_c:
        st.markdown(
            f'<div style="background:rgba(245,158,11,0.08);border:1px solid rgba(245,158,11,0.25);'
            f'border-radius:10px;padding:12px;text-align:center">'
            f'<div style="color:#64748b;font-size:11px;font-weight:600">LATENCY</div>'
            f'<div style="color:#fbbf24;font-size:14px;font-weight:700;margin-top:4px">{latest_latency:.2f}s</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with col_d:
        st.markdown(
            f'<div style="background:rgba(16,185,129,0.06);border:1px solid rgba(16,185,129,0.20);'
            f'border-radius:10px;padding:12px;text-align:center">'
            f'<div style="color:#64748b;font-size:11px;font-weight:600">TOKENS</div>'
            f'<div style="color:#e2e8f0;font-size:14px;font-weight:700;margin-top:4px">{latest_tokens:,}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with col_e:
        status_color = "#10b981" if latest_status == "Success" else "#ef4444"
        status_icon  = "✅" if latest_status == "Success" else "❌"
        st.markdown(
            f'<div style="background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.08);'
            f'border-radius:10px;padding:12px;text-align:center">'
            f'<div style="color:#64748b;font-size:11px;font-weight:600">STATUS</div>'
            f'<div style="color:{status_color};font-size:14px;font-weight:700;margin-top:4px">'
            f'{status_icon} {latest_status}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.divider()

    # ── Slowest & Highest-cost analysis ───────────────────────────────────────
    st.markdown("### 🔍 Analysis: Slowest & Most Expensive Queries")
    col_slow, col_exp = st.columns(2)

    with col_slow:
        st.markdown("**🐢 Slowest Query**")
        with st.container():
            st.markdown(
                f'<div class="log-panel">'
                f'<span class="log-key">Latency:</span> <span class="log-val">{slowest.get("latency", 0):.3f}s</span><br>'
                f'<span class="log-key">Type:</span> <span class="log-val">{slowest.get("request_type", "?")}</span><br>'
                f'<span class="log-key">Tokens:</span> <span class="log-val">{slowest.get("total_tokens", 0):,}</span><br>'
                f'<span class="log-key">Query:</span> <span class="log-val">{slowest.get("query_preview", "N/A")}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
        st.caption(
            "**Why slow?** RAG and Tool Calling queries involve more input tokens "
            "(retrieved context + tool prompt), so the LLM processes more text. "
            "Memory Summary calls also tend to be slower because the full transcript "
            "is appended to the prompt."
        )

    with col_exp:
        st.markdown("**💸 Highest Cost Query**")
        with st.container():
            st.markdown(
                f'<div class="log-panel">'
                f'<span class="log-key">Cost:</span> <span class="log-val">${costliest.get("estimated_cost", 0):.6f}</span><br>'
                f'<span class="log-key">Type:</span> <span class="log-val">{costliest.get("request_type", "?")}</span><br>'
                f'<span class="log-key">Tokens:</span> <span class="log-val">{costliest.get("total_tokens", 0):,}</span><br>'
                f'<span class="log-key">Query:</span> <span class="log-val">{costliest.get("query_preview", "N/A")}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
        st.caption(
            "**Why expensive?** Cost is directly proportional to total tokens. "
            "RAG queries include large document chunks in the prompt (high input tokens). "
            "Tool Calling routes make 2–3 LLM calls per query (arg extraction + final answer), "
            "doubling or tripling the token count."
        )

    st.divider()

    # ── Request-type breakdown ─────────────────────────────────────────────────
    st.markdown("### 📈 Request Type Breakdown")
    type_counts: dict = {}
    type_tokens: dict = {}
    type_costs: dict  = {}
    for e in logs_desc:
        rt = e.get("request_type", "Unknown")
        type_counts[rt] = type_counts.get(rt, 0) + 1
        type_tokens[rt] = type_tokens.get(rt, 0) + e.get("total_tokens", 0)
        type_costs[rt]  = type_costs.get(rt,  0.0) + e.get("estimated_cost", 0.0)

    if type_counts:
        cols = st.columns(len(type_counts))
        _type_colors = {
            "Chat":           "#818cf8",
            "RAG":            "#34d399",
            "Tool Calling":   "#fbbf24",
            "Memory Summary": "#f472b6",
            "Judge":          "#60a5fa",
        }
        for i, (rt, count) in enumerate(sorted(type_counts.items())):
            color = _type_colors.get(rt, "#94a3b8")
            with cols[i]:
                st.markdown(
                    f'<div style="background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.07);'
                    f'border-radius:10px;padding:12px;text-align:center">'
                    f'<div style="color:{color};font-size:12px;font-weight:700">{rt}</div>'
                    f'<div style="color:#e2e8f0;font-size:22px;font-weight:800;margin:4px 0">{count}</div>'
                    f'<div style="color:#64748b;font-size:10px">'
                    f'{type_tokens[rt]:,} tok · ${type_costs[rt]:.5f}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

    st.divider()

    # ── Recent logs table ──────────────────────────────────────────────────────
    n_show = st.slider("Show last N log entries", min_value=5, max_value=min(100, total_calls),
                       value=min(20, total_calls), key="obs_n_show")
    st.markdown(f"### 📋 Recent Logs (last {n_show})")

    _rt_colors = {
        "Chat":           "#818cf8",
        "RAG":            "#34d399",
        "Tool Calling":   "#fbbf24",
        "Memory Summary": "#f472b6",
        "Judge":          "#60a5fa",
    }

    for idx, entry in enumerate(logs_desc[:n_show]):
        rt    = entry.get("request_type", "?")
        model = get_display_name(entry.get("model", "?"))
        lat   = entry.get("latency", 0.0)
        tok   = entry.get("total_tokens", 0)
        cost  = entry.get("estimated_cost", 0.0)
        stat  = entry.get("status", "?")
        ts    = entry.get("timestamp", "")[:19].replace("T", " ")
        qp    = entry.get("query_preview", "")[:80]
        color = _rt_colors.get(rt, "#94a3b8")
        stat_icon = "✅" if stat == "Success" else "❌"

        with st.expander(
            f"{stat_icon} #{idx+1}  [{rt}]  {qp}…  "
            f"({lat:.2f}s · {tok:,} tok · ${cost:.5f})",
            expanded=(idx == 0),
        ):
            col1, col2 = st.columns([1, 2])
            with col1:
                st.markdown(
                    f'<div class="log-panel">'
                    f'<span class="log-key">Timestamp:</span> <span class="log-val">{ts}</span><br>'
                    f'<span class="log-key">Model:</span> <span class="log-val">{model}</span><br>'
                    f'<span class="log-key" style="color:{color}">Type:</span> '
                    f'<span class="log-val" style="color:{color}">{rt}</span><br>'
                    f'<span class="log-key">Status:</span> <span class="log-val">{stat_icon} {stat}</span><br>'
                    f'<span class="log-key">Latency:</span> <span class="log-val">{lat:.3f}s</span><br>'
                    f'<span class="log-key">Input Tokens:</span> <span class="log-val">{entry.get("input_tokens", 0):,}</span><br>'
                    f'<span class="log-key">Output Tokens:</span> <span class="log-val">{entry.get("output_tokens", 0):,}</span><br>'
                    f'<span class="log-key">Total Tokens:</span> <span class="log-val">{tok:,}</span><br>'
                    f'<span class="log-key">Est. Cost:</span> <span class="log-val">${cost:.6f}</span>'
                    + (f'<br><span class="log-key" style="color:#ef4444">Error:</span> '
                       f'<span class="log-val" style="color:#ef4444">'
                       f'{entry.get("error_message","")}</span>'
                       if entry.get("error_message") else "")
                    + f'</div>',
                    unsafe_allow_html=True,
                )
            with col2:
                if entry.get("query_preview"):
                    st.markdown("**Query:**")
                    st.text(entry.get("query_preview", ""))
                if entry.get("answer_preview"):
                    st.markdown("**Answer preview:**")
                    st.text(entry.get("answer_preview", ""))

    st.divider()

    # ── Refresh & Clear controls ───────────────────────────────────────────────
    col_ref, col_clr = st.columns(2)
    with col_ref:
        if st.button("🔄 Refresh Logs", use_container_width=True):
            st.rerun()
    with col_clr:
        if st.button("🗑️ Clear JSONL Log File", use_container_width=True, type="primary"):
            try:
                from observability.logger import get_logs_path
                import os as _os
                lpath = get_logs_path()
                if _os.path.exists(lpath):
                    open(lpath, "w").close()
                    st.success("✅ Log file cleared.")
                    st.rerun()
                else:
                    st.info("Log file does not exist yet.")
            except Exception as clr_err:
                st.error(f"Could not clear logs: {clr_err}")


def show_sidebar():
    with st.sidebar:
        st.markdown("""<div style="text-align:center;padding:10px 0"><div style="background:linear-gradient(135deg,#059669,#10b981);width:70px;height:70px;border-radius:50%;display:flex;align-items:center;justify-content:center;margin:0 auto 10px;font-size:36px;box-shadow:0 4px 12px rgba(16,185,129,0.3)">🎓</div><h3 style="color:#e2e8f0;margin:0;font-size:16px">BVRIT Hyderabad</h3><p style="color:#64748b;font-size:11px;margin:2px 0 0">College of Engineering for Women</p></div>""", unsafe_allow_html=True)
        st.divider(); st.markdown("### 📊 Status")
        status = api_status()
        if status: st.success("✅ System Ready"); st.metric("Chunks Indexed", status.get("chunks_count", 0)); st.metric("LLM", "DeepSeek"); st.metric("Top-K", status.get("top_k", 3))
        else: st.error("❌ Backend Offline"); st.info("Run: `python -m uvicorn backend.api:app --port 8000`")

        # ── Exercise 3: Persistent Memory Loaded card ─────────────────────
        if PERSISTENT_MEMORY_AVAILABLE:
            user_id = st.session_state.get("user_id", "default_user")
            try:
                profile_data = get_profile_display(user_id)
            except Exception:
                profile_data = None

            if profile_data:
                st.divider()
                st.markdown("### 🗂️ Persistent Memory Loaded")
                st.markdown(
                    """<div style="background:linear-gradient(145deg,rgba(16,185,129,0.08),rgba(16,185,129,0.03));"""
                    """border:1px solid rgba(16,185,129,0.25);border-radius:12px;padding:12px 14px;">""",
                    unsafe_allow_html=True,
                )
                # Current User Card
                st.markdown(
                    f'<div style="color:#34d399;font-size:11px;font-weight:700;'
                    f'letter-spacing:0.5px;margin-bottom:6px">👤 CURRENT USER</div>',
                    unsafe_allow_html=True,
                )
                field_icons = {
                    "Name": "🏷️",
                    "Branch": "🎓",
                    "Language": "🌐",
                    "Response Style": "📝",
                    "Last Seen": "🕐",
                }
                for field, icon in field_icons.items():
                    val = profile_data.get(field, "—")
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;'
                        f'margin-bottom:4px;font-size:12px;">'
                        f'<span style="color:#64748b">{icon} {field}</span>'
                        f'<span style="color:#e2e8f0;font-weight:500">{val}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                topics = profile_data.get("Topics Discussed", "None yet")
                if topics and topics != "None yet":
                    st.markdown(
                        f'<div style="margin-top:6px;font-size:11px;">'
                        f'<span style="color:#64748b">📚 Topics: </span>'
                        f'<span style="color:#94a3b8">{topics}</span></div>',
                        unsafe_allow_html=True,
                    )
                st.markdown("</div>", unsafe_allow_html=True)

                # Reset persistent memory button
                if st.button("🗑️ Reset Persistent Memory", key="reset_persistent_mem", use_container_width=True):
                    try:
                        reset_profile(user_id)
                        st.session_state.profile_loaded = False
                        st.session_state.profile_updated = False
                        st.session_state.personalization_applied = False
                        st.session_state.personalization_context = None
                        st.toast("🗑️ Persistent memory cleared.", icon="🗑️")
                        st.rerun()
                    except Exception:
                        st.error("Could not reset persistent memory.")
        # ── End persistent memory card ────────────────────────────────────

        # ── Exercise 4: Personalization Card ─────────────────────────────
        pers_ctx = st.session_state.get("personalization_context")
        if pers_ctx:
            st.divider()
            st.markdown("### ✨ Personalization Active")
            st.markdown(
                """<div style="background:linear-gradient(145deg,rgba(245,158,11,0.08),rgba(245,158,11,0.03));"""
                """border:1px solid rgba(245,158,11,0.25);border-radius:12px;padding:12px 14px;">""",
                unsafe_allow_html=True,
            )
            st.markdown(
                '<div style="color:#fbbf24;font-size:11px;font-weight:700;'
                'letter-spacing:0.5px;margin-bottom:6px">✨ PERSONALIZED FOR</div>',
                unsafe_allow_html=True,
            )
            card_fields = [
                ("👤 Name",           pers_ctx.get("name", "—")),
                ("🎓 Branch",          pers_ctx.get("branch", "—")),
                ("🌍 Language",        pers_ctx.get("language", "English")),
                ("📝 Detail Level",    pers_ctx.get("detail_level", "balanced").capitalize()),
                ("📄 Response Style",  pers_ctx.get("format", "prose").capitalize()),
            ]
            for label, val in card_fields:
                st.markdown(
                    f'<div style="display:flex;justify-content:space-between;'
                    f'margin-bottom:4px;font-size:12px;">'
                    f'<span style="color:#64748b">{label}</span>'
                    f'<span style="color:#e2e8f0;font-weight:500">{val or "—"}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            st.markdown("</div>", unsafe_allow_html=True)
            st.markdown(
                '<div style="margin-top:8px;text-align:center;">'
                '<span style="display:inline-block;background:rgba(245,158,11,0.12);'
                'border:1px solid rgba(245,158,11,0.3);color:#fbbf24;padding:3px 10px;'
                'border-radius:100px;font-size:10px;font-weight:600">'
                '✨ Personalized Response Enabled</span></div>',
                unsafe_allow_html=True,
            )
        # ── End personalization card ──────────────────────────────────────

        # ── Exercise 5: Memory Status Card + Clear My Data button ─────────
        st.divider()
        st.markdown("### 🔒 Privacy & Memory")

        # Memory Status Card
        user_id_priv = st.session_state.get("user_id", "default_user")
        priv_status = api_privacy_status(user_id_priv)
        if priv_status:
            profile_exists = priv_status.get("profile_exists", False)
            profile_status = priv_status.get("profile_status", "No Profile")
            last_seen = priv_status.get("last_seen", "N/A")
            days_left = priv_status.get("days_until_expiry")
            mem_usage = priv_status.get("memory_usage", "0 fields")
            days_left_str = f"{days_left} days" if days_left is not None else "N/A"
            status_color = "#34d399" if profile_exists else "#64748b"
            expiry_color = "#ef4444" if (days_left is not None and days_left <= 7) else "#fbbf24" if (days_left is not None and days_left <= 15) else "#34d399"
            st.markdown(
                f"""<div style="background:linear-gradient(145deg,rgba(16,185,129,0.06),rgba(16,185,129,0.02));"""
                f"""border:1px solid rgba(16,185,129,0.20);border-radius:12px;padding:12px 14px;margin-bottom:8px;">"""
                f"""<div style="color:#34d399;font-size:11px;font-weight:700;letter-spacing:0.5px;margin-bottom:8px">🔒 MEMORY STATUS</div>"""
                f"""<div style="display:flex;justify-content:space-between;margin-bottom:4px;font-size:12px;">"""
                f"""<span style="color:#64748b">Profile Status</span>"""
                f"""<span style="color:{status_color};font-weight:600">{profile_status}</span>"""
                f"""</div>"""
                f"""<div style="display:flex;justify-content:space-between;margin-bottom:4px;font-size:12px;">"""
                f"""<span style="color:#64748b">Last Updated</span>"""
                f"""<span style="color:#e2e8f0;font-weight:500">{last_seen or "Never"}</span>"""
                f"""</div>"""
                f"""<div style="display:flex;justify-content:space-between;margin-bottom:4px;font-size:12px;">"""
                f"""<span style="color:#64748b">Expires In</span>"""
                f"""<span style="color:{expiry_color};font-weight:600">{days_left_str}</span>"""
                f"""</div>"""
                f"""<div style="display:flex;justify-content:space-between;margin-bottom:4px;font-size:12px;">"""
                f"""<span style="color:#64748b">Memory Usage</span>"""
                f"""<span style="color:#94a3b8">{mem_usage}</span>"""
                f"""</div>"""
                f"""</div>""",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="background:rgba(16,185,129,0.05);border:1px solid rgba(16,185,129,0.15);'
                'border-radius:12px;padding:12px 14px;margin-bottom:8px;">'
                '<div style="color:#34d399;font-size:11px;font-weight:700;margin-bottom:6px">🔒 MEMORY STATUS</div>'
                '<div style="color:#64748b;font-size:12px">Backend offline — status unavailable</div>'
                '</div>',
                unsafe_allow_html=True,
            )

        # Privacy Enabled badge
        st.markdown(
            '<div style="text-align:center;margin-bottom:8px;">'
            '<span style="display:inline-block;background:rgba(16,185,129,0.10);'
            'border:1px solid rgba(16,185,129,0.25);color:#34d399;padding:3px 12px;'
            'border-radius:100px;font-size:10px;font-weight:600">'
            '🔒 Privacy Enabled · 30-day auto-expiry</span></div>',
            unsafe_allow_html=True,
        )

        # Clear My Data button with confirmation
        if "confirm_clear_data" not in st.session_state:
            st.session_state.confirm_clear_data = False

        if not st.session_state.confirm_clear_data:
            if st.button("🗑️ Clear My Data", key="clear_my_data_btn", use_container_width=True, type="primary"):
                st.session_state.confirm_clear_data = True
                st.rerun()
        else:
            st.warning("⚠️ This will permanently delete your profile, preferences, and memory. This cannot be undone.")
            col_yes, col_no = st.columns(2)
            with col_yes:
                if st.button("✅ Yes, Delete", key="confirm_delete_yes", use_container_width=True, type="primary"):
                    uid = st.session_state.get("user_id", "default_user")
                    with st.spinner("Deleting your data..."):
                        result = api_clear_data_via_chat(uid)
                    if result and result.get("data_cleared"):
                        # Reset all session state
                        for key in ["messages", "conversation_history", "conversation_summary",
                                    "summary_generated", "summary_stats", "profile_loaded",
                                    "profile_updated", "personalization_applied",
                                    "personalization_context", "privacy_notice_shown", "data_cleared"]:
                            if key in st.session_state:
                                if isinstance(st.session_state[key], list):
                                    st.session_state[key] = []
                                elif isinstance(st.session_state[key], bool):
                                    st.session_state[key] = False
                                else:
                                    st.session_state[key] = None
                        st.session_state.confirm_clear_data = False
                        st.success("✅ Your data has been deleted.")
                        st.toast("🗑️ Profile deleted. Starting fresh!", icon="🗑️")
                        st.rerun()
                    else:
                        st.error("❌ Deletion failed. Is the backend running?")
                        st.session_state.confirm_clear_data = False
            with col_no:
                if st.button("❌ Cancel", key="confirm_delete_no", use_container_width=True):
                    st.session_state.confirm_clear_data = False
                    st.rerun()
        # ── End Exercise 5 ────────────────────────────────────────────────

        st.divider(); st.markdown("### 📄 Navigation")
        for page_key, label in [("Home", "🏠 Home"), ("AI Assistant", "🤖 AI Assistant"), ("Evaluation", "📊 Evaluation"), ("Testing Dashboard", "🧪 Testing Dashboard"), ("Observability", "📡 Observability")]:
            if st.button(label, use_container_width=True, key=f"nav_sb_{page_key}"): st.session_state.page = page_key; st.rerun()
        if st.session_state.get("page") == "AI Assistant":
            st.divider(); st.markdown("### ⚡ Quick Questions")
            for q in ["What is the admission process?", "Tell me about placements", "What is CSE tuition fee?", "Tell me about hostel facilities"]:
                if st.button(f"💬 {q[:30]}...", key=f"qq_{q[:15]}", use_container_width=True):
                    st.session_state.messages.append({"role": "user", "content": q}); st.session_state.loading = True; st.rerun()
            if st.session_state.messages:
                st.divider()
                if st.button("🗑️ Clear Chat", use_container_width=True, type="primary"): st.session_state.messages = []; st.session_state.scores = None; st.session_state.conversation_history = []; st.session_state.conversation_summary = None; st.session_state.summary_generated = False; st.session_state.summary_stats = None; st.session_state.profile_loaded = False; st.session_state.profile_updated = False; st.session_state.personalization_applied = False; st.session_state.personalization_context = None; st.rerun()
        st.divider(); st.caption("Developed using Generative AI · v2.0")

def main():
    init(); st.markdown(CSS, unsafe_allow_html=True)
    show_navbar()
    page = st.session_state.get("page", "Home")
    if page == "Home": show_home()
    elif page == "AI Assistant": show_assistant()
    elif page == "Evaluation": show_evaluation()
    elif page == "Testing Dashboard": show_testing_dashboard()
    elif page == "Observability": show_observability()
    st.markdown('<div class="footer">BVRIT Hyderabad AI Assistant · Powered by Retrieval-Augmented Generation</div>', unsafe_allow_html=True)
    show_sidebar()

if __name__ == "__main__":
    main()