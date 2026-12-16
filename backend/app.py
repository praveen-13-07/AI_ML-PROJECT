"""FastAPI application for DermaAI (Phase 4).

Connects:
- SQLite database initialization and health checks
- Trained Phase 3 PyTorch predictor (`ml/inference/predictor.py`)
- Authentication, Profile, Skin Analysis, and Recommendation API routes
- Global error handling for invalid images and database failures
"""

from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.routes import (
    analysis,
    auth,
    catalog,
    chat,
    preferences,
    profile,
    recommendations,
    routines,
)
from backend.schemas import COSMETIC_DISCLAIMER, HealthResponse
from chatbot.llm_client import LLMClient
from database.session import SessionLocal, check_db_health, get_db, init_db
from ml.inference.predictor import ModelNotAvailableError, SkinAnalyzerPredictor
from ml.inference.quality_gate import ImageValidationError
from recommendation.catalog import seed_catalog
from utils.config import PROJECT_ROOT, get_settings


def _load_predictor(saved_models_dir: Path) -> tuple[SkinAnalyzerPredictor | None, str | None]:
    """Load the validated Phase 3 ML predictor, returning `(predictor, error_message)`."""
    try:
        predictor = SkinAnalyzerPredictor(saved_models_dir=saved_models_dir)
        return predictor, None
    except ModelNotAvailableError as exc:
        return None, str(exc)


def create_app(saved_models_dir: Path | None = None) -> FastAPI:
    """Create and configure the DermaAI FastAPI application."""
    settings = get_settings()
    models_dir = saved_models_dir or (PROJECT_ROOT / "ml" / "saved_models")

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        if getattr(application.state, "initialized", False) is not True:
            init_db()
            with SessionLocal() as db:
                seed_catalog(db)
            predictor, error_msg = _load_predictor(models_dir)
            application.state.predictor = predictor
            application.state.predictor_error = error_msg
            llm_status = LLMClient().validate_configuration()
            application.state.llm_config_status = llm_status
            application.state.last_llm_error = None
            application.state.initialized = True
        yield

    app = FastAPI(
        title=settings.app_name,
        version="0.8.0-phase8",
        description=(
            "DermaAI Backend API — Intelligent Skin Analysis and Personalized "
            "Skincare Recommendation System (Cosmetic guidance only; not medical diagnosis)."
        ),
        lifespan=lifespan,
    )

    # Load database, catalog, and Phase 3 ML model once at app creation.
    init_db()
    with SessionLocal() as db:
        seed_catalog(db)
    predictor, error_msg = _load_predictor(models_dir)
    app.state.predictor = predictor
    app.state.predictor_error = error_msg
    llm_status = LLMClient().validate_configuration()
    app.state.llm_config_status = llm_status
    app.state.last_llm_error = None
    logger = logging.getLogger("dermaai")
    if llm_status["configured"]:
        logger.info("DermaAI LLM configured: provider=%s model=%s", llm_status["provider"], llm_status["model"])
    else:
        logger.warning("DermaAI LLM not configured: %s", llm_status["message"])
    app.state.initialized = True

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:8501",
            "http://127.0.0.1:8501",
            "http://localhost:8502",
            "http://127.0.0.1:8502",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(ImageValidationError)
    async def handle_image_validation_error(_request: Request, exc: ImageValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "details": exc.details},
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_sqlalchemy_error(_request: Request, _exc: SQLAlchemyError) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={"detail": "A database error occurred while processing your request."},
        )

    @app.get("/", tags=["System"])
    def read_root() -> dict[str, object]:
        """Return basic application metadata and cosmetic-only disclaimer."""
        return {
            "app": settings.app_name,
            "version": app.version,
            "environment": settings.environment,
            "phase": "Phase 4 - Backend & SQLite Integration",
            "disclaimer": COSMETIC_DISCLAIMER,
        }

    @app.get("/health", response_model=HealthResponse, tags=["System"])
    def health_check(request: Request, db: Session = Depends(get_db)) -> HealthResponse:
        """Report database health and loaded ML model status honestly."""
        loaded_predictor = getattr(request.app.state, "predictor", None)
        db_ok = check_db_health(db)
        if loaded_predictor is not None:
            note = "Backend, SQLite database, and Phase 3 ML model are ready."
            model_name = loaded_predictor.model_name
            device = str(loaded_predictor.device)
        else:
            note = getattr(
                request.app.state,
                "predictor_error",
                "ML model checkpoint is not currently loaded.",
            )
            model_name = None
            device = None

        return HealthResponse(
            status="ok" if db_ok else "degraded",
            app=settings.app_name,
            database_connected=db_ok,
            ml_models_loaded=loaded_predictor is not None,
            model_name=model_name,
            device=device,
            note=note,
        )

    app.include_router(auth.router)
    app.include_router(profile.router)
    app.include_router(analysis.router)
    app.include_router(catalog.router)
    app.include_router(preferences.router)
    app.include_router(recommendations.router)
    app.include_router(routines.router)
    app.include_router(chat.router)

    return app


app = create_app()
