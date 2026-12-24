"""Database engine, session factory, and schema initialization/migration (SQLite & PostgreSQL)."""

from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from utils.config import get_settings
from utils.currency import USD_TO_INR_RATE, normalize_price_range_label


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM tables in DermaAI."""


def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Ensure SQLite enforces foreign key constraints and cascade deletes."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def normalize_database_url(database_url: str) -> str:
    """Normalize PostgreSQL URLs to SQLAlchemy's `psycopg` v3 dialect.

    Converts legacy `postgres://` and generic `postgresql://` URLs (commonly
    provided by Render, Neon, Supabase, and Railway) to `postgresql+psycopg://`
    so they work with `psycopg[binary]` without requiring `psycopg2`.
    """
    url = database_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy Engine configured for SQLite or PostgreSQL."""
    raw_url = database_url or get_settings().database_url
    url = normalize_database_url(raw_url)
    is_sqlite = url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True,
        future=True,
    )
    if is_sqlite:
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def _apply_safe_sqlite_migrations(target_engine: Engine) -> None:
    """Safely add columns to existing SQLite tables and normalize legacy currency/score rows once."""
    if not str(target_engine.url).startswith("sqlite"):
        return

    expected_additions: dict[str, list[tuple[str, str]]] = {
        "user_preferences": [
            ("preferred_categories_json", "JSON NOT NULL DEFAULT '[]'"),
            ("custom_budget_max", "FLOAT"),
            ("budget_currency", "VARCHAR(10) NOT NULL DEFAULT 'INR'"),
        ],
        "recommendations": [
            ("product_id", "INTEGER"),
            ("brand", "VARCHAR(150) NOT NULL DEFAULT ''"),
            ("price_inr", "FLOAT NOT NULL DEFAULT 0.0"),
            ("original_currency", "VARCHAR(10) NOT NULL DEFAULT 'INR'"),
            ("product_size", "VARCHAR(80) NOT NULL DEFAULT ''"),
            ("rating", "FLOAT"),
            ("product_url", "VARCHAR(500) NOT NULL DEFAULT ''"),
            ("image_url", "VARCHAR(500) NOT NULL DEFAULT ''"),
            ("score", "FLOAT NOT NULL DEFAULT 0.0"),
            ("excluded_products_json", "JSON NOT NULL DEFAULT '[]'"),
        ],
        "products": [
            ("price_inr", "FLOAT NOT NULL DEFAULT 0.0"),
            ("original_currency", "VARCHAR(10) NOT NULL DEFAULT 'INR'"),
            ("product_size", "VARCHAR(80) NOT NULL DEFAULT ''"),
            ("rating", "FLOAT"),
            ("product_url", "VARCHAR(500) NOT NULL DEFAULT ''"),
            ("image_url", "VARCHAR(500) NOT NULL DEFAULT ''"),
            ("usage_instructions", "TEXT NOT NULL DEFAULT ''"),
            ("is_sample_catalog", "BOOLEAN NOT NULL DEFAULT 1"),
            ("is_fragrance_free", "BOOLEAN NOT NULL DEFAULT 1"),
            ("spf_rating", "INTEGER"),
        ],
        "routine_items": [
            ("price_inr", "FLOAT NOT NULL DEFAULT 0.0"),
            ("original_currency", "VARCHAR(10) NOT NULL DEFAULT 'INR'"),
            ("product_size", "VARCHAR(80) NOT NULL DEFAULT ''"),
            ("product_url", "VARCHAR(500) NOT NULL DEFAULT ''"),
            ("image_url", "VARCHAR(500) NOT NULL DEFAULT ''"),
        ],
        "ingredients": [
            ("description", "TEXT NOT NULL DEFAULT ''"),
            ("skin_compatibility_json", "JSON NOT NULL DEFAULT '[]'"),
            ("usage_info", "TEXT NOT NULL DEFAULT ''"),
        ],
    }

    inspector = inspect(target_engine)
    existing_tables = set(inspector.get_table_names())
    added_cols: set[tuple[str, str]] = set()
    with target_engine.begin() as conn:
        for table_name, columns in expected_additions.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    conn.execute(
                        text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}")
                    )
                    added_cols.add((table_name, col_name))

        # One-time conversion of legacy USD budget ceiling if `budget_currency` was newly added.
        if ("user_preferences", "budget_currency") in added_cols:
            conn.execute(
                text(
                    "UPDATE user_preferences "
                    "SET custom_budget_max = ROUND(custom_budget_max * :rate, 0), budget_currency = 'INR' "
                    "WHERE custom_budget_max IS NOT NULL AND custom_budget_max <= 500.0"
                ),
                {"rate": USD_TO_INR_RATE},
            )

        # One-time backfill for legacy products / routine_items that only stored price_usd.
        if "products" in existing_tables:
            conn.execute(
                text(
                    "UPDATE products "
                    "SET price_inr = ROUND(price_usd * :rate, 2), original_currency = 'USD' "
                    "WHERE (price_inr IS NULL OR price_inr = 0.0) AND price_usd > 0"
                ),
                {"rate": USD_TO_INR_RATE},
            )
        if "routine_items" in existing_tables:
            conn.execute(
                text(
                    "UPDATE routine_items "
                    "SET price_inr = ROUND(price_usd * :rate, 2), original_currency = 'USD' "
                    "WHERE (price_inr IS NULL OR price_inr = 0.0) AND price_usd > 0"
                ),
                {"rate": USD_TO_INR_RATE},
            )

        # Normalize legacy unscaled additive recommendation scores (> 1.0) and "$" price strings once.
        if "recommendations" in existing_tables:
            conn.execute(
                text(
                    "UPDATE recommendations "
                    "SET score = MIN(0.98, ROUND(score / 16.0, 4)) "
                    "WHERE score > 1.0"
                )
            )
            legacy_recs = conn.execute(
                text(
                    "SELECT id, estimated_price_range, price_inr FROM recommendations "
                    "WHERE estimated_price_range LIKE '%$%' OR price_inr = 0.0"
                )
            ).fetchall()
            for rec_id, price_str, cur_inr in legacy_recs:
                if (cur_inr or 0.0) > 0:
                    continue
                inr_val, new_str = normalize_price_range_label(str(price_str or ""), price_inr=float(cur_inr or 0.0))
                if inr_val > 0:
                    conn.execute(
                        text(
                            "UPDATE recommendations "
                            "SET price_inr = :inr, original_currency = 'USD', estimated_price_range = :lbl "
                            "WHERE id = :rid"
                        ),
                        {"inr": inr_val, "lbl": new_str, "rid": rec_id},
                    )


def init_db(target_engine: Engine | None = None) -> None:
    """Create missing tables and apply safe non-destructive schema migrations."""
    import database.models  # noqa: F401

    active_engine = target_engine or engine
    Base.metadata.create_all(bind=active_engine)
    _apply_safe_sqlite_migrations(active_engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session and closing it afterward."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_health(db: Session) -> bool:
    """Verify the database connection responds cleanly to a lightweight query."""
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
