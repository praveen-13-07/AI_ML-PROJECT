# DermaAI — Requirements Documentation

## 1. Functional Requirements (Implemented)
1. **User Authentication & Profiles:** Account registration, login, PBKDF2-SHA256 password hashing, signed Bearer tokens, 5-question skin survey, allergy/sensitivity tracking, and facial image storage consent.
2. **Image Upload & Quality Gate:** JPG/JPEG/PNG validation, size limit (`10 MB` default), Pillow integrity check, resolution check (`>= 64x64`), Laplacian sharpness check, lighting check, and OpenCV face detection (with close-up skin patch toggle).
3. **ML Skin Analysis:** Multi-label inference (`mobilenet_v3_large`) for 5 SCIN attributes (`textures_raised_or_bumpy`, `textures_rough_or_flaky`, `textures_flat`, `textures_fluid_filled`, `symptom_darkening`) with explicit limitation and uncalibrated-score disclosure.
4. **Recommendation & Routine Engine:** 14 curated ingredients, 19 transparently labeled sample products, alias-aware allergy exclusion, budget filtering (`Budget`, `Mid-range`, `Premium`, `Custom`), deterministic ranking, and AM/PM routine generation with conflict checks and step customization.
5. **AI Chatbot:** Server-side LLM assistant (`OpenAI`, `Gemini`, or `OpenAI-compatible`) grounded in user SQLite records with prompt-injection resistance and medical/allergy guardrails.
6. **Multi-Page UI & Progress Tracker:** 10 Streamlit pages (`st.navigation`) including date-filtered progress charts, session comparisons, and data/image deletion.

---

## 2. Non-Functional, Privacy & Safety Requirements
- **Cosmetic-Only Boundary:** All inference, recommendations, UI banners, and chatbot replies explicitly state that DermaAI is non-diagnostic and not a substitute for a dermatologist.
- **Privacy & Deletion:** Images are analyzed in memory unless `consent_to_store_image=true`; `DELETE /api/analysis/{id}` removes both stored files and cascading DB records.
- **Zero Exposed Secrets:** API keys remain in backend `.env` and are excluded from Git via `.gitignore`.

---

## 3. Software & Hardware Requirements
- **OS & Python:** Windows 10/11, macOS, or Linux with Python `3.11+` (verified on **Python 3.13.14**).
- **Hardware:** CPU supported for inference; NVIDIA GPU with CUDA 12.6 recommended for training (verified on **NVIDIA GeForce RTX 3050 6GB Laptop GPU**, using ~`38.64 MB` peak inference VRAM).

---

## 4. Python Dependencies (`requirements.txt`)
- **Backend & HTTP:** `fastapi>=0.115.0`, `uvicorn[standard]>=0.32.0`, `python-multipart>=0.0.12`, `pydantic>=2.9.0`, `pydantic-settings>=2.6.0`, `httpx>=0.27.0`, `python-dotenv>=1.0.1`
- **Frontend:** `streamlit>=1.40.0` (verified `1.68.0`)
- **Database:** `sqlalchemy>=2.0.35` (verified `2.1.10`)
- **ML, Data & Visualization:** `numpy>=2.1.0`, `pandas>=2.2.3`, `scikit-learn>=1.5.2`, `matplotlib>=3.9.2`, `seaborn>=0.13.2`, `torch>=2.6.0` (verified `2.14.1+cu126`), `torchvision>=0.21.0`
- **Computer Vision:** `opencv-python-headless>=4.10.0.84,<5.0.0` (verified `4.14.0.94`), `pillow>=11.0.0`
- **Testing & Notebooks:** `pytest>=8.3.3`, `jupyter>=1.1.1`, `ipykernel>=6.29.5`
