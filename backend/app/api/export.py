from __future__ import annotations

import csv
import io
from typing import List

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from ..utils.upload_manager import upload_manager

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/csv")
async def export_csv(upload_id: str = Query(..., description="Upload identifier")) -> StreamingResponse:
    record = upload_manager.get(upload_id)
    if not record:
        raise HTTPException(status_code=404, detail="Upload not found")

    output = io.StringIO()
    fieldnames = [
        "ean",
        "brand",
        "model",
        "size",
        "purchasePrice",
        "suggestedPrice",
        "margin",
        "marginPercent",
        "status",
        "reason",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for row in record.results:
        output_row = {}
        for key in fieldnames:
            value = row.get(key)
            if value is None:
                output_row[key] = ""
            else:
                output_row[key] = value
        writer.writerow(output_row)

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=export_{upload_id}.csv"},
    )


@router.get("/excel")
async def export_excel(upload_id: str = Query(..., description="Upload identifier")) -> StreamingResponse:
    raise HTTPException(status_code=501, detail="Excel export not implemented in demo API")
