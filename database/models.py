"""SQLAlchemy ORM models for all DermaAI SQLite database tables.

Tables (Phases 4 & 5):
- users
- user_preferences
- skin_analysis
- detected_skin_concerns
- recommendations
- products
- ingredients
- product_ingredients
- routine_items
- chat_history
- progress_history
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.session import Base


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class User(Base):
    """Registered DermaAI user account."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    preferences: Mapped["UserPreference | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    analyses: Mapped[list["SkinAnalysis"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    recommendations: Mapped[list["Recommendation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    routine_items: Mapped[list["RoutineItem"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[list["ChatHistory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    progress_entries: Mapped[list["ProgressHistory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserPreference(Base):
    """User skin profile, allergies, budget range, and facial image consent."""

    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    skin_type_estimate: Mapped[str] = mapped_column(String(50), default="Uncertain", nullable=False)
    budget_range: Mapped[str] = mapped_column(String(50), default="medium", nullable=False)
    custom_budget_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    budget_currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    allergies_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    sensitivities_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preferred_categories_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preferred_routine_complexity: Mapped[str] = mapped_column(String(50), default="simple", nullable=False)
    questionnaire_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    image_storage_consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="preferences")


class SkinAnalysis(Base):
    """Top-level record for a single facial skin analysis session."""

    __tablename__ = "skin_analysis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), default="phase3-v1", nullable=False)
    consent_granted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    image_stored: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    image_quality_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    summary_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    limitations_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    user: Mapped["User"] = relationship(back_populates="analyses")
    concerns: Mapped[list["DetectedSkinConcern"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    recommendations: Mapped[list["Recommendation"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    routine_items: Mapped[list["RoutineItem"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    progress_entries: Mapped[list["ProgressHistory"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[list["ChatHistory"]] = relationship(back_populates="analysis")


class DetectedSkinConcern(Base):
    """Per-attribute ML prediction score belonging to a `SkinAnalysis`."""

    __tablename__ = "detected_skin_concerns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("skin_analysis.id", ondelete="CASCADE"), nullable=False, index=True
    )
    concern_name: Mapped[str] = mapped_column(String(100), nullable=False)
    probability: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_used: Mapped[float] = mapped_column(Float, nullable=False)
    is_detected: Mapped[bool] = mapped_column(Boolean, nullable=False)
    calibrated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str] = mapped_column(String(255), default="", nullable=False)

    analysis: Mapped["SkinAnalysis"] = relationship(back_populates="concerns")


class Ingredient(Base):
    """Curated cosmetic skincare ingredient knowledge entry."""

    __tablename__ = "ingredients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    benefits: Mapped[str] = mapped_column(Text, nullable=False)
    cautions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    usage_info: Mapped[str] = mapped_column(Text, default="", nullable=False)
    compatible_concerns_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    skin_compatibility_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    avoid_combinations_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    product_links: Mapped[list["ProductIngredient"]] = relationship(
        back_populates="ingredient", cascade="all, delete-orphan"
    )


class Product(Base):
    """Curated skincare product catalog entry (explicitly flagged when sample catalog)."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    brand: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    price_usd: Mapped[float] = mapped_column(Float, nullable=False)
    price_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    original_currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    price_tier: Mapped[str] = mapped_column(String(50), nullable=False)  # Budget / Mid-range / Premium
    product_size: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    product_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    image_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    suitable_skin_types_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    target_concerns_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    ingredients_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    usage_instructions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_sample_catalog: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_fragrance_free: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    spf_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    ingredient_links: Mapped[list["ProductIngredient"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )


class ProductIngredient(Base):
    """Many-to-many link between curated products and ingredients."""

    __tablename__ = "product_ingredients"
    __table_args__ = (
        UniqueConstraint("product_id", "ingredient_id", name="uq_product_ingredient"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ingredient_id: Mapped[int] = mapped_column(
        ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_note: Mapped[str] = mapped_column(String(100), default="active_or_base", nullable=False)

    product: Mapped["Product"] = relationship(back_populates="ingredient_links")
    ingredient: Mapped["Ingredient"] = relationship(back_populates="product_links")


class Recommendation(Base):
    """Stored skincare product recommendation linked to user, analysis, and product."""

    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    analysis_id: Mapped[int | None] = mapped_column(
        ForeignKey("skin_analysis.id", ondelete="SET NULL"), nullable=True, index=True
    )
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True
    )
    routine_type: Mapped[str] = mapped_column(String(50), nullable=False)  # morning / evening
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    brand: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    ingredients_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    price_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    original_currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    estimated_price_range: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    product_size: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    product_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    image_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    excluded_products_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user: Mapped["User"] = relationship(back_populates="recommendations")
    analysis: Mapped["SkinAnalysis | None"] = relationship(back_populates="recommendations")
    product: Mapped["Product | None"] = relationship()


class RoutineItem(Base):
    """Individual AM or PM step generated (or customized) for a user."""

    __tablename__ = "routine_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    analysis_id: Mapped[int | None] = mapped_column(
        ForeignKey("skin_analysis.id", ondelete="SET NULL"), nullable=True, index=True
    )
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True
    )
    routine_type: Mapped[str] = mapped_column(String(20), nullable=False)  # morning / evening
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    brand: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    ingredients_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    price_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    price_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    original_currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    product_size: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    product_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    image_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    compatibility_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_custom_modified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="routine_items")
    analysis: Mapped["SkinAnalysis | None"] = relationship(back_populates="routine_items")
    product: Mapped["Product | None"] = relationship()


class ChatHistory(Base):
    """Conversational history between a user and DermaAI Assistant (Phase 6)."""

    __tablename__ = "chat_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    analysis_id: Mapped[int | None] = mapped_column(
        ForeignKey("skin_analysis.id", ondelete="SET NULL"), nullable=True
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user / assistant
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user: Mapped["User"] = relationship(back_populates="chat_messages")
    analysis: Mapped["SkinAnalysis | None"] = relationship(back_populates="chat_messages")


class ProgressHistory(Base):
    """Snapshot of detected skin attributes over time for progress tracking."""

    __tablename__ = "progress_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("skin_analysis.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    detected_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    metrics_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    lighting_note: Mapped[str] = mapped_column(
        String(255),
        default="Image comparisons are approximate and sensitive to lighting/camera angle.",
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="progress_entries")
    analysis: Mapped["SkinAnalysis"] = relationship(back_populates="progress_entries")
