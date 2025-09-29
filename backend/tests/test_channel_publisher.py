from decimal import Decimal

from app.services.channel_publisher import ChannelPublisher
from app.services.pricing_engine import PricingResult


def _pricing_result() -> PricingResult:
    return PricingResult(
        price_net=Decimal("250"),
        price_gross=Decimal("307.50"),
        price_allegro=Decimal("338.25"),
        margin_value=Decimal("70"),
        margin_percent=Decimal("28"),
        applied_margin_cap=None,
        competitor_reference=None,
    )


def test_platformaopon_payload_uses_net_price():
    publisher = ChannelPublisher()
    payload = publisher.build_payload("platformaopon", _pricing_result())
    assert payload["channel"] == "platformaopon"
    assert "price_net" in payload
    assert payload["price_net"] == Decimal("250")


def test_allegro_payload_applies_fee_and_rounding():
    publisher = ChannelPublisher()
    payload = publisher.build_payload("allegro", _pricing_result())
    # Base gross 307.50 + extra 5 PLN = 312.50 -> +10% fee = 343.75 -> rounding step 1 => 344
    assert payload["price"] == Decimal("344")
    assert payload["price_gross"] == Decimal("344")


def test_unknown_channel_raises_error():
    publisher = ChannelPublisher()
    try:
        publisher.build_payload("unknown", _pricing_result())
    except ValueError as exc:
        assert "Unknown channel" in str(exc)
    else:
        raise AssertionError("Expected ValueError for unknown channel")
