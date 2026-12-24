"""Phase 4 integration tests: auth, ML inference, SQLite persistence, and error handling."""

from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
import numpy as np
import pandas as pd
from PIL import Image
import pytest
from sqlalchemy import inspect

from backend.app import create_app
from database.models import DetectedSkinConcern, ProgressHistory, SkinAnalysis
from database.session import Base, create_db_engine, get_db, init_db
from sqlalchemy.orm import sessionmaker
from utils.config import PROJECT_ROOT, get_settings


@pytest.fixture()
def isolated_client(tmp_path: Path, monkeypatch):
    """Create a FastAPI TestClient wired to an isolated temp SQLite DB and upload dir."""
    db_path = tmp_path / "test_dermaai.db"
    upload_dir = tmp_path / "uploads"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )

    # Override upload directory so test facial images are isolated in tmp_path.
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal, test_engine, upload_dir


def _register_and_get_headers(
    client: TestClient,
    email: str = "alice@example.com",
    username: str = "alice",
    password: str = "StrongPass123",
) -> dict[str, str]:
    resp = client.post(
        "/api/register",
        json={
            "email": email,
            "username": username,
            "password": password,
            "full_name": "Alice Tester",
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_all_nine_sqlite_tables_exist(isolated_client) -> None:
    """Verify SQLAlchemy creates all 9 required SQLite tables."""
    _, _, test_engine, _ = isolated_client
    inspector = inspect(test_engine)
    table_names = set(inspector.get_table_names())
    expected = {
        "users",
        "user_preferences",
        "skin_analysis",
        "detected_skin_concerns",
        "recommendations",
        "products",
        "ingredients",
        "chat_history",
        "progress_history",
    }
    assert expected.issubset(table_names)


def test_health_reports_loaded_model_and_database(isolated_client) -> None:
    """Verify `/health` reports database connectivity and loaded Phase 3 model."""
    client, _, _, _ = isolated_client
    resp = client.get("/health")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["status"] == "ok"
    assert payload["database_connected"] is True
    assert payload["ml_models_loaded"] is True
    assert payload["model_name"] == "mobilenet_v3_large"


def test_missing_checkpoint_returns_503_gracefully(tmp_path: Path) -> None:
    """Verify missing model checkpoints report degraded ML status and 503 on analyze."""
    db_path = tmp_path / "missing_ckpt.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

    app = create_app(saved_models_dir=tmp_path / "nonexistent_models")
    app.dependency_overrides[get_db] = lambda: (yield from _yield_session(TestingSessionLocal))

    with TestClient(app) as client:
        health = client.get("/health").json()
        assert health["ml_models_loaded"] is False
        headers = _register_and_get_headers(client, email="bob@example.com", username="bob")

        # Create a valid sharp non-face image using close-up mode to reach model check.
        arr = np.random.default_rng(42).integers(40, 200, size=(128, 128, 3), dtype=np.uint8)
        buf = BytesIO()
        Image.fromarray(arr, mode="RGB").save(buf, format="PNG")
        resp = client.post(
            "/api/analyze",
            headers=headers,
            files={"file": ("patch.png", buf.getvalue(), "image/png")},
            data={"allow_close_up_skin": "true"},
        )
        assert resp.status_code == 503


def _yield_session(session_factory):
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def test_registration_login_and_invalid_credentials(isolated_client) -> None:
    """Verify user registration, duplicate rejection, login, and password security."""
    client, _, _, _ = isolated_client
    _register_and_get_headers(client)

    dup = client.post(
        "/api/register",
        json={
            "email": "alice@example.com",
            "username": "alice2",
            "password": "StrongPass123",
        },
    )
    assert dup.status_code == 409

    bad_login = client.post(
        "/api/login",
        json={"username_or_email": "alice", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/login",
        json={"username_or_email": "alice@example.com", "password": "StrongPass123"},
    )
    assert good_login.status_code == 200
    body = good_login.json()
    assert "access_token" in body
    assert "hashed_password" not in body["user"]


def test_profile_protection_and_update(isolated_client) -> None:
    """Verify `/api/profile` requires auth and persists preference updates."""
    client, _, _, _ = isolated_client
    assert client.get("/api/profile").status_code == 401

    headers = _register_and_get_headers(client)
    put_resp = client.put(
        "/api/profile",
        headers=headers,
        json={
            "skin_type_estimate": "Combination",
            "budget_range": "low",
            "allergies": ["fragrance"],
            "image_storage_consent": True,
        },
    )
    assert put_resp.status_code == 200
    prefs = put_resp.json()["preferences"]
    assert prefs["skin_type_estimate"] == "Combination"
    assert prefs["budget_range"] == "low"
    assert prefs["allergies"] == ["fragrance"]
    assert prefs["image_storage_consent"] is True


def test_real_scin_image_inference_persistence_history_and_deletion(isolated_client) -> None:
    """End-to-end test: real SCIN facial image -> PyTorch model -> SQLite -> retrieve -> delete."""
    client, SessionFactory, _, upload_dir = isolated_client
    headers = _register_and_get_headers(client)
    other_headers = _register_and_get_headers(
        client, email="other@example.com", username="otheruser"
    )

    proc_dir = PROJECT_ROOT / "ml" / "data" / "processed" / "scin_head_neck"
    test_df = pd.read_csv(proc_dir / "test.csv")
    face_rows = test_df[test_df["detected_faces_count"] >= 1]
    assert not face_rows.empty
    sample_path = PROJECT_ROOT / "ml" / "data" / "raw" / "scin" / str(
        face_rows.iloc[0]["relative_raw_path"]
    )

    with sample_path.open("rb") as f:
        img_bytes = f.read()

    # 1. Analyze with explicit image-storage consent
    resp = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": (sample_path.name, img_bytes, "image/png")},
        data={"consent_to_store_image": "true", "allow_close_up_skin": "false"},
    )
    assert resp.status_code == 201, resp.text
    analysis = resp.json()
    analysis_id = analysis["id"]
    assert analysis["model_name"] == "mobilenet_v3_large"
    assert analysis["image_stored"] is True
    assert analysis["consent_granted"] is True
    assert len(analysis["predictions"]) == 5
    for pred in analysis["predictions"]:
        assert 0.0 <= pred["probability"] <= 1.0
        assert pred["calibrated"] is False
    assert "does not diagnose" in analysis["disclaimer"].lower()

    # Verify DB records exist directly in SQLite
    with SessionFactory() as db:
        db_row = db.get(SkinAnalysis, analysis_id)
        assert db_row is not None and db_row.image_path is not None
        saved_image_file = Path(db_row.image_path)
        assert saved_image_file.is_file()
        assert db.query(DetectedSkinConcern).filter_by(analysis_id=analysis_id).count() == 5
        assert db.query(ProgressHistory).filter_by(analysis_id=analysis_id).count() == 1

    # 2. Retrieve via history, detail, and recommendations endpoints
    hist_resp = client.get("/api/analysis/history", headers=headers)
    assert hist_resp.status_code == 200
    assert hist_resp.json()["total"] == 1
    assert hist_resp.json()["items"][0]["id"] == analysis_id

    detail_resp = client.get(f"/api/analysis/{analysis_id}", headers=headers)
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == analysis_id

    # Cross-user access must be denied (404)
    assert client.get(f"/api/analysis/{analysis_id}", headers=other_headers).status_code == 404

    rec_resp = client.get("/api/recommendations", headers=headers)
    assert rec_resp.status_code == 200
    assert rec_resp.json()["latest_analysis_id"] == analysis_id

    # 3. Delete analysis and confirm stored facial image + DB row are removed
    del_resp = client.delete(f"/api/analysis/{analysis_id}", headers=headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True
    assert del_resp.json()["stored_image_deleted"] is True
    assert not saved_image_file.exists()
    assert client.get(f"/api/analysis/{analysis_id}", headers=headers).status_code == 404


def test_analyze_without_consent_never_writes_image_file(isolated_client) -> None:
    """Verify no facial image is saved on disk when consent_to_store_image is False."""
    client, _, _, upload_dir = isolated_client
    headers = _register_and_get_headers(client)

    arr = np.random.default_rng(7).integers(30, 210, size=(128, 128, 3), dtype=np.uint8)
    buf = BytesIO()
    Image.fromarray(arr, mode="RGB").save(buf, format="PNG")

    resp = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("skin_patch.png", buf.getvalue(), "image/png")},
        data={"consent_to_store_image": "false", "allow_close_up_skin": "true"},
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["image_stored"] is False
    assert not upload_dir.exists() or list(upload_dir.rglob("*")) == []


def test_invalid_uploads_and_face_rejection(isolated_client) -> None:
    """Verify unsupported files, corrupted bytes, blur, and non-face images are rejected."""
    client, _, _, _ = isolated_client
    headers = _register_and_get_headers(client)

    # 1. Unsupported extension
    r_txt = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert r_txt.status_code == 400

    # 2. Corrupted PNG
    r_corrupt = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("broken.png", b"not_a_png", "image/png")},
    )
    assert r_corrupt.status_code == 400

    # 3. Blurry / flat dark image
    flat_img = np.full((128, 128, 3), 100, dtype=np.uint8)
    buf_blur = BytesIO()
    Image.fromarray(flat_img, mode="RGB").save(buf_blur, format="PNG")
    r_blur = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("blurry.png", buf_blur.getvalue(), "image/png")},
    )
    assert r_blur.status_code == 422

    # 4. Sharp random noise image without a face (require_face=True by default)
    noise = np.random.default_rng(99).integers(30, 210, size=(128, 128, 3), dtype=np.uint8)
    buf_noise = BytesIO()
    Image.fromarray(noise, mode="RGB").save(buf_noise, format="PNG")
    r_noface = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": ("noise.png", buf_noise.getvalue(), "image/png")},
    )
    assert r_noface.status_code == 422
    assert "face" in r_noface.json()["detail"].lower()
