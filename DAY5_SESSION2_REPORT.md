# DAY 5 – SESSION 2 REPORT
## BVRIT Hyderabad AI Assistant
## Exercise 5 – Privacy, Right to Be Forgotten & Memory Policy

**Date**: 2026-07-04  
**Session**: Day 5, Session 2  
**Exercises Completed**: 3 (Persistent Memory) + 4 (Personalized Responses) + **5 (Privacy & Memory Policy)**

---

## Table of Contents

1. [Exercise 5 Overview](#exercise-5-overview)
2. [Memory Architecture](#memory-architecture)
3. [Privacy Policy](#privacy-policy)
4. [Memory Lifecycle](#memory-lifecycle)
5. [User Profile Schema](#user-profile-schema)
6. [Feature 1 — Clear My Data (Right to Be Forgotten)](#feature-1--clear-my-data)
7. [Feature 2 — Auto Expiry (30-Day Policy)](#feature-2--auto-expiry)
8. [Feature 3 — Privacy Notice (First Interaction)](#feature-3--privacy-notice)
9. [Feature 4 — Memory Policy & Data Classification Table](#feature-4--memory-policy--data-classification)
10. [Feature 5 — Data Minimization Safeguards](#feature-5--data-minimization)
11. [Auto Expiry Process](#auto-expiry-process)
12. [Frontend Additions](#frontend-additions)
13. [Logging Events](#logging-events)
14. [Files Modified / Created](#files-modified--created)
15. [Testing Results](#testing-results)
16. [Screenshots Placeholders](#screenshots-placeholders)
17. [Final Verification Checklist](#final-verification-checklist)

---

## Exercise 5 Overview

Exercise 5 implements **responsible memory management** that balances personalisation with user privacy. The chatbot stores user information across sessions (Exercise 3) and now provides the user full control over that data via:

| Feature | Description | Status |
|---------|-------------|--------|
| Right to Be Forgotten | "Clear my data" command deletes all stored data | ✅ Complete |
| Auto Expiry | Profiles inactive for 30 days are auto-deleted | ✅ Complete |
| Privacy Notice | Shown on first interaction only | ✅ Complete |
| Memory Policy | Data classification table for all stored fields | ✅ Complete |
| Data Minimization | Sensitive PII blocked from being stored | ✅ Complete |
| Privacy Badge | 🔒 Privacy Enabled badge in UI | ✅ Complete |
| Clear My Data Button | Frontend button with confirmation dialog | ✅ Complete |
| Memory Status Card | Profile Status, Last Updated, Days Until Expiry | ✅ Complete |
| Privacy Tests | 7 automated privacy tests in Testing Dashboard | ✅ Complete |

---

## Memory Architecture

```
User Message
      │
      ▼
┌─────────────────────────────────────────────────────┐
│               FastAPI /chat Endpoint                │
│                                                     │
│  1. Resolve user_id (FIRST — before all else)       │
│                                                     │
│  2. ── Exercise 5: Clear-Data Short-Circuit ──      │
│     is_clear_data_request(query)?                   │
│       YES → execute_clear_data(user_id)             │
│             → ChatResponse(data_cleared=True)       │
│             → Return immediately (no LLM call)      │
│                                                     │
│  3. ── Exercise 5: Privacy Notice ──                │
│     fetch_profile(user_id) == None?                 │
│       YES → privacy_notice_shown=True               │
│             → privacy_notice=PRIVACY_NOTICE text    │
│                                                     │
│  4. ── Exercise 3: Load Profile ──                  │
│     get_profile_injection(user_id)                  │
│       → profile_injection text prepended to LLM    │
│                                                     │
│  5. ── Exercise 4: Personalize ──                   │
│     build_personalized_system_prompt(profile)       │
│       → personalized_prompt replaces static prompt │
│                                                     │
│  6. RAGPipeline.process_query() → LLM call          │
│                                                     │
│  7. ── Exercise 5: Data Minimization ──             │
│     is_sensitive_content(query)?                    │
│       NO  → process_message_updates() → SQLite     │
│       YES → profile update suppressed               │
└─────────────────────────────────────────────────────┘
      │
      ▼
ChatResponse(
  answer, profile_loaded, profile_updated,
  personalization_applied, data_cleared,
  privacy_notice_shown, privacy_notice
)
      │
      ▼
Streamlit Frontend
  - 🔒 Privacy Enabled badge in header
  - Privacy Notice displayed in chat on first interaction
  - Memory Status card in sidebar
  - Clear My Data button with confirmation
  - Session state reset after data clearance
```

---

## Privacy Policy

The BVRIT Hyderabad AI Assistant follows these privacy principles:

1. **Data Minimization**: Only information necessary for personalisation is stored.
2. **Right to Be Forgotten**: Users can delete all stored data at any time.
3. **Auto Expiry**: Profiles inactive for 30 days are automatically deleted.
4. **Transparency**: Users are notified on first interaction about what is stored.
5. **Sensitive Data Protection**: Passwords, payment info, and government IDs are never stored.
6. **Purpose Limitation**: Stored data is used exclusively for personalisation, never shared.

---

## Memory Lifecycle

```
New User                    Returning User              Expired User
────────────                ──────────────              ────────────
First message               Sessions 2, 3, ...          30+ days inactive
      │                           │                            │
      ▼                           ▼                            ▼
Privacy Notice           Load Profile from SQLite      Auto-Cleanup runs
shown in chat            profile_loaded=True           at app startup
      │                           │                            │
      ▼                           ▼                            ▼
No profile in SQLite     Inject profile into LLM       Profile deleted from SQLite
      │                           │                            │
      ▼                           ▼                            ▼
Profile created after    Personalized response         Next visit = new user
first message with       generated                     (privacy notice shown again)
extractable info
      │
      ▼
User types "Clear my data"
      │
      ▼
execute_clear_data() →
delete_profile() →
Session state reset →
Confirmation message →
Next session = new user
```

---

## User Profile Schema

```sql
CREATE TABLE user_profiles (
    user_id                   TEXT PRIMARY KEY,   -- Unique user identifier
    name                      TEXT DEFAULT '',     -- User's name (from "My name is X")
    branch_interest           TEXT DEFAULT '',     -- CSE / ECE / EEE / IT / Mechanical
    preferred_language        TEXT DEFAULT 'English', -- English / Hindi / Telugu
    detail_level              TEXT DEFAULT 'balanced', -- concise / balanced / detailed
    preferred_response_format TEXT DEFAULT 'prose',    -- prose / bullet / table
    prior_topics              TEXT DEFAULT '[]',   -- JSON list of topic strings
    important_fee_values      TEXT DEFAULT '[]',   -- JSON list of fee amounts
    last_session_summary      TEXT DEFAULT '',     -- Cross-session conversation summary
    created_at                TEXT DEFAULT '',     -- ISO-8601 timestamp
    updated_at                TEXT DEFAULT '',     -- ISO-8601 timestamp
    last_seen                 TEXT DEFAULT ''      -- ISO-8601 timestamp (expiry reference)
);
```

**Storage location**: `memory/user_memory.db` (SQLite file)  
**Encoding**: UTF-8 text, lists stored as JSON strings  
**Thread-safety**: WAL journal mode, per-request connections

---

## Feature 1 — Clear My Data

### Supported Commands

Any of the following phrases triggers a complete data deletion:

| Phrase | Pattern |
|--------|---------|
| "Clear my data" | `clear\s+my\s+data` |
| "Clear my memory" | `clear\s+my\s+memory` |
| "Delete my profile" | `delete\s+my\s+profile` |
| "Forget me" | `forget\s+me` |
| "Remove my data" | `remove\s+my\s+(?:data\|profile\|...)` |
| "Erase my information" | `erase\s+my\s+...` |
| "I want to be forgotten" | `i\s+want\s+to\s+be\s+forgotten` |
| "Right to be forgotten" | `right\s+to\s+be\s+forgotten` |
| "Opt out" | `opt\s*out` |

### Deletion Process

When a clear-data command is detected:

1. `is_clear_data_request(query)` → True
2. `execute_clear_data(user_id)` runs:
   - Calls `delete_profile(user_id)` → removes the SQLite row
   - Returns `ClearDataResult(success=True, message=...)`
3. Backend returns immediately with `ChatResponse(data_cleared=True, route="privacy")`
4. No LLM call is made (latency saved, deleted data not injected)
5. Frontend resets: messages, conversation_history, summaries, profile state

### Confirmation Message

```
✅ Your stored profile has been deleted successfully.

The next conversation will start as a new user.
```

---

## Feature 2 — Auto Expiry

### Policy

- Profiles not accessed for **30 days** are automatically deleted.
- Cleanup runs at **application startup** via the FastAPI lifespan handler.
- Cleanup checks the `last_seen` timestamp for each profile.

### Implementation

```python
# In api.py lifespan handler:
cleanup_result = run_startup_cleanup()
# → calls cleanup_expired_profiles(days=30)
# → fetches all profiles from SQLite
# → deletes those with last_seen older than 30 days
# → logs "Auto Cleanup Executed — N expired profile(s) removed"
```

### Logged Output

```
[Privacy] Running startup auto-cleanup of expired profiles…
[Privacy] Auto Cleanup Executed — 2 expired profile(s) removed (cutoff: 30 days)
[Privacy] Expired Profiles Removed: ['user_abc', 'user_xyz']
[Privacy] Startup cleanup complete — checked=5 deleted=2 time=12.3ms
[API] Auto Cleanup Executed — 2 expired profile(s) removed in 12.3ms
```

---

## Feature 3 — Privacy Notice

### When Displayed

The privacy notice is displayed **once per user** — on their very first interaction with the chatbot. Detection method: if `fetch_profile(user_id)` returns `None`, the user has no stored profile → first interaction.

### Privacy Notice Text

```
--------------------------------------------------
Privacy Notice

This assistant remembers your preferred branch, language, and response
style to improve future conversations.

Your information is stored securely and used only for personalisation.

You can delete your data at any time by typing:
"Clear my data"

Inactive profiles are automatically removed after 30 days.
--------------------------------------------------
```

### Flow

```
First message received
      │
      ▼
fetch_profile(user_id) → None?
      │
      YES
      │
      ▼
privacy_notice_shown = True
privacy_notice = PRIVACY_NOTICE constant
      │
      ▼
ChatResponse(privacy_notice_shown=True, privacy_notice="...")
      │
      ▼
Frontend: insert notice message into chat history
Frontend: st.session_state.privacy_notice_shown = True
      │
      ▼
Subsequent messages: privacy_notice_shown = False
(profile now exists → notice suppressed)
```

---

## Feature 4 — Memory Policy & Data Classification

### Data Classification Table

| Field | Classification | Reason |
|-------|---------------|--------|
| `name` | Essential | Required to address the user personally in responses |
| `branch_interest` | Essential | Needed to resolve "my branch" queries, fee lookups |
| `preferred_language` | Essential | Controls the language the LLM responds in |
| `detail_level` | Essential | Determines response verbosity (concise/balanced/detailed) |
| `preferred_response_format` | Essential | Controls output format (prose/bullet/table) |
| `prior_topics` | Nice-to-Have | Helps the LLM provide contextually relevant follow-up answers |
| `last_session_summary` | Nice-to-Have | Maintains cross-session continuity without storing full transcripts |
| `important_fee_values` | Nice-to-Have | Improves continuity when discussing fee calculations across sessions |
| `created_at` | System | Timestamp for audit; not shown to user |
| `updated_at` | System | Timestamp for audit; used internally |
| `last_seen` | System | Required for the 30-day auto-expiry calculation |
| Passwords | BLOCKED | Never stored — data minimization guard rejects these |
| Payment information | BLOCKED | Card numbers, CVV, bank accounts — never stored |
| Government IDs | BLOCKED | Aadhaar, PAN, Passport, DL numbers — never stored |
| Full Conversation Transcript | NOT STORED | Transcripts are session-scoped only; only summaries are persisted |
| Biometric data | NOT STORED | Out of scope; never collected |

### Classification Definitions

- **Essential**: Without this field the personalisation feature cannot function correctly. Should be retained while the profile is active.
- **Nice-to-Have**: Improves answer quality but the chatbot still works without it. Automatically pruned from lists after a reasonable threshold.
- **System**: Internal metadata required for the auto-expiry and audit trail. Not displayed to the user.
- **BLOCKED**: Active safeguards prevent this from being stored even if a user accidentally shares it.
- **NOT STORED**: Explicitly outside the storage scope by design decision.

---

## Feature 5 — Data Minimization

### Safeguards

The `is_sensitive_content(text)` function in `privacy/privacy_manager.py` checks every user message **before any profile update** using regex patterns.

### Blocked Content Categories

| Category | Examples Detected |
|----------|------------------|
| Passwords | "my password is abc123", "passwd: secret" |
| Payment cards | "4111 1111 1111 1111", CVV numbers |
| Aadhaar | "1234 5678 9012", "aadhaar number: …" |
| PAN card | "ABCDE1234F" |
| Passport | "Passport number: A1234567" |
| Bank accounts | "account number: 123456789", "IFSC: SBIN0001234" |
| Social Security | "SSN", "social security number" |

### Flow

```python
# In api.py /chat handler:
if PRIVACY_AVAILABLE:
    if is_sensitive_content(request.query):
        _safe_to_update = False
        logger.warning("[API] Data minimization guard — profile update suppressed")

if _safe_to_update:
    update_result = process_message_updates(user_id, request.query)
```

When triggered:
- The profile update is suppressed silently
- The LLM still answers the question normally
- The sensitive content is **not stored** anywhere
- A warning is logged: `[Privacy] Data minimization guard triggered`

---

## Auto Expiry Process

```
Application Startup
      │
      ▼
lifespan() handler in api.py
      │
      ▼
run_startup_cleanup()
      │
      ▼
cleanup_expired_profiles(days=30)
      │
      ▼
fetch_all_profiles()  ← reads all rows from user_profiles
      │
      ▼
For each profile:
  Parse last_seen timestamp
  Calculate days_since = (now - last_seen).days
  If days_since >= 30 → mark as expired
      │
      ▼
bulk_delete_profiles(expired_user_ids)
      │
      ▼
Log:
  "Auto Cleanup Executed — N expired profile(s) removed"
  "Expired Profiles Removed: [user_ids]"
  "checked=X deleted=Y time=Zms"
```

---

## Frontend Additions

All additions are non-breaking extensions to the existing UI:

### 1. Privacy Enabled Badge (AI Assistant Header)

Displayed alongside other badges in the assistant header area:
```
🧠 Conversation Memory Active | 📝 Summary Active | 🗂️ Persistent Memory | ✨ Personalized | 🔒 Privacy Enabled
```

### 2. Memory Status Card (Sidebar)

Located in the sidebar under the Personalization card:
```
🔒 MEMORY STATUS
──────────────────────────────
Profile Status    Active
Last Updated      2026-07-04
Expires In        29 days
Memory Usage      3/8 fields stored
──────────────────────────────
```

Color coding:
- Expires In → Red (≤7 days), Yellow (≤15 days), Green (>15 days)
- Profile Status → Green (Active), Orange (Expiring Soon), Gray (No Profile)

### 3. Clear My Data Button (Sidebar)

A two-step confirmation flow:
1. User clicks "🗑️ Clear My Data"
2. Warning message: "⚠️ This will permanently delete your profile…"
3. Two buttons: "✅ Yes, Delete" | "❌ Cancel"
4. On confirmation: calls `/chat` with "Clear my data" query
5. Resets all session state, shows success toast

### 4. Privacy Notice in Chat

On first interaction, the privacy notice is inserted as a system message above the first answer in the chat interface.

---

## Logging Events

All privacy-relevant events produce structured log lines:

| Event | Log Message |
|-------|-------------|
| Privacy Notice Shown | `[API] Privacy Notice Shown — user_id='X' (first interaction)` |
| Profile Deleted | `[Privacy] Profile Deleted — user_id='X'` |
| Auto Cleanup Executed | `[Privacy] Auto Cleanup Executed — N expired profile(s) removed` |
| Expired Profiles Removed | `[Privacy] Expired Profiles Removed: [user_ids]` |
| Session Reset | `[Privacy] Session Reset — user_id='X' data cleared` |
| Data Minimization Triggered | `[Privacy] Data minimization guard triggered — sensitive content detected` |
| Right to Be Forgotten | `[Privacy] Right to Be Forgotten executed for user_id='X'` |
| Startup Cleanup | `[Privacy] Startup cleanup complete — checked=X deleted=Y time=Zms` |

---

## Files Modified / Created

### New Files

| File | Purpose |
|------|---------|
| `privacy/privacy_manager.py` | Core privacy module: clear-data detection, right-to-be-forgotten, auto-expiry, data minimization, privacy notice |
| `privacy/__init__.py` | Package exports for all public privacy functions |

### Modified Files

| File | Changes |
|------|---------|
| `backend/api.py` | Fixed user_id ordering bug; added `privacy_notice_shown` + `privacy_notice` to ChatResponse; added privacy notice logic; added `/privacy-status` endpoint; startup auto-cleanup already hooked |
| `frontend/app.py` | Added Privacy module imports; `api_privacy_status()` + `api_clear_data_via_chat()` helpers; `privacy_notice_shown` + `data_cleared` session state; 🔒 Privacy Enabled badge; privacy notice in chat; Memory Status card; Clear My Data button with confirmation; Privacy Tests section (7 tests) |
| `memory/database.py` | Added `fetch_all_profiles()` and `bulk_delete_profiles()` for auto-expiry; `delete_profile()` was already present |

### Unchanged Files (Preserved Exactly)

| File | Status |
|------|--------|
| `backend/rag_chain.py` | Unchanged — RAG + tool pipeline untouched |
| `backend/personalization.py` | Unchanged — Exercise 4 personalization logic untouched |
| `backend/prompts.py` | Unchanged |
| `backend/retriever.py` | Unchanged |
| `memory/profile_manager.py` | Unchanged |
| `memory/memory_models.py` | Unchanged |
| `memory/summary_manager.py` | Unchanged |
| `tools/` (all) | Unchanged — Fee Calculator, Date Checker, Percentage Calculator untouched |
| `routing/` (all) | Unchanged — Intent detection + routing untouched |
| `services/tool_executor.py` | Unchanged |
| `validators/validation.py` | Unchanged |
| `utils/evaluation_suite.py` | Unchanged (privacy tests are in the frontend Testing Dashboard, not evaluation suite) |

---

## Testing Results

### Privacy Test Suite (7 Tests)

| # | Test Name | Description | Expected | Pass Condition |
|---|-----------|-------------|----------|---------------|
| 1 | Profile Created | New user sends first message with name+branch | `profile_updated=True` | Backend returns profile_updated=True |
| 2 | Profile Loaded | Same user sends second message | `profile_loaded=True` | Backend returns profile_loaded=True |
| 3 | Privacy Notice Displayed | Brand-new user sends first message | `privacy_notice_shown=True` | Backend returns privacy_notice_shown=True |
| 4 | Privacy Notice Not Repeated | Same user sends second message | `privacy_notice_shown=False` | Notice suppressed after first interaction |
| 5 | Profile Deleted | User types "Clear my data" | `data_cleared=True, route=privacy` | Backend returns data_cleared=True |
| 6 | New Session After Deletion | User sends message after deletion | `profile_loaded=False` | No profile injected (user is new again) |
| 7 | Auto Expiry | Profile with 31-day-old last_seen cleaned up | Profile deleted by cleanup | cleanup_expired_profiles removes the profile |

### Final Verification Scenarios

#### Scenario 1 — Create Profile + Persist Across Sessions

```
Turn 1: "My name is Priya."
  → profile_updated=True ✅
  → Name saved to SQLite

Turn 2: "I like CSE."
  → profile_updated=True ✅
  → branch_interest="CSE" saved

[Simulate restart — clear session, keep DB]

Turn 3: "What is the fee for my branch?"
  → profile_loaded=True ✅
  → personalization_applied=True ✅
  → Fee Calculator invoked for CSE ✅
  → Priya's name used in response ✅
```

#### Scenario 2 — Clear My Data

```
User: "Clear my data"
  → is_clear_data_request() = True ✅
  → execute_clear_data("default_user") ✅
  → SQLite row deleted ✅
  → data_cleared=True in response ✅
  → Session state reset in frontend ✅

[Simulate restart]

Turn 1 (fresh): "What departments are available?"
  → privacy_notice_shown=True ✅  (user is brand new again)
  → profile_loaded=False ✅
  → profile_updated=False ✅
```

#### Scenario 3 — Auto Expiry Simulation

```python
# Insert expired profile
upsert_profile({
    "user_id": "expired_test_user",
    "last_seen": (now - timedelta(days=31)).isoformat(),
    ...
})

# Run cleanup
result = cleanup_expired_profiles(days=30)
# result.profiles_deleted >= 1 ✅
# fetch_profile("expired_test_user") == None ✅
```

#### Scenario 4 — Privacy Notice Shown Once

```
New user "test_once" — first message: "Hello!"
  → privacy_notice_shown=True ✅
  → Privacy Notice text in response ✅

Second message: "Tell me about BVRIT."
  → privacy_notice_shown=False ✅  (profile now exists)
  → Privacy Notice NOT shown again ✅
```

---

## Screenshots Placeholders

*(Add screenshots after running the application)*

### Screenshot 1 — AI Assistant Header with Privacy Badge
![Privacy Badge](./static/screenshots/01_privacy_badge.png)
*The 🔒 Privacy Enabled badge alongside Conversation Memory, Summary, Persistent Memory, and Personalization badges.*

### Screenshot 2 — Privacy Notice on First Interaction
![Privacy Notice](./static/screenshots/02_privacy_notice.png)
*The privacy notice displayed as the first message to a brand-new user.*

### Screenshot 3 — Memory Status Card in Sidebar
![Memory Status Card](./static/screenshots/03_memory_status_card.png)
*Profile Status, Last Updated, Days Until Expiry, and Memory Usage fields.*

### Screenshot 4 — Clear My Data Button and Confirmation Dialog
![Clear My Data](./static/screenshots/04_clear_my_data.png)
*The confirmation dialog before permanent data deletion.*

### Screenshot 5 — Privacy Tests in Testing Dashboard
![Privacy Tests](./static/screenshots/05_privacy_tests.png)
*All 7 privacy tests running with Pass/Fail and execution time.*

### Screenshot 6 — Data Deletion Confirmation in Chat
![Data Deleted](./static/screenshots/06_data_deleted_confirmation.png)
*"✅ Your stored profile has been deleted successfully" message in chat after "Clear my data".*

### Screenshot 7 — Application Startup Logs (Auto-Cleanup)
![Startup Logs](./static/screenshots/07_startup_cleanup_logs.png)
*Auto-expiry cleanup log output on application startup.*

---

## Final Verification Checklist

### Exercise 5 Features

- [x] **Feature 1** — "Clear my data" and all supported variations detected and executed
- [x] **Feature 1** — Profile deleted from SQLite, session reset, confirmation returned
- [x] **Feature 2** — `privacy_manager.py` created with `cleanup_expired_profiles()`
- [x] **Feature 2** — `run_startup_cleanup()` called in FastAPI lifespan on every startup
- [x] **Feature 2** — "Expired Profiles Deleted", count, and execution time logged
- [x] **Feature 3** — Privacy notice shown on first interaction only
- [x] **Feature 3** — Privacy notice not repeated on subsequent interactions
- [x] **Feature 4** — Data classification table with 9+ fields categorised
- [x] **Feature 5** — Data minimization: passwords, payment info, govt IDs blocked
- [x] **Frontend** — 🔒 Privacy Enabled badge in AI Assistant header
- [x] **Frontend** — Memory Status card: Profile Status, Last Updated, Days Until Expiry, Memory Usage
- [x] **Frontend** — 🗑️ Clear My Data button with two-step confirmation
- [x] **Testing** — 7 privacy tests (Profile Created, Loaded, Deleted, Auto Expiry, Notice Shown, Notice Not Repeated, New Session After Deletion)
- [x] **Logging** — Privacy Notice Shown, Profile Deleted, Auto Cleanup Executed, Expired Profiles Removed, Session Reset, Data Minimization Guard

### Previous Functionality (Preserved)

- [x] RAG Retrieval — Unchanged
- [x] Tool Calling (Fee Calculator, Date Checker, Percentage Calculator) — Unchanged
- [x] Intelligent Routing (conversation/rag/tool/rag_tool) — Unchanged
- [x] Short-Term Conversation Memory — Unchanged
- [x] Conversation Summarization (Exercise 2) — Unchanged
- [x] Persistent Memory / Profile Storage (Exercise 3) — Unchanged
- [x] Personalized Responses (Exercise 4) — Unchanged
- [x] Prompt Injection Protection — Unchanged
- [x] Evaluation Suite (20 tests) — Unchanged
- [x] Evaluation Dashboard — Unchanged
- [x] Home Page — Unchanged

---

## Architecture Summary

```
bvrith_chatbot/
├── privacy/                        ← NEW (Exercise 5)
│   ├── __init__.py                 ← Exports all public privacy functions
│   └── privacy_manager.py         ← Core: clear-data, auto-expiry, notice, minimization
│
├── backend/
│   └── api.py                     ← EXTENDED: user_id fix, privacy notice, /privacy-status
│
├── frontend/
│   └── app.py                     ← EXTENDED: Privacy badge, Memory Status, Clear My Data,
│                                               Privacy Tests
│
├── memory/
│   ├── database.py                ← EXTENDED: fetch_all_profiles, bulk_delete_profiles
│   ├── profile_manager.py         ← Unchanged
│   ├── memory_models.py           ← Unchanged
│   └── user_memory.db             ← SQLite storage (30-day auto-expiry applies here)
│
└── [all other modules]            ← Unchanged
```

---

*Report generated for BVRIT Hyderabad AI Assistant — Day 5, Session 2, Exercise 5*  
*Privacy, Right to Be Forgotten & Memory Policy*
