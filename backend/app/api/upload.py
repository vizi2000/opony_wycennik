from __future__ import annotations

import csv
import io
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..schemas.upload import PricingResultRow, PricingStatus, UploadResponse, UploadStatus
from ..services.brand_categorizer import BrandCategorizer, TireBrandCategory
from ..services.pricing_engine import PricingContext, PricingEngine
from ..utils.identifiers import generate_upload_id
from ..utils.upload_manager import upload_manager

router = APIRouter(prefix="/upload", tags=["upload"])

categorizer = BrandCategorizer()
pricing_engine = PricingEngine()


def _parse_decimal(value: Optional[str]) -> Optional[Decimal]:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    value = value.replace(",", ".")
    try:
        return Decimal(value)
    except Exception:
        return None


@router.post("/", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)) -> UploadResponse:
    extension = Path(file.filename).suffix.lower()
    if extension != ".csv":
        raise HTTPException(status_code=400, detail="Only CSV uploads are supported in this demo implementation")

    raw_content = await file.read()
    if not raw_content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    text_stream = io.StringIO(raw_content.decode("utf-8-sig", errors="ignore"))
    reader = csv.DictReader(text_stream)

    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV file has no header row")

    upload_id = generate_upload_id()
    upload_manager.create(upload_id, file.filename)

    results: List[dict] = []
    warnings: List[str] = []

    for index, row in enumerate(reader, start=1):
        ean = (row.get("EAN") or row.get("ean") or "").strip()
        brand_name = (row.get("brand") or row.get("Brand") or row.get("marka") or "").strip()
        model = (row.get("model") or row.get("Model") or row.get("name") or "").strip()
        size = (row.get("size") or row.get("Size") or row.get("rozmiar") or "").strip()
        purchase_price = _parse_decimal(row.get("purchase_price") or row.get("price") or row.get("Cena zakupu"))
        quantity_str = row.get("quantity") or row.get("qty") or row.get("Ilość")
        production_year_str = row.get("production_year") or row.get("Rok")
        season = (row.get("season") or row.get("Sezon") or "").strip().lower() or None

        missing_reasons = []
        if not ean:
            missing_reasons.append("Brak EAN")
        if not brand_name:
            missing_reasons.append("Brak marki")
        if purchase_price is None:
            missing_reasons.append("Brak ceny zakupu")

        if missing_reasons:
            reason_text = "; ".join(missing_reasons)
            warnings.append(f"Row {index}: {reason_text}")
            results.append(
                {
                    "ean": ean or "",
                    "brand": brand_name or "",
                    "model": model or "",
                    "size": size or "",
                    "purchasePrice": float(purchase_price) if purchase_price is not None else None,
                    "suggestedPrice": None,
                    "margin": None,
                    "marginPercent": None,
                    "status": "error",
                    "competitiveScore": None,
                    "reason": reason_text,
                }
            )
            continue

        try:
            classification = categorizer.categorize(brand_name)
        except ValueError:
            classification = BrandCategorizer().categorize(brand_name)

        production_year = None
        if production_year_str:
            try:
                production_year = int(production_year_str)
            except ValueError:
                warnings.append(f"Row {index}: invalid production year '{production_year_str}', using current year")
        if production_year is None:
            production_year = datetime.utcnow().year

        quantity = 1
        if quantity_str:
            try:
                quantity = max(int(quantity_str), 1)
            except ValueError:
                warnings.append(f"Row {index}: invalid quantity '{quantity_str}', defaulting to 1")
                quantity = 1

        context = PricingContext(
            purchase_price=purchase_price,
            tire_category=TireBrandCategory(classification.category.value),
            production_year=production_year,
            quantity=quantity,
            season=season,
        )
        pricing_result = pricing_engine.calculate(context)

        results.append(
            {
                "ean": ean,
                "brand": brand_name,
                "model": model or "",
                "size": size or "",
                "purchasePrice": float(purchase_price),
                "suggestedPrice": float(pricing_result.price_net),
                "margin": float(pricing_result.margin_value),
                "marginPercent": float(pricing_result.margin_percent),
                "status": "matched",
                "competitiveScore": None,
                "reason": None,
            }
        )

    has_valid = any(row.get("status") == "matched" for row in results)
    errors = None if has_valid else ["No rows could be priced"]
    upload_manager.set_completed(upload_id, results, warnings=warnings, errors=errors)

    return UploadResponse(
        upload_id=upload_id,
        status=PricingStatus.COMPLETED if not errors else PricingStatus.ERROR,
        row_count=len(results),
        warnings=warnings or None,
        errors=errors,
    )


@router.get("/{upload_id}/status", response_model=UploadStatus)
async def get_upload_status(upload_id: str) -> UploadStatus:
    record = upload_manager.get(upload_id)
    if not record:
        raise HTTPException(status_code=404, detail="Upload not found")

    return UploadStatus(
        upload_id=record.upload_id,
        status=PricingStatus(record.status),
        processed_rows=record.processed_rows,
        total_rows=record.row_count,
        matched_rows=record.matched_rows,
        warnings=record.warnings or None,
        errors=record.errors or None,
        created_at=record.created_at,
    )


@router.get("/{upload_id}/results", response_model=List[PricingResultRow])
async def get_upload_results(upload_id: str) -> List[PricingResultRow]:
    record = upload_manager.get(upload_id)
    if not record:
        raise HTTPException(status_code=404, detail="Upload not found")

    return [PricingResultRow(**row) for row in record.results]
