# Frontend Module (`frontend/`)

This package implements the **multi-page Streamlit** user interface for DermaAI
using a clean white, soft pastel pink, lavender, and subtle purple theme.

## Architecture
- `app.py`: Multi-page router (`st.navigation` + `st.Page`), sidebar authentication (`Login` / `Register` / `Log Out`), and session state management.
- `api_client.py`: Reusable `DermaAPIClient` HTTP service wrapping all FastAPI endpoints with `APIError` and 401 session-expiration handling.
- `components.py`: Shared CSS theme, cosmetic-only safety banner, metric cards, auth gate, SCIN bar chart, and historical progress chart.
- `chat_ui.py`: Reusable DermaAI Assistant chat UI component.
- `views/`: 10 modular page modules:
  1. `dashboard.py` — Welcome dashboard, profile/analysis/routine previews, quick navigation
  2. `skin_analysis.py` — Facial image upload, preview, consent toggle, quality gate & PyTorch inference
  3. `analysis_results.py` — SCIN attribute visualizations, explanations, and session comparisons
  4. `skin_profile.py` — 5-question skin survey, allergies, sensitivities, budget & complexity
  5. `recommendations.py` — Budget- & allergy-filtered product cards, rationales, and exclusions
  6. `skincare_routine.py` — AM & PM routines with compatibility checks and step editing
  7. `ingredient_explorer.py` — Searchable curated ingredient knowledge base
  8. `ai_chatbot.py` — Contextual DermaAI Assistant page
  9. `progress_tracker.py` — Date-filtered progress timeline & historical charts
  10. `settings.py` — Profile settings, consent toggle, image/analysis deletion, and logout

## Security Boundary
Frontend code reads only `DERMAAI_API_URL` (from environment variables or Streamlit secrets, defaulting to `http://127.0.0.1:8000` locally) and communicates strictly with FastAPI over HTTP. It never accesses SQLite directly or imports LLM/backend secrets.
