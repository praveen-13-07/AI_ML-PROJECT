"""Application configuration loaded safely from environment variables.

This module uses `python-dotenv` and `pydantic-settings` to read values from
`<project_root>/.env` (if present) using an absolute path, while providing
sensible defaults for local development. Secret keys are kept strictly on the
backend and must never be imported into frontend components.
"""

from functools import lru_cache
from pathlib import Path
import os

from dotenv import dotenv_values
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Resolve the project root directory (parent of `utils/`) and absolute `.env` path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = (PROJECT_ROOT / ".env").resolve()
DEFAULT_SECRET_KEY = "change_this_to_a_long_random_secret_string"


def read_env_file_values(env_file: Path = ENV_FILE) -> dict[str, str]:
    """Read key/value pairs from `.env` using `python-dotenv` without mutating `os.environ`."""
    if not env_file.is_file():
        return {}
    raw_values = dotenv_values(env_file, encoding="utf-8")
    return {
        str(k): str(v)
        for k, v in raw_values.items()
        if k is not None and v is not None
    }


def _env_file_signature(env_file: Path = ENV_FILE) -> tuple[bool, int, int]:
    """Return a lightweight `(exists, mtime_ns, size)` fingerprint for `.env`."""
    try:
        stat = env_file.stat()
        return (True, stat.st_mtime_ns, stat.st_size)
    except OSError:
        return (False, 0, 0)


class Settings(BaseSettings):
    """Typed application settings for DermaAI."""

    app_name: str = "DermaAI"
    app_version: str = "0.1.0-phase1"
    environment: str = "development"
    debug: bool = True

    # Backend server configuration
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    api_base_url: str = "http://127.0.0.1:8000"
    cors_allowed_origins: str = (
        "http://localhost:8501,http://127.0.0.1:8501,"
        "http://localhost:8502,http://127.0.0.1:8502"
    )

    # Database configuration
    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'dermaai.db').as_posix()}"

    # Upload and privacy settings
    upload_dir: str = str(PROJECT_ROOT / "uploads")
    max_upload_size_mb: int = 10
    consent_required: bool = True

    # Backend-only LLM settings (used in Phase 6)
    llm_provider: str = "openai"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = ""
    llm_timeout_seconds: float = 30.0

    # Security key (used in Phase 4)
    secret_key: str = DEFAULT_SECRET_KEY

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins from `CORS_ALLOWED_ORIGINS`."""
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_allowed_origins.split(",")
            if origin.strip()
        ]

    def validate_production_security(self) -> None:
        """Fail fast when running in production with a missing or default `SECRET_KEY`.

        Never includes secret values in exception messages or logs.
        """
        if self.environment.strip().lower() != "production":
            return
        key = self.secret_key.strip()
        if not key or key == DEFAULT_SECRET_KEY or len(key) < 16:
            raise RuntimeError(
                "Invalid production security configuration: SECRET_KEY must be set to a "
                "non-default random value of at least 16 characters when ENVIRONMENT=production."
            )

    @model_validator(mode="after")
    def _fallback_empty_env_vars_to_dotenv(self) -> "Settings":
        """If an OS env var is set to empty string, fall back to non-empty `.env` values."""
        dotenv_map = read_env_file_values(ENV_FILE)
        for env_key, attr_name in (
            ("LLM_PROVIDER", "llm_provider"),
            ("OPENAI_API_KEY", "openai_api_key"),
            ("GEMINI_API_KEY", "gemini_api_key"),
            ("LLM_MODEL", "llm_model"),
            ("LLM_BASE_URL", "llm_base_url"),
        ):
            current_val = str(getattr(self, attr_name, "") or "").strip()
            env_os_val = os.environ.get(env_key)
            dotenv_val = dotenv_map.get(env_key, "").strip()
            # Only recover from `.env` if an empty OS env var masked a non-empty `.env` value.
            if not current_val and env_os_val == "" and dotenv_val:
                setattr(self, attr_name, dotenv_val)
        return self


@lru_cache(maxsize=4)
def _load_cached_settings(env_file_str: str, env_signature: tuple[bool, int, int]) -> Settings:
    """Cache `Settings` per `.env` file path & signature so edits to `.env` reload automatically."""
    _ = env_signature
    return Settings(_env_file=env_file_str)


def get_settings() -> Settings:
    """Return `Settings`, automatically reloading if `.env` changed on disk."""
    return _load_cached_settings(str(ENV_FILE), _env_file_signature(ENV_FILE))


def reload_settings() -> Settings:
    """Clear the cached Settings instance and reload values from `.env` and environment."""
    _load_cached_settings.cache_clear()
    return get_settings()
