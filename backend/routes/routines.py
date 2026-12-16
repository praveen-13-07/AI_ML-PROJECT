"""Personalized AM/PM skincare routine generation and management routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.schemas import (
    COSMETIC_DISCLAIMER,
    RoutineGenerateRequest,
    RoutineResponse,
    RoutineStepSchema,
    RoutineStepUpdateRequest,
)
from backend.security import get_current_user
from database.crud import (
    get_skin_analysis_by_id,
    get_skin_analysis_history,
    get_user_routines,
    update_routine_item_for_user,
)
from database.models import User
from database.session import get_db
from recommendation.routine import generate_am_pm_routines
from utils.currency import resolve_price_inr


router = APIRouter(prefix="/api", tags=["Routines"])


@router.post("/routines/generate", response_model=RoutineResponse)
def create_routines(
    payload: RoutineGenerateRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoutineResponse:
    """Generate and persist personalized morning (AM) and evening (PM) routines."""
    req = payload or RoutineGenerateRequest()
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

    result = generate_am_pm_routines(
        db=db,
        user=current_user,
        latest_analysis=analysis,
        preferences=current_user.preferences,
        complexity=req.complexity,
        persist=True,
    )
    return RoutineResponse(**result, disclaimer=COSMETIC_DISCLAIMER)


@router.get("/routines", response_model=RoutineResponse)
def list_routines(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoutineResponse:
    """Return the authenticated user's persisted AM and PM skincare routine steps."""
    rows = get_user_routines(db, current_user.id)
    steps = [
        RoutineStepSchema(
            id=r.id,
            routine_type=r.routine_type,
            step_order=r.step_order,
            category=r.category,
            product_id=r.product_id,
            product_name=r.product_name,
            brand=r.brand,
            ingredients=list(r.ingredients_json or []),
            price_usd=r.price_usd,
            price_inr=resolve_price_inr(
                price_inr=r.price_inr,
                price_usd=r.price_usd,
                original_currency=r.original_currency,
            ) or 0.0,
            currency="INR",
            original_currency=r.original_currency or "INR",
            product_size=r.product_size or "",
            product_url=r.product_url or "",
            image_url=r.image_url or "",
            explanation=r.explanation,
            compatibility_notes=r.compatibility_notes,
            is_custom_modified=r.is_custom_modified,
        )
        for r in rows
    ]
    complexity = (
        current_user.preferences.preferred_routine_complexity
        if current_user.preferences
        else "simple"
    )
    latest_analysis_id = rows[0].analysis_id if rows else None
    return RoutineResponse(
        user_id=current_user.id,
        analysis_id=latest_analysis_id,
        complexity=complexity,
        morning_routine=[s for s in steps if s.routine_type == "morning"],
        evening_routine=[s for s in steps if s.routine_type == "evening"],
        compatibility_checks=[],
        excluded_products=[],
        safety_notices=[
            "Cosmetic guidance only; patch-test new products before full-face application."
        ],
    )


@router.put("/routines/{item_id}", response_model=RoutineStepSchema)
def modify_routine_step(
    item_id: int,
    payload: RoutineStepUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoutineStepSchema:
    """Allow the authenticated user to customize one of their routine steps."""
    updated = update_routine_item_for_user(
        db=db,
        user_id=current_user.id,
        item_id=item_id,
        product_id=payload.product_id,
        product_name=payload.product_name,
        explanation=payload.explanation,
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Routine step {item_id} was not found.",
        )
    return RoutineStepSchema(
        id=updated.id,
        routine_type=updated.routine_type,
        step_order=updated.step_order,
        category=updated.category,
        product_id=updated.product_id,
        product_name=updated.product_name,
        brand=updated.brand,
        ingredients=list(updated.ingredients_json or []),
        price_usd=updated.price_usd,
        price_inr=resolve_price_inr(
            price_inr=updated.price_inr,
            price_usd=updated.price_usd,
            original_currency=updated.original_currency,
        ) or 0.0,
        currency="INR",
        original_currency=updated.original_currency or "INR",
        product_size=updated.product_size or "",
        product_url=updated.product_url or "",
        image_url=updated.image_url or "",
        explanation=updated.explanation,
        compatibility_notes=updated.compatibility_notes,
        is_custom_modified=updated.is_custom_modified,
    )
