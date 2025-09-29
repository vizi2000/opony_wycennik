# 01 - Database Setup

## Cel
PostgreSQL jest głównym magazynem danych dla wyceniarki opon. Baza przechowuje katalog produktów,
partie magazynowe, historię cen i feedback użytkowników tak, aby algorytmy mogły dynamicznie
kalkulować ceny oraz uczyć się na podstawie wyników sprzedaży.

## Technologie
- PostgreSQL 15 (partycjonowanie po czasie i indeksy GIN/GIST w krytycznych miejscach)
- SQLAlchemy 2.0 + Alembic (modele ORM i migracje)
- Redis (cache dla wyszukiwania podobnych opon i sesji cenowych)
- TimescaleDB (opcjonalnie) dla metryk czasowych, jeżeli okaże się potrzebna większa wydajność

## Architektura logiczna
- **Core katalog** – marki, modele, warianty opon i ich parametry techniczne
- **Magazyn** – partie zakupowe (DOT, cena zakupu, lokalizacja), ruchy magazynowe i stany
- **Ingestia** – przechwytywanie plików Excel/CSV od użytkowników i mapowanie pozycji na katalog
- **Konfiguracja wyceny** – profile marżowe, reguły dla kategorii, sezonu, ilości i wieku opony
- **Konkurencja** – oferty ze scrapingów platformaopon.pl i innych kanałów do porównań
- **Egzekucja wyceny** – przebiegi algorytmu, uzyskane rekomendacje cenowe i publikacje ofert
- **Feedback & ML** – sprzedaże, informacja zwrotna i próbki treningowe dla kolejnych iteracji

## Schemat danych

### Zarys relacji
```mermaid
erDiagram
    BRANDS ||--o{ BRAND_ALIASES : contains
    BRANDS ||--o{ TIRE_MODELS : offers
    TIRE_MODELS ||--o{ TIRE_VARIANTS : defines
    TIRE_VARIANTS ||--o{ INVENTORY_LOTS : stocked
    INVENTORY_LOTS ||--o{ PRICING_RESULTS : priced
    PRICING_PROFILES ||--o{ PRICING_RULES : owns
    PRICING_RUNS ||--o{ PRICING_RESULTS : produces
    COMPETITOR_SNAPSHOTS ||--o{ COMPETITOR_OFFERS : captures
    PRICING_RESULTS ||--o{ PRICING_FEEDBACK : collects
    SALES_CHANNELS ||--o{ CHANNEL_LISTINGS : publishes
```

### Typy ENUM
```sql
CREATE TYPE tire_category_enum AS ENUM ('premium', 'medium_tier1', 'medium_tier2', 'budget');
CREATE TYPE tire_condition_enum AS ENUM ('new', 'used', 'retread');
CREATE TYPE tire_type_enum AS ENUM ('passenger', 'suv', 'van', 'truck');
CREATE TYPE season_enum AS ENUM ('summer', 'winter', 'all-season');
CREATE TYPE pricing_rule_scope_enum AS ENUM (
    'brand', 'brand_category', 'model', 'quantity', 'age', 'season', 'stock_turn', 'custom_tag'
);
CREATE TYPE pricing_adjustment_type_enum AS ENUM ('absolute', 'percentage', 'multiplier');
CREATE TYPE pricing_result_status_enum AS ENUM ('pending', 'accepted', 'rejected', 'published');
CREATE TYPE pricing_feedback_type_enum AS ENUM ('sold_fast', 'sold_slow', 'not_selling', 'manual_override');
CREATE TYPE sales_channel_enum AS ENUM ('platformaopon', 'allegro', 'erli', 'other');
```

### Tabele referencyjne (marki i katalog)
```sql
CREATE TABLE brands (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    normalized_name VARCHAR(100) NOT NULL UNIQUE,
    tire_category tire_category_enum NOT NULL,
    hierarchy_rank SMALLINT NOT NULL CHECK (hierarchy_rank BETWEEN 1 AND 100),
    price_modifier NUMERIC(4,2) DEFAULT 1.00,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_brands_category ON brands(tire_category);

CREATE TABLE brand_aliases (
    id SERIAL PRIMARY KEY,
    brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    alias VARCHAR(100) NOT NULL,
    source VARCHAR(50),
    UNIQUE (brand_id, alias)
);

CREATE TABLE tire_models (
    id SERIAL PRIMARY KEY,
    brand_id INTEGER NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    name VARCHAR(200) NOT NULL,
    pattern VARCHAR(100),
    vehicle_type tire_type_enum DEFAULT 'passenger',
    run_flat BOOLEAN DEFAULT FALSE,
    reinforced BOOLEAN DEFAULT FALSE,
    is_discontinued BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (brand_id, LOWER(name))
);

CREATE TABLE tire_sizes (
    id SERIAL PRIMARY KEY,
    width SMALLINT NOT NULL,
    profile SMALLINT NOT NULL,
    diameter NUMERIC(4,1) NOT NULL,
    load_index SMALLINT,
    speed_index VARCHAR(5),
    tire_type tire_type_enum DEFAULT 'passenger',
    UNIQUE (width, profile, diameter, load_index, speed_index, tire_type)
);

CREATE TABLE tire_variants (
    id SERIAL PRIMARY KEY,
    ean VARCHAR(13) UNIQUE,
    brand_id INTEGER NOT NULL REFERENCES brands(id),
    model_id INTEGER REFERENCES tire_models(id),
    size_id INTEGER NOT NULL REFERENCES tire_sizes(id),
    season season_enum,
    homologation VARCHAR(50),
    tire_category tire_category_enum NOT NULL,
    production_year INTEGER,
    dot_code VARCHAR(10),
    run_flat BOOLEAN DEFAULT FALSE,
    reinforced BOOLEAN DEFAULT FALSE,
    noise_level_db SMALLINT,
    fuel_class VARCHAR(2),
    wet_grip_class VARCHAR(2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_tire_variants_brand_model ON tire_variants(brand_id, model_id);
CREATE INDEX idx_tire_variants_size ON tire_variants(size_id);
```

### Magazyn i zakupy
```sql
CREATE TABLE warehouse_locations (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(200),
    address VARCHAR(200),
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE inventory_lots (
    id SERIAL PRIMARY KEY,
    tire_variant_id INTEGER NOT NULL REFERENCES tire_variants(id),
    acquisition_source VARCHAR(50),
    purchase_price_net NUMERIC(10,2) NOT NULL,
    purchase_currency VARCHAR(3) DEFAULT 'PLN',
    quantity_total INTEGER NOT NULL,
    quantity_available INTEGER NOT NULL,
    warehouse_location_id INTEGER REFERENCES warehouse_locations(id),
    production_year INTEGER,
    dot_code VARCHAR(10),
    condition tire_condition_enum DEFAULT 'new',
    quality_grade VARCHAR(2),
    received_at DATE NOT NULL,
    expires_at DATE,
    notes TEXT
);

CREATE INDEX idx_inventory_lots_variant ON inventory_lots(tire_variant_id);
CREATE INDEX idx_inventory_lots_year ON inventory_lots(production_year);

CREATE TABLE inventory_movements (
    id SERIAL PRIMARY KEY,
    lot_id INTEGER NOT NULL REFERENCES inventory_lots(id) ON DELETE CASCADE,
    change_quantity INTEGER NOT NULL,
    reason VARCHAR(50) NOT NULL,
    source_reference VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Ingestia plików użytkownika
```sql
CREATE TABLE user_uploads (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    file_size INTEGER,
    row_count INTEGER,
    status VARCHAR(20) DEFAULT 'pending',
    processed_rows INTEGER DEFAULT 0,
    matched_rows INTEGER DEFAULT 0,
    error_message TEXT,
    result_file_path TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP,
    user_ip VARCHAR(45),
    user_agent TEXT,
    pricing_profile_id INTEGER REFERENCES pricing_profiles(id),
    channel sales_channel_enum DEFAULT 'platformaopon'
);

CREATE TABLE upload_items (
    id SERIAL PRIMARY KEY,
    upload_id INTEGER NOT NULL REFERENCES user_uploads(id) ON DELETE CASCADE,
    row_number INTEGER NOT NULL,
    ean VARCHAR(13),
    name VARCHAR(500),
    quantity INTEGER,
    purchase_price_net NUMERIC(10,2),
    tire_variant_id INTEGER REFERENCES tire_variants(id),
    inventory_lot_id INTEGER REFERENCES inventory_lots(id),
    matched_price NUMERIC(10,2),
    suggested_price_net NUMERIC(10,2),
    suggested_price_gross NUMERIC(10,2),
    margin NUMERIC(10,2),
    match_status VARCHAR(20) DEFAULT 'pending',
    similarity_score NUMERIC(4,2)
);

CREATE INDEX idx_upload_items_variant ON upload_items(tire_variant_id);
```

### Konfiguracja wyceny i reguły
```sql
CREATE TABLE sales_channels (
    id SERIAL PRIMARY KEY,
    code sales_channel_enum NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    platform_fee_pct NUMERIC(5,2) DEFAULT 0.00,
    payment_delay_days SMALLINT DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE pricing_profiles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    channel sales_channel_enum NOT NULL,
    default_min_margin NUMERIC(10,2) NOT NULL,
    default_margin_pct NUMERIC(5,2),
    allow_auto_publish BOOLEAN DEFAULT FALSE,
    notes TEXT,
    UNIQUE (channel, name)
);

CREATE TABLE pricing_rules (
    id SERIAL PRIMARY KEY,
    profile_id INTEGER NOT NULL REFERENCES pricing_profiles(id) ON DELETE CASCADE,
    scope pricing_rule_scope_enum NOT NULL,
    match_value VARCHAR(150) NOT NULL,
    min_margin NUMERIC(10,2),
    max_margin NUMERIC(10,2),
    margin_pct NUMERIC(5,2),
    adjustment_type pricing_adjustment_type_enum DEFAULT 'absolute',
    priority SMALLINT DEFAULT 100,
    is_active BOOLEAN DEFAULT TRUE,
    valid_from DATE,
    valid_to DATE,
    UNIQUE (profile_id, scope, match_value)
);

CREATE TABLE pricing_rule_conditions (
    id SERIAL PRIMARY KEY,
    rule_id INTEGER NOT NULL REFERENCES pricing_rules(id) ON DELETE CASCADE,
    condition_key VARCHAR(50) NOT NULL,
    condition_operator VARCHAR(10) NOT NULL,
    condition_value VARCHAR(100) NOT NULL
);
```

### Konkurencja i scraping
```sql
CREATE TABLE competitor_sources (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(50) NOT NULL UNIQUE,
    base_url VARCHAR(255),
    default_currency VARCHAR(3) DEFAULT 'PLN',
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE competitor_snapshots (
    id SERIAL PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES competitor_sources(id),
    collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    request_payload JSONB,
    status VARCHAR(20) DEFAULT 'completed'
);

CREATE TABLE competitor_offers (
    id SERIAL PRIMARY KEY,
    snapshot_id INTEGER NOT NULL REFERENCES competitor_snapshots(id) ON DELETE CASCADE,
    tire_variant_id INTEGER REFERENCES tire_variants(id),
    external_product_id VARCHAR(100),
    seller_name VARCHAR(150),
    price_net NUMERIC(10,2) NOT NULL,
    price_gross NUMERIC(10,2),
    stock_quantity INTEGER,
    production_year INTEGER,
    dot_code VARCHAR(10),
    url TEXT,
    availability VARCHAR(50)
);

CREATE INDEX idx_competitor_offers_variant ON competitor_offers(tire_variant_id);
CREATE INDEX idx_competitor_offers_price ON competitor_offers(price_net);
```

### Egzekucja wyceny i publikacje
```sql
CREATE TABLE pricing_runs (
    id SERIAL PRIMARY KEY,
    trigger_source VARCHAR(50) NOT NULL, -- manual, schedule, upload
    initiated_by VARCHAR(100),
    profile_id INTEGER NOT NULL REFERENCES pricing_profiles(id),
    snapshot_id INTEGER REFERENCES competitor_snapshots(id),
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'running'
);

CREATE TABLE pricing_results (
    id SERIAL PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES pricing_runs(id) ON DELETE CASCADE,
    inventory_lot_id INTEGER NOT NULL REFERENCES inventory_lots(id),
    competitor_offer_id INTEGER REFERENCES competitor_offers(id),
    suggested_margin NUMERIC(10,2) NOT NULL,
    margin_percent NUMERIC(5,2) NOT NULL,
    price_net NUMERIC(10,2) NOT NULL,
    price_gross NUMERIC(10,2) NOT NULL,
    channel_price NUMERIC(10,2),
    rule_trace JSONB,
    status pricing_result_status_enum DEFAULT 'pending',
    decided_at TIMESTAMP,
    decided_by VARCHAR(100),
    manual_override BOOLEAN DEFAULT FALSE
);

CREATE INDEX idx_pricing_results_lot ON pricing_results(inventory_lot_id);
CREATE INDEX idx_pricing_results_status ON pricing_results(status);

CREATE TABLE pricing_adjustments (
    id SERIAL PRIMARY KEY,
    pricing_result_id INTEGER NOT NULL REFERENCES pricing_results(id) ON DELETE CASCADE,
    adjustment_type pricing_adjustment_type_enum NOT NULL,
    value NUMERIC(10,2) NOT NULL,
    reason VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100)
);

CREATE TABLE channel_listings (
    id SERIAL PRIMARY KEY,
    pricing_result_id INTEGER NOT NULL REFERENCES pricing_results(id) ON DELETE CASCADE,
    channel sales_channel_enum NOT NULL,
    external_listing_id VARCHAR(100),
    current_price_gross NUMERIC(10,2),
    live_since TIMESTAMP,
    status VARCHAR(20) DEFAULT 'draft'
);

CREATE TABLE channel_price_history (
    id SERIAL PRIMARY KEY,
    listing_id INTEGER NOT NULL REFERENCES channel_listings(id) ON DELETE CASCADE,
    price_gross NUMERIC(10,2) NOT NULL,
    price_net NUMERIC(10,2) NOT NULL,
    valid_from TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    valid_to TIMESTAMP
);
```

### Feedback, sprzedaż i uczenie
```sql
CREATE TABLE sales_orders (
    id SERIAL PRIMARY KEY,
    channel sales_channel_enum NOT NULL,
    listing_id INTEGER REFERENCES channel_listings(id),
    inventory_lot_id INTEGER REFERENCES inventory_lots(id),
    quantity INTEGER NOT NULL,
    sale_price_net NUMERIC(10,2) NOT NULL,
    sale_price_gross NUMERIC(10,2) NOT NULL,
    sold_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    customer_type VARCHAR(50)
);

CREATE TABLE pricing_feedback (
    id SERIAL PRIMARY KEY,
    pricing_result_id INTEGER REFERENCES pricing_results(id) ON DELETE CASCADE,
    feedback_type pricing_feedback_type_enum NOT NULL,
    notes TEXT,
    reported_by VARCHAR(100),
    reported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE pricing_feedback_summary (
    id SERIAL PRIMARY KEY,
    inventory_lot_id INTEGER NOT NULL REFERENCES inventory_lots(id) ON DELETE CASCADE,
    rolling_period_days SMALLINT NOT NULL,
    avg_margin NUMERIC(10,2),
    median_days_to_sell NUMERIC(6,2),
    sold_quantity INTEGER,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE ml_training_samples (
    id SERIAL PRIMARY KEY,
    pricing_result_id INTEGER REFERENCES pricing_results(id),
    features JSONB NOT NULL,
    label NUMERIC(10,2) NOT NULL, -- oczekiwana cena lub czas sprzedaży
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Cache i wyszukiwanie podobnych opon
```sql
CREATE TABLE tire_similarity_cache (
    id SERIAL PRIMARY KEY,
    source_variant_id INTEGER NOT NULL REFERENCES tire_variants(id) ON DELETE CASCADE,
    similar_variant_id INTEGER NOT NULL REFERENCES tire_variants(id) ON DELETE CASCADE,
    similarity_score NUMERIC(4,2) NOT NULL,
    factors JSONB,
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (source_variant_id, similar_variant_id)
);
```

## Krytyczne indeksy i optymalizacje
- Materializowany widok `competitor_best_offers` z najniższą ceną netto na wariant
- Indeks GIN na `pricing_results.rule_trace` dla szybkiej analizy zastosowanych reguł
- Partycje miesięczne dla `competitor_offers`, `pricing_results` i `sales_orders`
- Złożony indeks `idx_sales_orders_lot_date` na `(inventory_lot_id, sold_at DESC)`

## Modele SQLAlchemy (przykład)
```python
class TireVariant(Base):
    __tablename__ = "tire_variants"

    id = Column(Integer, primary_key=True)
    ean = Column(String(13), unique=True)
    brand_id = Column(Integer, ForeignKey("brands.id"), nullable=False)
    model_id = Column(Integer, ForeignKey("tire_models.id"))
    size_id = Column(Integer, ForeignKey("tire_sizes.id"), nullable=False)
    season = Column(Enum(SeasonEnum))
    tire_category = Column(Enum(TireCategoryEnum), nullable=False)
    run_flat = Column(Boolean, default=False)
    reinforced = Column(Boolean, default=False)

    brand = relationship("Brand", back_populates="variants")
    model = relationship("TireModel", back_populates="variants")
    size = relationship("TireSize")
    lots = relationship("InventoryLot", back_populates="variant")
```

## Migracje i seeding
1. Utwórz typy ENUM i tabele referencyjne (`brands`, `sales_channels`, `pricing_profiles`)
2. Zeseeduj listę marek wraz z kategorią i rankingiem (np. Michelin = 100, Continental = 95)
3. Utwórz profile wyceny dla kanałów (platformaopon, allegro, erli)
4. Załaduj domyślne reguły marż dla kategorii `premium`, `medium_tier1`, `medium_tier2`, `budget`
5. Przygotuj migracje do przechowywania historii cen i feedbacku

## Integracja z Redis
- Cache dla `tire_similarity_cache` (klucz `similar:{variant_id}`)
- Cache dla wyników scrapingów (`competitor:offers:{variant_id}`) z TTL 1h
- Cache dla wyników ostatniej wyceny (`pricing:last_run:{profile_id}`)

## Następne kroki
- Zaimplementować logikę mapowania marki → kategoria na podstawie tabel `brands` i `brand_aliases`
- Wesprzeć algorytm wyceny w oparciu o `pricing_rules` i dane konkurencji z `competitor_offers`
- Dodać testy integracyjne dla przepływu: upload → dopasowanie → pricing_run → feedback
