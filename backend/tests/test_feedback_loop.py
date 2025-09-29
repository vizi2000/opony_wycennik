from datetime import datetime, timedelta
from decimal import Decimal

from app.services.feedback_loop import FeedbackAggregator, FeedbackLoopService, ManualFeedback, SaleEvent


def _create_sale(lot_id: str, margin: Decimal, days: int, quantity: int, offset_days: int = 0) -> SaleEvent:
    sold_at = datetime.utcnow() - timedelta(days=offset_days)
    return SaleEvent.from_numbers(
        lot_id=lot_id,
        sale_price_net=margin + Decimal("200"),
        purchase_price_net=Decimal("200"),
        margin_value=margin,
        days_to_sell=days,
        quantity=quantity,
        sold_at=sold_at,
    )


def test_feedback_aggregator_summary():
    aggregator = FeedbackAggregator()
    aggregator.record_sale(_create_sale("lot-1", Decimal("80"), days=5, quantity=2))
    aggregator.record_sale(_create_sale("lot-1", Decimal("60"), days=10, quantity=1))

    summary = aggregator.summarise("lot-1")
    assert summary is not None
    assert summary.sold_quantity == 3
    assert summary.average_margin == Decimal("73.33")
    assert summary.average_days_to_sell == Decimal("6.67")


def test_manual_feedback_updates_minimum_margin():
    aggregator = FeedbackAggregator()
    aggregator.record_sale(_create_sale("lot-2", Decimal("60"), days=15, quantity=1))
    aggregator.record_manual_feedback(
        ManualFeedback(lot_id="lot-2", feedback_type="manual_override", noted_margin=Decimal("90"))
    )
    summary = aggregator.summarise("lot-2")
    assert summary is not None
    assert summary.minimum_required_margin == Decimal("90")


def test_feedback_loop_service_snapshot_and_training_payload():
    service = FeedbackLoopService()
    service.ingest_sale(_create_sale("lot-3", Decimal("70"), days=7, quantity=2))
    service.ingest_sale(_create_sale("lot-3", Decimal("90"), days=3, quantity=1, offset_days=10))

    snapshot = service.margin_snapshot("lot-3")
    assert snapshot is not None
    assert snapshot.sold_quantity == 3

    payload = service.training_payload("lot-3")
    assert len(payload) == 2
    assert payload[0]["lot_id"] == "lot-3"
