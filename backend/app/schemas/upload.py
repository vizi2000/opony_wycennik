from __future__ import annotations

from typing import List, Optional
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field


class PricingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


class UploadResponse(BaseModel):
    upload_id: str = Field(..., alias="upload_id")
    status: PricingStatus
    row_count: Optional[int] = None
    warnings: Optional[List[str]] = None
    errors: Optional[List[str]] = None

    class Config:
        allow_population_by_field_name = True


class UploadStatus(BaseModel):
    upload_id: str
    status: PricingStatus
    processed_rows: int
    total_rows: int
    matched_rows: int
    warnings: Optional[List[str]] = None
    errors: Optional[List[str]] = None
    created_at: Optional[datetime] = None


class PricingResultRow(BaseModel):
    ean: str
    brand: str
    model: str
    size: str
    purchasePrice: Optional[float] = None
    suggestedPrice: Optional[float] = None
    margin: Optional[float] = None
    marginPercent: Optional[float] = None
    status: str
    competitiveScore: Optional[float] = None
    reason: Optional[str] = None


class UploadResults(BaseModel):
    items: List[PricingResultRow]


__all__ = [
    "PricingStatus",
    "UploadResponse",
    "UploadStatus",
    "PricingResultRow",
    "UploadResults",
]
