# Backend Module (`backend/`)

This package contains the **FastAPI** REST API, authentication/security utilities,
Pydantic schemas, and route handlers for DermaAI.

## Files
- `app.py`: FastAPI application factory (`create_app`), SQLite initialization, Phase 3 ML predictor startup loading, global error handlers (`ImageValidationError`, `SQLAlchemyError`), `/` metadata, and `/health`.
- `security.py`: Salted PBKDF2-HMAC-SHA256 password hashing, HMAC-SHA256 signed bearer tokens, and the `get_current_user` authentication dependency.
- `schemas.py`: Pydantic v2 request/response schemas with email/username validation and cosmetic-only disclaimers.
- `routes/auth.py`: `POST /api/register`, `POST /api/login`.
- `routes/profile.py`: `GET /api/profile`, `PUT /api/profile`.
- `routes/analysis.py`: `POST /api/analyze`, `GET /api/analysis/history`, `GET /api/analysis/{analysis_id}`, `DELETE /api/analysis/{analysis_id}`.
- `routes/recommendations.py`: `GET /api/recommendations` (Phase 4 SQLite-backed foundation; full recommendation engine in Phase 5).
