"""Pydantic request and response schemas for the DermaAI FastAPI backend."""

from datetime import datetime
import re
from typing import Any

from pydantic import BaseModel, Field, field_validator


COSMETIC_DISCLAIMER = (
    "DermaAI provides cosmetic skin observations and general educational skincare "
    "guidance only. It does NOT diagnose skin diseases or prescribe medication. "
    "Consult a qualified dermatologist for persistent, painful, or worsening concerns."
)

_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class HealthResponse(BaseModel):
    status: str
    app: str
    database_connected: bool
    ml_models_loaded: bool
    model_name: str | None = None
    device: str | None = None
    note: str


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=150)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not _EMAIL_REGEX.match(cleaned):
            raise ValueError("Please provide a valid email address.")
        return cleaned

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        cleaned = value.strip()
        if not re.match(r"^[A-Za-z0-9_.-]+$", cleaned):
            raise ValueError("Username may contain only letters, digits, '_', '.', and '-'.")
        return cleaned


class LoginRequest(BaseModel):
    username_or_email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    id: int
    email: str
    username: str
    full_name: str
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class UserPreferenceSchema(BaseModel):
    skin_type_estimate: str
    budget_range: str
    custom_budget_max: float | None = None
    budget_currency: str = "INR"
    allergies: list[str]
    sensitivities: list[str]
    preferred_routine_complexity: str
    questionnaire: dict[str, Any]
    image_storage_consent: bool
    updated_at: datetime


class ProfileResponse(BaseModel):
    user: UserPublic
    preferences: UserPreferenceSchema


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=150)
    skin_type_estimate: str | None = Field(default=None, max_length=50)
    budget_range: str | None = Field(default=None, max_length=50)
    allergies: list[str] | None = None
    sensitivities: list[str] | None = None
    preferred_routine_complexity: str | None = Field(default=None, max_length=50)
    questionnaire: dict[str, Any] | None = None
    image_storage_consent: bool | None = None


class ConcernPredictionSchema(BaseModel):
    concern_name: str
    probability: float
    threshold_used: float
    is_detected: bool
    calibrated: bool
    notes: str


class AnalysisResponse(BaseModel):
    id: int
    user_id: int
    model_name: str
    model_version: str
    consent_granted: bool
    image_stored: bool
    image_quality: dict[str, Any]
    predictions: list[ConcernPredictionSchema]
    summary_text: str
    limitations: list[str]
    unavailable_parameters: list[str]
    disclaimer: str = COSMETIC_DISCLAIMER
    created_at: datetime


class AnalysisHistoryItem(BaseModel):
    id: int
    model_name: str
    model_version: str
    image_stored: bool
    summary_text: str
    detected_concerns: list[str]
    created_at: datetime


class AnalysisHistoryResponse(BaseModel):
    total: int
    items: list[AnalysisHistoryItem]


class DeleteAnalysisResponse(BaseModel):
    deleted: bool
    analysis_id: int
    stored_image_deleted: bool
    message: str


class RecommendationItemSchema(BaseModel):
    id: int
    routine_type: str
    category: str
    title: str
    brand: str = ""
    rationale: str
    ingredients: list[str]
    price_inr: float = 0.0
    currency: str = "INR"
    original_currency: str = "INR"
    estimated_price_range: str
    product_size: str = ""
    rating: float | None = None
    product_url: str = ""
    image_url: str = ""
    score: float = 0.0


class RecommendationsResponse(BaseModel):
    status: str
    user_id: int
    skin_type_estimate: str
    budget_range: str
    latest_analysis_id: int | None
    detected_concerns: list[str]
    recommendations: list[RecommendationItemSchema]
    note: str
    disclaimer: str = COSMETIC_DISCLAIMER


# --- Phase 5 Schemas: Catalog, Preferences, Recommendations & Routines ---


class IngredientSchema(BaseModel):
    id: int
    name: str
    purpose: str
    description: str
    benefits: str
    cautions: str
    usage_info: str
    compatible_concerns: list[str]
    skin_compatibility: list[str]
    avoid_combinations: list[str]


class IngredientListResponse(BaseModel):
    total: int
    items: list[IngredientSchema]


class ProductSchema(BaseModel):
    id: int
    name: str
    brand: str
    category: str
    price_usd: float
    price_inr: float = 0.0
    currency: str = "INR"
    original_currency: str = "INR"
    price_tier: str
    product_size: str = ""
    rating: float | None = None
    product_url: str = ""
    image_url: str = ""
    suitable_skin_types: list[str]
    target_concerns: list[str]
    ingredients: list[str]
    usage_instructions: str
    notes: str
    is_sample_catalog: bool
    is_fragrance_free: bool
    spf_rating: int | None = None


class ProductListResponse(BaseModel):
    total: int
    items: list[ProductSchema]


class PreferencesRequest(BaseModel):
    skin_type_estimate: str | None = Field(default=None, max_length=50)
    budget_range: str | None = Field(default=None, max_length=50)
    custom_budget_max: float | None = Field(default=None, gt=0)
    allergies: list[str] | None = None
    sensitivities: list[str] | None = None
    preferred_categories: list[str] | None = None
    preferred_routine_complexity: str | None = Field(default=None, max_length=50)
    questionnaire: dict[str, Any] | None = None
    image_storage_consent: bool | None = None

    @field_validator("skin_type_estimate")
    @classmethod
    def validate_skin_type(cls, value: str | None) -> str | None:
        if value is None:
            return None
        allowed = {"Oily", "Dry", "Normal", "Combination", "Uncertain"}
        cleaned = value.strip().title()
        if cleaned not in allowed:
            raise ValueError(f"skin_type_estimate must be one of {sorted(allowed)}.")
        return cleaned

    @field_validator("budget_range")
    @classmethod
    def validate_budget_range(cls, value: str | None) -> str | None:
        if value is None:
            return None
        allowed = {"Budget", "Mid-range", "Premium", "Custom", "low", "medium", "high"}
        cleaned = value.strip()
        if cleaned.lower() not in {a.lower() for a in allowed}:
            raise ValueError("budget_range must be Budget, Mid-range, Premium, or Custom.")
        return cleaned


class PreferencesResponse(BaseModel):
    user_id: int
    skin_type_estimate: str
    is_sensitive: bool
    skin_profile_rationale: str
    budget_range: str
    custom_budget_max: float | None
    budget_currency: str = "INR"
    allergies: list[str]
    sensitivities: list[str]
    preferred_categories: list[str]
    preferred_routine_complexity: str
    questionnaire: dict[str, Any]
    questionnaire_questions: list[dict[str, str]]
    image_storage_consent: bool
    updated_at: datetime


class RecommendationGenerateRequest(BaseModel):
    analysis_id: int | None = None
    budget_range: str | None = Field(default=None, max_length=50)
    custom_budget_max: float | None = Field(default=None, gt=0)
    allergies: list[str] | None = None
    sensitivities: list[str] | None = None
    top_k_per_category: int = Field(default=2, ge=1, le=5)


class ExcludedProductSchema(BaseModel):
    product_id: int
    product_name: str
    category: str
    reason: str


class GeneratedProductRecommendationSchema(BaseModel):
    product_id: int
    category: str
    title: str
    brand: str
    price_usd: float
    price_inr: float = 0.0
    currency: str = "INR"
    original_currency: str = "INR"
    price_tier: str
    estimated_price_range: str
    product_size: str = ""
    rating: float | None = None
    product_url: str = ""
    image_url: str = ""
    ingredients: list[str]
    matched_ingredients: list[str]
    suitable_skin_types: list[str]
    usage_instructions: str
    is_sample_catalog: bool
    routine_type: str
    score: float
    rationale: str


class RecommendationGenerateResponse(BaseModel):
    user_id: int
    analysis_id: int | None
    skin_profile: dict[str, Any]
    scin_focus: dict[str, Any]
    budget_applied: dict[str, Any]
    allergies_applied: list[str]
    sensitivities_applied: list[str]
    recommendations: list[GeneratedProductRecommendationSchema]
    matched_ingredients: list[dict[str, str]]
    excluded_products: list[ExcludedProductSchema]
    safety_notices: list[str]
    disclaimer: str = COSMETIC_DISCLAIMER


class RecommendationHistoryItemSchema(BaseModel):
    id: int
    analysis_id: int | None
    product_id: int | None
    routine_type: str
    category: str
    title: str
    brand: str = ""
    rationale: str
    ingredients: list[str]
    price_inr: float = 0.0
    currency: str = "INR"
    original_currency: str = "INR"
    estimated_price_range: str
    product_size: str = ""
    rating: float | None = None
    product_url: str = ""
    image_url: str = ""
    score: float
    created_at: datetime


class RecommendationHistoryResponse(BaseModel):
    total: int
    items: list[RecommendationHistoryItemSchema]


class RoutineGenerateRequest(BaseModel):
    analysis_id: int | None = None
    complexity: str | None = Field(default=None, max_length=50)


class RoutineStepUpdateRequest(BaseModel):
    product_id: int | None = None
    product_name: str | None = Field(default=None, min_length=1, max_length=200)
    explanation: str | None = Field(default=None, min_length=1, max_length=1000)


class RoutineStepSchema(BaseModel):
    id: int | None = None
    routine_type: str
    step_order: int
    category: str
    product_id: int | None = None
    product_name: str
    brand: str
    ingredients: list[str]
    price_usd: float
    price_inr: float = 0.0
    currency: str = "INR"
    original_currency: str = "INR"
    product_size: str = ""
    product_url: str = ""
    image_url: str = ""
    explanation: str
    compatibility_notes: str
    is_custom_modified: bool = False


class RoutineResponse(BaseModel):
    user_id: int
    analysis_id: int | None = None
    complexity: str
    morning_routine: list[RoutineStepSchema]
    evening_routine: list[RoutineStepSchema]
    compatibility_checks: list[str]
    excluded_products: list[ExcludedProductSchema] = Field(default_factory=list)
    safety_notices: list[str] = Field(default_factory=list)
    disclaimer: str = COSMETIC_DISCLAIMER


# --- Phase 6 Schemas: AI Chatbot ---


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    analysis_id: int | None = None

    @field_validator("message")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Chat message cannot be empty.")
        return cleaned


class ChatResponse(BaseModel):
    user_message_id: int
    assistant_message_id: int
    reply: str
    provider: str
    model: str
    analysis_id_used: int | None = None
    safety_flags: list[str] = Field(default_factory=list)
    disclaimer: str = COSMETIC_DISCLAIMER
    created_at: datetime


class ChatHistoryMessageSchema(BaseModel):
    id: int
    role: str
    message: str
    analysis_id: int | None = None
    created_at: datetime


class ChatHistoryResponse(BaseModel):
    total: int
    items: list[ChatHistoryMessageSchema]


class ClearChatResponse(BaseModel):
    cleared: bool
    deleted_count: int
    message: str


class ChatSuggestionsResponse(BaseModel):
    personalized: bool
    suggestions: list[str]


class ChatStatusResponse(BaseModel):
    configured: bool
    provider: str
    model: str
    issue: str | None = None
    message: str
    runtime_ok: bool | None = None
    error_type: str | None = None
    error_message: str | None = None


class ProgressEntrySchema(BaseModel):
    id: int
    analysis_id: int
    recorded_at: datetime
    detected_count: int
    metrics: dict[str, float]
    lighting_note: str


class ProgressTimelineResponse(BaseModel):
    total: int
    items: list[ProgressEntrySchema]
