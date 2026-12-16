# DermaAI — System Diagrams

All diagrams below match the actual implemented Phase 1–8 codebase.

---

## 1. High-Level System Architecture

```mermaid
flowchart TD
    User["User Browser"] --> UI["Streamlit Multi-Page UI (frontend/app.py + 10 views)"]
    UI -->|"HTTP + Bearer Token via DermaAPIClient"| API["FastAPI Backend (backend/app.py)"]

    API --> Auth["Auth & Security (backend/security.py)"]
    API --> Quality["CV Quality Gate (ml/inference/quality_gate.py)"]
    Quality --> Predictor["PyTorch Predictor (MobileNetV3-Large GPU/CPU)"]
    API --> RecEngine["Hybrid Recommendation & Routine Engine (recommendation/)"]
    API --> Assistant["DermaAI Assistant (chatbot/assistant.py)"]

    Assistant -->|"HTTPS + Server-Side .env Key"| LLM["External LLM API (OpenAI or Gemini)"]

    API --> DB[("SQLite Database (11 Tables via SQLAlchemy)")]
    RecEngine --> DB
    Assistant --> DB
```

---

## 2. End-to-End User & Inference Workflow

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Streamlit UI
    participant BE as FastAPI Backend
    participant CV as OpenCV & Pillow Gate
    participant ML as MobileNetV3 Model
    participant DB as SQLite Database
    participant REC as Recommendation Engine
    participant AI as DermaAI Assistant

    U->>FE: Register / Sign In + Complete Skin Questionnaire
    FE->>BE: POST /api/register & POST /api/preferences
    BE->>DB: Save User & UserPreference
    U->>FE: Upload Facial Photo + Consent Choice
    FE->>BE: POST /api/analyze
    BE->>CV: Validate format, size, blur, lighting, face
    CV-->>BE: Validated 224x224 RGB image
    BE->>ML: Run MobileNetV3-Large forward pass
    ML-->>BE: 5 SCIN attribute scores (uncalibrated)
    BE->>DB: Save SkinAnalysis, DetectedSkinConcern, ProgressHistory
    BE-->>FE: Structured JSON + Cosmetic Disclaimer
    U->>FE: Generate Recommendations & AM/PM Routine
    FE->>BE: POST /api/recommendations/generate & /api/routines/generate
    BE->>REC: Filter allergies & budget, score products, check conflicts
    REC->>DB: Persist Recommendation & RoutineItem rows
    U->>FE: Ask skincare question
    FE->>BE: POST /api/chat
    BE->>AI: Load user DB context + safety guardrails + call LLM
    AI->>DB: Persist chat_history turns
```

---

## 3. Machine Learning & Evaluation Pipeline

```mermaid
flowchart LR
    Raw["Google SCIN Head-or-Neck (737 cases, 1581 images)"] --> Audit["Pillow + OpenCV Audit (0 corrupt, 6 MD5 dupes removed)"]
    Audit --> Split["StratifiedGroupKFold by case_id + dHash (0 leakage)"]
    Split --> TrainSet["Train Split (1101 images, 513 cases)"]
    Split --> ValSet["Val Split (237 images, 110 cases)"]
    Split --> TestSet["Test Split (237 images, 110 cases)"]

    TrainSet --> Models["Train Custom CNN, MobileNetV3-Large, EfficientNet-B0 (BCEWithLogitsLoss + pos_weight)"]
    ValSet --> Select["Early Stopping & Selection on Val PR-AUC -> MobileNetV3-Large"]
    Select --> Eval["Held-Out Test Evaluation + Monk & Fitzpatrick Subgroup Fairness"]
    Eval --> Saved["ml/saved_models/mobilenet_v3_large_best.pt + best_model_config.json"]
```

---

## 4. SQLite Database Relationship Diagram (11 Tables)

```mermaid
erDiagram
    users ||--|| user_preferences : has
    users ||--o{ skin_analysis : owns
    users ||--o{ recommendations : receives
    users ||--o{ routine_items : follows
    users ||--o{ chat_history : sends
    users ||--o{ progress_history : tracks

    skin_analysis ||--o{ detected_skin_concerns : contains
    skin_analysis ||--o{ recommendations : informs
    skin_analysis ||--o{ routine_items : informs
    skin_analysis ||--o{ progress_history : snapshots
    skin_analysis ||--o{ chat_history : contextualizes

    products ||--o{ product_ingredients : contains
    ingredients ||--o{ product_ingredients : linked_in
    products ||--o{ recommendations : suggested_as
    products ||--o{ routine_items : used_in
```
