from __future__ import annotations

"""Core pricing engine for tire valuation.

The engine converts purchase cost, category, production year and competitive data into
final selling prices for different channels. It enforces the business rules extracted
from transcripts: absolute minimum margin 50 PLN, category-specific target margins,
aging depreciation and competitive positioning.
"""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable, List, Optional

from .brand_categorizer import TireBrandCategory


DecimalInput = Decimal | float | int | str


@dataclass(frozen=True)
class CompetitorOffer:
    """Representation of a competitor price observation."""

    price_net: Decimal
    seller: Optional[str] = None
    production_year: Optional[int] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "price_net", ensure_decimal(self.price_net))


@dataclass
class PricingConfig:
    """Static configuration per tire category."""

    min_margin: Decimal
    target_margin: Decimal
    max_margin: Decimal
    yearly_depreciation: Decimal  # expressed as decimal fraction, e.g. 0.08 for 8%
    quantity_discounts: dict[int, Decimal]
    seasonal_adjustments: dict[str, Decimal]
    competitor_undercut_pln: Decimal = Decimal("1.00")


@dataclass
class PricingContext:
    """Inputs required to price a single tire lot."""

    purchase_price: Decimal
    tire_category: TireBrandCategory
    production_year: int
    quantity: int = 1
    season: Optional[str] = None  # "winter" / "summer" / "all-season"
    competitor_offers: Iterable[CompetitorOffer] = field(default_factory=list)
    current_year: int = datetime.utcnow().year

    def __post_init__(self) -> None:
        self.purchase_price = ensure_decimal(self.purchase_price)


@dataclass
class PricingResult:
    """Result returned by the pricing engine."""

    price_net: Decimal
    price_gross: Decimal
    price_allegro: Decimal
    margin_value: Decimal
    margin_percent: Decimal
    applied_margin_cap: Optional[str] = None
    competitor_reference: Optional[CompetitorOffer] = None

    def as_dict(self) -> dict[str, Decimal | str | None]:  # convenience for serialization
        return {
            "price_net": self.price_net,
            "price_gross": self.price_gross,
            "price_allegro": self.price_allegro,
            "margin_value": self.margin_value,
            "margin_percent": self.margin_percent,
            "applied_margin_cap": self.applied_margin_cap,
        }


CATEGORY_CONFIG: dict[TireBrandCategory, PricingConfig] = {
    TireBrandCategory.PREMIUM: PricingConfig(
        min_margin=Decimal("50"),
        target_margin=Decimal("135"),
        max_margin=Decimal("170"),
        yearly_depreciation=Decimal("0.08"),
        quantity_discounts={1: Decimal("0"), 2: Decimal("0.03"), 4: Decimal("0.05"), 8: Decimal("0.08")},
        seasonal_adjustments={"winter": Decimal("1.00"), "summer": Decimal("1.00"), "all-season": Decimal("1.00")},
    ),
    TireBrandCategory.MEDIUM_TIER1: PricingConfig(
        min_margin=Decimal("50"),
        target_margin=Decimal("105"),
        max_margin=Decimal("130"),
        yearly_depreciation=Decimal("0.10"),
        quantity_discounts={1: Decimal("0"), 2: Decimal("0.03"), 4: Decimal("0.05")},
        seasonal_adjustments={"winter": Decimal("1.00"), "summer": Decimal("0.97"), "all-season": Decimal("1.00")},
    ),
    TireBrandCategory.MEDIUM_TIER2: PricingConfig(
        min_margin=Decimal("50"),
        target_margin=Decimal("85"),
        max_margin=Decimal("110"),
        yearly_depreciation=Decimal("0.12"),
        quantity_discounts={1: Decimal("0"), 2: Decimal("0.03"), 4: Decimal("0.05")},
        seasonal_adjustments={"winter": Decimal("1.00"), "summer": Decimal("0.95"), "all-season": Decimal("1.00")},
    ),
    TireBrandCategory.BUDGET: PricingConfig(
        min_margin=Decimal("50"),
        target_margin=Decimal("70"),
        max_margin=Decimal("95"),
        yearly_depreciation=Decimal("0.15"),
        quantity_discounts={1: Decimal("0"), 2: Decimal("0.03"), 4: Decimal("0.05"), 8: Decimal("0.10")},
        seasonal_adjustments={"winter": Decimal("1.02"), "summer": Decimal("0.92"), "all-season": Decimal("1.00")},
    ),
}

VAT_RATE = Decimal("1.23")
ALLEGRO_COMMISSION = Decimal("1.10")


class PricingEngine:
    """Main orchestrator applying business rules to compute selling prices."""

    def calculate(self, context: PricingContext) -> PricingResult:
        config = CATEGORY_CONFIG[context.tire_category]

        margin = config.target_margin
        applied_cap: Optional[str] = None

        margin = self._apply_age_depreciation(margin, config, context)
        margin = self._apply_quantity_discount(margin, config, context)
        margin = max(margin, config.min_margin)

        (margin, competitor_offer, cap_reason) = self._apply_competition_rules(margin, config, context)
        if cap_reason:
            applied_cap = cap_reason

        margin = min(margin, config.max_margin)
        if margin == config.max_margin:
            applied_cap = applied_cap or "max_margin"

        price_net = context.purchase_price + margin
        price_net = apply_rounding(price_net)

        price_gross = apply_rounding(price_net * VAT_RATE)
        price_allegro = apply_rounding(price_gross * ALLEGRO_COMMISSION)

        margin_percent = apply_rounding((margin / context.purchase_price) * Decimal("100"))

        return PricingResult(
            price_net=price_net,
            price_gross=price_gross,
            price_allegro=price_allegro,
            margin_value=apply_rounding(margin),
            margin_percent=margin_percent,
            applied_margin_cap=applied_cap,
            competitor_reference=competitor_offer,
        )

    @staticmethod
    def _apply_age_depreciation(current_margin: Decimal, config: PricingConfig, context: PricingContext) -> Decimal:
        age = max(context.current_year - context.production_year, 0)
        if age == 0:
            return current_margin
        depreciation = config.yearly_depreciation * Decimal(age)
        depreciation = min(depreciation, Decimal("0.50"))  # cap at 50% reduction
        adjusted = current_margin * (Decimal("1.0") - depreciation)
        season = (context.season or "").lower()
        if season in config.seasonal_adjustments:
            adjusted *= config.seasonal_adjustments[season]
        return adjusted

    @staticmethod
    def _apply_quantity_discount(current_margin: Decimal, config: PricingConfig, context: PricingContext) -> Decimal:
        applicable_discount = Decimal("0")
        for threshold, discount in sorted(config.quantity_discounts.items()):
            if context.quantity >= threshold:
                applicable_discount = discount
        if applicable_discount == 0:
            return current_margin
        return current_margin * (Decimal("1.0") - applicable_discount)

    def _apply_competition_rules(
        self,
        current_margin: Decimal,
        config: PricingConfig,
        context: PricingContext,
    ) -> tuple[Decimal, Optional[CompetitorOffer], Optional[str]]:
        offers = list(context.competitor_offers)
        if not offers:
            return current_margin, None, None

        best_offer = min(offers, key=lambda offer: offer.price_net)
        target_price = best_offer.price_net - config.competitor_undercut_pln
        min_allowed_price = context.purchase_price + config.min_margin

        if target_price <= min_allowed_price:
            # Cannot beat competition without breaking minimum margin
            margin = config.min_margin
            return margin, best_offer, "min_margin_enforced"

        target_margin = target_price - context.purchase_price
        margin = min(current_margin, target_margin)
        if margin < config.min_margin:
            margin = config.min_margin
            return margin, best_offer, "min_margin_enforced"
        if margin < current_margin:
            return margin, best_offer, "competitor_adjustment"
        return margin, best_offer, None


def ensure_decimal(value: DecimalInput) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def apply_rounding(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


__all__ = [
    "PricingEngine",
    "PricingContext",
    "PricingResult",
    "CompetitorOffer",
    "ensure_decimal",
]
