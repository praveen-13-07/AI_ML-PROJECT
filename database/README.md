# Database Module (`database/`)

This package manages the **SQLite** database via **SQLAlchemy 2.0**.

## Files
- `session.py`: Configures the SQLite engine (with `PRAGMA foreign_keys=ON`), `SessionLocal`, FastAPI `get_db()` dependency, and `init_db()`.
- `models.py`: Defines all 9 relational tables with primary keys, foreign keys, cascades, and UTC timestamps:
  1. `users`
  2. `user_preferences`
  3. `skin_analysis`
  4. `detected_skin_concerns`
  5. `recommendations`
  6. `products`
  7. `ingredients`
  8. `chat_history`
  9. `progress_history`
- `crud.py`: Reusable database operations for user creation, profile/preference updates, persisting ML analysis & progress records, querying history, and deleting analyses + stored facial images.

## Privacy Guarantees
- Facial images are only written to disk when explicit consent is granted.
- Deleting an analysis (`DELETE /api/analysis/{analysis_id}`) deletes both the stored facial image file and the cascading SQLite records.
