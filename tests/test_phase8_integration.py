"""Phase 8 end-to-end integration, security, database, and ML consistency tests."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from fastapi.testclient import TestClient
import httpx
import pandas as pd
from PIL import Image
import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import sessionmaker
import torch

from backend.app import create_app
from backend.security import create_access_token, hash_password, verify_password
from chatbot.llm_client import LLMClient
from database.models import User
from database.session import create_db_engine, get_db, init_db
from ml.inference.predictor import SkinAnalyzerPredictor
from utils.config import PROJECT_ROOT, get_settings


class _MockOpenAITransport(httpx.BaseTransport):
    def handle_request(self, request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "Cosmetic overview based on your saved SCIN attributes and routine."
                        }
                    }
                ]
            },
        )


@pytest.fixture()
def e2e_env(tmp_path: Path, monkeypatch):
    """Isolated end-to-end FastAPI TestClient wired to temp DB, temp uploads, and mock LLM."""
    db_path = tmp_path / "phase8_e2e.db"
    upload_dir = tmp_path / "uploads"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))

    app = create_app()
    app.state.llm_client = LLMClient(
        provider="openai",
        model="gpt-4o-mini",
        openai_api_key="sk-phase8-test",
        transport=_MockOpenAITransport(),
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, app, TestingSessionLocal, test_engine, upload_dir


def test_complete_15_step_user_journey(e2e_env) -> None:
    """Execute the full DermaAI user journey from registration through deletion."""
    client, app, SessionFactory, _, upload_dir = e2e_env

    # 1. Open DermaAI & verify single model load
    assert client.get("/").status_code == 200
    health = client.get("/health").json()
    assert health["status"] == "ok" and health["ml_models_loaded"] is True
    assert app.state.initialized is True

    # 2. Register & 3. Login
    reg = client.post(
        "/api/register",
        json={
            "email": "journey@example.com",
            "username": "journey_user",
            "password": "JourneyPassword123!",
            "full_name": "Journey User",
        },
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/login",
        json={"username_or_email": "journey_user", "password": "JourneyPassword123!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # 4. Complete skin questionnaire
    pref = client.post(
        "/api/preferences",
        headers=headers,
        json={
            "budget_range": "Mid-range",
            "allergies": ["fragrance"],
            "preferred_routine_complexity": "standard",
            "questionnaire": {
                "oily_day": False,
                "tight_after_wash": True,
                "dry_cheeks": True,
                "oily_tzone": False,
                "frequent_irritation": False,
            },
        },
    )
    assert pref.status_code == 200
    assert pref.json()["skin_type_estimate"] == "Dry"

    # 5-7. Upload two real SCIN facial images & view results
    proc_dir = PROJECT_ROOT / "ml" / "data" / "processed" / "scin_head_neck"
    test_df = pd.read_csv(proc_dir / "test.csv")
    face_rows = test_df[test_df["detected_faces_count"] >= 1]
    assert len(face_rows) >= 2

    raw_scin_dir = PROJECT_ROOT / "ml" / "data" / "raw" / "scin"
    img1_path = raw_scin_dir / str(face_rows.iloc[0]["relative_raw_path"])
    img2_path = raw_scin_dir / str(face_rows.iloc[1]["relative_raw_path"])

    a1 = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": (img1_path.name, img1_path.read_bytes(), "image/png")},
        data={"consent_to_store_image": "true"},
    )
    assert a1.status_code == 201
    a1_id = a1.json()["id"]
    assert client.get(f"/api/analysis/{a1_id}", headers=headers).status_code == 200

    a2 = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": (img2_path.name, img2_path.read_bytes(), "image/png")},
        data={"consent_to_store_image": "false"},
    )
    assert a2.status_code == 201

    # 8. Generate skincare recommendations
    recs = client.post("/api/recommendations/generate", headers=headers, json={})
    assert recs.status_code == 200
    assert len(recs.json()["recommendations"]) >= 4

    # 9. View & customize AM/PM routines
    routines = client.post("/api/routines/generate", headers=headers, json={})
    assert routines.status_code == 200
    assert len(routines.json()["morning_routine"]) >= 3
    assert len(routines.json()["evening_routine"]) >= 2
    assert client.get("/api/routines", headers=headers).status_code == 200

    # 10. Explore ingredients
    ings = client.get("/api/ingredients", params={"search": "Ceramides"})
    assert ings.status_code == 200 and ings.json()["total"] == 1
    assert client.get(f"/api/ingredients/{ings.json()['items'][0]['id']}").status_code == 200

    # 11. Chat with DermaAI Assistant
    chat = client.post("/api/chat", headers=headers, json={"message": "Explain my latest analysis."})
    assert chat.status_code == 200
    assert client.get("/api/chat/history", headers=headers).json()["total"] == 2

    # 12-13. View analysis history & progress tracker
    hist = client.get("/api/analysis/history", headers=headers)
    assert hist.status_code == 200 and hist.json()["total"] == 2
    prog = client.get("/api/progress", headers=headers)
    assert prog.status_code == 200 and prog.json()["total"] == 2

    # 14. Update profile & delete stored facial image
    prof_upd = client.put("/api/profile", headers=headers, json={"full_name": "Updated Journey"})
    assert prof_upd.status_code == 200
    assert prof_upd.json()["user"]["full_name"] == "Updated Journey"

    del_res = client.delete(f"/api/analysis/{a1_id}", headers=headers)
    assert del_res.status_code == 200 and del_res.json()["stored_image_deleted"] is True


def test_ml_determinism_and_cpu_gpu_consistency() -> None:
    """Verify real ML inference is deterministic (not random) and matches across CPU and CUDA."""
    saved_dir = PROJECT_ROOT / "ml" / "saved_models"
    predictor = SkinAnalyzerPredictor(saved_models_dir=saved_dir)

    proc_dir = PROJECT_ROOT / "ml" / "data" / "processed" / "scin_head_neck"
    test_df = pd.read_csv(proc_dir / "test.csv")
    img_path = proc_dir / str(test_df.iloc[0]["processed_rel_path"])

    with Image.open(img_path) as img:
        rgb = img.convert("RGB")
        run1 = predictor.predict_image(rgb)
        run2 = predictor.predict_image(rgb)

        probs1 = [p["probability"] for p in run1["predictions"]]
        probs2 = [p["probability"] for p in run2["predictions"]]
        assert probs1 == probs2

        if torch.cuda.is_available():
            # Force a CPU pass and confirm outputs match CUDA closely.
            predictor.device = torch.device("cpu")
            predictor.model.to(predictor.device)
            run_cpu = predictor.predict_image(rgb)
            probs_cpu = [p["probability"] for p in run_cpu["predictions"]]
            for p_gpu, p_cpu in zip(probs1, probs_cpu):
                assert abs(p_gpu - p_cpu) < 1e-3


def test_security_hashing_sqli_path_traversal_and_gitignore(e2e_env) -> None:
    """Verify salted password hashing, SQLi safety, path traversal protection, and .gitignore."""
    client, app, SessionFactory, test_engine, upload_dir = e2e_env

    # 1. Password hashing: unique salts, never plaintext
    h1 = hash_password("MySecret123")
    h2 = hash_password("MySecret123")
    assert h1 != h2
    assert "MySecret123" not in h1
    assert verify_password("MySecret123", h1) is True
    assert verify_password("WrongPass", h1) is False

    # 2. Tampered / expired tokens rejected
    assert client.get("/api/profile", headers={"Authorization": "Bearer forged.token"}).status_code == 401
    expired_token = create_access_token(user_id=1, username="x", expires_hours=-1)
    assert client.get("/api/profile", headers={"Authorization": f"Bearer {expired_token}"}).status_code == 401

    # 3. SQL injection attempts fail safely and leave tables intact
    sqli_login = client.post(
        "/api/login", json={"username_or_email": "' OR '1'='1", "password": "' OR '1'='1"}
    )
    assert sqli_login.status_code == 401
    sqli_ing = client.get("/api/ingredients", params={"search": "'; DROP TABLE ingredients;--"})
    assert sqli_ing.status_code == 200
    assert "ingredients" in set(inspect(test_engine).get_table_names())

    # 4. Path traversal filename cannot escape upload_dir
    reg = client.post(
        "/api/register",
        json={"email": "sec@example.com", "username": "secuser", "password": "StrongPassword123"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    proc_dir = PROJECT_ROOT / "ml" / "data" / "processed" / "scin_head_neck"
    test_df = pd.read_csv(proc_dir / "test.csv")
    sample_path = PROJECT_ROOT / "ml" / "data" / "raw" / "scin" / str(
        test_df[test_df["detected_faces_count"] >= 1].iloc[0]["relative_raw_path"]
    )

    resp = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("../../outside_evil.png", sample_path.read_bytes(), "image/png")},
        data={"consent_to_store_image": "true"},
    )
    assert resp.status_code == 201
    stored_files = list(upload_dir.rglob("*.png"))
    assert len(stored_files) == 1
    assert stored_files[0].resolve().is_relative_to(upload_dir.resolve())

    # 5. .gitignore protects sensitive files
    gitignore_text = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in (".env", "*.db", "uploads/", ".venv/"):
        assert pattern in gitignore_text

    # 6. Verify all expected endpoints are registered in OpenAPI schema
    paths = set(app.openapi()["paths"].keys())
    expected_paths = {
        "/health",
        "/api/register",
        "/api/login",
        "/api/profile",
        "/api/analyze",
        "/api/analysis/history",
        "/api/analysis/{analysis_id}",
        "/api/progress",
        "/api/ingredients",
        "/api/ingredients/{ingredient_id}",
        "/api/products",
        "/api/products/{product_id}",
        "/api/preferences",
        "/api/recommendations",
        "/api/recommendations/generate",
        "/api/recommendations/history",
        "/api/routines/generate",
        "/api/routines",
        "/api/routines/{item_id}",
        "/api/chat",
        "/api/chat/history",
        "/api/chat/suggestions",
    }
    assert expected_paths.issubset(paths)
