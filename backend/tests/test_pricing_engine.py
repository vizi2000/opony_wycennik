from decimal import Decimal
from datetime import datetime

from app.services.brand_categorizer import TireBrandCategory
from app.services.pricing_engine import (
    CompetitorOffer,
    PricingContext,
    PricingEngine,
)


def test_premium_new_tire_margin_with_quantity_discount():
    engine = PricingEngine()
    current_year = datetime.utcnow().year
    context = PricingContext(
        purchase_price=Decimal("200"),
        tire_category=TireBrandCategory.PREMIUM,
        production_year=current_year,
        quantity=4,
    )

    result = engine.calculate(context)

    assert result.price_net == Decimal("328.25")
    assert result.margin_value == Decimal("128.25")
    assert result.margin_percent == Decimal("64.13")


def test_premium_old_tire_applies_age_depreciation():
    engine = PricingEngine()
    current_year = datetime.utcnow().year
    context = PricingContext(
        purchase_price=Decimal("200"),
        tire_category=TireBrandCategory.PREMIUM,
        production_year=current_year - 4,
        quantity=1,
    )

    result = engine.calculate(context)

    assert result.price_net == Decimal("291.80")
    assert result.margin_value == Decimal("91.80")
    assert result.applied_margin_cap is None


def test_competitor_adjustment_stays_above_minimum_margin():
    engine = PricingEngine()
    current_year = datetime.utcnow().year
    context = PricingContext(
        purchase_price=Decimal("200"),
        tire_category=TireBrandCategory.PREMIUM,
        production_year=current_year,
        quantity=1,
        competitor_offers=[CompetitorOffer(price_net=Decimal("260"))],
    )

    result = engine.calculate(context)

    assert result.price_net == Decimal("259.00")
    assert result.margin_value == Decimal("59.00")
    assert result.applied_margin_cap == "competitor_adjustment"


def test_competitor_cannot_force_margin_below_minimum():
    engine = PricingEngine()
    current_year = datetime.utcnow().year
    context = PricingContext(
        purchase_price=Decimal("200"),
        tire_category=TireBrandCategory.PREMIUM,
        production_year=current_year,
        quantity=1,
        competitor_offers=[CompetitorOffer(price_net=Decimal("245"))],
    )

    result = engine.calculate(context)

    assert result.price_net == Decimal("250.00")
    assert result.margin_value == Decimal("50.00")
    assert result.applied_margin_cap == "min_margin_enforced"
