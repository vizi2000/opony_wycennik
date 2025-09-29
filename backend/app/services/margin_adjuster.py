from __future__ import annotations

"""Adaptive margin adjustment service.

The logic codifies insights from the transcript: keep minimum 50 PLN margin, but
increase/decrease margins depending on feedback (time to sell, margin achieved)
and current competitor prices.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from .competitor_comparator import CompetitorSummary


DecimalInput = Decimal | float | int | str


@dataclass
class FeedbackSnapshot:
    """Aggregated feedback for a tire inventory lot."""

    average_margin: Decimal
    average_days_to_sell: Decimal
    sold_quantity: int
    minimum_required_margin: Decimal = Decimal("50")

    @classmethod
    def from_numbers(
        cls,
        average_margin: DecimalInput,
        average_days_to_sell: DecimalInput,
        sold_quantity: int,
        minimum_required_margin: DecimalInput = Decimal("50")
    ) -> "FeedbackSnapshot":
        return cls(
            average_margin=_to_decimal(average_margin),
            average_days_to_sell=_to_decimal(average_days_to_sell),
            sold_quantity=sold_quantity,
            minimum_required_margin=_to_decimal(minimum_required_margin),
        )


@dataclass
class MarginAdjustment:
    """Result instruction returned by the margin adjuster."""

    adjustment_type: str  # increase_margin, decrease_margin, keep_margin
    adjustment_value: Decimal
    reason: str


class MarginAdjuster:
    """Encapsulates business heuristics for adapting margins."""

    def __init__(
        self,
        quick_sale_threshold: Decimal = Decimal("3"),
        slow_sale_threshold: Decimal = Decimal("21"),
        competitor_gap_tolerance: Decimal = Decimal("10"),
        margin_step_up_pct: Decimal = Decimal("0.05"),
        margin_step_down_pct: Decimal = Decimal("0.07"),
    ) -> None:
        self.quick_sale_threshold = quick_sale_threshold
        self.slow_sale_threshold = slow_sale_threshold
        self.competitor_gap_tolerance = competitor_gap_tolerance
        self.margin_step_up_pct = margin_step_up_pct
        self.margin_step_down_pct = margin_step_down_pct

    def suggest(
        self,
        current_margin: DecimalInput,
        feedback: FeedbackSnapshot,
        competitor_summary: Optional[CompetitorSummary] = None,
    ) -> MarginAdjustment:
        """Return a suggested margin adjustment based on recent performance."""

        margin = _to_decimal(current_margin)
        days = feedback.average_days_to_sell
        adjustment_value = Decimal("0")

        # Quick sales → increase margin by percentage
        if days <= self.quick_sale_threshold:
            adjustment_value = (margin * self.margin_step_up_pct).quantize(Decimal("0.01"))
            return MarginAdjustment(
                adjustment_type="increase_margin",
                adjustment_value=adjustment_value,
                reason=f"Sold in <= {self.quick_sale_threshold} days",
            )

        # Slow sales → decrease margin by percentage
        if days >= self.slow_sale_threshold:
            adjustment_value = (margin * self.margin_step_down_pct).quantize(Decimal("0.01"))
            new_margin = margin - adjustment_value
            if new_margin < feedback.minimum_required_margin:
                adjustment_value = margin - feedback.minimum_required_margin
            return MarginAdjustment(
                adjustment_type="decrease_margin",
                adjustment_value=adjustment_value,
                reason=f"Sold in >= {self.slow_sale_threshold} days",
            )

        # Competitor price gap check
        if competitor_summary and competitor_summary.offer_count:
            competitor_gap = margin + feedback.minimum_required_margin - competitor_summary.min_price
            if competitor_gap > self.competitor_gap_tolerance:
                adjustment_value = min(competitor_gap, margin - feedback.minimum_required_margin)
                if adjustment_value > 0:
                    return MarginAdjustment(
                        adjustment_type="decrease_margin",
                        adjustment_value=adjustment_value.quantize(Decimal("0.01")),
                        reason="Significant competitor price gap",
                    )

        return MarginAdjustment(
            adjustment_type="keep_margin",
            adjustment_value=Decimal("0"),
            reason="Performance within target",
        )


def _to_decimal(value: DecimalInput) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


__all__ = [
    "FeedbackSnapshot",
    "MarginAdjustment",
    "MarginAdjuster",
]
