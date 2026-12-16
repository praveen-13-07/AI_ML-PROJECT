# DermaAI — Troubleshooting Guide

Common setup and runtime issues with verified solutions.

---

## 1. Python / Environment Issues

- **Symptom:** Running `python` in PowerShell prints `The file cannot be accessed by the system` (Windows Store alias issue inside restricted shells).
  - **Fix:** Invoke the project virtual environment directly:
    ```powershell
    .\.venv\Scripts\python.exe main.py check
    ```

- **Symptom:** `AttributeError: module 'cv2' has no attribute 'CascadeClassifier'`.
  - **Cause:** `opencv-python-headless` 5.x removed `CascadeClassifier` in its headless wheel.
  - **Fix:** Ensure OpenCV 4.x is installed as specified in `requirements.txt` (`opencv-python-headless>=4.10.0.84,<5.0.0`):
    ```powershell
    .\.venv\Scripts\python.exe -m pip install "opencv-python-headless>=4.10.0.84,<5.0.0"
    ```

- **Symptom:** PyTorch runs on CPU instead of your NVIDIA GPU.
  - **Fix:** Verify CUDA wheels are installed (`torch+cu126`) and check `.\.venv\Scripts\python.exe main.py check`. Note that CPU fallback works cleanly for inference if no NVIDIA GPU is present.

---

## 2. Backend & Database Issues

- **Symptom:** Frontend displays `Cannot reach DermaAI backend at http://127.0.0.1:8000`.
  - **Fix:** Start FastAPI in a separate terminal (`.\.venv\Scripts\python.exe main.py backend`) and wait ~5 seconds for PyTorch + MobileNetV3 to load.

- **Symptom:** `/api/analyze` returns `503 Service Unavailable: ML inference is unavailable`.
  - **Cause:** `ml/saved_models/best_model_config.json` or `mobilenet_v3_large_best.pt` is missing.
  - **Fix:** Run Phase 3 training and evaluation:
    ```powershell
    .\.venv\Scripts\python.exe -m ml.models.train_pipeline
    .\.venv\Scripts\python.exe -m ml.evaluation.evaluate_models
    ```

- **Symptom:** `401 Unauthorized` or sudden logout in Streamlit.
  - **Cause:** Bearer tokens expire after 24 hours, or `SECRET_KEY` in `.env` changed after signing in.
  - **Fix:** Sign in again from the sidebar **Account** panel.

---

## 3. Image Upload & Quality Gate Issues

- **Symptom:** `422 Unprocessable Entity: No clearly detectable face was found`.
  - **Cause:** The OpenCV frontal face Haar cascade expects a relatively clear, front-facing portrait in even lighting.
  - **Fix:** Retake the photo facing forward in bright, even lighting—or check **"Allow close-up skin patch mode"** on the **Skin Analysis** page if intentionally uploading a close-up cheek/forehead crop.

- **Symptom:** `422 Unprocessable Entity: Image is too blurry` or `Image lighting is out of range`.
  - **Fix:** Steady the camera, tap to focus, and move to soft natural daylight (`brightness` between `15` and `245`, Laplacian sharpness `>= 5.0`).

---

## 4. AI Chatbot Issues

- **Symptom:** Chatbot returns `(503) OPENAI_API_KEY is not configured in .env`.
  - **Fix:** Add a valid `OPENAI_API_KEY` (or set `LLM_PROVIDER=gemini` with `GEMINI_API_KEY`) inside `.env` and restart the FastAPI backend.

- **Symptom:** Chatbot returns `(429) LLM API rate limit or quota exceeded`.
  - **Fix:** Wait a moment before retrying or verify your LLM provider billing/quota limits.
