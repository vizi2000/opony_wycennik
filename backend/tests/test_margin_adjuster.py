from decimal import Decimal

from app.services.margin_adjuster import FeedbackSnapshot, MarginAdjuster
from app.services.competitor_comparator import CompetitorSummary
from app.services.platformaopon_scraper import PlatformaOponOffer


def test_quick_sales_increase_margin():
    adjuster = MarginAdjuster()
    feedback = FeedbackSnapshot.from_numbers(average_margin=120, average_days_to_sell=2, sold_quantity=10)
    result = adjuster.suggest(current_margin=Decimal("120"), feedback=feedback)
    assert result.adjustment_type == "increase_margin"
    assert result.adjustment_value > 0


def test_slow_sales_reduce_margin_with_floor():
    adjuster = MarginAdjuster()
    feedback = FeedbackSnapshot.from_numbers(average_margin=80, average_days_to_sell=30, sold_quantity=5, minimum_required_margin=50)
    result = adjuster.suggest(current_margin=Decimal("60"), feedback=feedback)
    assert result.adjustment_type == "decrease_margin"
    # Cannot drop below minimum margin (50)
    assert result.adjustment_value == Decimal("10")


def test_competitor_gap_triggers_reduction():
    adjuster = MarginAdjuster(competitor_gap_tolerance=Decimal("5"))
    feedback = FeedbackSnapshot.from_numbers(average_margin=90, average_days_to_sell=10, sold_quantity=3)
    competitor = CompetitorSummary(
        offer_count=3,
        min_price=Decimal("200"),
        avg_price=Decimal("210"),
        max_price=Decimal("220"),
        best_offer=PlatformaOponOffer(
            ean="123",
            name="Test",
            price_net=Decimal("200"),
            price_gross=None,
            seller="Seller",
            production_year=2024,
            stock_quantity=5,
            url=None,
        ),
        price_difference=Decimal("0"),
    )
    result = adjuster.suggest(current_margin=Decimal("160"), feedback=feedback, competitor_summary=competitor)
    assert result.adjustment_type == "decrease_margin"


def test_no_change_when_performance_ok():
    adjuster = MarginAdjuster()
    feedback = FeedbackSnapshot.from_numbers(average_margin=100, average_days_to_sell=7, sold_quantity=8)
    result = adjuster.suggest(current_margin=Decimal("100"), feedback=feedback)
    assert result.adjustment_type == "keep_margin"
