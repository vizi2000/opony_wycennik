# 10 - Brand Categorization

## Cele
- Ujednolicenie nazw marek pochodzących z plików Excel, scraperów i ręcznych wpisów.
- Mapowanie marek do kategorii wyceny: **Premium**, **Medium** (II poziomy) oraz **Chińskie/Budżetowe**.
- Zapewnienie, że algorytm wyceny respektuje ranking marek z transkrypcji i nie miesza klas.

## Główne obiekty
- `TireBrandCategory` – enum kompatybilny ze słownikiem `tire_category_enum` w bazie danych.
- `BrandClassification` – wynik działania kategoryzatora (nazwa znormalizowana, kategoria, segment, confidence, źródło).
- `BrandCategorizer` – serwis łączący lookup w bazie danych, aliasy i heurystyki fallback.

## Klasyfikacja marek
| Segment biznesowy | Kategoria enuma      | Przykłady marek                           | Uwagi |
|-------------------|----------------------|-------------------------------------------|-------|
| premium           | premium              | Michelin, Continental, Goodyear, Dunlop, Pirelli, Bridgestone | Zawsze najwyższa marża, +3-5% nawet przy starszym roczniku |
| medium            | medium_tier1         | Hankook, Firestone, Kleber, Nokian, Vredestein | Popularne marki, ale nie traktujemy ich jak premium |
| medium            | medium_tier2         | Nexen, Kumho                               | W oczach klientów bliżej "chińczyków" |
| chinskie          | budget               | LingLong, Sailun, Goodride, wszystkie inne | Domyślna kategoria dla nieznanych marek |

> **Uwaga:** `segment` w `BrandClassification` zwraca jedną z wartości: `premium`, `medium`, `chinskie` – dokładnie to, czego potrzebuje silnik wyceny w kolejnych zadaniach.

## Źródła danych
1. **Baza danych** (`BrandCatalogInterface`) – jeśli marka została już wprowadzona i przypisana do kategorii/aliasu, korzystamy z tego wpisu (confidence 1.0).
2. **Alias map** – lista typowych literówek i wariantów nazw (confidence 0.8-0.9).
3. **Primary list** – twardo zakodowane marki z transkrypcji (confidence 0.95).
4. **Keyword hints** – lista fraz charakterystycznych dla marek budżetowych (confidence 0.6).
5. **Fallback** – wszystko inne trafia do kategorii `budget` (confidence 0.3).

## API serwisu
```python
from app.services.brand_categorizer import BrandCategorizer

categorizer = BrandCategorizer()
classification = categorizer.categorize("Michelin")

assert classification.category.value == "premium"
assert classification.segment == "premium"
assert classification.confidence == 0.95
```

### Integracja z bazą danych
W przyszłych krokach serwis powinien być zasilany repozytorium odczytującym tabele `brands` i `brand_aliases`. Wystarczy zaimplementować interfejs `BrandCatalogInterface`:
```python
class SqlAlchemyBrandCatalog(BrandCatalogInterface):
    def __init__(self, session: Session):
        self.session = session

    def get_category(self, normalized_name: str) -> Optional[str]:
        brand = (
            self.session.query(Brand)
            .filter(Brand.normalized_name == normalized_name)
            .first()
        )
        return brand.tire_category if brand else None

    def resolve_alias(self, normalized_name: str) -> Optional[str]:
        alias = (
            self.session.query(BrandAlias)
            .filter(BrandAlias.normalized_alias == normalized_name)
            .first()
        )
        return alias.brand.normalized_name if alias else None
```

## Wykorzystanie w pipeline
1. **Excel parser** (`upload_items`) dostarcza surową nazwę lub markę.
2. **BrandCategorizer** normalizuje i przypisuje kategorię.
3. Wynik trafia do tabeli `brands`/`brand_aliases` lub jest wykorzystany ad-hoc przy wycenie.
4. **Pricing Engine** używa `segment` do wyboru zestawu reguł marżowych.

## Testy (do dodania)
- Sprawdzenie klasyfikacji dla wszystkich marek premium/medium wymienionych w transkrypcji.
- Scenariusz aliasu (`"Michelin-" -> MICHELIN`).
- Fallback dla nieznanej marki (`"XYZ Tyre" -> budget`).
- Weryfikacja integracji z repozytorium bazodanowym (mock lub test integracyjny po wdrożeniu modeli ORM).

## Następne kroki
- Wypełnić tabele `brands`/`brand_aliases` w migracjach seedowych.
- Zintegrować parser plików oraz scraper z `BrandCategorizer`.
- Przygotować testy jednostkowe dla modułu (pytest + parametrized cases).
