from __future__ import annotations

"""Utilities for preparing marketplace payloads from pricing results."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict

from .pricing_engine import PricingResult

DecimalInput = Decimal | float | int | str


@dataclass
class MarketplaceConfig:
    name: str
    fee_percent: Decimal
    requires_gross_price: bool = True
    rounding_step: Decimal = Decimal("0.01")
    extra_margin: Decimal = Decimal("0")  # additional margin specific to channel

    @classmethod
    def from_numbers(
        cls,
        name: str,
        fee_percent: DecimalInput,
        requires_gross_price: bool = True,
        rounding_step: DecimalInput = Decimal("0.01"),
        extra_margin: DecimalInput = Decimal("0"),
    ) -> "MarketplaceConfig":
        return cls(
            name=name,
            fee_percent=_to_decimal(fee_percent),
            requires_gross_price=requires_gross_price,
            rounding_step=_to_decimal(rounding_step),
            extra_margin=_to_decimal(extra_margin),
        )


class ChannelPublisher:
    """Generates channel-specific price payloads."""

    DEFAULT_CONFIGS: Dict[str, MarketplaceConfig] = {
        "platformaopon": MarketplaceConfig.from_numbers(
            name="platformaopon",
            fee_percent=0,
            requires_gross_price=False,
            rounding_step=Decimal("1"),
        ),
        "allegro": MarketplaceConfig.from_numbers(
            name="allegro",
            fee_percent=10,
            requires_gross_price=True,
            rounding_step=Decimal("1"),
            extra_margin=Decimal("5"),
        ),
        "erli": MarketplaceConfig.from_numbers(
            name="erli",
            fee_percent=8,
            requires_gross_price=True,
            rounding_step=Decimal("1"),
        ),
    }

    def __init__(self, configs: Dict[str, MarketplaceConfig] | None = None) -> None:
        self.configs = configs or self.DEFAULT_CONFIGS

    def build_payload(self, channel: str, pricing: PricingResult) -> Dict[str, Decimal | str]:
        if channel not in self.configs:
            raise ValueError(f"Unknown channel: {channel}")
        cfg = self.configs[channel]

        base_gross = pricing.price_gross
        margin_adjustment = cfg.extra_margin
        gross_with_extra = base_gross + margin_adjustment

        fee_multiplier = Decimal("1") + (cfg.fee_percent / Decimal("100"))
        final_price = gross_with_extra * fee_multiplier
        rounded_price = _round_to_step(final_price, cfg.rounding_step)

        payload = {
            "channel": cfg.name,
            "price": rounded_price,
            "currency": "PLN",
        }

        if not cfg.requires_gross_price:
            payload["price_net"] = _round_to_step(pricing.price_net, cfg.rounding_step)
        else:
            payload["price_gross"] = rounded_price

        payload["metadata"] = {
            "margin_value": pricing.margin_value,
            "margin_percent": pricing.margin_percent,
            "applied_margin_cap": pricing.applied_margin_cap,
        }

        return payload


def _to_decimal(value: DecimalInput) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _round_to_step(value: Decimal, step: Decimal) -> Decimal:
    if step == 0:
        return value
    multiplier = (value / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return (multiplier * step).quantize(step)
