from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class UploadRecord:
    upload_id: str
    filename: str
    status: str
    row_count: int = 0
    processed_rows: int = 0
    matched_rows: int = 0
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    results: List[dict] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)


class UploadManager:
    """Simple in-memory storage used for demo API implementation."""

    def __init__(self) -> None:
        self._records: Dict[str, UploadRecord] = {}

    def create(self, upload_id: str, filename: str) -> UploadRecord:
        record = UploadRecord(upload_id=upload_id, filename=filename, status="processing")
        self._records[upload_id] = record
        return record

    def set_completed(
        self,
        upload_id: str,
        results: List[dict],
        warnings: Optional[List[str]] = None,
        errors: Optional[List[str]] = None,
    ) -> UploadRecord:
        record = self._records[upload_id]
        record.status = "completed" if not errors else "error"
        record.results = results
        record.row_count = len(results)
        record.processed_rows = len(results)
        record.matched_rows = len([row for row in results if row.get("status") == "matched"])
        if warnings:
            record.warnings = warnings
        if errors:
            record.errors = errors
        return record

    def set_error(self, upload_id: str, errors: List[str]) -> UploadRecord:
        record = self._records[upload_id]
        record.status = "error"
        record.errors = errors
        return record

    def get(self, upload_id: str) -> Optional[UploadRecord]:
        return self._records.get(upload_id)


upload_manager = UploadManager()


__all__ = ["UploadRecord", "UploadManager", "upload_manager"]
