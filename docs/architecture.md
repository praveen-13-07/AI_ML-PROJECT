# DermaAI System Architecture

## 1. Overview

**DermaAI** is a full-stack AI, Machine Learning, Deep Learning, Computer Vision, and Generative AI skincare application. It analyzes user-uploaded facial images for visible cosmetic skin characteristics, combines observations with a user questionnaire to estimate a skin profile, generates personalized skincare routines and product recommendations, and provides a safety-constrained conversational skincare assistant.

> [!IMPORTANT]
> **Cosmetic Guidance Only — Not Medical Diagnosis**
> DermaAI provides cosmetic skincare analysis and general educational guidance. It does **not** diagnose skin diseases, prescribe medications, or replace evaluation by a qualified dermatologist.

---

## 2. High-Level Architecture

```
+-------------------------------------------------------------------+
|                   Frontend (Streamlit UI)                         |
|  Landing | Auth | Dashboard | Upload | Results | Products | Chat  |
+---------------------------------+---------------------------------+
                                  | HTTP / REST (JSON + Multipart)
                                  v
+-------------------------------------------------------------------+
|                   Backend API (FastAPI)                           |
|  Auth Routes | Analysis Routes | Recommendation | Chat | History  |
+--------+--------------------+--------------------+----------------+
         |                    |                    |
         v                    v                    v
+----------------+   +--------------------+   +---------------------+
| CV & ML Engine |   | Recommendation     |   | AI Chatbot          |
| (OpenCV +      |   | Engine (Hybrid     |   | (LLM API + Context  |
|  PyTorch CNN / |   |  Rules + Filtering)|   |  + Safety Guard)    |
|  EfficientNet) |   |                    |   |                     |
+--------+-------+   +---------+----------+   +----------+----------+
         |                     |                         |
         +---------------------+-------------------------+
                               |
                               v
+-------------------------------------------------------------------+
|               Database Layer (SQLite + SQLAlchemy)                |
|  users | preferences | skin_analysis | concerns | products | chat |
+-------------------------------------------------------------------+
```

---

## 3. Separation of Concerns

Each major capability is isolated into its own Python package so the codebase remains modular, testable, and beginner-friendly:

| Module | Responsibility |
| :--- | :--- |
| `frontend/` | Streamlit multi-page user interface, image upload preview, dashboard cards, progress charts, and chat UI. Calls the FastAPI backend over HTTP; never contains API keys or ML weights. |
| `backend/` | FastAPI REST API endpoints, request/response validation (Pydantic), file upload handling, orchestration of CV/ML inference, recommendations, chat, and database persistence. |
| `ml/` | End-to-end machine learning pipeline: dataset inventory & preprocessing (`ml/data/`), EDA & experiment notebooks (`ml/notebooks/`), PyTorch model definitions & training (`ml/models/`), evaluation metrics & fairness checks (`ml/evaluation/`), inference & image quality validation (`ml/inference/`), and trained checkpoints (`ml/saved_models/`). |
| `recommendation/` | Hybrid rule-based + data-driven skincare routine builder, curated product catalog filtering (by budget, skin profile, concerns), and ingredient conflict/allergy exclusion. |
| `chatbot/` | Secure server-side LLM integration using analysis results and user preferences as context, ingredient explanations, routine generation, and strict medical-safety guardrails. |
| `database/` | SQLAlchemy ORM models, SQLite session management, and CRUD repository helpers for users, preferences, analyses, concerns, products, ingredients, chat history, and progress tracking. |
| `utils/` | Shared configuration loader (`.env`), logging setup, and reusable helper functions. |
| `tests/` | Automated unit and integration tests (`pytest`) covering every phase before moving forward. |
| `docs/` | Architecture specifications, dataset licenses & inventory, model evaluation reports, and limitations. |

---

## 4. Core Data Flows

1. **Image Validation & Skin Analysis Flow (Phases 2–4 & 6)**
   - User grants explicit facial-image processing consent and uploads a JPG/JPEG/PNG image in Streamlit.
   - FastAPI forwards the image to the CV quality gate (`ml/inference/`): checks format, resolution, blur (Laplacian variance), lighting (brightness/contrast), and face presence (OpenCV face detector). Images without a clearly detectable face or with severe blur/darkness are rejected with actionable feedback.
   - Validated images are passed only to **trained and evaluated** PyTorch models for supported skin characteristics (no fabricated predictions; unsupported parameters are explicitly marked unavailable).
   - Analysis results, confidence scores (where calibrated), limitations, and optional user questionnaire answers are saved to SQLite.

2. **Recommendation Flow (Phase 5)**
   - Combines estimated skin profile (questionnaire + validated image observations), detected concerns, declared allergies/sensitivities, and budget range.
   - Generates morning and evening routines (cleanser, moisturizer, sunscreen, targeted serum/night care) from a curated, transparent product and ingredient catalog, explaining why each category is suggested and excluding allergens.

3. **Conversational Assistant Flow (Phase 6)**
   - User asks a question in Streamlit -> FastAPI `/chat` endpoint loads recent analysis context, preferences, and conversation history from SQLite -> passes structured prompt + safety rules to the LLM API using server-side `.env` credentials -> stores and returns the grounded response.

---

## 5. Privacy, Security & Scientific Honesty Principles

- **Explicit Consent & Deletion:** Facial images are only stored with explicit user consent and can be deleted on demand.
- **No Exposed Secrets:** All LLM keys and environment secrets remain in `.env` on the backend.
- **No Fake ML Outputs:** Untrained models are never presented as active predictors; model metrics, class imbalance, and skin-tone group performance are measured on held-out test splits with zero subject/person data leakage.
- **Lighting Consistency Warning:** Progress comparisons warn users that lighting or camera differences can affect visual estimates.
