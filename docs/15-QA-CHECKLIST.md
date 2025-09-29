# 15 - QA Checklist & Manual Verification

## Scenariusze E2E (demo)
1. **Upload CSV → Wyniki**
   - `curl -F "file=@fixtures/sample.csv" http://localhost:8000/api/v1/upload/`
   - Sprawdź `/upload/{id}/status` oraz `/upload/{id}/results`.
2. **Pricing API**
   - `POST /pricing/calculate` z przykładową oponą (premium/medium/budget) i zweryfikuj marże (≥50 PLN).
3. **Margin Adjustment**
   - Zainicjuj `FeedbackSnapshot` dla szybkiej i wolnej sprzedaży, sprawdź rekomendacje (`increase_margin`/`decrease_margin`).
4. **Channel Publishing**
   - Dla wygenerowanego `PricingResult` użyj `ChannelPublisher` i zweryfikuj ceny Allegro/Erli/platformaopon.
5. **Competitor Summary**
   - `GET /competitors/{ean}` powinien zwrócić `offer_count=0` (stub) – docelowo zastąpić scraperem.

## Testy automatyczne
- `pytest backend/tests` (wymaga Pythona 3.11+, zainstalowanych zależności z `backend/requirements.txt`).
- Najważniejsze moduły:
  - `test_pricing_engine.py`
  - `test_margin_adjuster.py`
  - `test_channel_publisher.py`
  - `test_feedback_loop.py`
  - `test_api_upload.py`
  - `test_integration_pipeline.py`

## Kontrola jakości danych
- Sample CSV powinien zawierać kolumny: `EAN`, `brand`, `purchase_price` (wymagane), opcjonalnie `model`, `size`, `production_year`, `quantity`, `season`.
- Minimalna marża 50 PLN – w przypadku naruszenia API powinno zwrócić błąd lub wymusić próg.

## Braki funkcjonalne do monitorowania
- Brak trwałej bazy danych (in-memory).
- Brak realnego scraper/analityki konkurencji.
- Brak eksportu Excel.
- Brak asynchronicznego pipeline’u (kolejki) i autentykacji API.

## Po wdrożeniu (TODO)
- Dodać monitoring błędów (Sentry/ELK).
- Zintegrować logowanie audytu (`pricing_adjustments`, `channel_listings`).
- Przygotować dashboard (Grafana/Metabase) dla metryk: liczba uploadów, średnia marża, czas sprzedaży.
