# 14 - Publikacja cen na kanałach sprzedaży

## Cel
Zbudować warstwę, która z wygenerowanych wyników wyceny (`PricingResult`) przygotuje payload dla poszczególnych platform sprzedażowych (platformaopon, Allegro, Erli). Dzięki temu możemy wykonać jedno przeliczenie ceny, a następnie łatwo wypchnąć ją na wiele marketplace’ów.

## Komponent
`backend/app/services/channel_publisher.py`

- `MarketplaceConfig` – konfiguruje prowizję, typ ceny (netto/brutto), krok zaokrągleń, dodatkową marżę kanałową.
- `ChannelPublisher` – posiada domyślne konfiguracje dla trzech kanałów i udostępnia metodę `build_payload(channel, pricing_result)`.

```python
publisher = ChannelPublisher()
pricing_result = PricingResult(...)
payload = publisher.build_payload("allegro", pricing_result)
```

### Założenia domyślne
| Kanał         | Prowizja | Dodatkowa marża | Wymaga ceny brutto | Zaokrąglenie |
|---------------|----------|-----------------|--------------------|--------------|
| platformaopon | 0%       | 0 PLN           | NIE (pracujemy na netto) | 1 PLN |
| allegro       | 10%      | +5 PLN          | TAK                 | 1 PLN |
| erli          | 8%       | 0 PLN           | TAK                 | 1 PLN |

## Testy
`backend/tests/test_channel_publisher.py` pokrywa scenariusze dla platformaopon, Allegro oraz obsługę kanału nieznanego.

## Integracja
- Payload może zostać użyty w modułach eksportu (`channel_listings`) i schedulerach publikacji.
- W `pricing_results` warto zapisywać wygenerowane ceny kanałowe i ID wystawień.
- Dodatkowe kanały można skonfigurować przez przekazanie własnego słownika `configs` do `ChannelPublisher`.

## Następne kroki
1. Podpiąć realne API Allegro/Erli (REST) lub eksport plików CSV/JSON.
2. Utrzymywać historię zmian cen w `channel_price_history`.
3. Dodać obsługę zaokrągleń specyficznych dla walut / minimalnych kroków cenowych.
