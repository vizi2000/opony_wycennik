import asyncio
from decimal import Decimal

import pytest

from app.services.competitor_comparator import CompetitorComparator
from app.services.platformaopon_scraper import PlatformaOponOffer


class DummyPlatformaService:
    def __init__(self, offers):
        self._offers = offers

    async def search_by_ean(self, ean: str):  # pragma: no cover - trivial
        await asyncio.sleep(0)
        return self._offers


@pytest.mark.asyncio
async def test_competitor_summary_computes_statistics():
    offers = [
        PlatformaOponOffer(
            ean="123",
            name="Test A",
            price_net=Decimal("250"),
            price_gross=None,
            seller="Seller A",
            production_year=2024,
            stock_quantity=4,
            url=None,
        ),
        PlatformaOponOffer(
            ean="123",
            name="Test B",
            price_net=Decimal("260"),
            price_gross=None,
            seller="Seller B",
            production_year=2023,
            stock_quantity=2,
            url=None,
        ),
    ]
    comparator = CompetitorComparator(service=DummyPlatformaService(offers))

    summary = await comparator.summarize_by_ean("123", target_price=Decimal("270"))

    assert summary is not None
    assert summary.offer_count == 2
    assert summary.min_price == Decimal("250")
    assert summary.max_price == Decimal("260")
    assert summary.price_difference == Decimal("20")
    assert summary.best_offer.seller == "Seller A"


@pytest.mark.asyncio
async def test_competitor_summary_returns_none_when_no_offers():
    comparator = CompetitorComparator(service=DummyPlatformaService([]))

    summary = await comparator.summarize_by_ean("000")

    assert summary is None
