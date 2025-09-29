-- Wycennik Opon - Schemat Bazy Danych
-- Based on real business logic from transcript analysis

-- Tabela kategorii i hierarchii marek
CREATE TABLE tire_brands (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    category VARCHAR(20) NOT NULL CHECK (category IN (
        'premium',
        'sub_premium',
        'medium_1',
        'medium_2',
        'budget'
    )),
    hierarchy_score INTEGER CHECK (hierarchy_score BETWEEN 1 AND 100),
    price_modifier DECIMAL(4,3) DEFAULT 1.000, -- np. 1.050 dla Michelin (+5%)
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Wstawienie danych marek zgodnie z transkrypcją
INSERT INTO tire_brands (name, category, hierarchy_score, price_modifier, notes) VALUES
-- PREMIUM
('Michelin', 'premium', 100, 1.050, 'Pan Bóg - najwyższa pozycja'),
('Continental', 'premium', 95, 1.000, 'Druga pozycja w premium'),
('Goodyear', 'premium', 90, 1.000, 'Trzecia pozycja w premium'),
('Dunlop', 'premium', 85, 1.000, 'Premium'),
('Bridgestone', 'premium', 85, 1.000, 'Premium'),
('Pirelli', 'premium', 80, 0.980, 'Premium ale ostatnie miejsce - krótsza żywotność'),
-- SUB-PREMIUM (nie uwzględniać jako premium!)
('Nokian', 'sub_premium', 70, 1.000, 'Pseudopremium - nie traktować jako premium'),
('Vredestein', 'sub_premium', 70, 1.000, 'Pseudopremium - nie traktować jako premium'),
-- MEDIUM pierwszej kategorii
('Hankook', 'medium_1', 65, 1.000, 'Bardzo dobra marka w klasie medium'),
('Firestone', 'medium_1', 60, 1.000, 'Medium pierwszej kategorii'),
('Kleber', 'medium_1', 60, 1.000, 'Medium pierwszej kategorii'),
-- MEDIUM drugiej kategorii (traktowane jak chińskie)
('Nexen', 'medium_2', 40, 1.000, 'Odbierane przez klientów jako chińczyki'),
('Kumho', 'medium_2', 40, 1.000, 'Odbierane przez klientów jako chińczyki');

-- Tabela reguł wyceny
CREATE TABLE pricing_rules (
    id SERIAL PRIMARY KEY,
    category VARCHAR(20) NOT NULL,
    min_margin DECIMAL(10,2) NOT NULL DEFAULT 50.00, -- Absolutne minimum 50 PLN
    target_margin DECIMAL(10,2) NOT NULL,
    max_margin DECIMAL(10,2) NOT NULL,
    age_depreciation_yearly DECIMAL(4,3), -- np. 0.08 = 8% rocznie
    quantity_discounts JSONB, -- {"1": 0, "2": 0.03, "4": 0.05}
    seasonal_factor JSONB, -- {"winter": 1.1, "summer": 0.9, "all_season": 1.0}
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Wstawienie reguł wyceny zgodnie z transkrypcją
INSERT INTO pricing_rules (category, min_margin, target_margin, max_margin, age_depreciation_yearly, quantity_discounts, seasonal_factor, notes) VALUES
('premium', 50.00, 120.00, 150.00, 0.08, '{"1": 0, "2": 0.03, "4": 0.05, "100+": 0.15}', '{"winter": 1.0, "summer": 1.0, "all_season": 1.0}', 'Premium - wyższa marża ale elastyczna'),
('sub_premium', 50.00, 100.00, 120.00, 0.10, '{"1": 0, "2": 0.03, "4": 0.05}', '{"winter": 1.0, "summer": 1.0, "all_season": 1.0}', 'Sub-premium traktowane jak medium'),
('medium_1', 50.00, 90.00, 110.00, 0.10, '{"1": 0, "2": 0.03, "4": 0.05}', '{"winter": 1.0, "summer": 1.0, "all_season": 1.0}', 'Medium pierwszej kategorii'),
('medium_2', 50.00, 70.00, 90.00, 0.12, '{"1": 0, "2": 0.03, "4": 0.05}', '{"winter": 1.0, "summer": 1.0, "all_season": 1.0}', 'Medium drugiej kategorii - jak chińskie'),
('budget', 50.00, 60.00, 80.00, 0.15, '{"1": 0, "2": 0.03, "4": 0.05}', '{"winter": 1.0, "summer": 1.0, "all_season": 1.0}', 'Budżetowe/chińskie - najniższa marża');

-- Główna tabela opon
CREATE TABLE tires (
    id SERIAL PRIMARY KEY,
    ean VARCHAR(20) UNIQUE,
    brand_id INTEGER REFERENCES tire_brands(id),
    model VARCHAR(200),
    size VARCHAR(50), -- np. "195/65R15"
    width INTEGER, -- 195
    profile INTEGER, -- 65
    diameter INTEGER, -- 15
    load_index VARCHAR(10), -- np. "91H"
    speed_index VARCHAR(5),
    season VARCHAR(20) CHECK (season IN ('summer', 'winter', 'all_season')),
    is_commercial BOOLEAN DEFAULT FALSE, -- końcówka "C" w rozmiarze
    homologation VARCHAR(50), -- np. dla Porsche, BMW
    image_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela stanów magazynowych użytkownika
CREATE TABLE user_inventory (
    id SERIAL PRIMARY KEY,
    tire_id INTEGER REFERENCES tires(id),
    ean VARCHAR(20),
    purchase_price DECIMAL(10,2) NOT NULL,
    production_year INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    quantity_available INTEGER NOT NULL DEFAULT 1,
    purchase_date DATE,
    days_in_stock INTEGER GENERATED ALWAYS AS (
        CASE
            WHEN purchase_date IS NOT NULL
            THEN EXTRACT(DAY FROM CURRENT_DATE - purchase_date)::INTEGER
            ELSE 0
        END
    ) STORED,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela cen konkurencji z platformaopon.pl
CREATE TABLE competitor_prices (
    id SERIAL PRIMARY KEY,
    tire_id INTEGER REFERENCES tires(id),
    ean VARCHAR(20),
    platform VARCHAR(50) DEFAULT 'platformaopon.pl',
    seller_name VARCHAR(200),
    price DECIMAL(10,2) NOT NULL,
    quantity INTEGER,
    production_year INTEGER,
    fetched_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_lowest BOOLEAN DEFAULT FALSE,
    position_in_results INTEGER
);

-- Tabela wycen
CREATE TABLE price_calculations (
    id SERIAL PRIMARY KEY,
    inventory_id INTEGER REFERENCES user_inventory(id),
    calculation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    purchase_price DECIMAL(10,2) NOT NULL,

    -- Składniki kalkulacji
    base_margin DECIMAL(10,2) NOT NULL,
    age_adjustment DECIMAL(10,2),
    quantity_adjustment DECIMAL(10,2),
    competition_adjustment DECIMAL(10,2),
    final_margin DECIMAL(10,2) NOT NULL,

    -- Ceny wynikowe
    price_net DECIMAL(10,2) NOT NULL,
    price_gross DECIMAL(10,2) NOT NULL, -- z VAT 23%
    price_allegro DECIMAL(10,2), -- +10% prowizja
    price_erli DECIMAL(10,2), -- inna prowizja

    -- Metryki konkurencyjności
    competitor_min_price DECIMAL(10,2),
    competitor_avg_price DECIMAL(10,2),
    competitor_count INTEGER,
    competitive_score DECIMAL(5,2), -- 0-100

    -- Dodatkowe dane
    calculation_method VARCHAR(50) DEFAULT 'standard',
    parameters JSONB,
    notes TEXT
);

-- Tabela feedbacku i uczenia się
CREATE TABLE pricing_feedback (
    id SERIAL PRIMARY KEY,
    calculation_id INTEGER REFERENCES price_calculations(id),
    inventory_id INTEGER REFERENCES user_inventory(id),

    -- Dane sprzedaży
    listed_price DECIMAL(10,2) NOT NULL,
    sold_price DECIMAL(10,2),
    days_to_sale INTEGER,
    platform VARCHAR(50),

    -- Typ feedbacku
    feedback_type VARCHAR(50) CHECK (feedback_type IN (
        'sold_quickly',      -- sprzedane < 3 dni
        'sold_normally',     -- sprzedane 3-14 dni
        'sold_slowly',       -- sprzedane > 14 dni
        'not_sold',         -- nie sprzedane > 30 dni
        'manual_adjustment', -- ręczna korekta
        'price_reduced',    -- obniżka ceny
        'price_increased'   -- podwyżka ceny
    )),

    -- Analiza
    margin_achieved DECIMAL(10,2),
    roi_percentage DECIMAL(5,2),

    -- Warunki rynkowe
    market_conditions JSONB,
    competitor_prices_snapshot JSONB,

    -- Notatki użytkownika
    user_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela historii zmian reguł (dla ML)
CREATE TABLE pricing_adjustments (
    id SERIAL PRIMARY KEY,
    tire_category VARCHAR(20),
    adjustment_type VARCHAR(50),
    adjustment_reason TEXT,
    old_rule JSONB,
    new_rule JSONB,

    -- Metryki skuteczności
    performance_before JSONB, -- {"avg_days_to_sale": 15, "avg_margin": 85}
    performance_after JSONB,
    improvement_percentage DECIMAL(5,2),

    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reverted_at TIMESTAMP,
    notes TEXT
);

-- Tabela sesji uczenia modelu ML
CREATE TABLE ml_training_sessions (
    id SERIAL PRIMARY KEY,
    model_version VARCHAR(20),
    training_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Dane treningowe
    samples_count INTEGER,
    features_used JSONB,

    -- Metryki modelu
    accuracy DECIMAL(5,2),
    mean_absolute_error DECIMAL(10,2),
    r_squared DECIMAL(5,4),

    -- Walidacja
    validation_samples INTEGER,
    validation_accuracy DECIMAL(5,2),

    -- Status
    status VARCHAR(20) DEFAULT 'training',
    deployed BOOLEAN DEFAULT FALSE,
    deployed_at TIMESTAMP,

    parameters JSONB,
    notes TEXT
);

-- Indeksy dla wydajności
CREATE INDEX idx_tires_ean ON tires(ean);
CREATE INDEX idx_tires_size ON tires(width, profile, diameter);
CREATE INDEX idx_inventory_ean ON user_inventory(ean);
CREATE INDEX idx_inventory_days ON user_inventory(days_in_stock);
CREATE INDEX idx_competitor_prices_tire ON competitor_prices(tire_id, fetched_at DESC);
CREATE INDEX idx_competitor_prices_lowest ON competitor_prices(is_lowest) WHERE is_lowest = TRUE;
CREATE INDEX idx_calculations_date ON price_calculations(calculation_date DESC);
CREATE INDEX idx_feedback_type ON pricing_feedback(feedback_type);
CREATE INDEX idx_feedback_days ON pricing_feedback(days_to_sale);

-- Trigger do aktualizacji updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_tire_brands_updated_at BEFORE UPDATE ON tire_brands
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_pricing_rules_updated_at BEFORE UPDATE ON pricing_rules
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_tires_updated_at BEFORE UPDATE ON tires
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_user_inventory_updated_at BEFORE UPDATE ON user_inventory
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Widok pomocniczy - aktualne najniższe ceny konkurencji
CREATE VIEW current_competitor_prices AS
SELECT DISTINCT ON (ean, production_year)
    ean,
    production_year,
    MIN(price) as min_price,
    AVG(price) as avg_price,
    MAX(price) as max_price,
    COUNT(*) as offer_count,
    MAX(fetched_at) as last_updated
FROM competitor_prices
WHERE fetched_at > CURRENT_TIMESTAMP - INTERVAL '7 days'
GROUP BY ean, production_year
ORDER BY ean, production_year, min_price;

-- Widok pomocniczy - skuteczność wycen
CREATE VIEW pricing_effectiveness AS
SELECT
    tb.category as tire_category,
    COUNT(DISTINCT pf.id) as total_sales,
    AVG(pf.days_to_sale) as avg_days_to_sale,
    AVG(pf.margin_achieved) as avg_margin,
    AVG(pf.roi_percentage) as avg_roi,
    COUNT(CASE WHEN pf.feedback_type = 'sold_quickly' THEN 1 END) as quick_sales,
    COUNT(CASE WHEN pf.feedback_type = 'sold_slowly' THEN 1 END) as slow_sales,
    COUNT(CASE WHEN pf.feedback_type = 'not_sold' THEN 1 END) as not_sold
FROM pricing_feedback pf
JOIN price_calculations pc ON pf.calculation_id = pc.id
JOIN user_inventory ui ON pc.inventory_id = ui.id
JOIN tires t ON ui.tire_id = t.id
JOIN tire_brands tb ON t.brand_id = tb.id
WHERE pf.created_at > CURRENT_DATE - INTERVAL '30 days'
GROUP BY tb.category;

-- Created by The Collective Borg.tools