"""Skincare recommendation generation and history routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.schemas import (
    RecommendationGenerateRequest,
    RecommendationGenerateResponse,
    RecommendationHistoryItemSchema,
    RecommendationHistoryResponse,
    RecommendationItemSchema,
    RecommendationsResponse,
)
from backend.security import get_current_user
from database.crud import (
    get_skin_analysis_by_id,
    get_skin_analysis_history,
    get_user_recommendations,
)
from database.models import User
from database.session import get_db
from recommendation.engine import generate_personalized_recommendations
from utils.currency import normalize_match_score, normalize_price_range_label


router = APIRouter(prefix="/api", tags=["Recommendations"])


@router.get("/recommendations", response_model=RecommendationsResponse)
def get_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationsResponse:
    """Return stored recommendations and latest analysis context for the user."""
    prefs = current_user.preferences
    history = get_skin_analysis_history(db, current_user.id)
    latest = history[0] if history else None
    detected_concerns = (
        [c.concern_name for c in latest.concerns if c.is_detected] if latest else []
    )

    saved_rows = get_user_recommendations(db, current_user.id)
    items = []
    for row in saved_rows:
        price_inr, est_range = normalize_price_range_label(
            row.estimated_price_range, price_inr=float(row.price_inr or 0.0)
        )
        items.append(
            RecommendationItemSchema(
                id=row.id,
                routine_type=row.routine_type,
                category=row.category,
                title=row.title,
                brand=row.brand or "",
                rationale=row.rationale,
                ingredients=list(row.ingredients_json or []),
                price_inr=price_inr,
                currency="INR",
                original_currency=row.original_currency or "INR",
                estimated_price_range=est_range,
                product_size=row.product_size or "",
                rating=row.rating,
                product_url=row.product_url or "",
                image_url=row.image_url or "",
                score=normalize_match_score(row.score),
            )
        )

    return RecommendationsResponse(
        status="phase5_active",
        user_id=current_user.id,
        skin_type_estimate=prefs.skin_type_estimate if prefs else "Uncertain",
        budget_range=prefs.budget_range if prefs else "Mid-range",
        latest_analysis_id=latest.id if latest else None,
        detected_concerns=detected_concerns,
        recommendations=items,
        note=(
            "Phase 5 hybrid recommendation engine is active. Use "
            "POST /api/recommendations/generate to compute personalized recommendations."
        ),
    )


@router.post("/recommendations/generate", response_model=RecommendationGenerateResponse)
def generate_recommendations(
    payload: RecommendationGenerateRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationGenerateResponse:
    """Run the Phase 5 hybrid rule-based recommendation engine and persist results."""
    req = payload or RecommendationGenerateRequest()

    if req.analysis_id is not None:
        analysis = get_skin_analysis_by_id(db, req.analysis_id, current_user.id)
        if analysis is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Analysis record {req.analysis_id} was not found.",
            )
    else:
        history = get_skin_analysis_history(db, current_user.id)
        analysis = history[0] if history else None

    result = generate_personalized_recommendations(
        db=db,
        user=current_user,
        latest_analysis=analysis,
        preferences=current_user.preferences,
        budget_override=req.budget_range,
        custom_budget_max_override=req.custom_budget_max,
        allergies_override=req.allergies,
        sensitivities_override=req.sensitivities,
        top_k_per_category=req.top_k_per_category,
        persist=True,
    )
    return RecommendationGenerateResponse(**result)


@router.get("/recommendations/history", response_model=RecommendationHistoryResponse)
def get_recommendation_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationHistoryResponse:
    """Return previously generated and persisted recommendations for the user."""
    rows = get_user_recommendations(db, current_user.id)
    items = []
    for r in rows:
        price_inr, est_range = normalize_price_range_label(
            r.estimated_price_range, price_inr=float(r.price_inr or 0.0)
        )
        items.append(
            RecommendationHistoryItemSchema(
                id=r.id,
                analysis_id=r.analysis_id,
                product_id=r.product_id,
                routine_type=r.routine_type,
                category=r.category,
                title=r.title,
                brand=r.brand or "",
                rationale=r.rationale,
                ingredients=list(r.ingredients_json or []),
                price_inr=price_inr,
                currency="INR",
                original_currency=r.original_currency or "INR",
                estimated_price_range=est_range,
                product_size=r.product_size or "",
                rating=r.rating,
                product_url=r.product_url or "",
                image_url=r.image_url or "",
                score=normalize_match_score(r.score),
                created_at=r.created_at,
            )
        )
    return RecommendationHistoryResponse(total=len(items), items=items)
