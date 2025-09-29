from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..schemas.pricing import PricingRequest, PricingResponse
from ..services.brand_categorizer import BrandCategorizer, TireBrandCategory
from ..services.pricing_engine import PricingContext, PricingEngine

router = APIRouter(prefix="/pricing", tags=["pricing"])

engine = PricingEngine()
categorizer = BrandCategorizer()


@router.post("/calculate", response_model=PricingResponse)
async def calculate_pricing(payload: PricingRequest) -> PricingResponse:
    try:
        classification = categorizer.categorize(payload.brand)
        tire_category = TireBrandCategory(classification.category.value)
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=400, detail=f"Unable to categorize brand: {payload.brand}") from exc

    from datetime import datetime

    production_year = payload.production_year or datetime.utcnow().year

    context = PricingContext(
        purchase_price=payload.purchase_price,
        tire_category=tire_category,
        production_year=production_year,
        quantity=payload.quantity,
        season=payload.season,
    )

    result = engine.calculate(context)

    return PricingResponse(
        ean=payload.ean,
        price_net=result.price_net,
        price_gross=result.price_gross,
        price_allegro=result.price_allegro,
        margin_value=result.margin_value,
        margin_percent=result.margin_percent,
        applied_margin_cap=result.applied_margin_cap,
    )


@router.post("/run")
async def trigger_pricing(payload: dict) -> dict:
    upload_id = payload.get("upload_id")
    if not upload_id:
        raise HTTPException(status_code=400, detail="upload_id is required")
    # In the demo implementation we process uploads synchronously in the /upload endpoint.
    return {"message": f"Pricing run triggered for upload {upload_id}"}
