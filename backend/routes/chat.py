"""FastAPI chatbot routes for DermaAI Assistant (`POST /api/chat`, history, suggestions)."""

import hashlib
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.schemas import (
    ChatHistoryMessageSchema,
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
    ChatStatusResponse,
    ChatSuggestionsResponse,
    ClearChatResponse,
)
from backend.security import get_current_user, get_optional_current_user
from chatbot.assistant import DermaAIAssistant, get_personalized_suggestions
from chatbot.llm_client import LLMClient, LLMConfigError, LLMProviderError
from database.crud import clear_chat_history, get_chat_history, get_skin_analysis_by_id
from database.models import User
from database.session import get_db


router = APIRouter(prefix="/api/chat", tags=["AI Chatbot"])
logger = logging.getLogger("dermaai.chat")


def _active_key_fingerprint(llm_client: LLMClient) -> str:
    """Return a one-way hash of the active provider key (never exposes raw secrets)."""
    raw_key = llm_client.gemini_api_key if llm_client.provider == "gemini" else llm_client.openai_api_key
    return hashlib.sha256(raw_key.strip().encode("utf-8")).hexdigest()[:16]


def _client_signature(request: Request, llm_client: LLMClient) -> tuple[Any, ...]:
    app_state_client = getattr(request.app.state, "llm_client", None)
    return (
        id(app_state_client) if app_state_client is not None else None,
        llm_client.provider,
        llm_client.model,
        llm_client.base_url,
        _active_key_fingerprint(llm_client),
    )


@router.post("", response_model=ChatResponse)
def send_chat_message(
    payload: ChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Send a skincare question to DermaAI Assistant with user-scoped context."""
    if payload.analysis_id is not None:
        owned = get_skin_analysis_by_id(
            db, analysis_id=payload.analysis_id, user_id=current_user.id
        )
        if owned is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Analysis record {payload.analysis_id} was not found.",
            )

    llm_client = getattr(request.app.state, "llm_client", None) or LLMClient()
    assistant = DermaAIAssistant(llm_client=llm_client)

    try:
        result = assistant.reply(
            db=db,
            user=current_user,
            message=payload.message,
            analysis_id=payload.analysis_id,
        )
    except LLMConfigError as exc:
        logger.warning("Chatbot configuration error (provider=%s): %s", llm_client.provider, exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except LLMProviderError as exc:
        logger.warning(
            "Chatbot provider error (provider=%s, type=%s, status=%s): %s",
            llm_client.provider,
            exc.error_type,
            exc.status_code,
            exc.message,
        )
        request.app.state.last_llm_error = {
            "signature": _client_signature(request, llm_client),
            "error_type": exc.error_type,
            "error_message": exc.message,
        }
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc

    request.app.state.last_llm_error = None
    return ChatResponse(**result)


@router.get("/history", response_model=ChatHistoryResponse)
def list_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatHistoryResponse:
    """Return the authenticated user's persisted conversation history."""
    rows = get_chat_history(db, user_id=current_user.id, limit=100)
    items = [
        ChatHistoryMessageSchema(
            id=r.id,
            role=r.role,
            message=r.message,
            analysis_id=r.analysis_id,
            created_at=r.created_at,
        )
        for r in rows
    ]
    return ChatHistoryResponse(total=len(items), items=items)


@router.delete("/history", response_model=ClearChatResponse)
def delete_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClearChatResponse:
    """Clear all saved conversation messages for the authenticated user."""
    deleted_count = clear_chat_history(db, user_id=current_user.id)
    return ClearChatResponse(
        cleared=True,
        deleted_count=deleted_count,
        message="Your DermaAI Assistant chat history has been cleared.",
    )


@router.get("/status", response_model=ChatStatusResponse)
def get_chatbot_status(request: Request) -> ChatStatusResponse:
    """Return non-secret backend LLM provider configuration and runtime diagnostics."""
    llm_client = getattr(request.app.state, "llm_client", None) or LLMClient()
    status_data = llm_client.validate_configuration()
    if not status_data["configured"]:
        status_data["runtime_ok"] = False
        status_data["error_type"] = status_data.get("issue")
        status_data["error_message"] = status_data.get("message")
        return ChatStatusResponse(**status_data)

    last_err = getattr(request.app.state, "last_llm_error", None)
    if isinstance(last_err, dict) and last_err.get("signature") == _client_signature(request, llm_client):
        status_data["runtime_ok"] = False
        status_data["error_type"] = last_err.get("error_type")
        status_data["error_message"] = last_err.get("error_message")
    else:
        status_data["runtime_ok"] = True
    return ChatStatusResponse(**status_data)


@router.get("/suggestions", response_model=ChatSuggestionsResponse)
def list_chat_suggestions(
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> ChatSuggestionsResponse:
    """Return suggested skincare prompts (personalized if signed in)."""
    suggestions = get_personalized_suggestions(db, current_user)
    return ChatSuggestionsResponse(
        personalized=current_user is not None,
        suggestions=suggestions,
    )
