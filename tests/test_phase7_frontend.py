"""Phase 7 tests: DermaAPIClient integration, progress endpoint, and all 10 Streamlit pages."""

import json
from pathlib import Path

from fastapi.testclient import TestClient
import httpx
import pandas as pd
import pytest
from sqlalchemy.orm import sessionmaker
from streamlit.testing.v1 import AppTest

from backend.app import create_app
from chatbot.llm_client import LLMClient
from database.session import create_db_engine, get_db, init_db
from frontend.api_client import APIError, DermaAPIClient
from utils.config import PROJECT_ROOT, get_settings


class _ASGITransportBridge(httpx.BaseTransport):
    """Bridge `DermaAPIClient` calls directly to FastAPI TestClient in-process."""

    def __init__(self, test_client: TestClient) -> None:
        self.test_client = test_client

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        headers = {k: v for k, v in request.headers.items() if k.lower() != "host"}
        body = request.read()
        resp = self.test_client.request(
            method=request.method,
            url=str(request.url.raw_path.decode("ascii")),
            headers=headers,
            content=body,
        )
        return httpx.Response(
            status_code=resp.status_code,
            headers=dict(resp.headers),
            content=resp.content,
        )


class _MockLLMTransport(httpx.BaseTransport):
    def handle_request(self, request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Mocked cosmetic guidance grounded in DB."}}]},
        )


@pytest.fixture()
def full_stack_env(tmp_path: Path, monkeypatch):
    """Provide an isolated FastAPI TestClient and bridged `DermaAPIClient`."""
    db_path = tmp_path / "phase7_test.db"
    upload_dir = tmp_path / "uploads"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))

    app = create_app()
    app.state.llm_client = LLMClient(
        provider="openai", model="gpt-4o-mini", openai_api_key="sk-test", transport=_MockLLMTransport()
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        transport = _ASGITransportBridge(tc)
        api = DermaAPIClient(base_url="http://testserver", transport=transport)
        yield api, transport


def _resolve_scin_image(row: pd.Series) -> Path:
    """Resolve SCIN image path cleanly across moved workspace directories."""
    raw = Path(str(row["raw_path"]))
    if raw.exists():
        return raw
    return PROJECT_ROOT / "ml" / "data" / "raw" / "scin" / str(row["relative_raw_path"])


def test_api_client_full_e2e_flow_and_error_handling(full_stack_env) -> None:
    """Verify DermaAPIClient handles auth, analysis, progress, prefs, recs, routines, chat, and 401."""
    api, _ = full_stack_env

    # 1. Health & public catalog
    assert api.health()["ml_models_loaded"] is True
    assert api.get_ingredients(search="Niacinamide")["total"] == 1
    assert api.get_products(category="Sunscreen")["total"] >= 1

    # 2. Register & token check
    reg = api.register("p7@example.com", "phase7_user", "StrongPass123", "Phase Seven")
    api.token = reg["access_token"]
    assert api.get_profile()["user"]["username"] == "phase7_user"

    # 3. Real SCIN image upload -> analysis -> progress endpoint
    proc_dir = PROJECT_ROOT / "ml" / "data" / "processed" / "scin_head_neck"
    test_df = pd.read_csv(proc_dir / "test.csv")
    sample_path = _resolve_scin_image(test_df[test_df["detected_faces_count"] >= 1].iloc[0])
    analysis = api.analyze_image(
        sample_path.name, sample_path.read_bytes(), "image/png", consent_to_store_image=False
    )
    assert len(analysis["predictions"]) == 5
    assert api.get_analysis_detail(analysis["id"])["id"] == analysis["id"]

    progress = api.get_progress_timeline()
    assert progress["total"] == 1
    assert progress["items"][0]["analysis_id"] == analysis["id"]

    # 4. Preferences, recommendations, routines, routine edit, chatbot
    prefs = api.save_preferences(
        {
            "budget_range": "Budget",
            "allergies": ["fragrance"],
            "questionnaire": {"oily_day": True, "oily_tzone": True},
        }
    )
    assert prefs["skin_type_estimate"] == "Oily"

    recs = api.generate_recommendations({"analysis_id": analysis["id"]})
    assert len(recs["recommendations"]) >= 4

    routines = api.generate_routines({"analysis_id": analysis["id"], "complexity": "standard"})
    step_id = routines["morning_routine"][0]["id"]
    updated_step = api.update_routine_step(step_id, {"explanation": "Updated AM note"})
    assert updated_step["is_custom_modified"] is True

    chat_reply = api.send_chat("Explain my latest skin analysis.", analysis_id=analysis["id"])
    assert "Mocked cosmetic guidance" in chat_reply["reply"]
    assert api.get_chat_history()["total"] == 2
    assert api.clear_chat_history()["deleted_count"] == 2

    # 5. Auth expiration handling (invalid token -> is_auth_expired=True)
    bad_api = DermaAPIClient(base_url="http://testserver", token="invalid.token.here", transport=api.transport)
    with pytest.raises(APIError) as exc_info:
        bad_api.get_profile()
    assert exc_info.value.is_auth_expired is True

    # 6. Unreachable backend error handling (deterministic ConnectError transport)
    def _raise_connect_error(_req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused")

    offline_api = DermaAPIClient(
        base_url="http://127.0.0.1:59999",
        transport=httpx.MockTransport(_raise_connect_error),
    )
    with pytest.raises(APIError) as off_exc:
        offline_api.health()
    assert off_exc.value.status_code == 0


def test_streamlit_multipage_app_boot_and_all_ten_views(full_stack_env, monkeypatch) -> None:
    """Verify Streamlit `app.py` boots cleanly and all 10 page callables run in AppTest."""
    api, transport = full_stack_env
    reg = api.register("ui@example.com", "ui_tester", "StrongPass123", "UI Tester")

    # Seed one analysis + preferences + routine + recommendation for authenticated page tests
    api.token = reg["access_token"]
    proc_dir = PROJECT_ROOT / "ml" / "data" / "processed" / "scin_head_neck"
    test_df = pd.read_csv(proc_dir / "test.csv")
    sample_path = _resolve_scin_image(test_df[test_df["detected_faces_count"] >= 1].iloc[0])
    api.analyze_image(sample_path.name, sample_path.read_bytes(), "image/png", consent_to_store_image=False)
    api.save_preferences({"budget_range": "Mid-range", "allergies": ["fragrance"]})
    api.generate_recommendations({})
    api.generate_routines({})

    # Route all `DermaAPIClient` calls from Streamlit views through our in-process ASGI bridge.
    def _bridged_client(base_url="http://testserver", token=None, **_kwargs):
        return DermaAPIClient(base_url="http://testserver", token=token, transport=transport)

    monkeypatch.setattr("frontend.components.DermaAPIClient", _bridged_client)
    monkeypatch.setattr("frontend.chat_ui.DermaAPIClient", _bridged_client)
    monkeypatch.setattr("frontend.app.DermaAPIClient", _bridged_client)

    # 1. Boot main multi-page app anonymously (verifies public-only st.navigation + landing page)
    at_main = AppTest.from_file(str(PROJECT_ROOT / "frontend" / "app.py"), default_timeout=15)
    at_main.run()
    assert not at_main.exception
    assert set(at_main.session_state["public_page_refs"].keys()) == {"home", "login", "signup"}
    assert at_main.session_state["page_refs"] == {}
    assert not at_main.error

    # 1b. Boot main multi-page app authenticated (verifies all 10 dashboard/studio pages unlocked)
    at_main_auth = AppTest.from_file(str(PROJECT_ROOT / "frontend" / "app.py"), default_timeout=15)
    at_main_auth.session_state["auth_token"] = reg["access_token"]
    at_main_auth.session_state["auth_user"] = reg["user"]
    at_main_auth.run()
    assert not at_main_auth.exception
    assert len(at_main_auth.session_state["page_refs"]) == 10
    assert at_main_auth.session_state["public_page_refs"] == {}

    # 2. Execute public pages (Landing, Login, Sign Up) + all 10 protected view functions
    for mod_name, fn_name in (
        ("frontend.views.landing", "render_landing_page"),
        ("frontend.views.auth", "render_login_page"),
        ("frontend.views.auth", "render_signup_page"),
    ):
        pub_script = (
            f"import streamlit as st\n"
            f"from {mod_name} import {fn_name}\n"
            f"{fn_name}()\n"
        )
        at_pub = AppTest.from_string(pub_script, default_timeout=15)
        at_pub.session_state["api_base_url"] = "http://testserver"
        at_pub.session_state["public_page_refs"] = {}
        at_pub.run()
        assert not at_pub.exception, f"Public exception in {fn_name}: {at_pub.exception}"
        assert not at_pub.error

    view_specs = [
        ("frontend.views.dashboard", "render_dashboard_page"),
        ("frontend.views.skin_analysis", "render_skin_analysis_page"),
        ("frontend.views.analysis_results", "render_analysis_results_page"),
        ("frontend.views.skin_profile", "render_skin_profile_page"),
        ("frontend.views.recommendations", "render_recommendations_page"),
        ("frontend.views.skincare_routine", "render_skincare_routine_page"),
        ("frontend.views.ingredient_explorer", "render_ingredient_explorer_page"),
        ("frontend.views.ai_chatbot", "render_ai_chatbot_page"),
        ("frontend.views.progress_tracker", "render_progress_tracker_page"),
        ("frontend.views.settings", "render_settings_page"),
    ]
    for mod_name, fn_name in view_specs:
        script = (
            f"import streamlit as st\n"
            f"from {mod_name} import {fn_name}\n"
            f"{fn_name}()\n"
        )
        # Unauthenticated check: must block access cleanly without leaking private content
        at_anon = AppTest.from_string(script, default_timeout=15)
        at_anon.session_state["api_base_url"] = "http://testserver"
        at_anon.session_state["page_refs"] = {}
        at_anon.session_state["public_page_refs"] = {}
        at_anon.run()
        assert not at_anon.exception, f"Anon exception in {fn_name}: {at_anon.exception}"
        gate_html = "".join(el.value for el in at_anon.html)
        assert "Sign in required" in gate_html, f"{fn_name} did not enforce render_auth_gate when logged out"

        # Authenticated check
        at_auth = AppTest.from_string(script, default_timeout=15)
        at_auth.session_state["api_base_url"] = "http://testserver"
        at_auth.session_state["auth_token"] = reg["access_token"]
        at_auth.session_state["auth_user"] = reg["user"]
        at_auth.session_state["page_refs"] = {}
        at_auth.run()
        assert not at_auth.exception, f"Auth exception in {fn_name}: {at_auth.exception}"


def test_frontend_contains_no_secrets_or_direct_sqlite() -> None:
    """Verify frontend files never expose API keys or import SQLAlchemy/database directly."""
    frontend_files = list((PROJECT_ROOT / "frontend").rglob("*.py"))
    assert len(frontend_files) >= 13
    for py_file in frontend_files:
        text = py_file.read_text(encoding="utf-8").lower()
        assert "openai_api_key" not in text
        assert "gemini_api_key" not in text
        assert "import database" not in text
        assert "from database" not in text


def test_streamlit_light_theme_config_and_no_split_html_cards() -> None:
    """Ensure `.streamlit/config.toml` enforces light theme and no split HTML card wrappers remain."""
    config_path = PROJECT_ROOT / ".streamlit" / "config.toml"
    assert config_path.exists(), "Missing .streamlit/config.toml light theme config"
    cfg_text = config_path.read_text(encoding="utf-8")
    assert 'base = "light"' in cfg_text
    assert 'primaryColor = "#B84C4C"' in cfg_text
    assert 'backgroundColor = "#F8F5F0"' in cfg_text
    assert 'secondaryBackgroundColor = "#FFFFFF"' in cfg_text
    assert 'textColor = "#150604"' in cfg_text

    for py_file in (PROJECT_ROOT / "frontend").rglob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        assert '<div class="derma-card">' not in text, f"Split derma-card wrapper in {py_file}"
        assert 'st.markdown("</div>"' not in text, f"Split closing div in {py_file}"
        assert "st.markdown('</div>'" not in text, f"Split closing div in {py_file}"


def test_handle_api_error_renders_gracefully() -> None:
    """Verify handle_api_error works with APIError.message across all error categories."""
    script = (
        "from frontend.api_client import APIError\n"
        "from frontend.components import handle_api_error\n"
        "handle_api_error(APIError('Offline', status_code=0))\n"
        "handle_api_error(APIError('Bad request', status_code=400))\n"
        "handle_api_error(APIError('Expired', status_code=401, is_auth_expired=True))\n"
    )
    at = AppTest.from_string(script, default_timeout=10)
    at.run()
    assert not at.exception
    assert len(at.error) == 2
    assert len(at.warning) == 1


def test_ai_chatbot_sidebar_navigation_entry_exists() -> None:
    """Verify `AI Chatbot` is registered cleanly in the top sidebar navigation section."""
    app_src = (PROJECT_ROOT / "frontend" / "app.py").read_text(encoding="utf-8")
    assert 'title="AI Chatbot"' in app_src
    assert 'url_path="ai-chatbot"' in app_src
    assert "render_ai_chatbot_page" in app_src


def test_auth_login_signup_and_logout_flow_in_apptest(full_stack_env, monkeypatch) -> None:
    """Verify visitor Sign Up, Login, and Logout flows end-to-end inside Streamlit AppTest."""
    _, transport = full_stack_env

    def _bridged_client(base_url="http://testserver", token=None, **_kwargs):
        return DermaAPIClient(base_url="http://testserver", token=token, transport=transport)

    monkeypatch.setattr("frontend.components.DermaAPIClient", _bridged_client)
    monkeypatch.setattr("frontend.app.DermaAPIClient", _bridged_client)

    # 1. Sign Up form creates user and sets auth session
    at_signup = AppTest.from_string(
        "from frontend.views.auth import render_signup_page\nrender_signup_page()\n",
        default_timeout=15,
    )
    at_signup.session_state["api_base_url"] = "http://testserver"
    at_signup.session_state["public_page_refs"] = {}
    at_signup.run()
    assert not at_signup.exception

    at_signup.text_input(key="auth_reg_fullname").input("Aria Vance")
    at_signup.text_input(key="auth_reg_username").input("aria_vance")
    at_signup.text_input(key="auth_reg_email").input("aria@example.com")
    at_signup.text_input(key="auth_reg_password").input("AriaSkin2026!")
    at_signup.text_input(key="auth_reg_confirm").input("AriaSkin2026!")
    [b for b in at_signup.button if b.label == "Create Account"][0].click().run()
    assert not at_signup.exception
    assert not at_signup.error, [e.value for e in at_signup.error]
    assert at_signup.session_state["auth_token"]
    assert at_signup.session_state["auth_user"]["username"] == "aria_vance"

    # 2. Invalid Login shows honest error without backend/session leakage
    at_bad_login = AppTest.from_string(
        "from frontend.views.auth import render_login_page\nrender_login_page()\n",
        default_timeout=15,
    )
    at_bad_login.session_state["api_base_url"] = "http://testserver"
    at_bad_login.session_state["public_page_refs"] = {}
    at_bad_login.run()
    at_bad_login.text_input(key="auth_login_identifier").input("aria_vance")
    at_bad_login.text_input(key="auth_login_password").input("WrongPassword!")
    [b for b in at_bad_login.button if b.label == "Log In"][0].click().run()
    assert not at_bad_login.exception
    assert len(at_bad_login.error) == 1
    assert "Invalid username/email or password" in at_bad_login.error[0].value

    # 3. Valid Login sets auth session and Logout clears it cleanly
    at_login = AppTest.from_string(
        "from frontend.views.auth import render_login_page\nrender_login_page()\n",
        default_timeout=15,
    )
    at_login.session_state["api_base_url"] = "http://testserver"
    at_login.session_state["public_page_refs"] = {}
    at_login.run()
    at_login.text_input(key="auth_login_identifier").input("aria@example.com")
    at_login.text_input(key="auth_login_password").input("AriaSkin2026!")
    [b for b in at_login.button if b.label == "Log In"][0].click().run()
    assert not at_login.exception
    assert not at_login.error, [e.value for e in at_login.error]
    assert at_login.session_state["auth_token"]

    # 4. Authenticated app renders Logout button in profile popover and clears session on click
    at_authed = AppTest.from_file(str(PROJECT_ROOT / "frontend" / "app.py"), default_timeout=15)
    at_authed.session_state["auth_token"] = at_login.session_state["auth_token"]
    at_authed.session_state["auth_user"] = at_login.session_state["auth_user"]
    at_authed.run()
    assert not at_authed.exception
    logout_btns = [b for b in at_authed.button if b.label == "Logout"]
    assert len(logout_btns) == 1
    logout_btns[0].click().run()
    assert not at_authed.exception
    assert at_authed.session_state["auth_token"] is None
    assert set(at_authed.session_state["public_page_refs"].keys()) == {"home", "login", "signup"}


def test_all_pages_render_consistent_inr_and_branded_products(full_stack_env, monkeypatch) -> None:
    """Verify every DermaAI page renders cleanly with INR currency, genuine brands, and zero USD/Sample strings."""
    import re
    from io import BytesIO
    import numpy as np
    from PIL import Image

    _, transport = full_stack_env
    orig_init = DermaAPIClient.__init__

    def _patched_init(self, base_url="http://testserver", token=None, **kwargs):
        kwargs["transport"] = transport
        orig_init(self, base_url=base_url, token=token, **kwargs)

    monkeypatch.setattr(DermaAPIClient, "__init__", _patched_init)

    # Create authenticated user + skin analyses + recommendations + AM/PM routines via ASGI API
    api = DermaAPIClient(base_url="http://testserver", transport=transport)
    reg = api.register(
        email="inr_page_user@example.com",
        username="inr_page_user",
        password="InrCheck2026!",
        full_name="Meera Nair",
    )
    token = reg["access_token"]
    api = DermaAPIClient(base_url="http://testserver", token=token, transport=transport)

    rng = np.random.default_rng(42)
    base = np.array([205, 170, 150], dtype=np.float32)
    arr = np.clip(base + rng.normal(0.0, 18.0, size=(224, 224, 3)), 0, 255).astype(np.uint8)
    buf = BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    img_bytes = buf.getvalue()
    analysis1 = api.analyze_image(
        "scan1.png", img_bytes, "image/png", consent_to_store_image=False, allow_close_up_skin=True
    )
    analysis2 = api.analyze_image(
        "scan2.png", img_bytes, "image/png", consent_to_store_image=False, allow_close_up_skin=True
    )
    analysis_id = analysis2["id"]

    api.save_preferences(
        {
            "skin_type_estimate": "Combination",
            "budget_range": "Mid-range",
            "allergies": [],
            "sensitivities": [],
            "preferred_routine_complexity": "standard",
        }
    )
    api.generate_recommendations({"analysis_id": analysis_id})
    api.generate_routines({"analysis_id": analysis_id})

    me = api.get_profile()

    pages_to_verify = [
        ("landing", "from frontend.views.landing import render_landing_page\nrender_landing_page()\n", False),
        ("dashboard", "from frontend.views.dashboard import render_dashboard_page\nrender_dashboard_page()\n", True),
        ("skin_analysis", "from frontend.views.skin_analysis import render_skin_analysis_page\nrender_skin_analysis_page()\n", False),
        ("analysis_results", "from frontend.views.analysis_results import render_analysis_results_page\nrender_analysis_results_page()\n", True),
        ("progress_tracker", "from frontend.views.progress_tracker import render_progress_tracker_page\nrender_progress_tracker_page()\n", False),
        ("recommendations", "from frontend.views.recommendations import render_recommendations_page\nrender_recommendations_page()\n", True),
        ("skincare_routine", "from frontend.views.skincare_routine import render_skincare_routine_page\nrender_skincare_routine_page()\n", True),
        ("skin_profile", "from frontend.views.skin_profile import render_skin_profile_page\nrender_skin_profile_page()\n", False),
        ("ingredient_explorer", "from frontend.views.ingredient_explorer import render_ingredient_explorer_page\nrender_ingredient_explorer_page()\n", False),
        ("ai_chatbot", "from frontend.views.ai_chatbot import render_ai_chatbot_page\nrender_ai_chatbot_page()\n", False),
        ("settings", "from frontend.views.settings import render_settings_page\nrender_settings_page()\n", False),
    ]

    for page_key, script, expects_inr in pages_to_verify:
        at = AppTest.from_string(script, default_timeout=20)
        at.session_state["api_base_url"] = "http://testserver"
        at.session_state["auth_token"] = token
        at.session_state["auth_user"] = me
        at.session_state["selected_analysis_id"] = analysis_id
        at.session_state["public_page_refs"] = {}
        at.run()
        assert not at.exception, f"Page {page_key} raised exception: {at.exception}"

        # Collect all rendered text from markdown, html, title, header, subheader, caption, text, metrics, alerts
        chunks: list[str] = []
        for elem_type in ("markdown", "html", "title", "header", "subheader", "caption", "text", "info", "warning", "error"):
            try:
                for el in at.get(elem_type):
                    val = getattr(el, "value", None) or getattr(el, "body", None) or str(el)
                    chunks.append(str(val))
            except Exception:
                pass
        for m in at.metric:
            chunks.append(f"{m.label} {m.value} {m.delta}")
        rendered_text = "\n".join(chunks)

        assert re.search(r"\$\s*\d", rendered_text) is None, f"USD price leaked on {page_key}: {rendered_text}"
        assert "Sample " not in rendered_text, f"Legacy Sample product leaked on {page_key}: {rendered_text}"
        if expects_inr:
            assert "₹" in rendered_text, f"Expected INR ₹ price on {page_key}"
            # Ensure no impossible >100% match scores appear
            for pct_match in re.findall(r"(\d+(?:\.\d+)?)\s*%\s*Match", rendered_text, flags=re.I):
                assert float(pct_match) <= 100.0, f"Out-of-bounds match score on {page_key}: {pct_match}%"

