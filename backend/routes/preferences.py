"""User preferences and skin questionnaire routes (`GET/POST /api/preferences`)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.schemas import PreferencesRequest, PreferencesResponse
from backend.security import get_current_user
from database.crud import update_user_profile
from database.models import User
from database.session import get_db
from recommendation.questionnaire import (
    QUESTIONNAIRE_QUESTIONS,
    estimate_skin_profile,
)


router = APIRouter(prefix="/api", tags=["Preferences"])


def _build_preferences_response(user: User) -> PreferencesResponse:
    prefs = user.preferences
    assert prefs is not None
    profile_eval = estimate_skin_profile(
        dict(prefs.questionnaire_json or {}),
        fallback_skin_type=prefs.skin_type_estimate,
    )
    return PreferencesResponse(
        user_id=user.id,
        skin_type_estimate=prefs.skin_type_estimate,
        is_sensitive=bool(profile_eval["is_sensitive"]),
        skin_profile_rationale=str(profile_eval["rationale"]),
        budget_range=prefs.budget_range,
        custom_budget_max=prefs.custom_budget_max,
        budget_currency=getattr(prefs, "budget_currency", "INR") or "INR",
        allergies=list(prefs.allergies_json or []),
        sensitivities=list(prefs.sensitivities_json or []),
        preferred_categories=list(prefs.preferred_categories_json or []),
        preferred_routine_complexity=prefs.preferred_routine_complexity,
        questionnaire=dict(prefs.questionnaire_json or {}),
        questionnaire_questions=QUESTIONNAIRE_QUESTIONS,
        image_storage_consent=prefs.image_storage_consent,
        updated_at=prefs.updated_at,
    )


@router.get("/preferences", response_model=PreferencesResponse)
def get_preferences(current_user: User = Depends(get_current_user)) -> PreferencesResponse:
    """Return the authenticated user's skincare preferences and questionnaire profile."""
    return _build_preferences_response(current_user)


@router.post("/preferences", response_model=PreferencesResponse)
def save_preferences(
    payload: PreferencesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PreferencesResponse:
    """Save questionnaire answers, allergies, sensitivities, and budget preferences.

    If questionnaire answers are provided and `skin_type_estimate` is omitted,
    derives the estimated skin profile automatically from the questionnaire.
    """
    derived_skin_type = payload.skin_type_estimate
    if derived_skin_type is None and payload.questionnaire is not None:
        current_skin = (
            current_user.preferences.skin_type_estimate
            if current_user.preferences
            else "Uncertain"
        )
        derived_skin_type = estimate_skin_profile(
            payload.questionnaire, fallback_skin_type=current_skin
        )["skin_type_estimate"]

    updated = update_user_profile(
        db=db,
        user=current_user,
        skin_type_estimate=derived_skin_type,
        budget_range=payload.budget_range,
        custom_budget_max=payload.custom_budget_max,
        allergies=payload.allergies,
        sensitivities=payload.sensitivities,
        preferred_categories=payload.preferred_categories,
        preferred_routine_complexity=payload.preferred_routine_complexity,
        questionnaire=payload.questionnaire,
        image_storage_consent=payload.image_storage_consent,
    )
    return _build_preferences_response(updated)
