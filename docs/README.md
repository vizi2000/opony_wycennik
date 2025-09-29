# Wycennik Opon - Architektura Systemu

## Przegląd Projektu
System do automatycznej wyceny opon na podstawie pliku Excel ze stockiem użytkownika.
Integracja z platformaopon.pl do pobierania aktualnych cen rynkowych.

## Struktura Katalogów

```
opony_wycennik/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app entry point
│   │   ├── config.py               # Configuration management
│   │   ├── database.py             # Database connection
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── upload.py           # File upload endpoints
│   │   │   ├── search.py           # Tire search endpoints
│   │   │   ├── pricing.py          # Pricing calculation endpoints
│   │   │   ├── similarity.py       # Similar tires endpoints
│   │   │   └── export.py           # Export results endpoints
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── tire.py             # Tire SQLAlchemy model
│   │   │   ├── price.py            # Price history model
│   │   │   └── user_upload.py      # User upload tracking
│   │   │
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── tire.py             # Pydantic schemas
│   │   │   ├── upload.py           # Upload schemas
│   │   │   └── response.py         # Response schemas
│   │   │
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── excel_parser.py     # Excel/CSV parsing
│   │   │   ├── platformaopon_scraper.py  # Web scraping
│   │   │   ├── pricing_engine.py   # Price calculation
│   │   │   ├── similarity_engine.py # Tire matching
│   │   │   └── image_manager.py    # Image handling
│   │   │
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── validators.py       # Data validators
│   │       └── helpers.py          # Helper functions
│   │
│   ├── crawler/
│   │   ├── __init__.py
│   │   ├── full_crawler.py         # Initial database population
│   │   └── incremental_updater.py  # Daily updates
│   │
│   ├── tests/
│   │   └── ...                     # Unit and integration tests
│   │
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── FileUpload.tsx
│   │   │   ├── ResultsTable.tsx
│   │   │   ├── SimilarTiresModal.tsx
│   │   │   └── PriceChart.tsx
│   │   │
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Upload.tsx
│   │   │   └── Results.tsx
│   │   │
│   │   ├── services/
│   │   │   └── api.ts
│   │   │
│   │   └── App.tsx
│   │
│   ├── package.json
│   └── Dockerfile
│
├── docker-compose.yml
├── nginx.conf
└── .env.example
```

## Stack Technologiczny

### Backend
- **Python 3.11** - główny język
- **FastAPI** - framework webowy
- **SQLAlchemy** - ORM
- **PostgreSQL** - główna baza danych
- **Redis** - cache
- **Celery** - zadania w tle
- **httpx** - HTTP client
- **BeautifulSoup4** - web scraping
- **Pandas** - przetwarzanie danych

### Frontend
- **React 18** - framework UI
- **TypeScript** - type safety
- **TailwindCSS** - stylowanie
- **AG-Grid** - tabele
- **Axios** - HTTP client
- **React Query** - state management

### Infrastructure
- **Docker** - konteneryzacja
- **nginx** - reverse proxy
- **GitHub Actions** - CI/CD

## Przepływ Danych

```mermaid
graph TD
    A[User Upload Excel] --> B[Parse File]
    B --> C[Extract EAN/Size]
    C --> D[Search Local DB]
    D --> E{Found?}
    E -->|Yes| F[Return Cached]
    E -->|No| G[Scrape PlatformaOpon]
    G --> H[Calculate Pricing]
    H --> I[Find Similar]
    I --> J[Return Results]
    F --> J
    J --> K[User Review]
    K --> L[Export Results]
```

## Kluczowe Komponenty

### 1. Excel Parser
- Obsługa formatów: .xlsx, .xls, .csv
- Walidacja kolumn: EAN, nazwa, ilość, cena zakupu
- Normalizacja danych

### 2. PlatformaOpon Scraper
- Wyszukiwanie po EAN
- Wyszukiwanie po rozmiarze
- Obsługa paginacji
- Rate limiting (1-2 req/sec)

### 3. Pricing Engine
- Kalkulacja marży
- Uwzględnienie roku produkcji
- Różnicowanie cen dla 1/2/4 sztuk
- Formuła: `cena_allegro = (cena_zakup + marża) * 1.23 * 1.1`

### 4. Similarity Engine
- Algorytm podobieństwa opon
- Wagi: rozmiar (40%), sezon (25%), klasa (20%)
- Próg akceptacji: >70%

### 5. Image Manager
- Pobieranie z files.platformaopon.pl
- Local cache w storage/images/
- Generowanie miniatur
- Fallback do placeholder

## API Endpoints

### Upload & Processing
- `POST /api/upload` - Upload pliku Excel
- `GET /api/upload/{id}/status` - Status przetwarzania

### Search & Pricing
- `GET /api/search/ean/{ean}` - Szukaj po EAN
- `GET /api/search/size` - Szukaj po rozmiarze
- `POST /api/pricing/calculate` - Kalkuluj cenę

### Similar & Export
- `GET /api/similar/{tire_id}` - Znajdź podobne
- `GET /api/export/{format}` - Export (CSV/Excel)

## Baza Danych

### Główne tabele
- `tires` - katalog opon
- `prices` - historia cen
- `user_uploads` - przesłane pliki
- `similarity_cache` - cache podobieństw

### Indeksy
- `tires.ean` - unique index
- `tires(width, profile, diameter)` - composite index
- `prices.tire_id, fetched_at` - dla historii

## Konfiguracja

### Environment Variables
```env
# Database
DATABASE_URL=postgresql://user:pass@localhost/opony
REDIS_URL=redis://localhost:6379

# PlatformaOpon
PLATFORM_BASE_URL=https://platformaopon.pl
RATE_LIMIT_DELAY=1.5

# API
API_KEY=your-secret-key
JWT_SECRET=your-jwt-secret

# Storage
IMAGE_STORAGE_PATH=/app/storage/images
MAX_IMAGE_SIZE=5242880
```

## Deployment

### Docker Compose
```yaml
version: '3.8'
services:
  postgres:
    image: postgres:15
  redis:
    image: redis:7
  backend:
    build: ./backend
  frontend:
    build: ./frontend
  nginx:
    image: nginx:alpine
```

### Skalowanie
### Europony WordPress (local + prod)

Local:
- `cd europony_wp && cp .env .env.local` (edit creds if needed)
- `docker compose up -d`
- Open `http://localhost:8080`
- Activate theme `Europony` in `/wp-admin`

Deploy to `europony.borg.tools`:
- Ensure SSH access as `vizi@borg.tools`
- `bash scripts/deploy_europony.sh` (syncs files to `~/europony_wp` and runs)
- Site served on port 80 via compose override
- Point DNS `europony.borg.tools` to server IP and wait for propagation

- Backend: 2-4 instancje
- Crawler: osobny worker
- Cache: Redis cluster
- DB: Read replicas

## Security
- Rate limiting na API
- Input validation
- SQL injection protection (ORM)
- XSS protection
- CORS configuration
- JWT authentication

## Monitoring
- Health checks endpoints
- Prometheus metrics
- Error tracking (Sentry)
- Performance monitoring

## Dokumentacja Szczegółowa

1. [01-DATABASE-SETUP.md](01-DATABASE-SETUP.md) - Konfiguracja bazy danych
2. [02-EXCEL-PARSER.md](02-EXCEL-PARSER.md) - Parser plików Excel
3. [03-PLATFORMAOPON-SCRAPER.md](03-PLATFORMAOPON-SCRAPER.md) - Web scraper
4. [04-PRICING-ENGINE.md](04-PRICING-ENGINE.md) - Algorytm wyceny
5. [05-IMAGE-MANAGER.md](05-IMAGE-MANAGER.md) - Zarządzanie obrazkami
6. [06-SIMILARITY-ENGINE.md](06-SIMILARITY-ENGINE.md) - Wyszukiwanie podobnych
7. [07-API-ENDPOINTS.md](07-API-ENDPOINTS.md) - Dokumentacja API
8. [08-FRONTEND-COMPONENTS.md](08-FRONTEND-COMPONENTS.md) - Komponenty UI
9. [09-CRAWLER-SYSTEM.md](09-CRAWLER-SYSTEM.md) - System crawlingu

---
Created by The Collective Borg.tools