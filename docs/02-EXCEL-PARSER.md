# 02 - Excel Parser

## Cel
Parsowanie plików Excel/CSV z danymi o oponach przesłanych przez użytkownika.
Walidacja, normalizacja i przygotowanie danych do dalszego przetwarzania.

## Obsługiwane Formaty
- Excel: .xlsx, .xls
- CSV: .csv (UTF-8, ISO-8859-1)
- Maksymalny rozmiar: 10MB
- Maksymalna liczba wierszy: 10,000

## Struktura Oczekiwana

### Wymagane Kolumny
1. **EAN** - kod kreskowy (13 cyfr)
2. **Nazwa** - nazwa produktu
3. **Ilość** - liczba sztuk
4. **Cena zakupu netto** - cena jednostkowa

### Opcjonalne Kolumny
- **Rozmiar** - np. "225/45R17"
- **Marka** - producent opony
- **Model** - model opony
- **Sezon** - letnia/zimowa/całoroczna
- **Rok produkcji** - np. 2022
- **DOT** - kod produkcji np. "3522"

## Implementacja

### backend/app/services/excel_parser.py

```python
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import re
from datetime import datetime

class ExcelParser:
    """Parser for Excel/CSV files with tire data"""

    # Column mappings (Polish/English variants)
    COLUMN_MAPPINGS = {
        'ean': ['ean', 'kod_ean', 'kod', 'barcode', 'kod_kreskowy'],
        'name': ['nazwa', 'name', 'produkt', 'product', 'opis'],
        'quantity': ['ilosc', 'quantity', 'sztuki', 'szt', 'liczba'],
        'price': ['cena', 'price', 'cena_zakupu', 'cena_netto', 'koszt'],
        'size': ['rozmiar', 'size', 'wymiar'],
        'brand': ['marka', 'brand', 'producent', 'manufacturer'],
        'model': ['model', 'typ'],
        'season': ['sezon', 'season'],
        'year': ['rok', 'year', 'rok_produkcji'],
        'dot': ['dot', 'kod_produkcji']
    }

    # Valid tire size pattern
    SIZE_PATTERN = re.compile(r'^(\d{3})/(\d{2})R(\d{2}(?:\.\d)?)$')

    # Valid EAN pattern (13 digits)
    EAN_PATTERN = re.compile(r'^\d{13}$')

    def __init__(self, max_rows: int = 10000):
        self.max_rows = max_rows
        self.errors = []
        self.warnings = []

    def parse_file(self, file_path: str) -> Tuple[List[Dict], List[str], List[str]]:
        """
        Parse Excel/CSV file and return normalized data

        Args:
            file_path: Path to the file

        Returns:
            Tuple of (data, errors, warnings)
        """
        self.errors = []
        self.warnings = []

        # Detect file type and read
        df = self._read_file(file_path)

        if df is None:
            return [], self.errors, self.warnings

        # Validate and normalize
        df = self._detect_columns(df)
        df = self._validate_data(df)
        df = self._normalize_data(df)

        # Convert to list of dicts
        data = df.to_dict('records')

        return data, self.errors, self.warnings

    def _read_file(self, file_path: str) -> Optional[pd.DataFrame]:
        """Read Excel or CSV file"""
        path = Path(file_path)

        if not path.exists():
            self.errors.append(f"File not found: {file_path}")
            return None

        # Check file size
        file_size = path.stat().st_size
        if file_size > 10 * 1024 * 1024:  # 10MB
            self.errors.append("File too large (max 10MB)")
            return None

        try:
            if path.suffix.lower() in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path, engine='openpyxl')
            elif path.suffix.lower() == '.csv':
                # Try different encodings
                for encoding in ['utf-8', 'iso-8859-1', 'windows-1250']:
                    try:
                        df = pd.read_csv(file_path, encoding=encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    self.errors.append("Could not detect file encoding")
                    return None
            else:
                self.errors.append(f"Unsupported file type: {path.suffix}")
                return None

            # Check row count
            if len(df) > self.max_rows:
                self.warnings.append(f"File has {len(df)} rows, processing only first {self.max_rows}")
                df = df.head(self.max_rows)

            return df

        except Exception as e:
            self.errors.append(f"Error reading file: {str(e)}")
            return None

    def _detect_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect and map column names"""
        df_normalized = pd.DataFrame()

        # Normalize column names (lowercase, strip spaces)
        df.columns = [str(col).lower().strip() for col in df.columns]

        # Map columns
        for target_col, possible_names in self.COLUMN_MAPPINGS.items():
            found = False
            for col_name in possible_names:
                if col_name in df.columns:
                    df_normalized[target_col] = df[col_name]
                    found = True
                    break

            if not found and target_col in ['ean', 'name', 'quantity', 'price']:
                self.errors.append(f"Required column not found: {target_col}")

        return df_normalized

    def _validate_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate data in each column"""

        # Check for required columns
        required = ['ean', 'name', 'quantity', 'price']
        missing = [col for col in required if col not in df.columns]
        if missing:
            self.errors.append(f"Missing required columns: {missing}")
            return pd.DataFrame()

        # Remove rows with missing required data
        initial_count = len(df)
        df = df.dropna(subset=required)
        if len(df) < initial_count:
            self.warnings.append(f"Removed {initial_count - len(df)} rows with missing data")

        # Validate EAN
        invalid_ean = []
        for idx, row in df.iterrows():
            ean = str(row['ean']).strip()
            if not self.EAN_PATTERN.match(ean):
                invalid_ean.append(idx)

        if invalid_ean:
            self.warnings.append(f"Found {len(invalid_ean)} rows with invalid EAN codes")
            df = df.drop(invalid_ean)

        # Validate quantity (must be positive integer)
        df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce')
        df = df[df['quantity'] > 0]

        # Validate price (must be positive)
        df['price'] = pd.to_numeric(df['price'], errors='coerce')
        df = df[df['price'] > 0]

        # Validate size format if present
        if 'size' in df.columns:
            df['size_valid'] = df['size'].apply(self._validate_size)
            invalid_sizes = df[~df['size_valid']]['size'].unique()
            if len(invalid_sizes) > 0:
                self.warnings.append(f"Invalid size format in {len(invalid_sizes)} entries")

        return df

    def _validate_size(self, size: str) -> bool:
        """Validate tire size format"""
        if pd.isna(size):
            return True
        return bool(self.SIZE_PATTERN.match(str(size).strip()))

    def _normalize_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize and clean data"""

        # Clean EAN codes
        df['ean'] = df['ean'].apply(lambda x: str(x).strip().zfill(13))

        # Clean text fields
        text_fields = ['name', 'brand', 'model']
        for field in text_fields:
            if field in df.columns:
                df[field] = df[field].apply(lambda x: str(x).strip() if pd.notna(x) else '')

        # Normalize season
        if 'season' in df.columns:
            season_map = {
                'letnia': 'summer',
                'letnie': 'summer',
                'summer': 'summer',
                'zimowa': 'winter',
                'zimowe': 'winter',
                'winter': 'winter',
                'całoroczna': 'all-season',
                'całoroczne': 'all-season',
                'all-season': 'all-season',
                'all season': 'all-season'
            }
            df['season'] = df['season'].apply(
                lambda x: season_map.get(str(x).lower().strip(), 'unknown') if pd.notna(x) else None
            )

        # Parse size into components
        if 'size' in df.columns:
            df[['width', 'profile', 'diameter']] = df['size'].apply(self._parse_size)

        # Round prices to 2 decimal places
        df['price'] = df['price'].round(2)

        # Convert quantity to integer
        df['quantity'] = df['quantity'].astype(int)

        return df

    def _parse_size(self, size: str) -> pd.Series:
        """Parse tire size into width, profile, diameter"""
        if pd.isna(size):
            return pd.Series([None, None, None])

        match = self.SIZE_PATTERN.match(str(size).strip())
        if match:
            width = int(match.group(1))
            profile = int(match.group(2))
            diameter = float(match.group(3))
            return pd.Series([width, profile, diameter])

        return pd.Series([None, None, None])


class ExcelValidator:
    """Additional validation utilities"""

    @staticmethod
    def validate_ean_checksum(ean: str) -> bool:
        """Validate EAN-13 checksum"""
        if len(ean) != 13 or not ean.isdigit():
            return False

        # Calculate checksum
        total = sum(int(ean[i]) * (3 if i % 2 else 1) for i in range(12))
        check_digit = (10 - (total % 10)) % 10

        return check_digit == int(ean[12])

    @staticmethod
    def parse_dot_code(dot: str) -> Optional[Dict]:
        """Parse DOT code to get production week and year"""
        if not dot or len(dot) < 4:
            return None

        # DOT format: WWYR (week week year)
        try:
            week = int(dot[:2])
            year = int(dot[2:4])

            # Convert 2-digit year to 4-digit
            if year < 70:
                year += 2000
            else:
                year += 1900

            if 1 <= week <= 53:
                return {'week': week, 'year': year}
        except ValueError:
            pass

        return None

    @staticmethod
    def estimate_tire_class(brand: str) -> str:
        """Estimate tire class based on brand"""
        brand_lower = str(brand).lower().strip()

        premium_brands = [
            'michelin', 'continental', 'bridgestone', 'goodyear',
            'pirelli', 'dunlop', 'nokian', 'yokohama'
        ]

        medium_brands = [
            'firestone', 'hankook', 'kumho', 'toyo', 'falken',
            'cooper', 'bfgoodrich', 'uniroyal', 'fulda'
        ]

        if any(b in brand_lower for b in premium_brands):
            return 'premium'
        elif any(b in brand_lower for b in medium_brands):
            return 'medium'
        else:
            return 'budget'


# Usage example
def process_upload(file_path: str, upload_id: int) -> Dict:
    """Process uploaded Excel file"""

    parser = ExcelParser()
    data, errors, warnings = parser.parse_file(file_path)

    if errors:
        return {
            'status': 'error',
            'errors': errors,
            'warnings': warnings,
            'data': []
        }

    # Additional validation
    validator = ExcelValidator()
    for item in data:
        # Validate EAN checksum
        if not validator.validate_ean_checksum(item.get('ean', '')):
            warnings.append(f"Invalid EAN checksum: {item.get('ean')}")

        # Parse DOT if present
        if 'dot' in item and item['dot']:
            dot_info = validator.parse_dot_code(item['dot'])
            if dot_info:
                item['production_week'] = dot_info['week']
                item['production_year'] = dot_info['year']

        # Estimate tire class if not provided
        if 'brand' in item and not item.get('tire_class'):
            item['tire_class'] = validator.estimate_tire_class(item['brand'])

    return {
        'status': 'success',
        'errors': errors,
        'warnings': warnings,
        'data': data,
        'row_count': len(data)
    }
```

## Error Handling

### Common Errors and Solutions

```python
ERROR_MESSAGES = {
    'FILE_TOO_LARGE': 'Plik jest za duży. Maksymalny rozmiar to 10MB.',
    'INVALID_FORMAT': 'Nieprawidłowy format pliku. Obsługiwane: Excel (.xlsx, .xls) i CSV (.csv)',
    'MISSING_COLUMNS': 'Brak wymaganych kolumn: EAN, Nazwa, Ilość, Cena',
    'NO_DATA': 'Plik nie zawiera danych',
    'ENCODING_ERROR': 'Nie można odczytać pliku. Sprawdź kodowanie.',
    'INVALID_EAN': 'Nieprawidłowy kod EAN (powinien mieć 13 cyfr)',
    'INVALID_PRICE': 'Nieprawidłowa cena (musi być liczbą dodatnią)',
    'INVALID_QUANTITY': 'Nieprawidłowa ilość (musi być liczbą całkowitą dodatnią)'
}

def format_error_response(error_code: str, details: str = None) -> Dict:
    """Format error response for API"""
    message = ERROR_MESSAGES.get(error_code, 'Nieznany błąd')
    if details:
        message += f": {details}"

    return {
        'error_code': error_code,
        'message': message,
        'timestamp': datetime.now().isoformat()
    }
```

## Testing

### Unit Tests

```python
import pytest
from app.services.excel_parser import ExcelParser, ExcelValidator

def test_ean_validation():
    validator = ExcelValidator()

    # Valid EAN
    assert validator.validate_ean_checksum("5901234123457")

    # Invalid EAN
    assert not validator.validate_ean_checksum("5901234123456")
    assert not validator.validate_ean_checksum("123")
    assert not validator.validate_ean_checksum("abcdefghijklm")

def test_size_parsing():
    parser = ExcelParser()

    # Valid sizes
    assert parser._validate_size("225/45R17")
    assert parser._validate_size("195/65R15")

    # Invalid sizes
    assert not parser._validate_size("225-45-17")
    assert not parser._validate_size("22545R17")

def test_dot_parsing():
    validator = ExcelValidator()

    # Valid DOT
    dot_info = validator.parse_dot_code("3522")
    assert dot_info['week'] == 35
    assert dot_info['year'] == 2022

    # Invalid DOT
    assert validator.parse_dot_code("abc") is None
```

---
Created by The Collective Borg.tools