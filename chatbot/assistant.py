"""DermaAI Assistant orchestrator combining SQLite context, safety guardrails, and LLM calls."""

from typing import Any

from sqlalchemy.orm import Session

from chatbot.context_builder import build_user_skincare_context, format_context_for_llm
from chatbot.llm_client import LLMClient
from chatbot.safety import (
    SYSTEM_SAFETY_PROMPT,
    apply_output_safety_guardrails,
    classify_conversation_mode,
    inspect_user_prompt_safety,
)
from database.crud import add_chat_message, get_chat_history
from database.models import User


DEFAULT_SUGGESTED_QUESTIONS: list[str] = [
    "Explain my latest skin analysis.",
    "What is niacinamide used for?",
    "Explain my AM skincare routine.",
    "Which ingredients should I avoid?",
    "Can I use vitamin C and niacinamide together?",
    "Explain my recommended products.",
]


def get_personalized_suggestions(db: Session, user: User | None) -> list[str]:
    """Return suggested questions tailored to whether the user has an analysis/routine."""
    if user is None:
        return list(DEFAULT_SUGGESTED_QUESTIONS)

    context = build_user_skincare_context(db, user)
    suggestions: list[str] = []

    if context["latest_skin_analysis"] is not None:
        suggestions.append("Explain my latest skin analysis.")
    else:
        suggestions.append("How should I prepare a photo for skin analysis?")

    if context["preferences"]["allergies"]:
        suggestions.append("Which ingredients should I avoid?")
    else:
        suggestions.append("What is niacinamide used for?")

    if context["routines"]["morning"]:
        suggestions.append("Explain my AM skincare routine.")
    if context["routines"]["evening"]:
        suggestions.append("Explain my PM skincare routine.")
    if context["recommended_products"]:
        suggestions.append("Explain my recommended products.")

    for q in DEFAULT_SUGGESTED_QUESTIONS:
        if q not in suggestions:
            suggestions.append(q)
    return suggestions[:6]


class DermaAIAssistant:
    """Coordinates context retrieval, safety checks, LLM inference, and chat persistence."""

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm_client = llm_client or LLMClient()

    def reply(
        self,
        db: Session,
        user: User,
        message: str,
        analysis_id: int | None = None,
        history_window: int = 10,
    ) -> dict[str, Any]:
        """Generate a grounded, safety-checked reply and store the turn in `chat_history`."""
        cleaned_message = message.strip()
        safety_check = inspect_user_prompt_safety(cleaned_message)

        # Load recent conversation turns belonging strictly to this user.
        prior_rows = get_chat_history(db, user_id=user.id, limit=history_window)
        messages_payload = [
            {"role": row.role, "content": row.message}
            for row in prior_rows
            if row.role in {"user", "assistant"}
        ]

        conversation_mode = classify_conversation_mode(
            cleaned_message,
            prior_messages=messages_payload,
            has_explicit_analysis=analysis_id is not None,
        )

        if conversation_mode == "skincare":
            context = build_user_skincare_context(
                db=db,
                user=user,
                user_message=cleaned_message,
                analysis_id=analysis_id,
            )
            allergies = context["preferences"]["allergies"]
            effective_analysis_id = (
                context["latest_skin_analysis"]["analysis_id"]
                if context["latest_skin_analysis"]
                else None
            )
        else:
            prefs = user.preferences
            allergies = list(prefs.allergies_json or []) if prefs else []
            context = {
                "user": {
                    "username": user.username,
                    "full_name": user.full_name or user.username,
                }
            }
            effective_analysis_id = None

        context_block = format_context_for_llm(context, conversation_mode=conversation_mode)
        system_prompt = f"{SYSTEM_SAFETY_PROMPT}\n\n{context_block}"

        messages_payload.append({"role": "user", "content": cleaned_message})

        llm_result = self.llm_client.generate_reply(
            system_prompt=system_prompt,
            messages=messages_payload,
        )
        safe_reply = apply_output_safety_guardrails(
            reply_text=llm_result["reply"],
            allergies=allergies,
            safety_check=safety_check,
            conversation_mode=conversation_mode,
        )

        user_row = add_chat_message(
            db=db,
            user_id=user.id,
            role="user",
            message=cleaned_message,
            analysis_id=effective_analysis_id,
        )
        assistant_row = add_chat_message(
            db=db,
            user_id=user.id,
            role="assistant",
            message=safe_reply,
            analysis_id=effective_analysis_id,
        )

        return {
            "user_message_id": user_row.id,
            "assistant_message_id": assistant_row.id,
            "reply": safe_reply,
            "provider": llm_result["provider"],
            "model": llm_result["model"],
            "analysis_id_used": effective_analysis_id,
            "safety_flags": safety_check.flags,
            "created_at": assistant_row.created_at,
        }
