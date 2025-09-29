# Europony - System E-commerce Opon

## Przegląd Projektu
Nowoczesny sklep internetowy opon z integracją Allegro, automatyczną synchronizacją produktów i systemem wyceny opon. Projekt obejmuje zarówno stronę WordPress z produktami Allegro (5% taniej), jak i zaawansowany system wyceny opon na podstawie pliku Excel.

## Status Projektu ✅ LIVE

### 🌐 Europony WordPress (PRODUCTION)
- **URL**: http://europony.borg.tools
- **Status**: ✅ DZIAŁA - Strona live z produktami Allegro
- **Funkcje**: 
  - Nowoczesny design z glassmorphism i animowanym tłem
  - Automatyczna synchronizacja produktów z Allegro
  - 5% rabat na wszystkie produkty
  - Panel administracyjny WordPress
  - Responsywny design

### 🔧 System Wyceny Opon (DEVELOPMENT)
- **Status**: 🚧 W TRAKCIE ROZWOJU
- **Funkcje**: Automatyczna wycena opon na podstawie pliku Excel ze stockiem użytkownika
- **Integracja**: platformaopon.pl do pobierania aktualnych cen rynkowych

## 🎯 Co Zostało Zrealizowane

### ✅ Europony WordPress (KOMPLETNE)
1. **Strona główna** z nowoczesnym designem (glassmorphism, animowane tło)
2. **System logowania** z hardcoded credentials (admin/europony2025)
3. **Panel administracyjny** z zarządzaniem produktami
4. **Strona produktów** (`/produkty`) z wyświetlaniem opon z Allegro
5. **Plugin WordPress** do synchronizacji produktów z Allegro
6. **Scraper Allegro** z automatycznym pobieraniem produktów
7. **System rabatów** - automatyczne 5% obniżki cen
8. **Deployment** na serwer `europony.borg.tools` przez SSH
9. **Responsywny design** działający na wszystkich urządzeniach

### 🚧 System Wyceny Opon (W TRAKCIE)
- Architektura systemu zaprojektowana
- Dokumentacja techniczna przygotowana
- Struktura katalogów zdefiniowana

## Struktura Katalogów

```
opony_wycennik/
├── europony_wp/                    # ✅ LIVE - WordPress z produktami Allegro
│   ├── docker-compose.yml         # Konfiguracja Docker
│   ├── docker-compose.prod.yml    # Override dla produkcji
│   ├── .env                       # Zmienne środowiskowe
│   ├── wp-content/
│   │   ├── themes/europony/       # ✅ Custom theme z glassmorphism
│   │   └── plugins/europony-product-sync/  # ✅ Plugin synchronizacji
│   ├── scraper/                   # ✅ Scraper Allegro
│   │   ├── allegro_scraper.py     # Główny skrypt scrapera
│   │   ├── requirements.txt       # Zależności Python
│   │   └── setup.sh              # Skrypt instalacji
│   └── scripts/
│       └── deploy_europony.sh     # ✅ Skrypt deploymentu
│
├── backend/                       # 🚧 System wyceny opon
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

## 🚀 Deployment

### ✅ Europony WordPress (PRODUCTION)

**Lokalny development:**
```bash
cd europony_wp
cp .env .env.local  # edytuj credentials jeśli potrzeba
docker compose up -d
# Otwórz http://localhost:8088
# Aktywuj theme 'Europony' w /wp-admin
```

**Deployment na produkcję:**
```bash
# Upewnij się że masz dostęp SSH jako vizi@borg.tools
bash scripts/deploy_europony.sh
# Synchronizuje pliki do ~/europony_wp i uruchamia kontenery
# Strona dostępna na http://europony.borg.tools
```

**Aktualny status:**
- ✅ Strona live na http://europony.borg.tools
- ✅ 3 produkty z Allegro z 5% rabatem
- ✅ Panel administracyjny działający
- ✅ Automatyczna synchronizacja produktów

**Aktualne produkty:**
1. **Opona Continental PremiumContact 6 205/55 R16 91V** - 450.00 PLN → 427.50 PLN (5% off)
2. **Opona Michelin Pilot Sport 4 225/45 R17 91W** - 650.00 PLN → 617.50 PLN (5% off)  
3. **Opona Bridgestone Blizzak LM005 195/65 R15 91T** - 380.00 PLN → 361.00 PLN (5% off)

**Następne kroki:**
- 🔄 Integracja z prawdziwym sklepem Allegro (Europony2)
- 📈 Rozszerzenie o więcej produktów
- 🤖 Automatyczne aktualizacje cen (cron jobs)
- 🛒 Dodanie funkcji e-commerce (koszyk, płatności)

### 🚧 System Wyceny Opon (PLANNED)

**Skalowanie (planowane):**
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

### 📋 Szybki Przegląd
- [PROJECT-SUMMARY.md](PROJECT-SUMMARY.md) - **Podsumowanie projektu**

### ✅ Europony WordPress (LIVE)
- [EUROPONY-STATUS.md](EUROPONY-STATUS.md) - **Status projektu WordPress**

### 🚧 System Wyceny Opon (PLANNED)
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