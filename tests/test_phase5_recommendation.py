"""Phase 5 tests: ingredient/product catalogs, allergy/budget filters, routines, and E2E API."""

from pathlib import Path

from fastapi.testclient import TestClient
import pandas as pd
import pytest
from sqlalchemy import inspect, select
from sqlalchemy.orm import sessionmaker

from backend.app import create_app
from database.models import Ingredient, Product, ProductIngredient, Recommendation, RoutineItem
from database.session import create_db_engine, get_db, init_db
from recommendation.catalog import seed_catalog
from recommendation.questionnaire import (
    estimate_skin_profile,
    map_scin_observations_to_cosmetic_focus,
)
from utils.config import PROJECT_ROOT, get_settings


@pytest.fixture()
def phase5_client(tmp_path: Path, monkeypatch):
    """Isolated FastAPI TestClient with fresh SQLite DB and seeded catalogs."""
    db_path = tmp_path / "phase5_test.db"
    upload_dir = tmp_path / "uploads"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )

    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal, test_engine


def _auth_headers(client: TestClient, username: str = "rec_user") -> dict[str, str]:
    resp = client.post(
        "/api/register",
        json={
            "email": f"{username}@example.com",
            "username": username,
            "password": "StrongPassword123",
            "full_name": "Phase 5 Tester",
        },
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_phase5_tables_and_idempotent_catalog_seeding(phase5_client) -> None:
    """Verify `product_ingredients` and `routine_items` tables exist and seeding avoids duplicates."""
    _, SessionFactory, test_engine = phase5_client
    table_names = set(inspect(test_engine).get_table_names())
    assert {"product_ingredients", "routine_items", "ingredients", "products"}.issubset(table_names)

    with SessionFactory() as db:
        first = seed_catalog(db)
        second = seed_catalog(db)
        assert second["created_ingredients"] == 0
        assert second["created_products"] == 0
        assert second["created_links"] == 0
        assert first["total_ingredients"] >= 10

        ing_names = {i.name for i in db.scalars(select(Ingredient)).all()}
        required_10 = {
            "Niacinamide",
            "Hyaluronic Acid",
            "Salicylic Acid",
            "Retinol",
            "Vitamin C",
            "Ceramides",
            "Glycerin",
            "Azelaic Acid",
            "Glycolic Acid",
            "Lactic Acid",
        }
        assert required_10.issubset(ing_names)

        products = list(db.scalars(select(Product)).all())
        assert {p.category for p in products} == {
            "Cleanser",
            "Moisturizer",
            "Sunscreen",
            "Serum",
            "Night Treatment",
        }
        assert all(p.is_sample_catalog is False for p in products)
        assert all(p.price_inr > 0 and p.original_currency == "INR" for p in products)
        assert all(bool(p.brand and p.product_size and p.product_url) for p in products)
        assert all("Sample " not in p.name for p in products)
        # Verify every product image asset actually exists on disk
        assets_dir = PROJECT_ROOT / "frontend" / "assets" / "images"
        assert all((assets_dir / p.image_url).is_file() for p in products)
        assert db.query(ProductIngredient).count() > 0


def test_catalog_api_endpoints_and_filters(phase5_client) -> None:
    """Test GET /api/ingredients, /api/ingredients/{id}, /api/products, /api/products/{id}."""
    client, _, _ = phase5_client

    r_ing = client.get("/api/ingredients", params={"search": "Niacinamide"})
    assert r_ing.status_code == 200
    assert r_ing.json()["total"] == 1
    ing_id = r_ing.json()["items"][0]["id"]

    r_ing_detail = client.get(f"/api/ingredients/{ing_id}")
    assert r_ing_detail.status_code == 200
    assert r_ing_detail.json()["name"] == "Niacinamide"
    assert client.get("/api/ingredients/99999").status_code == 404

    r_prod = client.get("/api/products", params={"category": "Sunscreen", "max_price": 550})
    assert r_prod.status_code == 200
    assert r_prod.json()["total"] >= 1
    assert all(p["price_inr"] <= 550 and p["currency"] == "INR" for p in r_prod.json()["items"])
    prod_id = r_prod.json()["items"][0]["id"]

    assert client.get(f"/api/products/{prod_id}").status_code == 200
    assert client.get("/api/products/99999").status_code == 404


def test_questionnaire_and_scin_safety_mapping() -> None:
    """Verify questionnaire estimates skin type and SCIN never claims oily/dry/acne."""
    oily_prof = estimate_skin_profile(
        {"oily_day": True, "oily_tzone": True, "tight_after_wash": False, "dry_cheeks": False}
    )
    assert oily_prof["skin_type_estimate"] == "Oily"

    combo_prof = estimate_skin_profile(
        {"oily_day": False, "oily_tzone": True, "tight_after_wash": False, "dry_cheeks": True}
    )
    assert combo_prof["skin_type_estimate"] == "Combination"

    focus = map_scin_observations_to_cosmetic_focus(
        [{"concern_name": "textures_fluid_filled", "is_detected": True}]
    )
    assert focus["has_fluid_filled_caution"] is True
    assert "oily" not in " ".join(focus["focus_explanations"]).lower()


def test_allergy_exclusion_and_budget_filtering(phase5_client) -> None:
    """Verify declared allergens (including aliases) are strictly excluded even across budgets."""
    client, _, _ = phase5_client
    headers = _auth_headers(client, "allergy_user")

    # Declare allergies to fragrance and BHA (Salicylic Acid alias), plus Budget tier
    pref_resp = client.post(
        "/api/preferences",
        headers=headers,
        json={
            "budget_range": "Budget",
            "allergies": ["fragrance", "BHA"],
            "sensitivities": ["retinol"],
            "questionnaire": {
                "oily_day": False,
                "tight_after_wash": True,
                "dry_cheeks": True,
                "oily_tzone": False,
                "frequent_irritation": True,
            },
        },
    )
    assert pref_resp.status_code == 200
    assert pref_resp.json()["skin_type_estimate"] == "Dry"
    assert pref_resp.json()["is_sensitive"] is True

    rec_resp = client.post("/api/recommendations/generate", headers=headers, json={})
    assert rec_resp.status_code == 200, rec_resp.text
    data = rec_resp.json()

    # Check all returned products obey INR Budget (<= ₹500), bounded match scores, AND zero declared allergens
    assert data["budget_applied"]["currency"] == "INR"
    assert data["budget_applied"]["max_price_inr"] == 500.0
    for item in data["recommendations"]:
        assert item["price_inr"] <= 500.0
        assert 0.0 <= item["score"] <= 1.0
        assert "₹" in item["estimated_price_range"]
        ings_lower = {i.lower() for i in item["ingredients"]}
        assert "fragrance" not in ings_lower
        assert "salicylic acid" not in ings_lower
        assert "retinol" not in ings_lower
        # Dry skin profile should not receive strictly-oily products
        assert "Dry" in item["suitable_skin_types"] or "Uncertain" in item["suitable_skin_types"]

    # Verify excluded_products explicitly document why fragrance/BHA/over-budget items were dropped
    excluded_reasons = " ".join(e["reason"].lower() for e in data["excluded_products"])
    assert "allergy" in excluded_reasons
    assert "budget" in excluded_reasons
    assert "₹" in excluded_reasons


def test_e2e_real_scin_analysis_to_recommendations_and_routines(phase5_client) -> None:
    """E2E: real SCIN facial image -> SQLite analysis -> preferences -> recommendations -> AM/PM routines."""
    client, SessionFactory, _ = phase5_client
    headers = _auth_headers(client, "e2e_user")

    # 1. Analyze an actual held-out SCIN test face image
    proc_dir = PROJECT_ROOT / "ml" / "data" / "processed" / "scin_head_neck"
    test_df = pd.read_csv(proc_dir / "test.csv")
    face_rows = test_df[test_df["detected_faces_count"] >= 1]
    raw_path = Path(str(face_rows.iloc[0]["raw_path"]))
    sample_path = raw_path if raw_path.exists() else (
        PROJECT_ROOT / "ml" / "data" / "raw" / "scin" / str(face_rows.iloc[0]["relative_raw_path"])
    )

    analyze_resp = client.post(
        "/api/analyze",
        headers=headers,
        files={"file": (sample_path.name, sample_path.read_bytes(), "image/png")},
        data={"consent_to_store_image": "false"},
    )
    assert analyze_resp.status_code == 201, analyze_resp.text
    analysis_id = analyze_resp.json()["id"]

    # 2. Save user preferences and questionnaire
    pref_resp = client.post(
        "/api/preferences",
        headers=headers,
        json={
            "budget_range": "Mid-range",
            "allergies": ["fragrance"],
            "preferred_routine_complexity": "standard",
            "questionnaire": {
                "oily_day": True,
                "oily_tzone": True,
                "tight_after_wash": False,
                "dry_cheeks": False,
                "frequent_irritation": False,
            },
        },
    )
    assert pref_resp.status_code == 200
    assert client.get("/api/preferences", headers=headers).status_code == 200

    # 3. Generate recommendations linked to actual stored analysis
    rec_resp = client.post(
        "/api/recommendations/generate",
        headers=headers,
        json={"analysis_id": analysis_id},
    )
    assert rec_resp.status_code == 200, rec_resp.text
    rec_data = rec_resp.json()
    assert rec_data["analysis_id"] == analysis_id
    assert rec_data["skin_profile"]["skin_type_estimate"] == "Oily"
    assert len(rec_data["recommendations"]) >= 4
    assert "does not diagnose" in rec_data["disclaimer"].lower()

    # Check deterministic ranking & persistence
    hist_resp = client.get("/api/recommendations/history", headers=headers)
    assert hist_resp.status_code == 200
    assert hist_resp.json()["total"] == len(rec_data["recommendations"])

    # 4. Generate AM & PM routines
    routine_resp = client.post(
        "/api/routines/generate",
        headers=headers,
        json={"analysis_id": analysis_id, "complexity": "standard"},
    )
    assert routine_resp.status_code == 200, routine_resp.text
    r_data = routine_resp.json()
    am_cats = [s["category"] for s in r_data["morning_routine"]]
    pm_cats = [s["category"] for s in r_data["evening_routine"]]
    assert "Cleanser" in am_cats and "Moisturizer" in am_cats and "Sunscreen" in am_cats
    assert "Cleanser" in pm_cats and "Moisturizer" in pm_cats

    # Ensure Retinol is NEVER placed in morning routine
    for step in r_data["morning_routine"]:
        assert "retinol" not in {i.lower() for i in step["ingredients"]}

    # Retrieve saved routines via GET /api/routines and modify one step
    get_r = client.get("/api/routines", headers=headers)
    assert get_r.status_code == 200
    first_step_id = get_r.json()["morning_routine"][0]["id"]
    upd_r = client.put(
        f"/api/routines/{first_step_id}",
        headers=headers,
        json={"explanation": "Custom user note: lukewarm water only."},
    )
    assert upd_r.status_code == 200
    assert upd_r.json()["is_custom_modified"] is True

    with SessionFactory() as db:
        assert db.query(Recommendation).count() == len(rec_data["recommendations"])
        assert db.query(RoutineItem).count() == len(r_data["morning_routine"]) + len(r_data["evening_routine"])


def test_invalid_preference_and_recommendation_inputs(phase5_client) -> None:
    """Verify invalid budget, skin type, or missing analysis ID return clean errors."""
    client, _, _ = phase5_client
    headers = _auth_headers(client, "bad_inputs")

    bad_pref = client.post(
        "/api/preferences",
        headers=headers,
        json={"skin_type_estimate": "InvalidType"},
    )
    assert bad_pref.status_code == 422

    bad_budget = client.post(
        "/api/preferences",
        headers=headers,
        json={"budget_range": "UltraBillionaire"},
    )
    assert bad_budget.status_code == 422

    missing_analysis = client.post(
        "/api/recommendations/generate",
        headers=headers,
        json={"analysis_id": 999999},
    )
    assert missing_analysis.status_code == 404


def test_inr_currency_formatting_conversion_and_score_clamping() -> None:
    """Verify Indian number formatting, non-repeated USD->INR conversion, and 0-100% match clamping."""
    from utils.currency import (
        USD_TO_INR_RATE,
        convert_usd_to_inr,
        ensure_inr_amount,
        format_budget_label,
        format_inr,
        normalize_match_score,
    )

    assert convert_usd_to_inr(10.0) == round(10.0 * USD_TO_INR_RATE, 2)
    assert ensure_inr_amount(499.0, "INR") == 499.0
    assert ensure_inr_amount(10.0, "USD") == round(10.0 * USD_TO_INR_RATE, 2)
    assert format_inr(499) == "₹499"
    assert format_inr(1199) == "₹1,199"
    assert format_inr(125000) == "₹1,25,000"
    assert "₹500" in format_budget_label("Budget")
    assert "₹1,000" in format_budget_label("Mid-range")
    assert "₹750" in format_budget_label("Custom", 750.0)

    # Legacy raw additive scores (e.g., 14.75 -> 1475% bug) must clamp cleanly to [0.0, 1.0]
    assert 0.0 <= normalize_match_score(14.75) <= 1.0
    assert 0.0 <= normalize_match_score(13.30) <= 1.0
    assert normalize_match_score(0.88) == 0.88
    assert normalize_match_score(-0.5) == 0.0


def test_no_double_conversion_for_migrated_usd_origin_rows(phase5_client) -> None:
    """Verify migrated rows with `price_inr > 0` and `original_currency='USD'` are never re-multiplied."""
    from database.models import RoutineItem, User
    from utils.currency import format_inr, normalize_price_range_label, resolve_price_inr

    # Direct utility check: price_inr already populated must never be multiplied again even if original_currency='USD'
    assert resolve_price_inr(price_inr=1017.5, price_usd=11.0, original_currency="USD") == 1017.5
    assert format_inr(1017.5) == "₹1,018"
    val, lbl = normalize_price_range_label("$11.00 (Budget)")
    assert val == 1017.5
    assert lbl == "₹1,018 (Budget)"

    # End-to-end API check via GET /api/routines with a migrated USD-origin row
    client, SessionFactory, _ = phase5_client
    headers = _auth_headers(client, "double_conv_user")
    with SessionFactory() as db:
        user = db.query(User).filter_by(username="double_conv_user").one()
        db.add(
            RoutineItem(
                user_id=user.id,
                routine_type="morning",
                step_order=1,
                category="Cleanser",
                product_name="Migrated Cleanser",
                brand="Legacy",
                ingredients_json=["Glycerin"],
                price_usd=11.0,
                price_inr=1017.5,
                original_currency="USD",
                explanation="Migrated row check",
            )
        )
        db.commit()

    r = client.get("/api/routines", headers=headers)
    assert r.status_code == 200
    step = r.json()["morning_routine"][0]
    assert step["price_inr"] == 1017.5
    assert step["currency"] == "INR"


def test_seed_catalog_migrates_legacy_sample_recommendations_and_routines(phase5_client) -> None:
    """Verify legacy 'Sample ...' Recommendation and RoutineItem rows remap to real branded INR products."""
    from database.models import Recommendation, RoutineItem, User
    from recommendation.catalog import seed_catalog

    client, SessionFactory, _ = phase5_client
    headers = _auth_headers(client, "legacy_sample_user")

    with SessionFactory() as db:
        user = db.query(User).filter_by(username="legacy_sample_user").one()
        db.add(
            Recommendation(
                user_id=user.id,
                routine_type="morning",
                category="Cleanser",
                title="Sample Gentle Hydrating Cleanser (Glycerin + Ceramides)",
                rationale="Gentle hydration",
                ingredients_json=["Glycerin", "Ceramides"],
                estimated_price_range="₹1,017.50 (Budget)",
                price_inr=1017.5,
                original_currency="USD",
                brand="",
                image_url="",
                score=14.75,
            )
        )
        db.add(
            RoutineItem(
                user_id=user.id,
                routine_type="morning",
                step_order=1,
                category="Cleanser",
                product_name="Sample Gentle Hydrating Cleanser (Glycerin + Ceramides)",
                brand="DermaAI Sample Catalog",
                ingredients_json=["Glycerin", "Ceramides"],
                price_usd=11.0,
                price_inr=1017.5,
                original_currency="USD",
                explanation="Morning cleanser",
            )
        )
        db.commit()

        summary = seed_catalog(db)
        assert summary["updated_recommendations"] >= 1
        assert summary["updated_routine_items"] >= 1

    rec_resp = client.get("/api/recommendations/history", headers=headers)
    assert rec_resp.status_code == 200
    rec_items = rec_resp.json()["items"]
    assert len(rec_items) == 1
    assert rec_items[0]["title"] == "Cetaphil Gentle Skin Cleanser"
    assert rec_items[0]["brand"] == "Cetaphil"
    assert rec_items[0]["price_inr"] == 399.0
    assert rec_items[0]["original_currency"] == "INR"
    assert rec_items[0]["image_url"] == "products/cetaphil_gentle_cleanser.jpg"
    assert 0.0 <= rec_items[0]["score"] <= 1.0

    rt_resp = client.get("/api/routines", headers=headers)
    assert rt_resp.status_code == 200
    rt_step = rt_resp.json()["morning_routine"][0]
    assert rt_step["product_name"] == "Cetaphil Gentle Skin Cleanser"
    assert rt_step["brand"] == "Cetaphil"
    assert rt_step["price_inr"] == 399.0
    assert rt_step["original_currency"] == "INR"
    assert rt_step["image_url"] == "products/cetaphil_gentle_cleanser.jpg"

