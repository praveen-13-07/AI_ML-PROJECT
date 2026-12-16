# Recommendation Engine (`recommendation/`)

This package implements DermaAI's modular hybrid rule-based skincare recommendation
and AM/PM routine generation engine, completely decoupled from FastAPI routes and
PyTorch model inference.

## Modules
- `catalog.py`: Curated catalog of 14 ingredients (including all 10 required actives/humectants) and 19 transparently labeled sample products (`is_sample_catalog=True`), with idempotent SQLite seeding (`seed_catalog()`).
- `questionnaire.py`: Interprets the 5-question skin profile survey (`Oily`, `Dry`, `Normal`, `Combination`, `Uncertain`) and maps observable SCIN predictions safely to cosmetic focus areas without medical claims.
- `filters.py`: Enforces strict allergy/sensitivity exclusions (with synonym matching) and budget filtering (`Budget`, `Mid-range`, `Premium`, `Custom`) without ever sacrificing allergy safety.
- `engine.py`: Deterministic scoring and ranking engine that combines skin profile, SCIN focus, matched ingredients, allergies, and budget to produce explainable recommendations.
- `routine.py`: Builds minimalist, non-excessive AM and PM skincare routines with ingredient conflict checks (e.g., never pairing Retinol with AHA/BHA acids).
