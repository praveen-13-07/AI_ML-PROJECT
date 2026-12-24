"""Modular LLM API client supporting OpenAI, Google Gemini, and OpenAI-compatible endpoints.

Reads credentials strictly from environment-backed `Settings` (never hardcoded,
never exposed to the frontend, never logged). Supports optional `httpx.BaseTransport`
injection for deterministic offline testing.
"""

import math
import re
from typing import Any

import httpx

from utils.config import get_settings

SUPPORTED_LLM_PROVIDERS = ("openai", "gemini", "openai_compatible")

DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"

SUPPORTED_OPENAI_MODELS = (
    "gpt-4o-mini",
    "gpt-4o",
    "gpt-4.1-mini",
    "gpt-4.1-nano",
    "gpt-4.1",
    "gpt-4-turbo",
    "gpt-4",
    "gpt-3.5-turbo",
    "o1",
    "o1-mini",
    "o3",
    "o3-mini",
    "o4-mini",
    "gpt-5",
    "gpt-5-mini",
    "gpt-5-nano",
    "chatgpt-4o-latest",
)

SUPPORTED_GEMINI_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-pro",
)



_OPENAI_MODEL_PATTERN = re.compile(
    r"^(?:gpt-(?:3\.5-turbo(?:-16k)?|4o(?:-mini)?|4\.1(?:-mini|-nano)?|4(?:-turbo)?|4\.5-preview|5(?:-mini|-nano)?)"
    r"|o[134](?:-mini|-preview)?|chatgpt-4o-latest)"
    r"(?:-\d{4}-\d{2}-\d{2}|-preview|-latest)?$",
    re.IGNORECASE,
)

_GEMINI_MODEL_PATTERN = re.compile(
    r"^gemini-(?:2\.5|3(?:\.\d+)?)-(?:flash(?:-lite)?|pro)(?:-[a-z0-9.-]+)?$",
    re.IGNORECASE,
)


def is_supported_model(provider: str, model: str) -> bool:
    """Return True if `model` is valid for the selected `provider`."""
    cleaned = model.strip()
    if not cleaned:
        return False
    norm_provider = provider.strip().lower()
    if norm_provider == "openai":
        return cleaned.lower() in SUPPORTED_OPENAI_MODELS or bool(_OPENAI_MODEL_PATTERN.match(cleaned))
    if norm_provider == "gemini":
        return cleaned.lower() in SUPPORTED_GEMINI_MODELS or bool(_GEMINI_MODEL_PATTERN.match(cleaned))
    if norm_provider == "openai_compatible":
        return True
    return False


class LLMConfigError(RuntimeError):
    """Raised when the configured LLM provider, model, or API key is missing/unconfigured."""


class LLMProviderError(RuntimeError):
    """Raised when the upstream LLM API fails, rejects credentials, hits quota/rate limits, or times out."""

    def __init__(self, message: str, status_code: int = 502, error_type: str = "provider_error") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type


def _is_placeholder_key(key: str) -> bool:
    cleaned = key.strip()
    if not cleaned:
        return True
    lower = cleaned.lower()
    return (
        lower.startswith(("your_", "your-", "your ", "replace_", "paste_", "example_", "enter_", "insert_"))
        or lower in {"changeme", "none", "null", "todo", "xxx", "placeholder", "api_key"}
        or (cleaned.startswith("<") and cleaned.endswith(">"))
    )


def _sanitize_error_text(text: str, secret_keys: tuple[str, ...] = ()) -> str:
    """Ensure no configured secret values or key-like tokens appear in diagnostic error text."""
    sanitized = text
    for secret in secret_keys:
        val = secret.strip()
        if val and len(val) >= 6:
            sanitized = sanitized.replace(val, "***")
    # Mask common API key formats if an upstream provider echoes a truncated key.
    sanitized = re.sub(r"\bsk-[A-Za-z0-9_-]{8,}\b", "sk-***", sanitized)
    sanitized = re.sub(r"\bAIza[A-Za-z0-9_-]{10,}\b", "AIza***", sanitized)
    return sanitized


class LLMClient:
    """Stateless HTTP client for server-side LLM chat completions."""

    def __init__(
        self,
        provider: str | None = None,
        model: str | None = None,
        openai_api_key: str | None = None,
        gemini_api_key: str | None = None,
        base_url: str | None = None,
        timeout: float | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        settings = get_settings()
        self.provider = (provider if provider is not None else settings.llm_provider or "openai").strip().lower()
        raw_model = (model if model is not None else settings.llm_model or "").strip()
        if self.provider == "gemini":
            # Only auto-switch when LLM_MODEL is unset or still holds the `.env.example` OpenAI default.
            if not raw_model or raw_model.lower() == DEFAULT_OPENAI_MODEL:
                self.model = DEFAULT_GEMINI_MODEL
            elif raw_model.lower().startswith("models/"):
                self.model = raw_model[len("models/") :]
            else:
                self.model = raw_model
        elif self.provider == "openai_compatible":
            self.model = raw_model or DEFAULT_OPENAI_MODEL
        else:
            self.model = raw_model or DEFAULT_OPENAI_MODEL

        self.openai_api_key = openai_api_key if openai_api_key is not None else settings.openai_api_key
        self.gemini_api_key = gemini_api_key if gemini_api_key is not None else settings.gemini_api_key
        self.base_url = (base_url if base_url is not None else settings.llm_base_url).strip()
        raw_timeout = timeout if timeout is not None else settings.llm_timeout_seconds
        try:
            self.timeout = float(raw_timeout)
        except (TypeError, ValueError):
            self.timeout = -1.0
        self.transport = transport

    def validate_configuration(self) -> dict[str, Any]:
        """Validate provider name, API key presence, and model support without exposing secrets."""
        if self.provider not in SUPPORTED_LLM_PROVIDERS:
            return {
                "configured": False,
                "provider": self.provider,
                "model": self.model,
                "issue": "unsupported_provider",
                "message": (
                    f"Unsupported LLM_PROVIDER='{self.provider}' in `.env`. "
                    "Supported providers: 'openai', 'gemini', 'openai_compatible'."
                ),
            }

        if not math.isfinite(self.timeout) or self.timeout <= 0:
            return {
                "configured": False,
                "provider": self.provider,
                "model": self.model,
                "issue": "invalid_timeout",
                "message": "LLM_TIMEOUT_SECONDS in `.env` must be a positive number (e.g. 30).",
            }

        if self.provider in {"openai", "openai_compatible"}:
            if _is_placeholder_key(self.openai_api_key):
                return {
                    "configured": False,
                    "provider": self.provider,
                    "model": self.model,
                    "issue": "missing_api_key",
                    "message": (
                        "OPENAI_API_KEY is not configured in `.env`. Set a valid backend API key "
                        "(or switch LLM_PROVIDER=gemini with GEMINI_API_KEY) to enable DermaAI Assistant."
                    ),
                }
            if self.provider == "openai_compatible" and not self.base_url.startswith(("http://", "https://")):
                return {
                    "configured": False,
                    "provider": self.provider,
                    "model": self.model,
                    "issue": "missing_base_url",
                    "message": (
                        "LLM_BASE_URL must be set to a valid http(s) endpoint when "
                        "LLM_PROVIDER=openai_compatible."
                    ),
                }
            if not is_supported_model(self.provider, self.model):
                return {
                    "configured": False,
                    "provider": self.provider,
                    "model": self.model,
                    "issue": "unsupported_model",
                    "message": (
                        f"Unsupported LLM_MODEL='{self.model}' for provider '{self.provider}'. "
                        "Use a supported OpenAI model such as 'gpt-4o-mini', 'gpt-4o', 'gpt-4.1-mini', "
                        "or switch LLM_PROVIDER=gemini for Gemini models."
                    ),
                }
            return {
                "configured": True,
                "provider": self.provider,
                "model": self.model,
                "issue": None,
                "message": f"LLM provider '{self.provider}' is configured with model '{self.model}'.",
            }

        if _is_placeholder_key(self.gemini_api_key):
            return {
                "configured": False,
                "provider": "gemini",
                "model": self.model,
                "issue": "missing_api_key",
                "message": (
                    "GEMINI_API_KEY is not configured in `.env`. Set a valid Gemini API key "
                    "on the backend to enable DermaAI Assistant."
                ),
            }
        if not is_supported_model("gemini", self.model):
            return {
                "configured": False,
                "provider": "gemini",
                "model": self.model,
                "issue": "unsupported_model",
                "message": (
                    f"Unsupported LLM_MODEL='{self.model}' for provider 'gemini'. "
                    "Use a supported Gemini model such as 'gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', "
                    "'gemini-2.5-flash', 'gemini-2.5-flash-lite', or 'gemini-2.5-pro'."
                ),
            }
        return {
            "configured": True,
            "provider": "gemini",
            "model": self.model,
            "issue": None,
            "message": f"LLM provider 'gemini' is configured with model '{self.model}'.",
        }

    def generate_reply(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
    ) -> dict[str, str]:
        """Send conversation messages to the configured LLM provider and return reply text."""
        status_info = self.validate_configuration()
        if not status_info["configured"]:
            raise LLMConfigError(status_info["message"])

        # Never silently fall back to another provider if the selected provider fails.
        if self.provider in {"openai", "openai_compatible"}:
            return self._call_openai_compatible(system_prompt, messages, temperature)
        return self._call_gemini(system_prompt, messages, temperature)

    def _call_openai_compatible(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float,
    ) -> dict[str, str]:
        if _is_placeholder_key(self.openai_api_key):
            raise LLMConfigError(
                "OPENAI_API_KEY is not configured in `.env`. Set a valid backend API key "
                "(or switch LLM_PROVIDER=gemini with GEMINI_API_KEY) to enable DermaAI Assistant."
            )

        endpoint = (
            self.base_url.rstrip("/")
            if self.base_url
            else "https://api.openai.com/v1/chat/completions"
        )
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
        }
        if not self.model.lower().startswith(("o1", "o3", "o4", "gpt-5")):
            payload["temperature"] = temperature
        headers = {
            "Authorization": f"Bearer {self.openai_api_key.strip()}",
            "Content-Type": "application/json",
        }
        data = self._post_json(endpoint, headers=headers, payload=payload)
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMProviderError(
                "Unexpected response structure from OpenAI-compatible LLM API.",
                status_code=502,
                error_type="invalid_response",
            ) from exc
        if not isinstance(content, str) or not content.strip():
            raise LLMProviderError(
                "LLM API returned an empty response.",
                status_code=502,
                error_type="empty_response",
            )
        return {"reply": content.strip(), "provider": self.provider, "model": self.model}

    def _call_gemini(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        temperature: float,
    ) -> dict[str, str]:
        if _is_placeholder_key(self.gemini_api_key):
            raise LLMConfigError(
                "GEMINI_API_KEY is not configured in `.env`. Set a valid Gemini API key "
                "on the backend to enable DermaAI Assistant."
            )
        if not is_supported_model("gemini", self.model):
            raise LLMConfigError(
                f"Unsupported LLM_MODEL='{self.model}' for provider 'gemini'."
            )

        model_name = self.model
        base = self.base_url.rstrip("/") if self.base_url else "https://generativelanguage.googleapis.com/v1beta"
        endpoint = f"{base}/models/{model_name}:generateContent"

        contents = [
            {
                "role": "model" if m["role"] == "assistant" else "user",
                "parts": [{"text": m["content"]}],
            }
            for m in messages
        ]
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {"temperature": temperature},
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.gemini_api_key.strip(),
        }
        data = self._post_json(endpoint, headers=headers, payload=payload)
        prompt_block = (data.get("promptFeedback") or {}).get("blockReason")
        if prompt_block:
            raise LLMProviderError(
                f"Gemini blocked the prompt ({prompt_block}). Please rephrase your skincare question.",
                status_code=400,
                error_type="bad_request",
            )
        try:
            candidate = data["candidates"][0]
            parts = candidate["content"]["parts"]
            content = "".join(str(p.get("text", "")) for p in parts)
        except (KeyError, IndexError, TypeError) as exc:
            finish_reason = ""
            if isinstance(data.get("candidates"), list) and data["candidates"]:
                finish_reason = str(data["candidates"][0].get("finishReason") or "")
            if finish_reason == "SAFETY":
                raise LLMProviderError(
                    "Gemini could not complete that response due to safety filters. Please rephrase your question.",
                    status_code=400,
                    error_type="bad_request",
                ) from exc
            raise LLMProviderError(
                "Unexpected response structure from Gemini API.",
                status_code=502,
                error_type="invalid_response",
            ) from exc
        if not content.strip():
            raise LLMProviderError(
                "Gemini API returned an empty response.",
                status_code=502,
                error_type="empty_response",
            )
        return {"reply": content.strip(), "provider": "gemini", "model": model_name}

    @staticmethod
    def _extract_provider_error(response: httpx.Response) -> tuple[str, str]:
        """Extract provider error `(message, error_code)` safely from JSON responses."""
        try:
            body = response.json()
        except ValueError:
            return "", ""

        if isinstance(body, dict) and isinstance(body.get("error"), dict):
            err = body["error"]
            msg = str(err.get("message") or "").strip()
            code_parts = [str(err.get("code") or ""), str(err.get("status") or "")]
            details = err.get("details")
            if isinstance(details, list):
                for item in details:
                    if isinstance(item, dict) and item.get("reason"):
                        code_parts.append(str(item["reason"]))
            code = " ".join(p for p in code_parts if p).strip()
            return msg, code
        if isinstance(body, dict) and body.get("detail"):
            return str(body["detail"]).strip(), ""
        return "", ""

    def _post_json(
        self,
        url: str,
        headers: dict[str, str],
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        secrets = (self.openai_api_key, self.gemini_api_key)
        try:
            with httpx.Client(timeout=self.timeout, transport=self.transport) as client:
                response = client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise LLMProviderError(
                "The LLM service timed out. Please try again in a moment.",
                status_code=504,
                error_type="timeout",
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError(
                f"Network error contacting {self.provider} LLM provider ({exc.__class__.__name__}).",
                status_code=502,
                error_type="network_error",
            ) from exc

        if response.status_code >= 400:
            raw_msg, raw_code = self._extract_provider_error(response)
            safe_msg = _sanitize_error_text(raw_msg, secrets)
            combined = f"{raw_code} {safe_msg}".lower()

            # 1. Quota or billing exhaustion -> HTTP 402 (Payment / Quota Required)
            if response.status_code == 402 or any(
                tok in combined
                for tok in ("insufficient_quota", "billing", "exceeded your current quota", "credit balance", "resource_exhausted")
            ):
                detail = (
                    f"{self.provider.upper()} API quota or billing credit has been exhausted. "
                    "Please verify your provider plan/billing settings."
                )
                raise LLMProviderError(detail, status_code=402, error_type="quota_error")

            # 2. Invalid or unauthorized API key -> HTTP 502 (never 401 so user JWT stays intact)
            if response.status_code in {401, 403} or any(
                tok in combined
                for tok in ("api_key_invalid", "invalid_api_key", "incorrect api key", "api key not valid", "permission_denied")
            ):
                raise LLMProviderError(
                    f"LLM API authentication failed for provider '{self.provider}'. "
                    "Please verify the API key configured in `.env` and restart the backend.",
                    status_code=502,
                    error_type="auth_error",
                )

            # 3. Rate limit (without billing exhaustion) -> HTTP 429
            if response.status_code == 429:
                raise LLMProviderError(
                    f"{self.provider.upper()} rate limit reached. Please wait a moment and try again.",
                    status_code=429,
                    error_type="rate_limit",
                )

            # 4. Unsupported/missing model reported by provider -> HTTP 400
            if response.status_code in {400, 404} and any(
                tok in combined
                for tok in ("model_not_found", "unknown model", "does not exist", "not found for api version", "not supported for generatecontent")
            ):
                msg_suffix = f" ({safe_msg})" if safe_msg else ""
                raise LLMProviderError(
                    f"Configured LLM_MODEL='{self.model}' is unsupported or unavailable for provider '{self.provider}'{msg_suffix}.",
                    status_code=400,
                    error_type="unsupported_model",
                )

            # 5. Bad request -> HTTP 400
            if response.status_code in {400, 404}:
                msg_suffix = f": {safe_msg}" if safe_msg else "."
                raise LLMProviderError(
                    f"LLM request rejected by {self.provider} (HTTP {response.status_code}){msg_suffix}",
                    status_code=400,
                    error_type="bad_request",
                )

            # 6. Any other upstream 5xx / 4xx provider error -> HTTP 502
            msg_suffix = f": {safe_msg}" if safe_msg else "."
            raise LLMProviderError(
                f"LLM provider '{self.provider}' returned HTTP {response.status_code}{msg_suffix}",
                status_code=502,
                error_type="provider_error",
            )

        try:
            return response.json()
        except ValueError as exc:
            raise LLMProviderError(
                "LLM provider returned invalid JSON.",
                status_code=502,
                error_type="invalid_json",
            ) from exc
