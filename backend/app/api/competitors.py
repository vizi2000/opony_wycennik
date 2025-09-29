from __future__ import annotations

from fastapi import APIRouter

from ..schemas.competitor import CompetitorSummaryResponse
from ..services.competitor_comparator import CompetitorComparator

router = APIRouter(prefix="/competitors", tags=["competitors"])


class _StubPlatformaService:
    async def search_by_ean(self, ean: str):  # pragma: no cover - simple stub
        return []


comparator = CompetitorComparator(service=_StubPlatformaService())


@router.get("/{ean}", response_model=CompetitorSummaryResponse)
async def get_competitor_summary(ean: str) -> CompetitorSummaryResponse:
    summary = await comparator.summarize_by_ean(ean)
    if not summary:
        return CompetitorSummaryResponse(offer_count=0)

    return CompetitorSummaryResponse(
        offer_count=summary.offer_count,
        min_price=summary.min_price,
        avg_price=summary.avg_price,
        max_price=summary.max_price,
        price_difference=summary.price_difference,
    )
