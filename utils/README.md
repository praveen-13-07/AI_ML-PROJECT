# Utilities Module (`utils/`)

This package contains reusable configuration and helper functions shared across DermaAI modules.

## Phase 1 Files
- `config.py`: Loads environment variables from `.env` using `pydantic-settings` and provides typed application settings without exposing sensitive keys to the frontend.
