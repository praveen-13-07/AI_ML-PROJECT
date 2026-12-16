# DermaAI — Intelligent Skin Analysis and Personalized Skincare Recommendation System

DermaAI is a full-stack Python AI/ML, Deep Learning, Computer Vision, and Generative AI application built with **FastAPI**, **Streamlit**, **PyTorch**, **OpenCV**, **Scikit-learn**, and **SQLite (SQLAlchemy)**.

> **Disclaimer:** DermaAI is a cosmetic skincare exploration and educational tool. It does **not** provide medical diagnoses, prescribe treatments, or replace consultation with a qualified dermatologist.

---

## Project Structure

```text
AI_ML PROJECT/                 # DermaAI Project Root
├── main.py                    # Unified CLI launcher for backend, frontend, or setup checks
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variables template (copy to .env)
├── .gitignore                 # Git ignore rules
├── README.md                  # This file
├── frontend/                  # Streamlit web application & UI components
├── backend/                   # FastAPI REST API server & routes
├── ml/
│   ├── data/                  # Dataset loaders, inventories & preprocessing scripts
│   ├── notebooks/             # Exploratory Data Analysis (EDA) & experiment notebooks
│   ├── models/                # PyTorch CNN / MobileNetV3 / EfficientNet architectures & training
│   ├── evaluation/            # Model metrics, confusion matrices & fairness evaluation
│   ├── inference/             # Face detection, image quality gates & model inference pipelines
│   └── saved_models/          # Trained model checkpoints (.pt/.pth)
├── recommendation/            # Hybrid skincare routine & product recommendation engine
├── chatbot/                   # LLM-powered DermaAI Assistant & safety guardrails
├── database/                  # SQLite + SQLAlchemy ORM models and CRUD operations
├── utils/                     # Shared configuration, logging & helper utilities
├── tests/                     # Unit and integration tests (pytest)
└── docs/                      # Architecture, dataset licenses & evaluation reports
```

---

## Implementation Phases

1. **Phase 1 — Project Setup** *(Complete)*: Folder structure, architecture documentation, environment & dependency setup, starter FastAPI backend and Streamlit frontend.
2. **Phase 2 — Dataset Collection & EDA** *(Complete)*: License-verified Google SCIN Head-or-Neck dataset collection, quality/duplicate audit, `224x224` preprocessing, leakage-free `case_id` + `dHash` splits, and EDA notebooks.
3. **Phase 3 — Machine Learning & Deep Learning** *(Complete)*: Custom CNN baseline, MobileNetV3-Large, and EfficientNet-B0 multi-label training on RTX 3050 GPU, test & skin-tone subgroup evaluation (`mobilenet_v3_large` selected on validation).
4. **Phase 4 — Backend Development & SQLite Persistence** *(Complete)*: FastAPI REST API, salted PBKDF2 auth & signed Bearer tokens, CV image quality gate, real PyTorch inference, and 9-table SQLite schema.
5. **Phase 5 — Recommendation System** *(Complete)*: Curated 14-ingredient & 19-sample-product catalog, alias-aware allergy/budget filtering, deterministic ranking, and AM/PM routines (`product_ingredients`, `routine_items`).
6. **Phase 6 — AI Chatbot** *(Complete)*: Contextual **DermaAI Assistant** grounded in user SQLite records with prompt-injection & medical-safety guardrails.
7. **Phase 7 — Frontend Development** *(Complete)*: 10-page Streamlit UI (`st.navigation`) with shared pastel-pink/lavender theme, charts, and `DermaAPIClient`.
8. **Phase 8 — Integration & Testing** *(Complete)*: 40 automated unit & integration tests, startup/catalog performance optimizations, security audit, and full 15-step user journey verification.
9. **Phase 9 — Documentation & Deployment** *(Complete)*: Full technical report, methodology, model evaluation, API reference, user guide, deployment guide, troubleshooting, requirements, and Mermaid diagrams.

---

## Documentation Index

- [Project Report](docs/PROJECT_REPORT.md) — Introduction, objectives, features, scope, and limitations
- [Methodology](docs/METHODOLOGY.md) — End-to-end architecture, dataset selection, preprocessing, ML, recommendations, and chatbot design
- [Model Evaluation](docs/MODEL_EVALUATION.md) — Training runs, held-out test metrics, skin-tone fairness, and confusion matrices
- [API Documentation](docs/API_DOCUMENTATION.md) — All 23 OpenAPI paths, examples, and error codes
- [User Guide](docs/USER_GUIDE.md) — Step-by-step walkthrough of all 10 Streamlit pages
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md) — Verified local setup and cloud deployment architecture notes
- [Troubleshooting](docs/TROUBLESHOOTING.md) — Common environment, image quality, and API fixes
- [Architecture Diagrams](docs/ARCHITECTURE_DIAGRAMS.md) — Mermaid system, sequence, ML pipeline, and ER diagrams
- [Requirements](docs/REQUIREMENTS.md) — Functional, security, hardware, and package requirements
- [Dataset Inventory](docs/dataset_inventory.md) — License verification and dataset catalog

---

## Installation & Setup

### 1. Environment Variables
Copy `.env.example` to `.env` and configure your local settings:
```powershell
Copy-Item .env.example .env
```

| Variable | Purpose | Default |
| :--- | :--- | :--- |
| `BACKEND_HOST` / `BACKEND_PORT` | FastAPI listen address and port | `127.0.0.1` / `8000` |
| `API_BASE_URL` | Public URL used by Streamlit to call FastAPI | `http://127.0.0.1:8000` |
| `DATABASE_URL` | SQLite connection string | `sqlite:///./dermaai.db` |
| `SECRET_KEY` | HMAC signing secret for Bearer tokens (change in production!) | `change_this_...` |
| `LLM_PROVIDER` | `openai`, `gemini`, or `openai_compatible` | `openai` |
| `LLM_MODEL` | Chat model name (e.g., `gpt-4o-mini`, `gemini-2.0-flash`) | `gpt-4o-mini` |
| `OPENAI_API_KEY` / `GEMINI_API_KEY` | Backend-only LLM credential (never exposed to frontend) | Placeholder |
| `LLM_BASE_URL` | Optional custom endpoint for OpenAI-compatible providers | Empty |
| `CONSENT_REQUIRED` | Require explicit consent before saving facial images | `true` |

### 2. Python Virtual Environment & Dependencies
Create and activate a virtual environment, then install the project dependencies:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Optional (recommended if you have an NVIDIA GPU): install CUDA-enabled PyTorch
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126

# Install remaining dependencies
pip install -r requirements.txt
```

---

## Backend Architecture (Phase 4)

```text
Client / Streamlit  ──(HTTPS/JSON + Multipart)──>  backend/app.py (FastAPI + Lifespan)
                                                        │
        ┌───────────────────────────────────────────────┼───────────────────────────────────────────┐
        v                                               v                                           v
backend/security.py                         ml/inference/quality_gate.py                  database/session.py
(PBKDF2-SHA256 + Signed Bearer)             (JPG/PNG, Size, Blur, Lighting, Face)         (SQLite + SQLAlchemy)
                                                        │                                           │
                                                        v                                           v
                                            ml/inference/predictor.py                     database/models.py & crud.py
                                            (MobileNetV3-Large @ 224x224 GPU/CPU)         (9 Relational Tables)
```

- **ML Inference Integration ([ml/inference/predictor.py](ml/inference/predictor.py)):** Loads `ml/saved_models/best_model_config.json` and `mobilenet_v3_large_best.pt` on startup, preprocesses images identically to Phase 3 validation (`224x224` RGB, ImageNet normalization), runs on CUDA GPU with CPU fallback, and returns multi-label probabilities for all 5 SCIN attributes (`textures_raised_or_bumpy`, `textures_rough_or_flaky`, `textures_flat`, `textures_fluid_filled`, `symptom_darkening`) with honest `calibrated: false` indicators and explicit unsupported-parameter disclosures.
- **Image Quality Gate ([ml/inference/quality_gate.py](ml/inference/quality_gate.py)):** Validates file extensions (`JPG`/`JPEG`/`PNG`), max upload size, Pillow integrity, resolution (`>= 64x64`), Laplacian sharpness, grayscale lighting range, and OpenCV Haar frontal face presence before inference.
- **Consent & Privacy:** Facial images are analyzed in memory and **never saved to disk** unless `consent_to_store_image=true` is explicitly submitted. Deleting an analysis via `DELETE /api/analysis/{analysis_id}` removes both the stored image file and cascading SQLite rows.

---

## SQLite Database Schema ([database/models.py](database/models.py))

All 9 tables use primary keys, foreign keys (`PRAGMA foreign_keys=ON`), cascade rules, and UTC timestamps:

1. `users`: `id`, `email`, `username`, `hashed_password`, `full_name`, `is_active`, `created_at`, `updated_at`
2. `user_preferences`: `id`, `user_id` (FK -> `users.id`), `skin_type_estimate`, `budget_range`, `allergies_json`, `sensitivities_json`, `preferred_routine_complexity`, `questionnaire_json`, `image_storage_consent`, `updated_at`
3. `skin_analysis`: `id`, `user_id` (FK), `model_name`, `model_version`, `consent_granted`, `image_stored`, `image_path`, `image_quality_json`, `summary_text`, `limitations_json`, `created_at`
4. `detected_skin_concerns`: `id`, `analysis_id` (FK -> `skin_analysis.id`), `concern_name`, `probability`, `threshold_used`, `is_detected`, `calibrated`, `notes`
5. `recommendations`: `id`, `user_id` (FK), `analysis_id` (FK nullable), `routine_type`, `category`, `title`, `rationale`, `ingredients_json`, `estimated_price_range`, `created_at`
6. `products`: `id`, `name`, `brand`, `category`, `price_usd`, `price_tier`, `suitable_skin_types_json`, `target_concerns_json`, `ingredients_json`, `notes`, `created_at`
7. `ingredients`: `id`, `name`, `purpose`, `benefits`, `cautions`, `compatible_concerns_json`, `avoid_combinations_json`, `created_at`
8. `chat_history`: `id`, `user_id` (FK), `analysis_id` (FK nullable), `role`, `message`, `created_at`
9. `progress_history`: `id`, `user_id` (FK), `analysis_id` (FK), `recorded_at`, `detected_count`, `metrics_json`, `lighting_note`

---

## API Endpoints & Examples

| Method & Path | Auth | Description |
| :--- | :---: | :--- |
| `GET /health` | Public | Reports backend, SQLite connectivity, loaded ML model name, and GPU/CPU device |
| `POST /api/register` | Public | Registers user, creates default `user_preferences`, returns Bearer token |
| `POST /api/login` | Public | Authenticates email or username + password, returns Bearer token |
| `POST /api/analyze` | Bearer | Multipart image upload (`file`, `consent_to_store_image`, `allow_close_up_skin`), runs quality gate + PyTorch model, persists analysis |
| `GET /api/analysis/history` | Bearer | Lists the authenticated user's past analyses (newest first) |
| `GET /api/analysis/{analysis_id}` | Bearer | Returns full prediction details for one owned analysis |
| `DELETE /api/analysis/{analysis_id}` | Bearer | Deletes owned analysis record and any stored facial image from disk |
| `GET /api/profile` | Bearer | Returns user info and `user_preferences` |
| `PUT /api/profile` | Bearer | Updates profile name, skin type estimate, budget, allergies, sensitivities, questionnaire, and consent |
| `GET /api/progress` | Bearer | Returns chronological `ProgressHistory` snapshots for the progress tracker |
| `GET /api/ingredients` | Public | Lists curated ingredients (`?search=&concern=`) |
| `GET /api/ingredients/{ingredient_id}` | Public | Returns full details and combination cautions for one ingredient |
| `GET /api/products` | Public | Lists curated sample products (`?category=&price_tier=&max_price=&skin_type=`) |
| `GET /api/products/{product_id}` | Public | Returns full catalog details for one sample product |
| `GET /api/preferences` | Bearer | Returns user preferences and 5-question skin survey schema |
| `POST /api/preferences` | Bearer | Saves questionnaire, allergies, sensitivities, budget, and updates skin profile estimate |
| `GET /api/recommendations` | Bearer | Returns saved recommendations and latest analysis summary |
| `POST /api/recommendations/generate` | Bearer | Runs deterministic hybrid recommendation engine with allergy & budget filters |
| `GET /api/recommendations/history` | Bearer | Lists previously generated product recommendations |
| `POST /api/routines/generate` | Bearer | Generates and persists AM & PM routines with ingredient conflict checks |
| `GET /api/routines` | Bearer | Returns persisted morning and evening routine steps |
| `PUT /api/routines/{item_id}` | Bearer | Customizes a specific routine step |
| `POST /api/chat` | Bearer | Sends a question to DermaAI Assistant grounded in SQLite context |
| `GET /api/chat/history` | Bearer | Returns chronological chat history for the signed-in user |
| `DELETE /api/chat/history` | Bearer | Clears saved chat history for the signed-in user |
| `GET /api/chat/suggestions` | Optional | Returns suggested skincare prompts (personalized when signed in) |

### Example Requests & Responses

**1. Register (`POST /api/register`)**
```json
// Request
{
  "email": "user@example.com",
  "username": "skincare_user",
  "password": "StrongPassword123",
  "full_name": "Alex Rivera"
}
```
```json
// Response (201 Created)
{
  "access_token": "<signed_bearer_token>",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "skincare_user",
    "full_name": "Alex Rivera",
    "created_at": "2026-12-06T07:00:00Z"
  }
}
```

**2. Analyze Facial Image (`POST /api/analyze`)**
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/analyze" `
  -Method Post `
  -Headers @{ Authorization = "Bearer <TOKEN>" } `
  -Form @{ file = Get-Item "face.jpg"; consent_to_store_image = "false" }
```
```json
// Response (201 Created)
{
  "id": 1,
  "user_id": 1,
  "model_name": "mobilenet_v3_large",
  "model_version": "phase3-ep6",
  "consent_granted": false,
  "image_stored": false,
  "image_quality": {
    "width": 810,
    "height": 1080,
    "blur_laplacian_var": 236.13,
    "brightness_mean": 126.07,
    "detected_faces_count": 1,
    "warnings": []
  },
  "predictions": [
    {
      "concern_name": "textures_raised_or_bumpy",
      "probability": 0.6421,
      "threshold_used": 0.2,
      "is_detected": true,
      "calibrated": false,
      "notes": "Uncalibrated sigmoid score from weighted-BCE logits; indicative visual estimate only."
    }
  ],
  "summary_text": "Observed elevated model scores for: textures_raised_or_bumpy.",
  "limitations": [
    "Trained strictly on Google SCIN head-or-neck images for 5 observable texture/darkening attributes."
  ],
  "unavailable_parameters": [
    "Blackheads (not labeled in Google SCIN)",
    "Enlarged Pores (not labeled in Google SCIN)"
  ],
  "disclaimer": "DermaAI provides cosmetic skin observations and general educational skincare guidance only. It does NOT diagnose skin diseases or prescribe medication...",
  "created_at": "2026-12-06T07:01:00Z"
}
```

---

## Starting & Testing the Application

Start the FastAPI backend (Terminal 1):
```powershell
.\.venv\Scripts\python.exe main.py backend
```
Interactive OpenAPI / Swagger documentation is available at `http://127.0.0.1:8000/docs`.

Start the multi-page Streamlit frontend (Terminal 2):
```powershell
.\.venv\Scripts\python.exe main.py frontend
```
Then open `http://localhost:8501` in your browser.

Run the complete automated test suite (Phases 1–8):
```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

---

## Known Limitations & Troubleshooting

### Known Limitations
- **Cosmetic Scope Only:** DermaAI is an educational skincare assistant. It does not diagnose skin conditions, prescribe medications, or guarantee results.
- **ML Scope (Google SCIN Head-or-Neck):** The Phase 3 `mobilenet_v3_large` model estimates 5 observable attributes (`textures_raised_or_bumpy`, `textures_rough_or_flaky`, `textures_flat`, `textures_fluid_filled`, `symptom_darkening`) with uncalibrated scores (`macro ROC-AUC = 0.5939` on held-out test data). It does **not** predict acne severity, blackheads, pores, wrinkles, or oily/dry/combination skin type.
- **Curated Sample Catalog:** Product recommendations use 19 transparently labeled sample reference entries (`is_sample_catalog: true`), not live store inventory.
- **Live Chatbot Requires API Key:** Set a valid `OPENAI_API_KEY` or `GEMINI_API_KEY` in `.env` before using `POST /api/chat` live (otherwise HTTP `503` is returned).

### Troubleshooting
- **Windows Store `python` inside restricted shells:** Always invoke `.\.venv\Scripts\python.exe` inside the project root.
- **Chatbot returns `503 Service Unavailable`:** Replace the placeholder `your_openai_api_key_here` in `.env` with a valid key and restart the FastAPI backend.
- **Photo rejected with `422` ("No clearly detectable face"):** Ensure bright, even lighting and a front-facing face, or check *Allow close-up skin patch mode* when analyzing a cheek/forehead patch.
- **Frontend shows "Cannot reach DermaAI backend":** Confirm Terminal 1 (`python main.py backend`) is running on `http://127.0.0.1:8000`.
