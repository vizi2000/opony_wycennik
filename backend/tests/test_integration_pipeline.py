"""Integration test exercising upload -> pricing -> channel publishing chain."""

import csv
import io
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import create_app
from app.services.margin_adjuster import FeedbackSnapshot, MarginAdjuster
from app.services.channel_publisher import ChannelPublisher
from app.services.pricing_engine import PricingContext, PricingEngine
from app.services.brand_categorizer import BrandCategorizer, TireBrandCategory
from app.utils.upload_manager import upload_manager


client = TestClient(create_app())


def _reset_state():
    upload_manager._records.clear()  # type: ignore[attr-defined]


def _create_csv(rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=["EAN", "brand", "purchase_price", "model", "size"])
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    buffer.seek(0)
    return buffer.getvalue()


def test_full_pipeline():
    _reset_state()
    csv_content = _create_csv([
        {
            "EAN": "1234567890123",
            "brand": "Michelin",
            "purchase_price": "200",
            "model": "Pilot Sport",
            "size": "225/45R17",
        }
    ])

    upload_response = client.post(
        "/api/v1/upload/",
        files={"file": ("tires.csv", csv_content, "text/csv")},
    )
    assert upload_response.status_code == 200
    upload_id = upload_response.json()["upload_id"]

    results_resp = client.get(f"/api/v1/upload/{upload_id}/results")
    assert results_resp.status_code == 200
    result = results_resp.json()[0]

    # Margin adjuster snapshot (simulate sales feedback)
    feedback = FeedbackSnapshot.from_numbers(average_margin=80, average_days_to_sell=5, sold_quantity=2)
    adjuster = MarginAdjuster()
    recommendation = adjuster.suggest(current_margin=Decimal(result["margin"]), feedback=feedback)
    assert recommendation.adjustment_type in {"keep_margin", "increase_margin", "decrease_margin"}

    # Channel publishing using freshly computed pricing result
    categorizer = BrandCategorizer()
    classification = categorizer.categorize(result["brand"])
    engine = PricingEngine()
    context = PricingContext(
        purchase_price=Decimal(result["purchasePrice"]),
        tire_category=TireBrandCategory(classification.category.value),
        production_year=2024,
        quantity=4,
        season="winter",
    )
    pricing_result = engine.calculate(context)

    publisher = ChannelPublisher()
    allegro_payload = publisher.build_payload("allegro", pricing_result)
    assert allegro_payload["channel"] == "allegro"
    assert allegro_payload["price"] > pricing_result.price_gross

    platform_payload = publisher.build_payload("platformaopon", pricing_result)
    assert platform_payload["price_net"] == pricing_result.price_net.quantize(Decimal("1"))
