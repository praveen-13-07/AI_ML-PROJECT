"""Reusable HTTP service client connecting the Streamlit frontend to FastAPI.

All network requests, Bearer authentication headers, timeouts, and structured
error handling live here so UI pages stay focused strictly on presentation.
Frontend code never imports backend secrets or accesses SQLite directly.
"""

from typing import Any

import httpx


class APIError(RuntimeError):
    """Structured error raised when the FastAPI backend returns an error or is unreachable."""

    def __init__(
        self,
        message: str,
        status_code: int = 0,
        is_auth_expired: bool = False,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.is_auth_expired = is_auth_expired


class DermaAPIClient:
    """Typed wrapper around DermaAI's FastAPI REST endpoints."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        token: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.transport = transport

    def _headers(self) -> dict[str, str]:
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}

    def _request(
        self,
        method: str,
        path: str,
        timeout: float = 15.0,
        **kwargs: Any,
    ) -> Any:
        url = f"{self.base_url}{path}"
        headers = {**self._headers(), **kwargs.pop("headers", {})}
        try:
            is_local = self.base_url.startswith(
                ("http://127.0.0.1", "http://localhost", "https://127.0.0.1", "https://localhost")
            )
            with httpx.Client(timeout=timeout, transport=self.transport, trust_env=not is_local) as client:
                response = client.request(method, url, headers=headers, **kwargs)
        except httpx.TimeoutException as exc:
            raise APIError(
                "The backend took too long to respond. Please try again.",
                status_code=504,
            ) from exc
        except httpx.HTTPError as exc:
            raise APIError(
                f"Cannot reach DermaAI backend at {self.base_url}. Ensure FastAPI is running (`python main.py backend`).",
                status_code=0,
            ) from exc

        if response.status_code == 401:
            detail = self._extract_detail(response, "Session expired or invalid credentials.")
            raise APIError(detail, status_code=401, is_auth_expired=True)

        if response.status_code >= 400:
            detail = self._extract_detail(response, f"Request failed with HTTP {response.status_code}.")
            raise APIError(detail, status_code=response.status_code)

        return response.json()

    @staticmethod
    def _extract_detail(response: httpx.Response, fallback: str) -> str:
        try:
            data = response.json()
            if isinstance(data, dict) and "detail" in data:
                return str(data["detail"])
        except Exception:
            pass
        return fallback

    # --- System & Auth ---

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health", timeout=4.0)

    def register(
        self, email: str, username: str, password: str, full_name: str = ""
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/register",
            json={
                "email": email,
                "username": username,
                "password": password,
                "full_name": full_name,
            },
        )

    def login(self, username_or_email: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/login",
            json={"username_or_email": username_or_email, "password": password},
        )

    # --- Profile & Preferences ---

    def get_profile(self) -> dict[str, Any]:
        return self._request("GET", "/api/profile")

    def update_profile(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", "/api/profile", json=payload)

    def get_preferences(self) -> dict[str, Any]:
        return self._request("GET", "/api/preferences")

    def save_preferences(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/preferences", json=payload)

    # --- Skin Analysis & Progress ---

    def analyze_image(
        self,
        filename: str,
        file_bytes: bytes,
        content_type: str,
        consent_to_store_image: bool = False,
        allow_close_up_skin: bool = False,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/analyze",
            timeout=45.0,
            files={"file": (filename, file_bytes, content_type)},
            data={
                "consent_to_store_image": str(consent_to_store_image).lower(),
                "allow_close_up_skin": str(allow_close_up_skin).lower(),
            },
        )

    def get_analysis_history(self) -> dict[str, Any]:
        return self._request("GET", "/api/analysis/history")

    def get_analysis_detail(self, analysis_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/analysis/{analysis_id}")

    def delete_analysis(self, analysis_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/api/analysis/{analysis_id}")

    def get_progress_timeline(self) -> dict[str, Any]:
        return self._request("GET", "/api/progress")

    # --- Catalog, Recommendations & Routines ---

    def get_ingredients(
        self, search: str | None = None, concern: str | None = None
    ) -> dict[str, Any]:
        params = {k: v for k, v in {"search": search, "concern": concern}.items() if v}
        return self._request("GET", "/api/ingredients", params=params)

    def get_products(
        self,
        category: str | None = None,
        price_tier: str | None = None,
        max_price: float | None = None,
        skin_type: str | None = None,
    ) -> dict[str, Any]:
        params = {
            k: v
            for k, v in {
                "category": category,
                "price_tier": price_tier,
                "max_price": max_price,
                "skin_type": skin_type,
            }.items()
            if v is not None and v != ""
        }
        return self._request("GET", "/api/products", params=params)

    def generate_recommendations(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._request("POST", "/api/recommendations/generate", json=payload or {})

    def get_recommendation_history(self) -> dict[str, Any]:
        return self._request("GET", "/api/recommendations/history")

    def generate_routines(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._request("POST", "/api/routines/generate", json=payload or {})

    def get_routines(self) -> dict[str, Any]:
        return self._request("GET", "/api/routines")

    def update_routine_step(self, item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", f"/api/routines/{item_id}", json=payload)

    # --- Chatbot ---

    def send_chat(self, message: str, analysis_id: int | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"message": message}
        if analysis_id is not None:
            body["analysis_id"] = analysis_id
        return self._request("POST", "/api/chat", timeout=45.0, json=body)

    def get_chat_history(self) -> dict[str, Any]:
        return self._request("GET", "/api/chat/history")

    def clear_chat_history(self) -> dict[str, Any]:
        return self._request("DELETE", "/api/chat/history")

    def get_chat_suggestions(self) -> dict[str, Any]:
        return self._request("GET", "/api/chat/suggestions")

    def get_chat_status(self) -> dict[str, Any]:
        return self._request("GET", "/api/chat/status")
