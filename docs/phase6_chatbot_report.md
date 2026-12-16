# Phase 6 Report — DermaAI Assistant (AI Chatbot)

## 1. Architecture Overview

```text
Streamlit Chat UI (frontend/chat_ui.py)
   │  HTTP + Bearer Token (never touches API keys or SQLite)
   v
FastAPI Chat Routes (backend/routes/chat.py)
   │
   v
DermaAIAssistant (chatbot/assistant.py)
   ├── chatbot/safety.py          (Prompt-injection & medical-safety guardrails)
   ├── chatbot/context_builder.py (User profile, SCIN analysis, routines, catalog ingredients)
   ├── chatbot/llm_client.py      (OpenAI / Gemini / OpenAI-compatible REST client via httpx)
   └── database/crud.py           (Reads/persists `chat_history` scoped to user_id)
```

---

## 2. Module Explanations (Beginner-Friendly)

- [chatbot/safety.py](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/chatbot/safety.py):
  - `SYSTEM_SAFETY_PROMPT`: Instructs the LLM to stay strictly cosmetic/educational, never diagnose diseases or prescribe drugs, never guess oily/dry skin from SCIN images, and never recommend declared allergens.
  - `inspect_user_prompt_safety()`: Scans incoming messages for prompt-injection phrases, diagnosis/prescription requests, and severe symptoms (bleeding, blistering, severe pain).
  - `apply_output_safety_guardrails()`: Ensures a dermatologist referral notice is attached for medical/severe queries and adds an allergy reminder if a declared allergen name appears in the reply.
- [chatbot/context_builder.py](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/chatbot/context_builder.py):
  - `build_user_skincare_context()`: Fetches ONLY the signed-in user's preferences, questionnaire estimate, latest `SkinAnalysis`, recommendations, AM/PM `RoutineItem`s, and relevant curated `Ingredient` profiles from SQLite. Marks missing items explicitly (`UNAVAILABLE`).
- [chatbot/llm_client.py](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/chatbot/llm_client.py):
  - `LLMClient`: Reads `LLM_PROVIDER`, `LLM_MODEL`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `LLM_BASE_URL`, and `LLM_TIMEOUT_SECONDS` from `.env` via `utils/config.py`. Raises `LLMConfigError` (`503`) if no valid key is configured and `LLMProviderError` (`429`/`502`/`504`) on rate limits, auth failures, or timeouts.
- [chatbot/assistant.py](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/chatbot/assistant.py):
  - `DermaAIAssistant.reply()`: Coordinates context retrieval, recent `chat_history` windowing (last 10 turns), LLM call, output safety checks, and persisting both `user` and `assistant` turns in SQLite.
- [frontend/chat_ui.py](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/frontend/chat_ui.py):
  - Renders the Streamlit chat bubbles, loading spinner, suggested question buttons, New Chat / Clear Saved History controls, and sidebar auth integration in [frontend/app.py](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/frontend/app.py).

---

## 3. Environment Setup & LLM Provider Configuration

Configure your backend `.env` file (never expose keys in `frontend/`):

**Option A — OpenAI (default):**
```env
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
OPENAI_API_KEY=sk-...
```

**Option B — Google Gemini:**
```env
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.0-flash
GEMINI_API_KEY=AIza...
```

**Option C — OpenAI-Compatible Endpoint (e.g., local Ollama / Groq / OpenRouter):**
```env
LLM_PROVIDER=openai_compatible
LLM_MODEL=llama-3.1-8b-instant
LLM_BASE_URL=https://api.groq.com/openai/v1/chat/completions
OPENAI_API_KEY=gsk_...
```

---

## 4. API Endpoints

- `POST /api/chat` (Bearer auth) — Accepts `{"message": "...", "analysis_id": null}` and returns the grounded reply, provider/model used, `analysis_id_used`, `safety_flags`, and cosmetic disclaimer.
- `GET /api/chat/history` (Bearer auth) — Returns the user's chronological conversation history from `chat_history`.
- `DELETE /api/chat/history` (Bearer auth) — Clears all saved chat messages for the authenticated user.
- `GET /api/chat/suggestions` (Optional auth) — Returns 6 suggested questions (personalized to the user's analysis, allergies, and routines when signed in).

---

## 5. Known Limitations

- **API Key Required for Live LLM Calls:** `.env` currently ships with placeholder keys (`your_openai_api_key_here`). Until you add a valid `OPENAI_API_KEY` or `GEMINI_API_KEY` in `.env`, `POST /api/chat` intentionally returns HTTP `503` instead of fabricating fake AI replies.
- **Cosmetic Scope Only:** DermaAI Assistant cannot diagnose skin diseases, interpret clinical lesions, or prescribe treatments.
