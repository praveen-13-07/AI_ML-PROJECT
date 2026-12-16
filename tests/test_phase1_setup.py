"""Phase 1 verification tests for DermaAI project structure and FastAPI setup."""

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import app
from utils.config import PROJECT_ROOT, get_settings


client = TestClient(app)


def test_project_folder_structure_exists() -> None:
    """Ensure all required Phase 1 directories and root files are present."""
    expected_dirs = [
        "frontend",
        "backend",
        "ml",
        "ml/data",
        "ml/notebooks",
        "ml/models",
        "ml/evaluation",
        "ml/inference",
        "ml/saved_models",
        "recommendation",
        "chatbot",
        "database",
        "utils",
        "tests",
        "docs",
    ]
    for relative_dir in expected_dirs:
        assert (PROJECT_ROOT / relative_dir).is_dir(), f"Missing directory: {relative_dir}"

    expected_files = [
        "README.md",
        "requirements.txt",
        ".env.example",
        ".gitignore",
        "main.py",
    ]
    for relative_file in expected_files:
        assert (PROJECT_ROOT / relative_file).is_file(), f"Missing file: {relative_file}"


def test_settings_load_defaults() -> None:
    """Verify configuration loads with expected non-empty defaults."""
    settings = get_settings()
    assert settings.app_name == "DermaAI"
    assert settings.backend_port > 0
    assert settings.consent_required is True


def test_root_endpoint() -> None:
    """Verify the FastAPI root endpoint returns metadata and disclaimer."""
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["app"] == "DermaAI"
    assert "disclaimer" in payload


def test_health_endpoint_reports_ml_status_honestly() -> None:
    """Verify `/health` responds cleanly and matches whether Phase 3 model exists."""
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    expected_loaded = (PROJECT_ROOT / "ml" / "saved_models" / "best_model_config.json").is_file()
    assert payload["ml_models_loaded"] is expected_loaded
