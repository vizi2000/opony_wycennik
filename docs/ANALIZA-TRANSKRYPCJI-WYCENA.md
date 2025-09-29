# Analiza Transkrypcji - Mechanika Wyceny Opon

## 📊 Kluczowe informacje wydobyte z transkrypcji

### 1. Hierarchia marek opon

#### PREMIUM (klasa główna):
1. **Michelin** - "Pan Bóg" - najwyższa pozycja, zawsze droższa o 3-5% nawet przy starszych rocznikach
2. **Continental** - druga pozycja, bardzo dobra jakość, ale krótsza żywotność niż Michelin
3. **Goodyear** - trzecia pozycja w premium
4. **Dunlop** - premium
5. **Pirelli** - premium ale ostatnie miejsce w grupie (krótsza żywotność)
6. **Bridgestone** - premium

#### SUB-PREMIUM (pseudopremium - NIE uwzględniać jako premium):
- Nokian
- Vredestein

#### MEDIUM (pierwszej kategorii):
- **Hankook** - bardzo dobra marka w klasie medium, dobrze sprzedająca się
- **Firestone**
- **Kleber**
- Inne marki poza wymienionymi w innych kategoriach

#### MEDIUM (drugiej kategorii - traktowane jak chińskie):
- **Nexen** - odbierane przez klientów jako "chińczyki"
- **Kumho** - podobnie jak Nexen

#### BUDŻETOWE/CHIŃSKIE:
- Wszystkie pozostałe marki nieznane
- Traktowane jako najtańsza kategoria

### 2. Zasady wyceny

#### Minimalna marża:
- **50 PLN minimum** na oponie - absolutne minimum poniżej którego nie schodzić
- Marża procentowa zależna od klasy opony

#### Czynniki wpływające na cenę:
1. **Rok produkcji** - kluczowy czynnik:
   - Nie ma sztywnej zasady (np. -5% rocznie)
   - Cena musi być proporcjonalna do rocznika
   - Stare opony (>5 lat) - znaczący spadek wartości
   - Homologacja traci znaczenie przy starszych rocznikach (>3 lata)

2. **Ilość sztuk**:
   - Pojedyncze opony - najtańsze (rzadko się sprzedają)
   - Parzystki i czwórki - standardowe ceny
   - Duże ilości (>100 sztuk) - możliwość obniżki dla pozbycia się zapasów

3. **Sezon**:
   - Zimowe - obecnie 99% sprzedaży (w sezonie)
   - Letnie - poza sezonem
   - Wielosezonowe - rosnący udział (30-40% rynku)

4. **Typ opony**:
   - Dostawcze (litera "C" po rozmiarze np. 185/75R16C) - zawsze droższe
   - Osobowe - standardowe

### 3. Proces wyceny - krok po kroku

#### Algorytm stosowany przez sprzedawcę:
1. **Wczytanie danych opony** (kod EAN z Excela)
2. **Sprawdzenie platformaopon.pl** - ten sam model/EAN
3. **Analiza konkurencji w danej klasie**:
   - Jeśli cena wydaje się za wysoka → szukanie podobnych w tej samej klasie
   - Patrzenie na najtańszą ofertę w danej kategorii (premium/medium)
4. **Kalkulacja marży**:
   - Sprawdzenie ile zapłacono za oponę
   - Dodanie marży min. 50 PLN
   - Weryfikacja czy cena jest konkurencyjna
5. **Pozycjonowanie względem konkurencji**:
   - Bycie o 1 PLN tańszym może być kluczowe
   - Nie zawsze najtańszy = najlepszy (trzeba zachować rozsądną marżę)

### 4. Platformy sprzedażowe

#### PlatformaOpon.pl:
- Główne źródło danych cenowych
- Najbardziej wiarygodne źródło informacji o cenach
- Głównie B2B (wulkanizacje, zakłady)

#### Allegro:
- Cena = cena_netto + 10% prowizji Allegro
- Mniej wiarygodne źródło cen (te same firmy co na platformie + marża)

#### Erli:
- Konkurent Allegro
- Niższe prowizje
- Rosnący udział w rynku

### 5. Ważne szczegóły biznesowe

- **Konkurencja "kopiująca"**: Niektóre firmy zawsze dają +20 PLN do ceny lidera
- **Wyjątki w wycenie**: Gdy ma się bardzo dużo sztuk tego samego modelu (>300), można zejść z ceną dla szybszej rotacji
- **Cross-border**: Nieopłacalny dla opon (problemy logistyczne, zwroty)
- **Upselling**: Nieistotny (wentyle, śruby - za mała marża vs czas obsługi)

### 6. Percepcja klientów

- **Zawsze patrzą najpierw na cenę** (sortowanie rosnąco)
- **Przy podobnych cenach wybierają lepszy rocznik**
- **Michelin** ma szczególny status - klienci gotowi zapłacić więcej
- **Przy starszych oponach (>3 lata) homologacja nie ma znaczenia**

## 📋 Plan implementacji systemu wyceny

### Faza 1: Struktura danych i kategoryzacja

1. **Rozszerzenie bazy danych o hierarchię marek**:
   ```sql
   CREATE TABLE tire_brands (
       id INT PRIMARY KEY,
       name VARCHAR(100),
       category ENUM('premium', 'sub_premium', 'medium_1', 'medium_2', 'budget'),
       hierarchy_score INT, -- 1-100, gdzie Michelin = 100
       price_modifier DECIMAL(3,2) -- np. 1.05 dla Michelin
   );
   ```

2. **Tabela reguł wyceny**:
   ```sql
   CREATE TABLE pricing_rules (
       id INT PRIMARY KEY,
       category VARCHAR(50),
       min_margin DECIMAL(10,2),
       max_margin DECIMAL(10,2),
       age_depreciation_rate DECIMAL(3,2),
       quantity_discount JSONB
   );
   ```

### Faza 2: Algorytmy wyceny

1. **Moduł kategoryzacji marek** (tire_classifier.py)
2. **Moduł kalkulacji marży** uwzględniający:
   - Kategorię opony
   - Rok produkcji
   - Ilość sztuk
   - Ceny konkurencji
3. **Moduł analizy konkurencji** - pobieranie i analiza cen z platformaopon.pl

### Faza 3: Logika biznesowa

1. **Implementacja zasady minimalnej marży** (50 PLN)
2. **System dynamicznej wyceny** uwzględniający:
   - Czas w magazynie
   - Ilość w stocku
   - Sezon
3. **Algorytm pozycjonowania konkurencyjnego**

### Faza 4: System uczenia się i feedback loop

#### Model przechowywania feedbacku:
```sql
CREATE TABLE pricing_feedback (
    id INT PRIMARY KEY,
    tire_ean VARCHAR(20),
    suggested_price DECIMAL(10,2),
    actual_price DECIMAL(10,2),
    feedback_type ENUM('sold_quickly', 'sold_slowly', 'not_sold', 'manual_adjustment'),
    days_to_sale INT,
    competitor_prices JSONB,
    market_conditions JSONB,
    user_notes TEXT,
    created_at TIMESTAMP
);

CREATE TABLE pricing_adjustments (
    id INT PRIMARY KEY,
    tire_category VARCHAR(50),
    adjustment_reason VARCHAR(200),
    old_rule JSONB,
    new_rule JSONB,
    performance_metrics JSONB,
    applied_at TIMESTAMP
);
```

#### Mechanizm feedback loop:

1. **Zbieranie danych sprzedażowych**:
   - Czas do sprzedaży (dni)
   - Finalna cena sprzedaży
   - Ilość zapytań przed sprzedażą
   - Pozycja cenowa względem konkurencji

2. **Analiza skuteczności wyceny**:
   ```python
   class PricingFeedbackAnalyzer:
       def analyze_performance(self, ean, period_days=30):
           # Metryki sukcesu
           - conversion_rate (zapytania -> sprzedaż)
           - time_to_sale (średni czas sprzedaży)
           - margin_achieved (osiągnięta marża)
           - competitive_position (pozycja cenowa)

       def suggest_adjustment(self, category, performance_data):
           # Rekomendacje zmian
           if time_to_sale > 30 and margin > 100:
               return "decrease_margin_by_10_percent"
           elif time_to_sale < 3 and margin < 80:
               return "increase_margin_by_5_percent"
   ```

3. **System uczenia maszynowego**:
   ```python
   class PricingMLModel:
       features = [
           'tire_category',
           'production_year',
           'quantity',
           'season',
           'competitor_avg_price',
           'days_in_stock',
           'previous_sales_velocity'
       ]

       def train(self, historical_data):
           # Model regresji do predykcji optymalnej ceny
           # Uwzględnia historyczne dane sprzedaży

       def predict_optimal_price(self, tire_data):
           # Zwraca sugerowaną cenę i poziom pewności
           return {
               'suggested_price': price,
               'confidence': 0.85,
               'expected_days_to_sale': 7
           }
   ```

4. **Interface feedbacku dla użytkownika**:
   - Możliwość oznaczenia "sprzedało się za szybko" (cena za niska)
   - Możliwość oznaczenia "nie sprzedaje się" (cena za wysoka)
   - Ręczne korekty z uzasadnieniem
   - Notatki o warunkach rynkowych

5. **Automatyczne dostosowania**:
   - Co tydzień analiza skuteczności
   - Propozycje zmian w regułach
   - A/B testing różnych strategii
   - Raport z rekomendacjami

### Faza 5: Integracje

1. **API do platformaopon.pl** - scraping cen
2. **Generator cen dla Allegro** (+10% do ceny bazowej)
3. **Generator cen dla Erli**
4. **System automatycznego aktualizowania cen**

### Faza 6: Interfejs użytkownika

1. **Dashboard z podglądem wyceny**
2. **Panel feedbacku** - oznaczanie skuteczności wycen
3. **Raporty efektywności** z rekomendacjami zmian
4. **Historia zmian** i ich wpływ na sprzedaż

### Faza 7: Optymalizacja i ML

1. **Analiza historyczna sprzedaży** - które wyceny działały najlepiej
2. **Model predykcyjny** optymalnej ceny
3. **A/B testing** różnych strategii cenowych
4. **Reinforcement learning** - ciągłe uczenie się z wyników

## 🎯 Priorytety implementacji (według Pareto 80/20)

1. **KRYTYCZNE (daje 80% wartości)**:
   - Kategoryzacja marek (premium/medium/budget)
   - Podstawowy algorytm marży z minimum 50 PLN
   - Uwzględnienie roku produkcji
   - Scraping cen z platformaopon.pl
   - **System zbierania feedbacku sprzedażowego**

2. **WAŻNE (kolejne 15%)**:
   - Dynamiczne dostosowanie do konkurencji
   - Rabaty ilościowe
   - Integracja z Allegro
   - **Automatyczne uczenie się z feedbacku**

3. **NICE TO HAVE (ostatnie 5%)**:
   - Zaawansowane ML/AI
   - Cross-platform arbitraż
   - Predykcja popytu
   - **Reinforcement learning**

## 🔄 Cykl doskonalenia (Feedback Loop)

```mermaid
graph TD
    A[Wycena początkowa] --> B[Wystawienie oferty]
    B --> C[Monitorowanie sprzedaży]
    C --> D{Analiza skuteczności}
    D -->|Sprzedane szybko| E[Zwiększ marżę +5%]
    D -->|Sprzedane wolno| F[Zmniejsz marżę -5%]
    D -->|Nie sprzedane| G[Analiza konkurencji]
    E --> H[Aktualizacja reguł]
    F --> H
    G --> H
    H --> I[Nowa wycena]
    I --> A
    H --> J[Trening modelu ML]
    J --> K[Ulepszone predykcje]
    K --> A
```

## 🚀 Następne kroki

1. Rozpocząć od implementacji modułu kategoryzacji marek
2. Stworzyć podstawowy algorytm wyceny z regułami minimalnymi
3. **Zaimplementować system zbierania feedbacku**
4. Zaimplementować scraper dla platformaopon.pl
5. **Stworzyć pierwszy model ML na podstawie feedbacku**
6. Przetestować na rzeczywistych danych z Excela
7. **Uruchomić cykl ciągłego doskonalenia**
8. Iteracyjnie udoskonalać na podstawie feedbacku

## 📈 Metryki sukcesu

- **Conversion rate**: >15% (zapytania -> sprzedaż)
- **Średni czas sprzedaży**: <14 dni
- **Średnia marża**: 80-120 PLN
- **Dokładność predykcji ceny**: >85%
- **ROI systemu**: zwrot inwestycji w 3 miesiące

---
Created by The Collective Borg.tools