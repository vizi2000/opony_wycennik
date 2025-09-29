# 04 - Pricing Engine

## Cel
Algorytm wyceny musi przekształcić koszty zakupu, rocznik, ilość oraz dane konkurencji w sugerowane ceny sprzedaży dla różnych kanałów. Wymusza on minimalną marżę 50 PLN, dopasowuje marżę do kategorii marki i reaguje na ceny konkurentów (być o 1 PLN taniej, o ile to nie łamie minimalnej marży).

## Typy danych
- `PricingContext` – wejście: cena zakupu, kategoria (`TireBrandCategory`), rocznik, ilość, sezon i opcjonalnie ceny konkurencji.
- `PricingResult` – wyjście: ceny netto/brutto/Allegro, marża w PLN i % oraz informacja, czy zadziałał limit marży.
- `CompetitorOffer` – pojedyncza obserwacja konkurencyjnej ceny netto.

## Konfiguracja kategorii
| Kategoria (`TireBrandCategory`) | Min marża | Target marża | Max marża | Deprecjacja roczna | Rabaty ilościowe | Korekty sezonowe |
|---------------------------------|-----------|--------------|-----------|--------------------|------------------|------------------|
| premium                         | 50        | 135          | 170       | 8%                 | 2szt −3%, 4szt −5%, 8szt −8% | brak (1.00) |
| medium_tier1                    | 50        | 105          | 130       | 10%                | 2szt −3%, 4szt −5% | lato ×0.97 |
| medium_tier2                    | 50        | 85           | 110       | 12%                | 2szt −3%, 4szt −5% | lato ×0.95 |
| budget                          | 50        | 70           | 95        | 15%                | 2szt −3%, 4szt −5%, 8szt −10% | lato ×0.92, zima ×1.02 |

## Logika krok po kroku
1. **Bazowa marża** – wykorzystujemy `target_margin` z tabeli powyżej.
2. **Starzenie** – redukujemy marżę o `yearly_depreciation × wiek` (max 50% redukcji), następnie mnożymy przez korektę sezonową.
3. **Ilość** – stosujemy najlepszy rabat procentowy pasujący do ilości (komplety/pary).
4. **Minimum 50 PLN** – marża nie może spaść poniżej `min_margin`.
5. **Konkurencja** – jeśli mamy `CompetitorOffer`, próbujemy być tańsi o 1 PLN. Jeżeli cena konkurencji jest zbyt niska, wracamy do `min_margin` i oznaczamy to flagą `min_margin_enforced`.
6. **Sufit kategorii** – marża nie przekracza `max_margin`.
7. **Ceny kanałów** – `price_net = purchase + marża`, `price_gross = price_net × 1.23`, `price_allegro = price_gross × 1.10`.

## Implementacja
Plik źródłowy: `backend/app/services/pricing_engine.py`

```python
from app.services.pricing_engine import PricingContext, PricingEngine, CompetitorOffer
from app.services.brand_categorizer import TireBrandCategory

engine = PricingEngine()
ctx = PricingContext(
    purchase_price="200",
    tire_category=TireBrandCategory.PREMIUM,
    production_year=2024,
    quantity=4,
    competitor_offers=[CompetitorOffer(price_net="330")]
)

result = engine.calculate(ctx)
print(result.price_net)       # 328.25 PLN
print(result.margin_value)    # 128.25 PLN
```

## Testy
Scenariusze w pliku `backend/tests/test_pricing_engine.py` pokrywają:
- marżę dla nowej opony premium z kompletem 4 szt.
- obniżkę marży dla rocznika o 4 lata.
- dopasowanie do konkurencji bez łamania progu 50 PLN.
- wymuszenie minimalnej marży, gdy konkurencja jest zbyt tania.

## Dalsze kroki
- Dołączyć feedback `PricingResult` do tabel `pricing_results` oraz kanałów sprzedaży.
- Zintegrować sezonowe korekty z realnymi danymi sprzedażowymi.
- Rozbudować porównanie konkurencji o średnie ceny i liczbę ofert.
