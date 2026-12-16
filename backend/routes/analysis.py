"""Image upload, ML skin analysis, history, and deletion routes."""

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from backend.schemas import (
    AnalysisHistoryItem,
    AnalysisHistoryResponse,
    AnalysisResponse,
    ConcernPredictionSchema,
    DeleteAnalysisResponse,
    ProgressEntrySchema,
    ProgressTimelineResponse,
)
from backend.security import get_current_user
from database.crud import (
    create_skin_analysis_record,
    delete_skin_analysis_by_id,
    get_progress_history,
    get_skin_analysis_by_id,
    get_skin_analysis_history,
)
from database.models import SkinAnalysis, User
from database.session import get_db
from ml.inference.predictor import UNAVAILABLE_COSMETIC_PARAMETERS
from ml.inference.quality_gate import validate_and_assess_image
from utils.config import get_settings


router = APIRouter(prefix="/api", tags=["Skin Analysis"])


def _analysis_to_response(record: SkinAnalysis) -> AnalysisResponse:
    """Convert a SQLAlchemy `SkinAnalysis` record into a safe API response."""
    predictions = [
        ConcernPredictionSchema(
            concern_name=c.concern_name,
            probability=c.probability,
            threshold_used=c.threshold_used,
            is_detected=c.is_detected,
            calibrated=c.calibrated,
            notes=c.notes,
        )
        for c in record.concerns
    ]
    return AnalysisResponse(
        id=record.id,
        user_id=record.user_id,
        model_name=record.model_name,
        model_version=record.model_version,
        consent_granted=record.consent_granted,
        image_stored=record.image_stored,
        image_quality=dict(record.image_quality_json or {}),
        predictions=predictions,
        summary_text=record.summary_text,
        limitations=list(record.limitations_json or []),
        unavailable_parameters=UNAVAILABLE_COSMETIC_PARAMETERS,
        created_at=record.created_at,
    )


@router.post("/analyze", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def analyze_skin_image(
    request: Request,
    file: UploadFile = File(...),
    consent_to_store_image: bool = Form(False),
    allow_close_up_skin: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisResponse:
    """Validate an uploaded image, run the trained Phase 3 ML model, and save results."""
    settings = get_settings()
    file_bytes = await file.read()

    validated = validate_and_assess_image(
        file_bytes=file_bytes,
        filename=file.filename,
        content_type=file.content_type,
        max_size_mb=settings.max_upload_size_mb,
        require_face=not allow_close_up_skin,
    )

    predictor = getattr(request.app.state, "predictor", None)
    if predictor is None:
        reason = getattr(
            request.app.state,
            "predictor_error",
            "Trained ML model checkpoint is not loaded.",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"ML inference is unavailable: {reason}",
        )

    try:
        inference_result = predictor.predict_image(validated.rgb_image)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Model inference failed: {exc}",
        ) from exc

    # Store facial image on disk ONLY when explicit consent is granted.
    image_stored = False
    stored_path_str: str | None = None
    if consent_to_store_image:
        user_upload_dir = Path(settings.upload_dir) / f"user_{current_user.id}"
        user_upload_dir.mkdir(parents=True, exist_ok=True)
        dest_path = user_upload_dir / f"{uuid4().hex}.png"
        validated.rgb_image.save(dest_path, format="PNG")
        image_stored = True
        stored_path_str = str(dest_path)

    record = create_skin_analysis_record(
        db=db,
        user_id=current_user.id,
        model_name=inference_result["model_name"],
        model_version=inference_result["model_version"],
        consent_granted=consent_to_store_image,
        image_stored=image_stored,
        image_path=stored_path_str,
        image_quality=validated.quality_dict(),
        summary_text=inference_result["summary_text"],
        limitations=inference_result["limitations"],
        predictions=inference_result["predictions"],
    )
    return _analysis_to_response(record)


@router.get("/analysis/history", response_model=AnalysisHistoryResponse)
def list_analysis_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisHistoryResponse:
    """Return all past skin analyses for the authenticated user."""
    records = get_skin_analysis_history(db, current_user.id)
    items = [
        AnalysisHistoryItem(
            id=r.id,
            model_name=r.model_name,
            model_version=r.model_version,
            image_stored=r.image_stored,
            summary_text=r.summary_text,
            detected_concerns=[c.concern_name for c in r.concerns if c.is_detected],
            created_at=r.created_at,
        )
        for r in records
    ]
    return AnalysisHistoryResponse(total=len(items), items=items)


@router.get("/analysis/{analysis_id}", response_model=AnalysisResponse)
def get_analysis_detail(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisResponse:
    """Retrieve a specific skin analysis owned by the authenticated user."""
    record = get_skin_analysis_by_id(db, analysis_id=analysis_id, user_id=current_user.id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis record {analysis_id} was not found.",
        )
    return _analysis_to_response(record)


@router.delete("/analysis/{analysis_id}", response_model=DeleteAnalysisResponse)
def delete_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DeleteAnalysisResponse:
    """Delete a specific skin analysis and any stored facial image from disk."""
    deleted, deleted_file = delete_skin_analysis_by_id(
        db, analysis_id=analysis_id, user_id=current_user.id
    )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis record {analysis_id} was not found.",
        )
    return DeleteAnalysisResponse(
        deleted=True,
        analysis_id=analysis_id,
        stored_image_deleted=deleted_file,
        message="Skin analysis record and any stored facial image were permanently deleted.",
    )


@router.get("/progress", response_model=ProgressTimelineResponse)
def get_progress_timeline(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProgressTimelineResponse:
    """Return chronological skin analysis snapshots for progress tracking."""
    rows = get_progress_history(db, current_user.id)
    items = [
        ProgressEntrySchema(
            id=r.id,
            analysis_id=r.analysis_id,
            recorded_at=r.recorded_at,
            detected_count=r.detected_count,
            metrics={str(k): float(v) for k, v in (r.metrics_json or {}).items()},
            lighting_note=r.lighting_note,
        )
        for r in rows
    ]
    return ProgressTimelineResponse(total=len(items), items=items)
