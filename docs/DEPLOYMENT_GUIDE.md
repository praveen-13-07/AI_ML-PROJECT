# DermaAI — Deployment Guide

This guide covers verified **local deployment** and planning considerations for **cloud deployment**.

> **Honesty Note:** Local deployment has been tested and verified end-to-end on Windows 11 with CUDA 12.6 (`NVIDIA GeForce RTX 3050 6GB`) and CPU fallback. Cloud deployment has **not** been executed in this project; Section 2 documents architectural requirements and suitable hosting options.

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

# 3. Install project dependencies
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

## 2. Cloud Deployment Considerations (Design Guide)

### Suitable Hosting Options
- **Backend (`FastAPI` + `PyTorch`):** Render, Railway, Fly.io, AWS EC2/ECS, or Google Cloud Run (containerized with CPU or GPU PyTorch wheels; note `mobilenet_v3_large` inference needs only ~40 MB GPU VRAM or ~300–500 MB system RAM on CPU).
- **Frontend (`Streamlit`):** Streamlit Community Cloud, Render Web Service, or Cloud Run container pointing `API_BASE_URL` to the HTTPS backend URL.

### Key Architectural Requirements for Cloud
1. **Persistent Database Storage:** SQLite (`dermaai.db`) is ideal for local/single-instance setups, but ephemeral container filesystems wipe local files on redeploy. For cloud hosting, either mount a persistent disk volume for SQLite OR switch `DATABASE_URL` to managed **PostgreSQL** (`psycopg`).
2. **ML Model Artifact Storage:** `ml/saved_models/*.pt` files are excluded from Git in `.gitignore` (`~16–20 MB` for MobileNetV3). Bundle checkpoints into the Docker image / build artifact or download them from private object storage (S3/GCS) at startup.
3. **Image Storage & Privacy:** Never store user facial images on ephemeral container disks without consent; use encrypted private object storage with signed URLs and automated retention/deletion matching `DELETE /api/analysis/{analysis_id}`, or default to memory-only analysis (`consent_to_store_image=false`).
4. **CORS & Environment Variables:** Update `allow_origins` in `backend/app.py` to your deployed Streamlit HTTPS origin, set `SECRET_KEY` and LLM keys as encrypted platform secrets (never committed to Git), and disable `DEBUG=false`.
5. **HTTPS & TLS:** Always terminate TLS/HTTPS in front of both FastAPI and Streamlit so Bearer tokens, passwords, and uploaded facial photos are encrypted in transit.
