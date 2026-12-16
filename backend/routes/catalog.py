"""Public ingredient and curated sample product catalog routes."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.schemas import (
    IngredientListResponse,
    IngredientSchema,
    ProductListResponse,
    ProductSchema,
)
from database.crud import (
    get_ingredient_by_id,
    get_product_by_id,
    list_ingredients,
    list_products,
)
from database.models import Ingredient, Product
from database.session import get_db
from recommendation.catalog import seed_catalog
from utils.currency import resolve_price_inr


router = APIRouter(prefix="/api", tags=["Catalog"])


def _to_ingredient_schema(row: Ingredient) -> IngredientSchema:
    return IngredientSchema(
        id=row.id,
        name=row.name,
        purpose=row.purpose,
        description=row.description,
        benefits=row.benefits,
        cautions=row.cautions,
        usage_info=row.usage_info,
        compatible_concerns=list(row.compatible_concerns_json or []),
        skin_compatibility=list(row.skin_compatibility_json or []),
        avoid_combinations=list(row.avoid_combinations_json or []),
    )


def _to_product_schema(row: Product) -> ProductSchema:
    price_inr = resolve_price_inr(
        price_inr=row.price_inr,
        price_usd=row.price_usd,
        original_currency=row.original_currency,
    ) or 0.0
    return ProductSchema(
        id=row.id,
        name=row.name,
        brand=row.brand,
        category=row.category,
        price_usd=row.price_usd,
        price_inr=price_inr,
        currency="INR",
        original_currency=row.original_currency or "INR",
        price_tier=row.price_tier,
        product_size=row.product_size or "",
        rating=row.rating,
        product_url=row.product_url or "",
        image_url=row.image_url or "",
        suitable_skin_types=list(row.suitable_skin_types_json or []),
        target_concerns=list(row.target_concerns_json or []),
        ingredients=list(row.ingredients_json or []),
        usage_instructions=row.usage_instructions,
        notes=row.notes,
        is_sample_catalog=row.is_sample_catalog,
        is_fragrance_free=row.is_fragrance_free,
        spf_rating=row.spf_rating,
    )


@router.get("/ingredients", response_model=IngredientListResponse)
def get_ingredients(
    search: str | None = Query(default=None, description="Search by ingredient name or benefit"),
    concern: str | None = Query(default=None, description="Filter by compatible skin concern"),
    db: Session = Depends(get_db),
) -> IngredientListResponse:
    """List curated skincare ingredients with optional search and concern filters."""
    seed_catalog(db)
    rows = list_ingredients(db, search=search, concern=concern)
    items = [_to_ingredient_schema(r) for r in rows]
    return IngredientListResponse(total=len(items), items=items)


@router.get("/ingredients/{ingredient_id}", response_model=IngredientSchema)
def get_ingredient_detail(
    ingredient_id: int,
    db: Session = Depends(get_db),
) -> IngredientSchema:
    """Return full cosmetic details and cautions for a specific ingredient."""
    seed_catalog(db)
    row = get_ingredient_by_id(db, ingredient_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ingredient {ingredient_id} was not found.",
        )
    return _to_ingredient_schema(row)


@router.get("/products", response_model=ProductListResponse)
def get_products(
    category: str | None = Query(default=None, description="Cleanser, Moisturizer, Sunscreen, Serum, or Night Treatment"),
    price_tier: str | None = Query(default=None, description="Budget, Mid-range, or Premium"),
    max_price: float | None = Query(default=None, gt=0, description="Maximum price in INR"),
    skin_type: str | None = Query(default=None, description="Oily, Dry, Normal, Combination, or Uncertain"),
    db: Session = Depends(get_db),
) -> ProductListResponse:
    """List curated branded skincare products with optional category, INR budget, and skin-type filters."""
    seed_catalog(db)
    rows = list_products(
        db,
        category=category,
        price_tier=price_tier,
        max_price=max_price,
        skin_type=skin_type,
    )
    items = [_to_product_schema(r) for r in rows]
    return ProductListResponse(total=len(items), items=items)


@router.get("/products/{product_id}", response_model=ProductSchema)
def get_product_detail(
    product_id: int,
    db: Session = Depends(get_db),
) -> ProductSchema:
    """Return full catalog details for a specific curated sample product."""
    seed_catalog(db)
    row = get_product_by_id(db, product_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} was not found.",
        )
    return _to_product_schema(row)
