"""Database CRUD operations for users, preferences, analyses, and history."""

from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from database.models import (
    ChatHistory,
    DetectedSkinConcern,
    Ingredient,
    Product,
    ProgressHistory,
    Recommendation,
    RoutineItem,
    SkinAnalysis,
    User,
    UserPreference,
)


def get_user_by_id(db: Session, user_id: int) -> User | None:
    """Return a User with preferences loaded, or None."""
    stmt = select(User).options(selectinload(User.preferences)).where(User.id == user_id)
    return db.scalar(stmt)


def get_user_by_email_or_username(
    db: Session, email: str | None = None, username: str | None = None
) -> User | None:
    """Lookup an existing user by email or username."""
    if email:
        user = db.scalar(select(User).where(User.email == email.lower()))
        if user:
            return user
    if username:
        return db.scalar(select(User).where(User.username == username))
    return None


def create_user(
    db: Session,
    email: str,
    username: str,
    hashed_password: str,
    full_name: str = "",
) -> User:
    """Create a new user along with a default `UserPreference` row."""
    user = User(
        email=email.lower().strip(),
        username=username.strip(),
        hashed_password=hashed_password,
        full_name=full_name.strip(),
    )
    db.add(user)
    db.flush()

    prefs = UserPreference(user_id=user.id)
    db.add(prefs)
    db.commit()
    db.refresh(user)
    return get_user_by_id(db, user.id) or user


def update_user_profile(
    db: Session,
    user: User,
    full_name: str | None = None,
    skin_type_estimate: str | None = None,
    budget_range: str | None = None,
    custom_budget_max: float | None = None,
    allergies: list[str] | None = None,
    sensitivities: list[str] | None = None,
    preferred_categories: list[str] | None = None,
    preferred_routine_complexity: str | None = None,
    questionnaire: dict[str, Any] | None = None,
    image_storage_consent: bool | None = None,
) -> User:
    """Update a user's profile and skincare preference fields."""
    if full_name is not None:
        user.full_name = full_name.strip()

    prefs = user.preferences
    if prefs is None:
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)

    if skin_type_estimate is not None:
        prefs.skin_type_estimate = skin_type_estimate
    if budget_range is not None:
        prefs.budget_range = budget_range
    if custom_budget_max is not None:
        prefs.custom_budget_max = custom_budget_max
        prefs.budget_currency = "INR"
    elif budget_range is not None and budget_range.strip().lower() != "custom":
        prefs.custom_budget_max = None
        prefs.budget_currency = "INR"
    if allergies is not None:
        prefs.allergies_json = allergies
    if sensitivities is not None:
        prefs.sensitivities_json = sensitivities
    if preferred_categories is not None:
        prefs.preferred_categories_json = preferred_categories
    if preferred_routine_complexity is not None:
        prefs.preferred_routine_complexity = preferred_routine_complexity
    if questionnaire is not None:
        prefs.questionnaire_json = questionnaire
    if image_storage_consent is not None:
        prefs.image_storage_consent = image_storage_consent

    db.commit()
    return get_user_by_id(db, user.id) or user


def create_skin_analysis_record(
    db: Session,
    user_id: int,
    model_name: str,
    model_version: str,
    consent_granted: bool,
    image_stored: bool,
    image_path: str | None,
    image_quality: dict[str, Any],
    summary_text: str,
    limitations: list[str],
    predictions: list[dict[str, Any]],
) -> SkinAnalysis:
    """Persist a skin analysis, its detected concerns, and a progress snapshot."""
    analysis = SkinAnalysis(
        user_id=user_id,
        model_name=model_name,
        model_version=model_version,
        consent_granted=consent_granted,
        image_stored=image_stored,
        image_path=image_path,
        image_quality_json=image_quality,
        summary_text=summary_text,
        limitations_json=limitations,
    )
    db.add(analysis)
    db.flush()

    detected_count = 0
    metrics_snapshot: dict[str, float] = {}
    for pred in predictions:
        if pred["is_detected"]:
            detected_count += 1
        metrics_snapshot[pred["concern_name"]] = float(pred["probability"])
        db.add(
            DetectedSkinConcern(
                analysis_id=analysis.id,
                concern_name=pred["concern_name"],
                probability=float(pred["probability"]),
                threshold_used=float(pred["threshold_used"]),
                is_detected=bool(pred["is_detected"]),
                calibrated=bool(pred.get("calibrated", False)),
                notes=str(pred.get("notes", "")),
            )
        )

    db.add(
        ProgressHistory(
            user_id=user_id,
            analysis_id=analysis.id,
            detected_count=detected_count,
            metrics_json=metrics_snapshot,
        )
    )
    db.commit()
    return get_skin_analysis_by_id(db, analysis.id, user_id) or analysis


def get_skin_analysis_history(db: Session, user_id: int) -> list[SkinAnalysis]:
    """Return all analyses belonging to `user_id`, newest first."""
    stmt = (
        select(SkinAnalysis)
        .options(selectinload(SkinAnalysis.concerns))
        .where(SkinAnalysis.user_id == user_id)
        .order_by(SkinAnalysis.created_at.desc(), SkinAnalysis.id.desc())
    )
    return list(db.scalars(stmt).all())


def get_skin_analysis_by_id(
    db: Session, analysis_id: int, user_id: int
) -> SkinAnalysis | None:
    """Return a single analysis owned by `user_id`, or None."""
    stmt = (
        select(SkinAnalysis)
        .options(selectinload(SkinAnalysis.concerns))
        .where(SkinAnalysis.id == analysis_id, SkinAnalysis.user_id == user_id)
    )
    return db.scalar(stmt)


def delete_skin_analysis_by_id(
    db: Session, analysis_id: int, user_id: int
) -> tuple[bool, bool]:
    """Delete an analysis owned by `user_id` and remove any stored facial image.

    Returns:
        `(deleted_from_db, deleted_image_file)`
    """
    analysis = get_skin_analysis_by_id(db, analysis_id, user_id)
    if analysis is None:
        return False, False

    deleted_file = False
    if analysis.image_stored and analysis.image_path:
        file_path = Path(analysis.image_path)
        if file_path.is_file():
            try:
                file_path.unlink()
                deleted_file = True
            except OSError:
                deleted_file = False

    db.delete(analysis)
    db.commit()
    return True, deleted_file


def get_user_recommendations(db: Session, user_id: int) -> list[Recommendation]:
    """Fetch saved skincare recommendations for a user (newest first)."""
    stmt = (
        select(Recommendation)
        .where(Recommendation.user_id == user_id)
        .order_by(Recommendation.created_at.desc(), Recommendation.id.desc())
    )
    return list(db.scalars(stmt).all())


def list_ingredients(
    db: Session,
    search: str | None = None,
    concern: str | None = None,
) -> list[Ingredient]:
    """Return curated ingredients optionally filtered by search text or concern."""
    rows = list(db.scalars(select(Ingredient).order_by(Ingredient.name.asc())).all())
    if search:
        q = search.strip().lower()
        rows = [
            r
            for r in rows
            if q in r.name.lower() or q in r.purpose.lower() or q in r.benefits.lower()
        ]
    if concern:
        c_q = concern.strip().lower()
        rows = [
            r
            for r in rows
            if any(c_q in str(item).lower() for item in (r.compatible_concerns_json or []))
        ]
    return rows


def get_ingredient_by_id(db: Session, ingredient_id: int) -> Ingredient | None:
    """Return a single Ingredient by ID, or None."""
    return db.get(Ingredient, ingredient_id)


def list_products(
    db: Session,
    category: str | None = None,
    price_tier: str | None = None,
    max_price: float | None = None,
    skin_type: str | None = None,
) -> list[Product]:
    """Return curated products optionally filtered by category, tier, INR price, or skin type."""
    stmt = select(Product).order_by(Product.category.asc(), Product.price_inr.asc())
    rows = list(db.scalars(stmt).all())
    if category:
        cat_q = category.strip().lower()
        rows = [r for r in rows if r.category.lower() == cat_q]
    if price_tier:
        tier_q = price_tier.strip().lower()
        rows = [r for r in rows if r.price_tier.lower() == tier_q]
    if max_price is not None:
        rows = [r for r in rows if r.price_inr <= max_price]
    if skin_type:
        st_q = skin_type.strip().lower()
        rows = [
            r
            for r in rows
            if any(st_q == str(s).lower() for s in (r.suitable_skin_types_json or []))
        ]
    return rows


def get_product_by_id(db: Session, product_id: int) -> Product | None:
    """Return a single Product by ID, or None."""
    return db.get(Product, product_id)


def save_generated_recommendations(
    db: Session,
    user_id: int,
    analysis_id: int | None,
    items: list[dict[str, Any]],
    excluded_summary: list[dict[str, Any]],
) -> list[Recommendation]:
    """Persist newly generated product recommendations for a user."""
    created: list[Recommendation] = []
    for item in items:
        rec = Recommendation(
            user_id=user_id,
            analysis_id=analysis_id,
            product_id=item.get("product_id"),
            routine_type=item.get("routine_type", "daily"),
            category=item["category"],
            title=item["title"],
            brand=item.get("brand", ""),
            rationale=item["rationale"],
            ingredients_json=item.get("ingredients", []),
            price_inr=float(item.get("price_inr", 0.0)),
            original_currency=str(item.get("original_currency", "INR")),
            estimated_price_range=item.get("estimated_price_range", ""),
            product_size=str(item.get("product_size", "")),
            rating=float(item["rating"]) if item.get("rating") is not None else None,
            product_url=str(item.get("product_url", "")),
            image_url=str(item.get("image_url", "")),
            score=float(item.get("score", 0.0)),
            excluded_products_json=excluded_summary,
        )
        db.add(rec)
        created.append(rec)
    db.commit()
    for rec in created:
        db.refresh(rec)
    return created


def replace_user_routines(
    db: Session,
    user_id: int,
    analysis_id: int | None,
    routine_rows: list[dict[str, Any]],
) -> list[RoutineItem]:
    """Replace the user's current AM/PM routine steps with newly generated ones."""
    db.execute(delete(RoutineItem).where(RoutineItem.user_id == user_id))
    created: list[RoutineItem] = []
    for row in routine_rows:
        item = RoutineItem(
            user_id=user_id,
            analysis_id=analysis_id,
            product_id=row.get("product_id"),
            routine_type=row["routine_type"],
            step_order=int(row["step_order"]),
            category=row["category"],
            product_name=row["product_name"],
            brand=row.get("brand", ""),
            ingredients_json=row.get("ingredients", []),
            price_usd=float(row.get("price_usd", 0.0)),
            price_inr=float(row.get("price_inr", 0.0)),
            original_currency=str(row.get("original_currency", "INR")),
            product_size=str(row.get("product_size", "")),
            product_url=str(row.get("product_url", "")),
            image_url=str(row.get("image_url", "")),
            explanation=row["explanation"],
            compatibility_notes=row.get("compatibility_notes", ""),
            is_custom_modified=bool(row.get("is_custom_modified", False)),
        )
        db.add(item)
        created.append(item)
    db.commit()
    for item in created:
        db.refresh(item)
    return created


def get_user_routines(db: Session, user_id: int) -> list[RoutineItem]:
    """Fetch the user's saved morning and evening routine items ordered by step."""
    stmt = (
        select(RoutineItem)
        .where(RoutineItem.user_id == user_id)
        .order_by(RoutineItem.routine_type.asc(), RoutineItem.step_order.asc())
    )
    return list(db.scalars(stmt).all())


def update_routine_item_for_user(
    db: Session,
    user_id: int,
    item_id: int,
    product_id: int | None = None,
    product_name: str | None = None,
    explanation: str | None = None,
) -> RoutineItem | None:
    """Allow a user to customize an existing routine step safely."""
    item = db.scalar(
        select(RoutineItem).where(RoutineItem.id == item_id, RoutineItem.user_id == user_id)
    )
    if item is None:
        return None
    if product_id is not None:
        prod = db.get(Product, product_id)
        if prod is not None:
            item.product_id = prod.id
            item.product_name = prod.name
            item.brand = prod.brand
            item.category = prod.category
            item.ingredients_json = list(prod.ingredients_json or [])
            item.price_usd = prod.price_usd
            item.price_inr = prod.price_inr
            item.original_currency = prod.original_currency
            item.product_size = prod.product_size
            item.product_url = prod.product_url
            item.image_url = prod.image_url
    if product_name is not None:
        item.product_name = product_name.strip()
    if explanation is not None:
        item.explanation = explanation.strip()
    item.is_custom_modified = True
    db.commit()
    db.refresh(item)
    return item


def add_chat_message(
    db: Session,
    user_id: int,
    role: str,
    message: str,
    analysis_id: int | None = None,
) -> ChatHistory:
    """Persist a single chat turn (`user` or `assistant`) in `chat_history`."""
    row = ChatHistory(
        user_id=user_id,
        analysis_id=analysis_id,
        role=role,
        message=message,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_chat_history(db: Session, user_id: int, limit: int = 50) -> list[ChatHistory]:
    """Return the user's most recent chat messages in chronological order."""
    stmt = (
        select(ChatHistory)
        .where(ChatHistory.user_id == user_id)
        .order_by(ChatHistory.created_at.desc(), ChatHistory.id.desc())
        .limit(limit)
    )
    rows = list(db.scalars(stmt).all())
    rows.reverse()
    return rows


def clear_chat_history(db: Session, user_id: int) -> int:
    """Delete all chat messages belonging to `user_id` and return count removed."""
    result = db.execute(delete(ChatHistory).where(ChatHistory.user_id == user_id))
    db.commit()
    return int(result.rowcount or 0)


def get_progress_history(db: Session, user_id: int) -> list[ProgressHistory]:
    """Return chronological progress snapshots for `user_id`."""
    stmt = (
        select(ProgressHistory)
        .where(ProgressHistory.user_id == user_id)
        .order_by(ProgressHistory.recorded_at.asc(), ProgressHistory.id.asc())
    )
    return list(db.scalars(stmt).all())
