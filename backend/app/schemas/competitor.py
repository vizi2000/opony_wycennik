from __future__ import annotations

from decimal import Decimal
from typing import Optional
from pydantic import BaseModel


class CompetitorSummaryResponse(BaseModel):
    offer_count: int
    min_price: Optional[Decimal] = None
    avg_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    price_difference: Optional[Decimal] = None


__all__ = ["CompetitorSummaryResponse"]
