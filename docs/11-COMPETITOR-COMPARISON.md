# 11 - Porównanie cen z platformaopon.pl

## Cel
Zapewnienie modułu, który pobiera aktualne oferty konkurencji z platformaopon.pl, buforuje wyniki i udostępnia zwięzłe statystyki (min/średnia/max) na potrzeby silnika wyceny.

## Warstwy
1. **PlatformaOponClient** – asynchroniczny klient HTTP (httpx) obsługujący rate limiting i parsowanie JSON/HTML.
2. **PlatformaOponService** – fasada z cache TTL i retry, gotowa do wstrzyknięcia w FastAPI.
3. **CompetitorComparator** – generuje podsumowanie (`CompetitorSummary`) dla danego EAN-u i opcjonalnej ceny targetowej.

## API modułu
```python
from app.services.competitor_comparator import CompetitorComparator

comparator = CompetitorComparator()
summary = await comparator.summarize_by_ean("1234567890123", target_price=Decimal("299"))

if summary:
    print(summary.min_price)
    print(summary.price_difference)
```

### `CompetitorSummary`
- `offer_count` – liczba ofert.
- `min_price`, `avg_price`, `max_price` – wartości netto.
- `best_offer` – obiekt `PlatformaOponOffer` z najniższą ceną.
- `price_difference` – `target_price - min_price` (jeśli przekazano target).

## Cache i retry
- Cache TTL domyślnie 15 minut (`AsyncTTLCache`).
- Retry z eksponencjalnym backoffem (1.5s, 3 próby).
- Klient honoruje limit ~1 request na 1.5 sekundy.

## Integracja z pricing engine
1. `PricingEngine.calculate()` może pobrać `summary` i porównać `summary.min_price` z proponowaną ceną.
2. `price_difference` dodatnia → jesteśmy drożsi od konkurencji, można zmniejszyć marżę.
3. W kolejnych iteracjach dane trafiają do `competitor_offers` / `pricing_results` w bazie.

## Testy
`backend/tests/test_competitor_comparator.py` wykorzystuje mock `PlatformaOponService`, aby potwierdzić, że moduł poprawnie liczy statystyki i że brak danych zwraca `None`.

## Następne kroki
- Zaimplementować persistencję wyników w tabeli `competitor_offers`.
- Rozbudować parser HTML o dodatkowe pola (czas dostawy, koszt wysyłki). 
- Wpiąć mechanizm do harmonogramu, aby cyklicznie aktualizować dane konkurencji dla popularnych EAN-ów.
