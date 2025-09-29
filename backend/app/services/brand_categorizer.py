from __future__ import annotations

"""Brand categorization logic for tires.

This module maps raw brand names coming from Excel uploads or external sources to
pricing categories used by the rest of the pricing engine. Rules are derived from
business interviews and transcripts.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Iterable, Optional
import re
import unicodedata

try:  # Python 3.8 compatibility
    from typing import Protocol
except ImportError:  # pragma: no cover - fallback for older runtime
    from typing_extensions import Protocol


class TireBrandCategory(str, Enum):
    """Fine-grained categories stored in the database."""

    PREMIUM = "premium"
    MEDIUM_TIER1 = "medium_tier1"
    MEDIUM_TIER2 = "medium_tier2"
    BUDGET = "budget"

    @property
    def pricing_segment(self) -> str:
        """Map internal category to business segment (Premium/Medium/Chinese)."""
        if self is TireBrandCategory.PREMIUM:
            return "premium"
        if self is TireBrandCategory.BUDGET:
            return "chinskie"
        return "medium"


@dataclass
class BrandClassification:
    """Result of the brand categorization process."""

    normalized_name: str
    category: TireBrandCategory
    segment: str
    confidence: float
    source: str
    reason: str


class BrandCatalogInterface(Protocol):
    """Interface for looking up brand metadata stored in the database."""

    def get_category(self, normalized_name: str) -> Optional[str]:
        ...

    def resolve_alias(self, normalized_name: str) -> Optional[str]:
        ...


PRIMARY_BRAND_CATEGORIES: Dict[str, TireBrandCategory] = {
    # Premium brands (strictly kept separate per transcript guidance)
    "MICHELIN": TireBrandCategory.PREMIUM,
    "CONTINENTAL": TireBrandCategory.PREMIUM,
    "GOODYEAR": TireBrandCategory.PREMIUM,
    "DUNLOP": TireBrandCategory.PREMIUM,
    "PIRELLI": TireBrandCategory.PREMIUM,
    "BRIDGESTONE": TireBrandCategory.PREMIUM,
    # Medium tier 1 (well perceived, should not be treated as premium)
    "HANKOOK": TireBrandCategory.MEDIUM_TIER1,
    "FIRESTONE": TireBrandCategory.MEDIUM_TIER1,
    "KLEBER": TireBrandCategory.MEDIUM_TIER1,
    "NOKIAN": TireBrandCategory.MEDIUM_TIER1,
    "VREDESTEIN": TireBrandCategory.MEDIUM_TIER1,
    # Medium tier 2 (customers perceive them closer to "Chinese")
    "NEXEN": TireBrandCategory.MEDIUM_TIER2,
    "KUMHO": TireBrandCategory.MEDIUM_TIER2,
}


# Aliases and common misspellings observed in Excel files or marketplaces.
BRAND_ALIASES: Dict[str, str] = {
    "MICHLEN": "MICHELIN",
    "MICHELIN-": "MICHELIN",
    "CONTINENTALAG": "CONTINENTAL",
    "GOODYEARR": "GOODYEAR",
    "PIRELLI\u00ae": "PIRELLI",
    "PIRELI": "PIRELLI",
    "BRIDGSTONE": "BRIDGESTONE",
    "NOKIAN TYRES": "NOKIAN",
    "HANKOOKTIRE": "HANKOOK",
    "VREDESTEIN TYRE": "VREDESTEIN",
    "NEXEN-TIRE": "NEXEN",
    "KUMHO TIRE": "KUMHO",
}


# Substring hints for Chinese/budget producers; anything not matched defaults to budget.
BUDGET_KEYWORDS: Iterable[str] = (
    "LINGLONG",
    "SUNITRAC",
    "TRIANGLE",
    "SAILUN",
    "GOODRIDE",
    "ROYALBLACK",
    "GRENLANDER",
    "LASSA",
    "DEBICA",
)


_ALIAS_NORMALIZED: Dict[str, str] = {}
_HINTRGX = re.compile(r"[^A-Z0-9]")


def normalize_brand_name(name: str) -> str:
    """Normalize brand name to an uppercase token without diacritics or spaces."""
    if not name:
        return ""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    ascii_name = ascii_name.upper()
    return _HINTRGX.sub("", ascii_name)


def _lazy_alias_map() -> Dict[str, str]:
    if _ALIAS_NORMALIZED:
        return _ALIAS_NORMALIZED
    for alias, target in BRAND_ALIASES.items():
        _ALIAS_NORMALIZED[normalize_brand_name(alias)] = normalize_brand_name(target)
    return _ALIAS_NORMALIZED


class BrandCategorizer:
    """Encapsulate all rules for mapping brand names to pricing categories."""

    def __init__(self, catalog: Optional[BrandCatalogInterface] = None):
        self.catalog = catalog

    def categorize(self, raw_brand_name: str) -> BrandClassification:
        normalized = normalize_brand_name(raw_brand_name)
        if not normalized:
            return BrandClassification(
                normalized_name="",
                category=TireBrandCategory.BUDGET,
                segment=TireBrandCategory.BUDGET.pricing_segment,
                confidence=0.1,
                source="fallback",
                reason="Empty brand name defaults to budget",
            )

        # 1. Database lookup (if available)
        if self.catalog:
            catalog_category = self.catalog.get_category(normalized)
            if catalog_category:
                category = TireBrandCategory(catalog_category)
                return BrandClassification(
                    normalized_name=normalized,
                    category=category,
                    segment=category.pricing_segment,
                    confidence=1.0,
                    source="database",
                    reason="Exact brand match in catalog",
                )
            alias_target = self.catalog.resolve_alias(normalized)
            if alias_target:
                catalog_category = self.catalog.get_category(alias_target)
                if catalog_category:
                    category = TireBrandCategory(catalog_category)
                    return BrandClassification(
                        normalized_name=alias_target,
                        category=category,
                        segment=category.pricing_segment,
                        confidence=0.9,
                        source="database-alias",
                        reason="Alias resolved via catalog",
                    )

        # 2. Hardcoded alias map
        alias_map = _lazy_alias_map()
        if normalized in alias_map:
            resolved = alias_map[normalized]
            category = self._category_from_primary(resolved)
            if category:
                return BrandClassification(
                    normalized_name=resolved,
                    category=category,
                    segment=category.pricing_segment,
                    confidence=0.8,
                    source="alias",
                    reason=f"Matched alias -> {resolved}",
                )

        # 3. Direct primary match
        category = self._category_from_primary(normalized)
        if category:
            return BrandClassification(
                normalized_name=normalized,
                category=category,
                segment=category.pricing_segment,
                confidence=0.95,
                source="primary",
                reason="Matched brand in primary list",
            )

        # 4. Keyword hints for budget/Chinese brands
        for keyword in BUDGET_KEYWORDS:
            if keyword in normalized:
                category = TireBrandCategory.BUDGET
                return BrandClassification(
                    normalized_name=normalized,
                    category=category,
                    segment=category.pricing_segment,
                    confidence=0.6,
                    source="keyword",
                    reason=f"Keyword '{keyword}' indicates budget segment",
                )

        # 5. Heuristic: unknown brands default to budget/Chinese segment
        return BrandClassification(
            normalized_name=normalized,
            category=TireBrandCategory.BUDGET,
            segment=TireBrandCategory.BUDGET.pricing_segment,
            confidence=0.3,
            source="fallback",
            reason="Unknown brand defaults to budget segment",
        )

    @staticmethod
    def _category_from_primary(normalized: str) -> Optional[TireBrandCategory]:
        if normalized in PRIMARY_BRAND_CATEGORIES:
            return PRIMARY_BRAND_CATEGORIES[normalized]
        return None


__all__ = [
    "TireBrandCategory",
    "BrandClassification",
    "BrandCatalogInterface",
    "BrandCategorizer",
    "normalize_brand_name",
]
