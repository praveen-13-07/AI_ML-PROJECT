# DermaAI — Deployment Guide

This guide covers verified **local deployment** and the recommended **split cloud deployment** (FastAPI + CPU PyTorch backend in Docker, Streamlit frontend on Streamlit Community Cloud).

> **Honesty Note:** Local deployment has been tested and verified end-to-end on Windows 11 with CUDA 12.6 (`NVIDIA GeForce RTX 3050 6GB`) and CPU fallback. Cloud deployment is prepared via `Dockerfile`, `requirements-backend.txt`, and `frontend/requirements.txt`, and still needs to be executed on your chosen cloud accounts.

---

## 1. Local Deployment (Verified)

### Prerequisites
- Python `3.11+` (tested on **Python 3.13.14**)
- Optional: NVIDIA GPU with CUDA 12.6 drivers for faster ML inference (CPU fallback works automatically)

### Step-by-Step Setup
```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. (Optional, for NVIDIA GPU) Install CUDA-enabled PyTorch
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126

# 3. Install full local dev/training/frontend/backend dependencies
pip install -r requirements.txt

# 4. Configure environment variables
Copy-Item .env.example .env
```

### Configure `.env`
Edit `.env` before starting:
1. Replace `SECRET_KEY` with a long random string (`python -c "import secrets; print(secrets.token_hex(32))"`).
2. Add your backend LLM key (`OPENAI_API_KEY` or `GEMINI_API_KEY`) and set `LLM_PROVIDER` / `LLM_MODEL` if using the AI Chatbot live.

### Database & ML Model Initialization
On backend startup (`backend/app.py`):
- `init_db()` creates or migrates all 11 tables in `dermaai.db` automatically.
- `seed_catalog()` idempotently seeds the 14 curated ingredients and 19 sample products.
- `SkinAnalyzerPredictor` loads `ml/saved_models/best_model_config.json` and `ml/saved_models/mobilenet_v3_large_best.pt` onto `cuda` (or `cpu`).

### Launch Commands
```powershell
# Terminal 1 — FastAPI Backend (http://127.0.0.1:8000)
.\.venv\Scripts\python.exe main.py backend

# Terminal 2 — Streamlit Multi-Page Frontend (http://localhost:8501)
.\.venv\Scripts\python.exe main.py frontend
```

### Verify Local Health
- Backend health JSON: `http://127.0.0.1:8000/health` (`database_connected: true`, `ml_models_loaded: true`)
- Swagger API docs: `http://127.0.0.1:8000/docs`
- Streamlit UI: `http://localhost:8501`

---

## 2. Recommended Cloud Deployment (Docker Backend + Streamlit Cloud)

Vercel serverless functions enforce a strict `500 MB` uncompressed bundle limit, cannot run stateful Streamlit apps, and are a poor fit for PyTorch + OpenCV inference. DermaAI uses a **split cloud architecture** instead:

### Dependency & Packaging Files
| File | Purpose |
| :--- | :--- |
| `requirements.txt` | Full local dev, training, EDA, testing, frontend, and backend dependencies |
| `requirements-backend.txt` | Minimal production FastAPI + OpenCV + `psycopg[binary]` (CPU PyTorch installed separately in `Dockerfile`) |
| `frontend/requirements.txt` | Auto-detected by Streamlit Community Cloud when main file is `frontend/app.py` |
| `Dockerfile` & `.dockerignore` | Slim `python:3.12-slim` image containing only backend runtime code + `mobilenet_v3_large_best.pt` (`11.56 MB`) |

### Step A — Deploy Backend (`FastAPI` + CPU `PyTorch`)
Deploy the repository root using the provided **`Dockerfile`** on any container host with **at least 1 GB RAM recommended** (for CPU PyTorch inference):
- **Render** (Web Service, Docker runtime — Starter plan recommended over 512 MB Free tier)
- **Railway** (Docker service + managed PostgreSQL plugin)
- **Google Cloud Run** (scale-to-zero container, 1–2 GB RAM)
- **Hugging Face Spaces** (Docker Space — free 2 vCPU / 16 GB RAM CPU tier for public demos)

Set these environment variables on your backend host:
- `ENVIRONMENT=production`
- `DEBUG=false`
- `SECRET_KEY=<strong-random-64-char-hex>`
- `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME` *(recommended: Neon, Supabase, or Render Postgres — SQLite on ephemeral container disks is wiped on redeploy)*
- `CORS_ALLOWED_ORIGINS=https://your-app.streamlit.app` *(comma-separated if multiple origins)*
- `LLM_PROVIDER=openai` *(or `gemini`)*, `LLM_MODEL=...`, and `OPENAI_API_KEY` or `GEMINI_API_KEY`

Verify `https://<your-backend-url>/health` returns `database_connected: true` and `ml_models_loaded: true`.

### Step B — Deploy Frontend (`Streamlit Community Cloud`)
1. Connect your GitHub repository on [share.streamlit.io](https://share.streamlit.io/).
2. Set **Main file path** to: `frontend/app.py`
   - Streamlit Community Cloud automatically reads `frontend/requirements.txt` (avoiding `torch` and dev packages) and keeps reading `.streamlit/config.toml` from the repository root.
3. Under **Advanced settings → Secrets / Environment variables**, set:
   ```toml
   DERMAAI_API_URL = "https://<your-backend-url>"
   ```

### Key Production Checklist
1. **Persistent Database:** Switch `DATABASE_URL` to managed PostgreSQL. `database/session.py` automatically normalizes `postgres://` and `postgresql://` URLs to `postgresql+psycopg://` (for `psycopg[binary]` v3), enables `pool_pre_ping=True`, and skips SQLite-only migrations on Postgres.
2. **Production `SECRET_KEY`:** When `ENVIRONMENT=production`, `backend/app.py` fails fast at startup if `SECRET_KEY` is blank, shorter than 16 characters, or still set to the default placeholder (without ever logging secret values). Generate one with `python -c "import secrets; print(secrets.token_hex(32))"`.
3. **ML Model Storage:** `ml/saved_models/mobilenet_v3_large_best.pt` (`11.56 MB`) is tracked in Git and baked into the Docker image. Unused checkpoints (`efficientnet_b0_best.pt`, `custom_cnn_best.pt`) and datasets (`ml/data/raw/`, `ml/data/processed/`) are excluded by `.gitignore` and `.dockerignore`.
4. **CPU-Only PyTorch in Docker:** `Dockerfile` installs `torch>=2.6.0` and `torchvision>=0.21.0` in a separate step using `--index-url https://download.pytorch.org/whl/cpu` (not `--extra-index-url`) so `pip` never pulls CUDA wheels from PyPI.
5. **Consent-Based Image Uploads & Persistent Storage:**
   - Current behavior (unchanged): `POST /api/analyze` (`backend/routes/analysis.py`) validates uploaded images in memory and writes them to disk (`UPLOAD_DIR/user_{id}/{uuid}.png`) **only** when `consent_to_store_image=true`; `DELETE /api/analysis/{analysis_id}` (`database/crud.py`) removes the database row and calls `unlink()` on the stored file if present.
   - Cloud requirement: Standard container disks (Render, Railway, Cloud Run, HF Spaces) are ephemeral, so stored photos disappear on restart/redeploy while `image_stored` stays `true` in the DB. For production, either:
     - **Option 1 (Recommended for privacy & zero disk setup):** Keep `consent_to_store_image=false` (memory-only inference; no facial image persisted).
     - **Option 2 (Persistent disk volume):** Mount a persistent volume on your container host and point `UPLOAD_DIR` to that mount path (e.g., `/data/uploads`). Make sure the mount is writable by the non-root `dermaai` user inside the container.
     - **Option 3 (Multi-instance / serverless scale):** Replace local filesystem read/write/delete in `backend/routes/analysis.py` and `database/crud.py` with encrypted private object storage (AWS S3, Cloudflare R2, GCS, or Supabase Storage) using bucket keys in `image_path` and deleting objects on `DELETE /api/analysis/{analysis_id}`.
6. **HTTPS & TLS:** Both Streamlit Community Cloud and container hosts terminate HTTPS automatically so Bearer tokens, credentials, and uploaded photos remain encrypted in transit.
7. **Local Git History Note:** Untracking `ml/data/` prevents future bloat in deployments and new commits while keeping your local dataset intact on disk. Existing `.git/` history can optionally be pruned later with `git filter-repo` if desired.
