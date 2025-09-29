from __future__ import annotations

"""Competitor comparison helpers built on top of PlatformaOponService."""

from dataclasses import dataclass
from decimal import Decimal
from statistics import mean
from typing import Iterable, Optional

from .platformaopon_scraper import PlatformaOponOffer, PlatformaOponService

DecimalInput = Decimal | float | int | str


@dataclass(frozen=True)
class CompetitorSummary:
    """Aggregate insight about competitor offers for a tire."""

    offer_count: int
    min_price: Decimal
    avg_price: Decimal
    max_price: Decimal
    best_offer: PlatformaOponOffer
    price_difference: Optional[Decimal] = None  # our target price - competitor min


class CompetitorComparator:
    """High-level API used by pricing engine to benchmark suggested prices."""

    def __init__(self, service: PlatformaOponService | None = None) -> None:
        self._service = service or PlatformaOponService()

    async def summarize_by_ean(self, ean: str, target_price: Optional[DecimalInput] = None) -> Optional[CompetitorSummary]:
        offers = await self._service.search_by_ean(ean)
        if not offers:
            return None
        prices = [offer.price_net for offer in offers if offer.price_net is not None]
        if not prices:
            return None
        min_price = min(prices)
        avg_price = Decimal(str(round(mean([float(p) for p in prices]), 2)))
        max_price = max(prices)
        best_offer = min(offers, key=lambda offer: offer.price_net)

        price_diff = None
        if target_price is not None:
            price_diff = ensure_decimal(target_price) - min_price

        return CompetitorSummary(
            offer_count=len(prices),
            min_price=min_price,
            avg_price=avg_price,
            max_price=max_price,
            best_offer=best_offer,
            price_difference=price_diff,
        )


def ensure_decimal(value: DecimalInput) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


__all__ = ["CompetitorComparator", "CompetitorSummary"]
