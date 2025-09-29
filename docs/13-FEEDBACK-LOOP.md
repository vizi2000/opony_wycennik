# 13 - Feedback Loop & ML Pipeline

## Cel
Stworzyć warstwę, która zbiera wyniki sprzedaży oraz manualne uwagi, przelicza je na dane wejściowe dla algorytmów (MarginAdjuster, przyszły model ML) i utrzymuje historię do analizy trendów.

## Warstwy
1. **FeedbackAggregator** (`backend/app/services/feedback_loop.py`) – przechowuje w pamięci zdarzenia sprzedaży / feedback.
2. **FeedbackLoopService** – fasada do zasilania agregatora i pobierania `FeedbackSnapshot` lub danych treningowych.
3. **MarginAdjuster** – pobiera snapshot, by zaproponować korektę marży (opisany w `docs/12-MARGIN-ADJUSTMENT.md`).
4. **ML Training (stub)** – `generate_training_samples` dostarcza surowe rekordy do późniejszego modelu predykcyjnego.

## Klasy zdarzeń
- `SaleEvent`: lot_id, cena sprzedaży, marża, czas sprzedaży (dni), ilość, data sprzedaży.
- `ManualFeedback`: typ feedbacku (`sold_fast`, `sold_slow`, `manual_override`, `not_selling`) oraz opcjonalna marża, którą operator chce utrzymać.

## Agregacja
- Funkcja `summarise(lot_id, window_days=30)` oblicza średnią marżę i średni czas sprzedaży dla sprzedaży z ostatnich X dni.
- Manualne feedbacki typu `manual_override` ustawiają nowy próg minimalnej marży dla lotu.
- `generate_snapshot` → `FeedbackSnapshot`, gotowy do podania w `MarginAdjuster`.
- `generate_training_samples` → listy słowników dla pipeline’u ML (na dziś – surowe dane; docelowo wskazane jest podłączenie do `ml_training_samples`).

## Testy
`backend/tests/test_feedback_loop.py`:
- weryfikuje średnie marże/czasy,
- sprawdza aktualizację minimalnej marży przez manualny feedback,
- potwierdza działanie serwisu i generatora próbek.

## Integracja z bazą danych
Docelowo `FeedbackAggregator` powinien zostać zastąpiony zapytaniami do tabel:
- `sales_orders` – źródło `SaleEvent`;
- `pricing_feedback` / `pricing_feedback_summary` – manualne oznaczenia operatorów;
- `pricing_adjustments` – docelowe miejsce zapisu rekomendacji.

## Następne kroki
1. Podpiąć aggregator do realnych danych (ORM + zapytania).
2. Zapewnić harmonogram przyrostowy (np. job co 24h, generujący snapshoty dla wszystkich lotów).
3. Rozszerzyć `training_payload` o cechy (rok produkcji, sezon, konkurencja) i zapisywać dane do `ml_training_samples`.
4. Zaimplementować endpoint API pozwalający wyświetlać historię feedbacku i sugerowanych korekt.

---
Zobacz też: `docs/12-MARGIN-ADJUSTMENT.md` (adaptacja marż) oraz `docs/11-COMPETITOR-COMPARISON.md` (dane konkurencji).
