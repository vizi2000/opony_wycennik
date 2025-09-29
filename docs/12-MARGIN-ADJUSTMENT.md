# 12 - Adaptacyjne dostosowywanie marż

## Cel
Automatycznie reagować na wyniki sprzedaży i ceny konkurencji, zwiększając lub zmniejszając marże bez manualnej interwencji. Moduł `MarginAdjuster` koduje heurystyki z transkrypcji (minimum 50 PLN marży, szybkie/słabe rotacje, porównanie do platformaopon.pl).

## Wejścia
- **FeedbackSnapshot** – zagregowane dane z tabeli `pricing_feedback_summary`:
  - `average_margin`
  - `average_days_to_sell`
  - `sold_quantity`
  - `minimum_required_margin` (domyślnie 50 PLN)
- **CompetitorSummary** – wynik `CompetitorComparator` (min/avg/max cena konkurencji, liczba ofert).
- **current_margin** – aktualna marża (np. z `pricing_results.margin_value`).

## Heurystyki
1. Sprzedaż w ≤3 dni → zwiększ marżę o +5% (maksymalizujemy zysk przy mocnym popycie).
2. Sprzedaż w ≥21 dni → zmniejsz marżę o 7%, ale nigdy poniżej progu minimalnego.
3. Jeśli nasza cena netto (purchase + margin) jest o ≥10 PLN wyższa od najniższej konkurencji → obniż marżę o tyle, by zbliżyć się do konkurencji (z zachowaniem progu minimalnego).
4. W pozostałych przypadkach pozostaw marżę bez zmian (`keep_margin`).

## Implementacja
Plik: `backend/app/services/margin_adjuster.py`

```python
adjuster = MarginAdjuster()
feedback = FeedbackSnapshot.from_numbers(average_margin=100, average_days_to_sell=4, sold_quantity=6)
summary = await comparator.summarize_by_ean(ean)
recommendation = adjuster.suggest(current_margin=Decimal("105"), feedback=feedback, competitor_summary=summary)
```

Zwracany `MarginAdjustment` zawiera typ akcji (`increase_margin`, `decrease_margin`, `keep_margin`), wartość korekty i uzasadnienie.

## Testy
`backend/tests/test_margin_adjuster.py` pokrywa cztery scenariusze: szybka sprzedaż, wolna sprzedaż z progiem minimalnym, luka konkurencyjna oraz brak zmian.

## Integracja
- Wynik `MarginAdjustment` należy zapisać w `pricing_adjustments` oraz wykorzystać do aktualizacji `pricing_rules`/`pricing_profiles`.
- Przy kolejnym `pricing_run` marża powinna korzystać z nowej wartości.
- Dodatkowo można logować rekomendacje do audytu (`rule_trace`).

## Kolejne kroki
1. Zasilać `FeedbackSnapshot` danymi z pipeline’u sprzedażowego.
2. Rozszerzyć heurystykę o analizę trendów sezonowych (np. wzrost zapotrzebowania zimą).
3. Dodać API do manualnego zatwierdzania/odrzucania sugestii przez operatora.
