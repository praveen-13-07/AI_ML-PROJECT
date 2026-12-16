# DermaAI — Project Report

**Project Title:** DermaAI — Intelligent Skin Analysis and Personalized Skincare Recommendation System  
**Tech Stack:** Python 3.13, FastAPI, Streamlit, PyTorch, Torchvision, OpenCV, Pillow, Scikit-learn, SQLAlchemy (SQLite), Pandas, Matplotlib, Seaborn  

> **Cosmetic & Educational Disclaimer:** DermaAI is strictly a cosmetic skincare exploration and educational tool. It is **not** a medical device, is **not** clinically validated, and does **not** diagnose skin diseases or prescribe medications. Users with persistent, painful, bleeding, or worsening skin concerns should consult a qualified dermatologist.

---

## 1. Introduction & Problem Statement

Many consumers choose skincare products through trial and error without understanding ingredient functions, ingredient conflicts (such as layering retinoids with exfoliating acids), or allergen risks. At the same time, generic beauty apps often make unverified claims—such as claiming to detect oily vs. dry skin type or clinical conditions reliably from a single uncontrolled selfie.

**DermaAI** addresses this gap by combining:
1. **Honest Computer Vision & Deep Learning:** Analyzing user-uploaded photos only after consistent quality checks (format, resolution, sharpness, lighting, and face detection) and reporting real, validated outputs on the 5 observable attributes supported by the **Google SCIN** dataset.
2. **Questionnaire-Grounded Skin Profiling:** Estimating `Oily`, `Dry`, `Normal`, `Combination`, or `Uncertain` skin profiles solely from a 5-question self-report survey rather than guessing from selfie pixels.
3. **Rule-Based Allergy & Budget Recommendation Engine:** Filtering a curated catalog of 14 ingredients and 19 transparently labeled sample products by declared allergies/sensitivities and budget before building safe AM/PM routines.
4. **Contextual Safety-Guarded AI Assistant:** Providing a conversational LLM interface grounded in the user's actual SQLite profile, analysis scores, routines, and catalog data while enforcing strict non-diagnostic safety rules.

---

## 2. Project Objectives

- Build a clean, modular full-stack Python architecture separating frontend, backend, ML pipeline, recommendation engine, chatbot, and SQLite database.
- Collect, license-verify, audit, and preprocess real skin imagery with zero contributor (`case_id`) or duplicate (`dHash`) data leakage.
- Train and compare a Custom CNN baseline against pretrained `MobileNetV3-Large` and `EfficientNet-B0` transfer learning models on GPU (`NVIDIA GeForce RTX 3050 6GB`).
- Persist user accounts, preferences, analyses, recommendations, AM/PM routines, progress snapshots, and chat history in SQLite.
- Verify the complete application end-to-end with automated `pytest` suites (`40` tests) and live server probes.

---

## 3. Proposed Solution & Key Features

| Module | Implemented Features |
| :--- | :--- |
| **Computer Vision Gate** (`ml/inference/quality_gate.py`) | Validates JPG/JPEG/PNG format, file size, Pillow integrity, minimum resolution (`>= 64x64`), Laplacian sharpness, brightness range, and OpenCV Haar frontal face presence (with explicit close-up patch toggle). |
| **Multi-Label Deep Learning** (`ml/models/`, `ml/inference/`) | `mobilenet_v3_large` trained on Google SCIN Head-or-Neck (`1,575` cleaned images) predicting `textures_raised_or_bumpy`, `textures_rough_or_flaky`, `textures_flat`, `textures_fluid_filled`, and `symptom_darkening` (`uncalibrated` scores). |
| **Hybrid Recommendation Engine** (`recommendation/`) | 14 curated ingredients, 19 sample catalog products (`is_sample_catalog=True`), alias-aware allergy/sensitivity exclusions, `Budget` / `Mid-range` / `Premium` / `Custom` filtering, deterministic scoring, and AM/PM routine conflict checks. |
| **DermaAI Assistant** (`chatbot/`) | OpenAI / Google Gemini / OpenAI-compatible REST client reading `.env` keys server-side, grounded in user SQLite context, with prompt-injection resistance and medical/allergy output guardrails. |
| **Multi-Page Frontend** (`frontend/`) | 10-page Streamlit app (`st.navigation`) with pastel pink/lavender theme, charts, interactive forms, and `DermaAPIClient` session management. |
| **Backend & Database** (`backend/`, `database/`) | FastAPI (`0.8.0-phase8`) with 23 OpenAPI paths, salted PBKDF2-SHA256 auth, HMAC-SHA256 Bearer tokens, and 11 relational SQLite tables. |

---

## 4. Scope, Limitations & Incomplete Items

### Implemented Scope & Honest Boundaries
- **Supported ML Attributes:** Only the 5 observable SCIN attributes (`textures_raised_or_bumpy`, `textures_rough_or_flaky`, `textures_flat`, `textures_fluid_filled`, `symptom_darkening`) are predicted. Held-out test macro `ROC-AUC = 0.5939` (`PR-AUC = 0.4136`), reflecting real-world smartphone photo variability and label noise.
- **Unsupported Parameters (Explicitly Disclosed):** Acne severity, blackheads, dark spots (as a standalone class), enlarged pores, wrinkles, and photo-based oily/dry skin classification are **not** predicted by the active model.
- **Kaggle Skin Issues Dataset:** Not downloaded automatically because Kaggle requires authentication and the dataset currently reports `licenseName: "Unknown"`. Ready-to-run loader (`ml/data/kaggle_loader.py`) and EDA template (`02_kaggle_skin_issues_eda_template.ipynb`) are included if you verify its license and download manually.
- **Curated Sample Catalog:** Product recommendations use 19 reference sample items (`DermaAI Sample Catalog`) rather than live commercial store feeds.
- **Live LLM Key Required for Chat:** `.env` ships with placeholder keys; live `POST /api/chat` requests return HTTP `503` until a valid `OPENAI_API_KEY` or `GEMINI_API_KEY` is added.
- **Account Deletion & Cloud Hosting:** Users can delete individual skin analyses + stored facial images (`DELETE /api/analysis/{id}`) and chat history (`DELETE /api/chat/history`). A full `DELETE /api/account` endpoint and cloud deployment were not part of Phases 1–8 and remain future extensions.
