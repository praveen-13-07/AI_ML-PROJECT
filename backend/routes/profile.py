"""User profile and skincare preference routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.schemas import (
    ProfileResponse,
    ProfileUpdateRequest,
    UserPreferenceSchema,
    UserPublic,
)
from backend.security import get_current_user
from database.crud import update_user_profile
from database.models import User
from database.session import get_db


router = APIRouter(prefix="/api", tags=["Profile"])


def _to_profile_response(user: User) -> ProfileResponse:
    prefs = user.preferences
    assert prefs is not None
    return ProfileResponse(
        user=UserPublic(
            id=user.id,
            email=user.email,
            username=user.username,
            full_name=user.full_name,
            created_at=user.created_at,
        ),
        preferences=UserPreferenceSchema(
            skin_type_estimate=prefs.skin_type_estimate,
            budget_range=prefs.budget_range,
            custom_budget_max=prefs.custom_budget_max,
            budget_currency=getattr(prefs, "budget_currency", "INR") or "INR",
            allergies=list(prefs.allergies_json or []),
            sensitivities=list(prefs.sensitivities_json or []),
            preferred_routine_complexity=prefs.preferred_routine_complexity,
            questionnaire=dict(prefs.questionnaire_json or {}),
            image_storage_consent=prefs.image_storage_consent,
            updated_at=prefs.updated_at,
        ),
    )


@router.get("/profile", response_model=ProfileResponse)
def get_profile(current_user: User = Depends(get_current_user)) -> ProfileResponse:
    """Return the authenticated user's profile and skincare preferences."""
    return _to_profile_response(current_user)


@router.put("/profile", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    """Update the authenticated user's profile, allergies, budget, or consent."""
    updated = update_user_profile(
        db=db,
        user=current_user,
        full_name=payload.full_name,
        skin_type_estimate=payload.skin_type_estimate,
        budget_range=payload.budget_range,
        allergies=payload.allergies,
        sensitivities=payload.sensitivities,
        preferred_routine_complexity=payload.preferred_routine_complexity,
        questionnaire=payload.questionnaire,
        image_storage_consent=payload.image_storage_consent,
    )
    return _to_profile_response(updated)
