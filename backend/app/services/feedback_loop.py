from __future__ import annotations

"""Feedback loop utilities for adaptive pricing and ML training.

This module aggregates sales + manual feedback and converts them into
`FeedbackSnapshot` objects consumed by `MarginAdjuster`. It also prepares data
samples that can feed a future ML model.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Iterable, List, Optional

from .margin_adjuster import FeedbackSnapshot


DecimalInput = Decimal | float | int | str


@dataclass(frozen=True)
class SaleEvent:
    lot_id: str
    sale_price_net: Decimal
    purchase_price_net: Decimal
    margin_value: Decimal
    days_to_sell: int
    quantity: int
    sold_at: datetime

    @classmethod
    def from_numbers(
        cls,
        lot_id: str,
        sale_price_net: DecimalInput,
        purchase_price_net: DecimalInput,
        margin_value: DecimalInput,
        days_to_sell: int,
        quantity: int,
        sold_at: Optional[datetime] = None,
    ) -> "SaleEvent":
        return cls(
            lot_id=lot_id,
            sale_price_net=_to_decimal(sale_price_net),
            purchase_price_net=_to_decimal(purchase_price_net),
            margin_value=_to_decimal(margin_value),
            days_to_sell=days_to_sell,
            quantity=quantity,
            sold_at=sold_at or datetime.utcnow(),
        )


@dataclass(frozen=True)
class ManualFeedback:
    lot_id: str
    feedback_type: str  # sold_fast / sold_slow / not_selling / manual_override
    noted_margin: Optional[Decimal] = None
    created_at: datetime = datetime.utcnow()


@dataclass
class FeedbackSummary:
    lot_id: str
    average_margin: Decimal
    average_days_to_sell: Decimal
    sold_quantity: int
    minimum_required_margin: Decimal

    def to_snapshot(self) -> FeedbackSnapshot:
        return FeedbackSnapshot(
            average_margin=self.average_margin,
            average_days_to_sell=self.average_days_to_sell,
            sold_quantity=self.sold_quantity,
            minimum_required_margin=self.minimum_required_margin,
        )


class FeedbackAggregator:
    """Collects events and produces rolling summaries."""

    def __init__(self, minimum_margin_floor: Decimal = Decimal("50")) -> None:
        self._minimum_margin_floor = minimum_margin_floor
        self._sales: Dict[str, List[SaleEvent]] = defaultdict(list)
        self._manual: Dict[str, List[ManualFeedback]] = defaultdict(list)

    def record_sale(self, event: SaleEvent) -> None:
        self._sales[event.lot_id].append(event)

    def record_manual_feedback(self, feedback: ManualFeedback) -> None:
        self._manual[feedback.lot_id].append(feedback)

    def summarise(self, lot_id: str, window_days: int = 30) -> Optional[FeedbackSummary]:
        cutoff = datetime.utcnow() - timedelta(days=window_days)
        sales = [sale for sale in self._sales.get(lot_id, []) if sale.sold_at >= cutoff]

        if not sales:
            return None

        total_margin = sum(sale.margin_value * sale.quantity for sale in sales)
        total_quantity = sum(sale.quantity for sale in sales)
        total_days = sum(sale.days_to_sell * sale.quantity for sale in sales)

        if total_quantity == 0:
            return None

        avg_margin = (total_margin / total_quantity).quantize(Decimal("0.01"))
        avg_days = (Decimal(total_days) / Decimal(total_quantity)).quantize(Decimal("0.01"))

        minimum_margin = self._minimum_margin_floor
        manual_feedback = [fb for fb in self._manual.get(lot_id, []) if fb.created_at >= cutoff]
        for feedback in manual_feedback:
            if feedback.feedback_type == "manual_override" and feedback.noted_margin:
                minimum_margin = max(minimum_margin, feedback.noted_margin)

        return FeedbackSummary(
            lot_id=lot_id,
            average_margin=avg_margin,
            average_days_to_sell=avg_days,
            sold_quantity=total_quantity,
            minimum_required_margin=minimum_margin,
        )

    def generate_snapshot(self, lot_id: str, window_days: int = 30) -> Optional[FeedbackSnapshot]:
        summary = self.summarise(lot_id, window_days=window_days)
        if not summary:
            return None
        return summary.to_snapshot()

    def generate_training_samples(self, lot_id: str, window_days: int = 90) -> Iterable[dict]:
        cutoff = datetime.utcnow() - timedelta(days=window_days)
        for sale in self._sales.get(lot_id, []):
            if sale.sold_at < cutoff:
                continue
            yield {
                "lot_id": sale.lot_id,
                "sale_price_net": float(sale.sale_price_net),
                "margin_value": float(sale.margin_value),
                "days_to_sell": sale.days_to_sell,
                "quantity": sale.quantity,
                "sold_at": sale.sold_at.isoformat(),
            }


class FeedbackLoopService:
    """Facade connecting aggregator output with margin adjuster and ML training."""

    def __init__(self, aggregator: Optional[FeedbackAggregator] = None) -> None:
        self.aggregator = aggregator or FeedbackAggregator()

    def ingest_sale(self, sale: SaleEvent) -> None:
        self.aggregator.record_sale(sale)

    def ingest_manual_feedback(self, feedback: ManualFeedback) -> None:
        self.aggregator.record_manual_feedback(feedback)

    def margin_snapshot(self, lot_id: str) -> Optional[FeedbackSnapshot]:
        return self.aggregator.generate_snapshot(lot_id)

    def training_payload(self, lot_id: str) -> List[dict]:
        return list(self.aggregator.generate_training_samples(lot_id))


__all__ = [
    "SaleEvent",
    "ManualFeedback",
    "FeedbackSummary",
    "FeedbackAggregator",
    "FeedbackLoopService",
]


def _to_decimal(value: DecimalInput) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))
