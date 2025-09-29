# 07 - API Endpoints

## Cel
Udostępnić lekkie API (FastAPI) spinające dotychczasowe moduły: upload CSV, natychmiastowa wycena, eksport wyników oraz pomocnicze endpointy dla frontendu. Implementacja jest "demo" – dane trzymamy w pamięci procesu, dzięki czemu można szybko iterować na frontendzie i dalszych usługach.

## Konfiguracja
- Framework: **FastAPI**
- Middleware: CORS (domyślnie `allow_origins=['*']`)
- Prefiks: `/api/v1`
- Plik startowy: `backend/app/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import api_router

app = FastAPI(title="Wycennik Opon API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix="/api/v1")
```

## Upload i wycena (`/upload`)
| Metoda | Ścieżka | Opis |
|--------|--------|------|
| `POST` | `/upload/` | Przyjmuje pojedynczy plik **CSV** (UTF-8). Dla każdej poprawnej linii wykonuje kategoryzację marki i przelicza cenę (`PricingEngine`). Zwraca `upload_id`, status i liczbę przetworzonych wierszy. |
| `GET` | `/upload/{upload_id}/status` | Zwraca status przetwarzania – w implementacji demo przetwarzanie odbywa się synchronicznie, ale endpoint zachowany na przyszłość. |
| `GET` | `/upload/{upload_id}/results` | Lista pozycji wyceny w formacie zgodnym z frontendem (`PricingResultRow`), w tym pole `reason` opisujące powód braku wyceny (np. brak EAN). |

**Założenia / ograniczenia**
- Obsługujemy wyłącznie pliki CSV (bez nagłówków → błąd 400).
- Wymagane kolumny: `EAN`, `brand`, `purchase_price`. Pozostałe pola (`model`, `size`, `quantity`, `production_year`, `season`) są opcjonalne.
- Kategoryzacja marek wykorzystuje `BrandCategorizer`; dla nieznanych marek trafiamy do kategorii `budget`.
- Dane przechowywane są w pamięci (`UploadManager`). W docelowej implementacji należy podmienić na bazę danych + kolejkę.

## Eksport (`/export`)
| Metoda | Ścieżka | Opis |
|--------|--------|------|
| `GET` | `/export/csv?upload_id=` | Zwraca wygenerowany plik CSV (stream) z wynikami wyceny. |
| `GET` | `/export/excel?upload_id=` | Tymczasowo zwraca `501 Not Implemented` – przygotowany punkt rozszerzenia pod eksport XLSX. |

## Moduł wyceny (`/pricing`)
| Metoda | Ścieżka | Opis |
|--------|--------|------|
| `POST` | `/pricing/calculate` | Przelicza pojedynczą pozycję (body `PricingRequest`) i zwraca szczegóły (`PricingResponse`). |
| `POST` | `/pricing/run` | Stub – przyjmuje `{"upload_id": "..."}` i zwraca komunikat. W przyszłości powinien uruchamiać asynchroniczny batch dla danego uploadu. |

## Konkurencja (`/competitors`)
| Metoda | Ścieżka | Opis |
|--------|--------|------|
| `GET` | `/competitors/{ean}` | Zwraca podsumowanie ofert konkurencji. W wersji demo korzystamy ze stubu (brak realnych danych) i zwracamy `offer_count = 0`. |

> Docelowo `CompetitorComparator` powinien być zasilony realnym scraperem/ETL (zob. `docs/11-COMPETITOR-COMPARISON.md`).

## Schematy (`backend/app/schemas`)
- `upload.py` – Pydantic do odpowiedzi `UploadResponse`, `UploadStatus`, `PricingResultRow`.
- `pricing.py` – żądania/odpowiedzi modułu wyceny.
- `competitor.py` – agregat statystyk konkurencji.

## Testy i dalsze prace
- Brak środowiska Pythona → testy nie są uruchamiane lokalnie (należy dostarczyć interpreter + zależności `fastapi`, `uvicorn`, `pydantic`).
- Kolejny krok: podpiąć faktyczną warstwę persystencji, kolejkę do asynchronicznego przetwarzania oraz prawdziwe dane konkurencji.
