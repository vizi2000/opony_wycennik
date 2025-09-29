from __future__ import annotations

"""Asynchronous client for fetching competitor offers from platformaopon.pl.

The client follows the scraping plan defined in the documentation but keeps network
access contained behind an interface so it can be mocked in tests. It supports lookups
po EAN oraz po parametrach rozmiaru i udostępnia wynik w formacie dogodnym dla modułu
porównującego ceny.
"""

import asyncio
import json
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Callable, Iterable, List, Optional

try:  # optional dependencies – they might not be installed in test environments
    import httpx
except ImportError:  # pragma: no cover - runtime guard
    httpx = None  # type: ignore

try:
    from bs4 import BeautifulSoup  # type: ignore
except ImportError:  # pragma: no cover - runtime guard
    BeautifulSoup = None  # type: ignore


DecimalInput = Decimal | float | int | str


@dataclass(frozen=True)
class PlatformaOponOffer:
    """Single offer scraped from platformaopon.pl."""

    ean: Optional[str]
    name: str
    price_net: Decimal
    price_gross: Optional[Decimal]
    seller: Optional[str]
    production_year: Optional[int]
    stock_quantity: Optional[int]
    url: Optional[str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "price_net", ensure_decimal(self.price_net))
        if self.price_gross is not None:
            object.__setattr__(self, "price_gross", ensure_decimal(self.price_gross))


class AsyncTTLCache:
    """Minimal asynchronous TTL cache used to throttle scraper calls."""

    def __init__(self, ttl_seconds: float = 900.0):
        self._ttl = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Any:
        async with self._lock:
            payload = self._store.get(key)
            if not payload:
                return None
            expires_at, value = payload
            if expires_at < time.monotonic():
                self._store.pop(key, None)
                return None
            return value

    async def set(self, key: str, value: Any) -> None:
        async with self._lock:
            self._store[key] = (time.monotonic() + self._ttl, value)


class PlatformaOponClient:
    """Low-level HTTP client responsible for performing requests and parsing responses."""

    BASE_URL = "https://platformaopon.pl"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json, text/html",
        "Accept-Language": "pl-PL,pl;q=0.9,en;q=0.8",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://platformaopon.pl/buy/offers",
    }

    def __init__(self, rate_limit_delay: float = 1.5, timeout: float = 30.0):
        if httpx is None:  # pragma: no cover - safeguard if dependency missing
            raise RuntimeError("httpx is required for PlatformaOponClient")
        self._delay = rate_limit_delay
        self._timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
        self._last_request = 0.0

    async def __aenter__(self) -> "PlatformaOponClient":
        self._client = httpx.AsyncClient(
            headers=self.HEADERS,
            timeout=self._timeout,
            follow_redirects=True,
        )
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._client:
            await self._client.aclose()
        self._client = None

    async def search_by_ean(self, ean: str) -> List[PlatformaOponOffer]:
        """Fetch offers for a given EAN."""
        payload = {"query": ean, "type": "ean"}
        response = await self._request("/xhr/product-search", params=payload)
        return self._parse_response(response, fallback_ean=ean)

    async def search_by_size(
        self,
        width: int,
        profile: int,
        diameter: float,
        season: Optional[str] = None,
        tire_class: Optional[str] = None,
    ) -> List[PlatformaOponOffer]:
        params = {
            "width": width,
            "profile": profile,
            "diameter": diameter,
        }
        if season:
            params["season"] = season
        if tire_class:
            params["class"] = tire_class
        response = await self._request("/xhr/size-search", params=params)
        return self._parse_response(response)

    async def _request(self, path: str, params: Optional[dict[str, Any]] = None) -> httpx.Response:
        if not self._client:
            raise RuntimeError("Client not initialised. Use 'async with PlatformaOponClient()'.")
        await self._rate_limit()
        response = await self._client.get(f"{self.BASE_URL}{path}", params=params)
        response.raise_for_status()
        return response

    async def _rate_limit(self) -> None:
        now = asyncio.get_event_loop().time()
        elapsed = now - self._last_request
        if elapsed < self._delay:
            await asyncio.sleep(self._delay - elapsed)
        self._last_request = asyncio.get_event_loop().time()

    def _parse_response(
        self,
        response: "httpx.Response",
        fallback_ean: Optional[str] = None,
    ) -> List[PlatformaOponOffer]:
        content_type = response.headers.get("content-type", "")
        if "json" in content_type:
            data = response.json()
            return self._parse_json_payload(data, fallback_ean)
        return self._parse_html_payload(response.text, fallback_ean)

    def _parse_json_payload(
        self,
        data: Any,
        fallback_ean: Optional[str],
    ) -> List[PlatformaOponOffer]:
        offers: List[PlatformaOponOffer] = []
        rows = data.get("results") if isinstance(data, dict) else None
        if not rows:
            return offers
        for row in rows:
            try:
                offers.append(
                    PlatformaOponOffer(
                        ean=row.get("ean") or fallback_ean,
                        name=row.get("name", ""),
                        price_net=ensure_decimal(row.get("price_net", 0)),
                        price_gross=ensure_decimal(row["price_gross"]) if row.get("price_gross") else None,
                        seller=row.get("seller"),
                        production_year=_safe_int(row.get("production_year")),
                        stock_quantity=_safe_int(row.get("stock")),
                        url=row.get("url"),
                    )
                )
            except Exception:  # pragma: no cover - defensive; malformed record ignored
                continue
        return offers

    def _parse_html_payload(
        self,
        text: str,
        fallback_ean: Optional[str],
    ) -> List[PlatformaOponOffer]:
        if BeautifulSoup is None:  # pragma: no cover
            raise RuntimeError("BeautifulSoup4 is required to parse HTML responses")
        soup = BeautifulSoup(text, "html.parser")
        offers: List[PlatformaOponOffer] = []
        for offer_el in soup.select(".offer-row"):
            try:
                name = offer_el.select_one(".offer-name").get_text(strip=True)
                price_node = offer_el.select_one(".offer-price")
                price_net = ensure_decimal(price_node["data-price-net"]) if price_node else Decimal("0")
                price_gross = ensure_decimal(price_node["data-price-gross"]) if price_node else None
                seller = offer_el.select_one(".offer-seller").get_text(strip=True) if offer_el.select_one(".offer-seller") else None
                year_node = offer_el.select_one(".offer-year")
                offers.append(
                    PlatformaOponOffer(
                        ean=fallback_ean,
                        name=name,
                        price_net=price_net,
                        price_gross=price_gross,
                        seller=seller,
                        production_year=_safe_int(year_node.get_text(strip=True) if year_node else None),
                        stock_quantity=_safe_int(offer_el.get("data-stock")),
                        url=offer_el.get("data-url"),
                    )
                )
            except Exception:  # pragma: no cover - ignore malformed row
                continue
        return offers


class PlatformaOponService:
    """High-level facade combining HTTP client with cache and retry logic."""

    def __init__(
        self,
        client_factory: Callable[[], PlatformaOponClient] = lambda: PlatformaOponClient(),
        cache: Optional[AsyncTTLCache] = None,
        cache_ttl: float = 900.0,
        max_retries: int = 3,
    ) -> None:
        self._client_factory = client_factory
        self._cache = cache or AsyncTTLCache(ttl_seconds=cache_ttl)
        self._max_retries = max_retries

    async def search_by_ean(self, ean: str) -> List[PlatformaOponOffer]:
        cache_key = f"ean:{ean}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            return cached

        offers = await self._with_retries(lambda: self._fetch(lambda client: client.search_by_ean(ean)))
        await self._cache.set(cache_key, offers)
        return offers

    async def search_by_size(
        self,
        width: int,
        profile: int,
        diameter: float,
        season: Optional[str] = None,
        tire_class: Optional[str] = None,
    ) -> List[PlatformaOponOffer]:
        cache_key = f"size:{width}:{profile}:{diameter}:{season}:{tire_class}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            return cached

        offers = await self._with_retries(
            lambda: self._fetch(
                lambda client: client.search_by_size(width, profile, diameter, season=season, tire_class=tire_class)
            )
        )
        await self._cache.set(cache_key, offers)
        return offers

    async def _with_retries(self, operation: Callable[[], asyncio.Future]) -> Any:
        delay = 1.5
        for attempt in range(1, self._max_retries + 1):
            try:
                return await operation()
            except Exception:  # pragma: no cover - network errors propagate after retries
                if attempt == self._max_retries:
                    raise
                await asyncio.sleep(delay)
                delay *= 2

    async def _fetch(self, action: Callable[[PlatformaOponClient], asyncio.Future]) -> Any:
        client = self._client_factory()
        async with client as session:
            return await action(session)


def ensure_decimal(value: DecimalInput) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _safe_int(value: Any) -> Optional[int]:
    if value in (None, ""):
        return None
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


__all__ = [
    "PlatformaOponOffer",
    "PlatformaOponClient",
    "PlatformaOponService",
]
