# 09 - Crawler System

## Cel
System masowego pobierania danych o oponach z platformaopon.pl.
Initial crawl ~114,000 produktów, daily updates.

## Strategia Crawlingu

### Parametry
- **Szerokości**: 155-335mm (19 wartości)
- **Profile**: 30-85 (12 wartości)
- **Średnice**: 13-22" (10 wartości)
- **Kombinacje**: ~2,280
- **Produkty**: ~50 per kombinacja = 114,000 total

## Implementacja

### backend/crawler/full_crawler.py

```python
import asyncio
import httpx
from typing import List, Dict
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.platformaopon_scraper import PlatformaOponAPI
from app.services.image_manager import ImageBatchProcessor
import redis
import json

class FullCrawler:
    """Full database crawler for PlatformaOpon"""

    def __init__(self, workers: int = 3):
        self.workers = workers
        self.api = PlatformaOponAPI()
        self.redis = redis.Redis(host='localhost', port=6379)
        self.rate_limiter = RateLimiter(rate=2.0)  # 2 req/sec per worker

    async def crawl_all(self):
        """
        Crawl entire tire database

        Estimated time: 3-5 days with 3 workers
        """
        print(f"Starting full crawl with {self.workers} workers")
        start_time = datetime.now()

        # Generate all size combinations
        combinations = self._generate_size_combinations()
        print(f"Total combinations to crawl: {len(combinations)}")

        # Create work queue
        queue = asyncio.Queue()
        for combo in combinations:
            await queue.put(combo)

        # Start workers
        workers = [
            asyncio.create_task(self._worker(f"Worker-{i}", queue))
            for i in range(self.workers)
        ]

        # Wait for completion
        await queue.join()

        # Cancel workers
        for w in workers:
            w.cancel()

        # Final stats
        elapsed = datetime.now() - start_time
        stats = self._get_crawl_stats()
        print(f"Crawl completed in {elapsed}")
        print(f"Stats: {stats}")

    def _generate_size_combinations(self) -> List[Dict]:
        """Generate all tire size combinations"""
        widths = list(range(155, 340, 10))  # 155, 165, 175...335
        profiles = list(range(30, 90, 5))   # 30, 35, 40...85
        diameters = list(range(13, 23))     # 13, 14, 15...22

        combinations = []
        for width in widths:
            for profile in profiles:
                for diameter in diameters:
                    combinations.append({
                        'width': width,
                        'profile': profile,
                        'diameter': diameter
                    })

        # Prioritize common sizes
        common_sizes = [
            (205, 55, 16), (195, 65, 15), (225, 45, 17),
            (215, 60, 16), (185, 65, 15), (235, 45, 18)
        ]

        # Move common sizes to front
        for size in common_sizes:
            combo = {'width': size[0], 'profile': size[1], 'diameter': size[2]}
            if combo in combinations:
                combinations.remove(combo)
                combinations.insert(0, combo)

        return combinations

    async def _worker(self, name: str, queue: asyncio.Queue):
        """Worker to process size combinations"""
        print(f"{name} started")

        async with httpx.AsyncClient() as client:
            while True:
                try:
                    # Get next combination
                    combo = await queue.get()

                    # Check if already crawled
                    cache_key = f"crawled:{combo['width']}_{combo['profile']}_{combo['diameter']}"
                    if self.redis.get(cache_key):
                        print(f"{name}: Skipping {combo} (already crawled)")
                        queue.task_done()
                        continue

                    # Rate limit
                    await self.rate_limiter.acquire()

                    # Crawl this size
                    print(f"{name}: Crawling {combo}")
                    products = await self._crawl_size(client, combo)

                    if products:
                        # Save to database
                        await self._save_products(products)

                        # Mark as crawled
                        self.redis.setex(cache_key, 86400, '1')  # Cache for 24h

                        print(f"{name}: Found {len(products)} products for {combo}")

                    queue.task_done()

                except asyncio.CancelledError:
                    break
                except Exception as e:
                    print(f"{name}: Error processing {combo}: {e}")
                    queue.task_done()

    async def _crawl_size(
        self,
        client: httpx.AsyncClient,
        combo: Dict
    ) -> List[Dict]:
        """Crawl all products for given size"""
        products = []
        page = 1
        max_pages = 50

        while page <= max_pages:
            url = f"https://platformaopon.pl/xhr/product-size/1/0/{page}"
            params = {
                'size': f"{combo['width']}/{combo['profile']}R{combo['diameter']}"
            }

            try:
                response = await client.get(
                    url,
                    params=params,
                    headers={'X-Requested-With': 'XMLHttpRequest'},
                    timeout=30.0
                )

                if response.status_code != 200:
                    break

                # Parse response
                page_products = self._parse_response(response.text)

                if not page_products:
                    break

                products.extend(page_products)
                page += 1

                # Small delay between pages
                await asyncio.sleep(0.5)

            except Exception as e:
                print(f"Error crawling page {page}: {e}")
                break

        return products

    def _parse_response(self, html: str) -> List[Dict]:
        """Parse products from HTML response"""
        # Implementation depends on actual HTML structure
        # This is simplified example
        products = []

        # Would use BeautifulSoup here
        # soup = BeautifulSoup(html, 'html.parser')
        # ... parse products

        return products

    async def _save_products(self, products: List[Dict]):
        """Save products to database"""
        from app.database import SessionLocal
        from app.models.tire import Tire, Price

        db = SessionLocal()
        try:
            for product in products:
                # Check if exists
                tire = db.query(Tire).filter(
                    Tire.ean == product.get('ean')
                ).first()

                if not tire:
                    # Create new tire
                    tire = Tire(
                        ean=product.get('ean'),
                        brand=product.get('brand'),
                        model=product.get('model'),
                        size=product.get('size'),
                        width=product.get('width'),
                        profile=product.get('profile'),
                        diameter=product.get('diameter'),
                        season=product.get('season'),
                        tire_class=product.get('tire_class'),
                        image_url=product.get('image_url')
                    )
                    db.add(tire)
                    db.flush()

                # Add price record
                price = Price(
                    tire_id=tire.id,
                    price_net=product.get('price_net'),
                    price_gross=product.get('price_gross'),
                    availability=product.get('availability'),
                    delivery_time=product.get('delivery_time')
                )
                db.add(price)

            db.commit()
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()

    def _get_crawl_stats(self) -> Dict:
        """Get crawling statistics"""
        from app.database import SessionLocal
        from app.models.tire import Tire, Price

        db = SessionLocal()
        try:
            tire_count = db.query(Tire).count()
            price_count = db.query(Price).count()

            return {
                'total_tires': tire_count,
                'total_prices': price_count,
                'crawled_combinations': self.redis.dbsize()
            }
        finally:
            db.close()


class IncrementalUpdater:
    """Daily incremental updates"""

    def __init__(self):
        self.crawler = FullCrawler(workers=1)

    async def update_prices(self):
        """
        Update prices for existing products

        Runs daily at 2 AM
        """
        print("Starting incremental price update")

        from app.database import SessionLocal
        from app.models.tire import Tire

        db = SessionLocal()
        try:
            # Get all unique sizes
            sizes = db.query(
                Tire.width,
                Tire.profile,
                Tire.diameter
            ).distinct().all()

            print(f"Updating prices for {len(sizes)} sizes")

            for size in sizes:
                combo = {
                    'width': size.width,
                    'profile': size.profile,
                    'diameter': float(size.diameter)
                }

                # Crawl and update
                products = await self.crawler._crawl_size(
                    httpx.AsyncClient(),
                    combo
                )

                if products:
                    await self._update_prices(products)

                # Rate limit
                await asyncio.sleep(2)

        finally:
            db.close()

    async def _update_prices(self, products: List[Dict]):
        """Update prices for existing products"""
        from app.database import SessionLocal
        from app.models.tire import Tire, Price

        db = SessionLocal()
        try:
            for product in products:
                # Find existing tire
                tire = db.query(Tire).filter(
                    Tire.ean == product.get('ean')
                ).first()

                if tire:
                    # Add new price record
                    price = Price(
                        tire_id=tire.id,
                        price_net=product.get('price_net'),
                        price_gross=product.get('price_gross'),
                        availability=product.get('availability'),
                        delivery_time=product.get('delivery_time')
                    )
                    db.add(price)

            db.commit()
        finally:
            db.close()


class RateLimiter:
    """Token bucket rate limiter"""

    def __init__(self, rate: float = 2.0):
        self.rate = rate
        self.tokens = rate
        self.last_update = asyncio.get_event_loop().time()
        self.lock = asyncio.Lock()

    async def acquire(self):
        """Acquire token for request"""
        async with self.lock:
            now = asyncio.get_event_loop().time()
            elapsed = now - self.last_update
            self.tokens = min(self.rate, self.tokens + elapsed * self.rate)
            self.last_update = now

            if self.tokens < 1:
                sleep_time = (1 - self.tokens) / self.rate
                await asyncio.sleep(sleep_time)
                self.tokens = 0
            else:
                self.tokens -= 1


# CLI Commands
import click

@click.group()
def cli():
    """Crawler management CLI"""
    pass

@cli.command()
@click.option('--workers', default=3, help='Number of workers')
def crawl_full(workers):
    """Run full database crawl"""
    crawler = FullCrawler(workers=workers)
    asyncio.run(crawler.crawl_all())

@cli.command()
def update_prices():
    """Run incremental price update"""
    updater = IncrementalUpdater()
    asyncio.run(updater.update_prices())

@cli.command()
def stats():
    """Show crawling statistics"""
    crawler = FullCrawler()
    stats = crawler._get_crawl_stats()
    print(json.dumps(stats, indent=2))

if __name__ == '__main__':
    cli()
```

### Scheduler Configuration

```python
# backend/crawler/scheduler.py
from celery import Celery
from celery.schedules import crontab

app = Celery('crawler', broker='redis://localhost:6379')

app.conf.beat_schedule = {
    'update-prices-daily': {
        'task': 'crawler.tasks.update_prices',
        'schedule': crontab(hour=2, minute=0),  # 2:00 AM daily
    },
    'crawl-new-products-weekly': {
        'task': 'crawler.tasks.crawl_new_products',
        'schedule': crontab(hour=3, minute=0, day_of_week=0),  # Sunday 3 AM
    },
    'cleanup-old-prices': {
        'task': 'crawler.tasks.cleanup_old_prices',
        'schedule': crontab(hour=4, minute=0, day_of_month=1),  # Monthly
    }
}
```

## Monitoring

```python
# backend/crawler/monitor.py
class CrawlerMonitor:
    """Monitor crawler health and progress"""

    def get_status(self) -> Dict:
        return {
            'last_crawl': self._get_last_crawl_time(),
            'products_today': self._get_today_count(),
            'errors_today': self._get_error_count(),
            'queue_size': self._get_queue_size(),
            'workers_active': self._get_active_workers()
        }

    def send_alert(self, message: str):
        """Send alert on crawler issues"""
        # Send email/Slack notification
        pass
```

## Docker Setup

```dockerfile
# Dockerfile.crawler
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "crawler/full_crawler.py", "crawl-full"]
```

---
Created by The Collective Borg.tools