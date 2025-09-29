from __future__ import annotations

from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field


class PricingRequest(BaseModel):
    ean: str
    brand: str
    model: str
    size: str
    purchase_price: Decimal = Field(..., gt=0)
    production_year: Optional[int] = None
    quantity: int = Field(default=1, gt=0)
    season: Optional[str] = None


class PricingResponse(BaseModel):
    ean: str
    price_net: Decimal
    price_gross: Decimal
    price_allegro: Decimal
    margin_value: Decimal
    margin_percent: Decimal
    applied_margin_cap: Optional[str] = None


__all__ = ["PricingRequest", "PricingResponse"]
