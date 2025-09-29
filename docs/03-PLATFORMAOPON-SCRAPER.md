# 03 - PlatformaOpon Scraper

## Cel
Web scraping platformaopon.pl do pobierania aktualnych cen opon.
Wyszukiwanie po EAN, rozmiarze, obsługa paginacji i rate limiting.

## Technologie
- httpx - asynchroniczny HTTP client
- BeautifulSoup4 - parsowanie HTML
- Playwright - dla JavaScript-heavy pages
- asyncio - asynchroniczność

## Implementacja

### backend/app/services/platformaopon_scraper.py

```python
import httpx
import asyncio
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from datetime import datetime
import re
import json
from urllib.parse import urlencode, quote

class PlatformaOponScraper:
    """Scraper for platformaopon.pl"""

    BASE_URL = "https://platformaopon.pl"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json, text/html",
        "Accept-Language": "pl-PL,pl;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://platformaopon.pl/buy/offers"
    }

    def __init__(self, rate_limit_delay: float = 1.5):
        self.rate_limit_delay = rate_limit_delay
        self.session = None
        self.last_request_time = 0

    async def __aenter__(self):
        """Async context manager entry"""
        self.session = httpx.AsyncClient(
            headers=self.HEADERS,
            timeout=30.0,
            follow_redirects=True
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.aclose()

    async def _rate_limit(self):
        """Enforce rate limiting between requests"""
        current_time = asyncio.get_event_loop().time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.rate_limit_delay:
            await asyncio.sleep(self.rate_limit_delay - time_since_last)
        self.last_request_time = asyncio.get_event_loop().time()

    async def search_by_ean(self, ean: str) -> Optional[Dict]:
        """
        Search tire by EAN code

        Args:
            ean: EAN-13 code

        Returns:
            Dictionary with tire data or None if not found
        """
        await self._rate_limit()

        # Search endpoint
        search_url = f"{self.BASE_URL}/xhr/product-search"
        params = {
            "query": ean,
            "type": "ean"
        }

        try:
            response = await self.session.get(search_url, params=params)
            response.raise_for_status()

            if response.headers.get("content-type", "").startswith("application/json"):
                data = response.json()
                return self._parse_json_response(data)
            else:
                # Fallback to HTML parsing
                return self._parse_html_response(response.text)

        except Exception as e:
            print(f"Error searching by EAN {ean}: {e}")
            return None

    async def search_by_size(
        self,
        width: int,
        profile: int,
        diameter: float,
        season: Optional[str] = None,
        tire_class: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict]:
        """
        Search tires by size parameters

        Args:
            width: Tire width (e.g., 225)
            profile: Tire profile (e.g., 45)
            diameter: Rim diameter (e.g., 17)
            season: Optional season filter
            tire_class: Optional class filter
            limit: Maximum results

        Returns:
            List of tire dictionaries
        """
        await self._rate_limit()

        # Build search URL
        search_url = f"{self.BASE_URL}/buy/offers"
        params = {
            "size": f"{width}/{profile}R{int(diameter)}",
            "groupedList": 1
        }

        if season:
            season_map = {
                "summer": "letnie",
                "winter": "zimowe",
                "all-season": "caloroczne"
            }
            params["season"] = season_map.get(season, season)

        if tire_class:
            params["segment"] = tire_class

        try:
            response = await self.session.get(search_url, params=params)
            response.raise_for_status()

            # Parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            return self._extract_tires_from_html(soup, limit)

        except Exception as e:
            print(f"Error searching by size: {e}")
            return []

    def _parse_json_response(self, data: Dict) -> Optional[Dict]:
        """Parse JSON response from API"""
        if not data or "product" not in data:
            return None

        product = data["product"]
        return {
            "ean": product.get("ean"),
            "brand": product.get("brand"),
            "model": product.get("model"),
            "size": product.get("size"),
            "width": product.get("width"),
            "profile": product.get("profile"),
            "diameter": product.get("diameter"),
            "season": product.get("season"),
            "tire_class": product.get("segment"),
            "price_net": float(product.get("price_net", 0)),
            "price_gross": float(product.get("price_gross", 0)),
            "availability": product.get("availability"),
            "delivery_time": product.get("delivery_time"),
            "image_url": product.get("image_url"),
            "offers_count": product.get("offers_count", 0)
        }

    def _extract_tires_from_html(self, soup: BeautifulSoup, limit: int) -> List[Dict]:
        """Extract tire data from HTML"""
        tires = []

        # Find product containers
        product_divs = soup.find_all("div", class_="product-item")[:limit]

        for div in product_divs:
            try:
                tire = self._parse_product_div(div)
                if tire:
                    tires.append(tire)
            except Exception as e:
                print(f"Error parsing product: {e}")
                continue

        return tires

    def _parse_product_div(self, div) -> Optional[Dict]:
        """Parse single product div"""
        tire = {}

        # Extract brand and model
        title_elem = div.find("h3", class_="product-title")
        if title_elem:
            title_text = title_elem.get_text(strip=True)
            # Usually format: "Brand Model"
            parts = title_text.split(" ", 1)
            tire["brand"] = parts[0] if parts else ""
            tire["model"] = parts[1] if len(parts) > 1 else ""

        # Extract size
        size_elem = div.find("span", class_="product-size")
        if size_elem:
            tire["size"] = size_elem.get_text(strip=True)
            # Parse size components
            size_match = re.match(r"(\d+)/(\d+)R(\d+(?:\.\d)?)", tire["size"])
            if size_match:
                tire["width"] = int(size_match.group(1))
                tire["profile"] = int(size_match.group(2))
                tire["diameter"] = float(size_match.group(3))

        # Extract price
        price_elem = div.find("span", class_="price-value")
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            # Remove currency and convert to float
            price_text = re.sub(r"[^\d,.]", "", price_text).replace(",", ".")
            tire["price_net"] = float(price_text)
            tire["price_gross"] = tire["price_net"] * 1.23

        # Extract availability
        avail_elem = div.find("span", class_="availability")
        if avail_elem:
            tire["availability"] = avail_elem.get_text(strip=True)

        # Extract delivery time
        delivery_elem = div.find("span", class_="delivery-time")
        if delivery_elem:
            tire["delivery_time"] = delivery_elem.get_text(strip=True)

        # Extract image URL
        img_elem = div.find("img", class_="product-image")
        if img_elem:
            tire["image_url"] = img_elem.get("src", "")
            if not tire["image_url"].startswith("http"):
                tire["image_url"] = f"{self.BASE_URL}{tire['image_url']}"

        # Extract EAN if available
        ean_elem = div.find("span", {"data-ean": True})
        if ean_elem:
            tire["ean"] = ean_elem.get("data-ean")

        # Extract year if available
        year_elem = div.find("span", class_="production-year")
        if year_elem:
            year_text = year_elem.get_text(strip=True)
            year_match = re.search(r"\d{4}", year_text)
            if year_match:
                tire["production_year"] = int(year_match.group())

        return tire if tire else None


class PlatformaOponAPI:
    """Direct API access for PlatformaOpon (when available)"""

    BASE_URL = "https://platformaopon.pl"

    def __init__(self):
        self.session = None

    async def __aenter__(self):
        self.session = httpx.AsyncClient(timeout=30.0)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.aclose()

    async def get_producers(self) -> List[Dict]:
        """Get list of all tire producers"""
        url = f"{self.BASE_URL}/sale/orders/producers"
        response = await self.session.get(url)
        response.raise_for_status()
        return response.json()

    async def get_products_by_size(
        self,
        category: int = 1,
        subcategory: int = 0,
        page: int = 1
    ) -> Dict:
        """
        Get products by size using API endpoint

        Args:
            category: Category ID (1 for tires)
            subcategory: Subcategory ID
            page: Page number

        Returns:
            API response with products
        """
        url = f"{self.BASE_URL}/xhr/product-size/{category}/{subcategory}/{page}"
        headers = {"X-Requested-With": "XMLHttpRequest"}

        response = await self.session.get(url, headers=headers)
        response.raise_for_status()

        # Response might be HTML, parse accordingly
        content_type = response.headers.get("content-type", "")
        if "json" in content_type:
            return response.json()
        else:
            # Parse HTML response
            return self._parse_product_size_html(response.text)

    def _parse_product_size_html(self, html: str) -> Dict:
        """Parse HTML response from product-size endpoint"""
        soup = BeautifulSoup(html, 'html.parser')
        products = []

        # Extract products from HTML structure
        # Structure depends on actual response format
        product_elements = soup.find_all("div", class_="product-row")

        for elem in product_elements:
            product = {}
            # Extract product details
            # This is template - adjust based on actual HTML
            products.append(product)

        return {"products": products, "total": len(products)}


class ScraperWithCache:
    """Scraper with Redis caching"""

    def __init__(self, scraper: PlatformaOponScraper, cache_ttl: int = 3600):
        self.scraper = scraper
        self.cache_ttl = cache_ttl
        # Import here to avoid circular dependency
        from app.cache import cache
        self.cache = cache

    async def search_by_ean(self, ean: str) -> Optional[Dict]:
        """Search by EAN with caching"""
        cache_key = f"tire:ean:{ean}"

        # Check cache
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        # Fetch from scraper
        result = await self.scraper.search_by_ean(ean)

        # Cache result
        if result:
            self.cache.set(cache_key, result, self.cache_ttl)

        return result

    async def search_by_size(
        self,
        width: int,
        profile: int,
        diameter: float,
        **kwargs
    ) -> List[Dict]:
        """Search by size with caching"""
        cache_key = f"tire:size:{width}_{profile}_{diameter}"

        # Add filters to cache key
        for key, value in kwargs.items():
            if value:
                cache_key += f":{key}_{value}"

        # Check cache
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        # Fetch from scraper
        result = await self.scraper.search_by_size(
            width, profile, diameter, **kwargs
        )

        # Cache result
        if result:
            self.cache.set(cache_key, result, self.cache_ttl)

        return result


# Usage functions
async def fetch_tire_data(ean: str) -> Optional[Dict]:
    """Fetch tire data by EAN"""
    async with PlatformaOponScraper() as scraper:
        return await scraper.search_by_ean(ean)

async def fetch_tires_by_size(
    width: int,
    profile: int,
    diameter: float
) -> List[Dict]:
    """Fetch tires by size"""
    async with PlatformaOponScraper() as scraper:
        return await scraper.search_by_size(width, profile, diameter)

async def fetch_with_retry(
    func,
    *args,
    max_retries: int = 3,
    backoff: float = 2.0,
    **kwargs
):
    """Fetch with exponential backoff retry"""
    for attempt in range(max_retries):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            wait_time = backoff ** attempt
            print(f"Retry {attempt + 1}/{max_retries} after {wait_time}s")
            await asyncio.sleep(wait_time)
```

## Rate Limiting Strategy

```python
class RateLimiter:
    """Token bucket rate limiter"""

    def __init__(self, rate: float = 1.0, capacity: int = 10):
        self.rate = rate  # tokens per second
        self.capacity = capacity
        self.tokens = capacity
        self.last_update = asyncio.get_event_loop().time()

    async def acquire(self, tokens: int = 1):
        """Acquire tokens, wait if necessary"""
        while True:
            now = asyncio.get_event_loop().time()
            elapsed = now - self.last_update
            self.tokens = min(
                self.capacity,
                self.tokens + elapsed * self.rate
            )
            self.last_update = now

            if self.tokens >= tokens:
                self.tokens -= tokens
                return

            # Wait for tokens
            wait_time = (tokens - self.tokens) / self.rate
            await asyncio.sleep(wait_time)
```

## Error Handling

```python
class ScraperError(Exception):
    """Base scraper exception"""
    pass

class RateLimitError(ScraperError):
    """Rate limit exceeded"""
    pass

class ParseError(ScraperError):
    """HTML parsing error"""
    pass

class NetworkError(ScraperError):
    """Network request error"""
    pass
```

---
Created by The Collective Borg.tools