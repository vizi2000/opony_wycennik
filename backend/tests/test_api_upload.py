import io
import csv

from fastapi.testclient import TestClient

from app.main import create_app
from app.utils.upload_manager import upload_manager


def _build_client() -> TestClient:
    app = create_app()
    return TestClient(app)


def _reset_upload_manager():
    upload_manager._records.clear()  # type: ignore[attr-defined]


def test_upload_csv_flow():
    _reset_upload_manager()
    client = _build_client()

    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=["EAN", "brand", "purchase_price", "model", "size"])
    writer.writeheader()
    writer.writerow({
        "EAN": "1234567890123",
        "brand": "Michelin",
        "purchase_price": "200",
        "model": "Pilot Sport",
        "size": "225/40R18",
    })

    response = client.post(
        "/api/v1/upload/",
        files={"file": ("tires.csv", csv_buffer.getvalue(), "text/csv")},
    )

    assert response.status_code == 200
    data = response.json()
    upload_id = data["upload_id"]
    assert data["row_count"] == 1

    status_resp = client.get(f"/api/v1/upload/{upload_id}/status")
    assert status_resp.status_code == 200
    status_payload = status_resp.json()
    assert status_payload["status"] == "completed"
    assert status_payload["processed_rows"] == 1

    results_resp = client.get(f"/api/v1/upload/{upload_id}/results")
    assert results_resp.status_code == 200
    results = results_resp.json()
    assert isinstance(results, list)
    assert results[0]["ean"] == "1234567890123"
    assert results[0]["reason"] is None

    export_resp = client.get(f"/api/v1/export/csv", params={"upload_id": upload_id})
    assert export_resp.status_code == 200
    assert export_resp.headers["content-type"].startswith("text/csv")


def test_upload_rejects_non_csv():
    _reset_upload_manager()
    client = _build_client()

    response = client.post(
        "/api/v1/upload/",
        files={"file": ("data.xlsx", b"fake", "application/vnd.ms-excel")},
    )

    assert response.status_code == 400


def test_upload_missing_ean_reports_reason():
    _reset_upload_manager()
    client = _build_client()

    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=["EAN", "brand", "purchase_price"])
    writer.writeheader()
    writer.writerow({"EAN": "", "brand": "Michelin", "purchase_price": "200"})

    response = client.post(
        "/api/v1/upload/",
        files={"file": ("tires.csv", csv_buffer.getvalue(), "text/csv")},
    )

    assert response.status_code == 200
    upload_id = response.json()["upload_id"]
    results = client.get(f"/api/v1/upload/{upload_id}/results").json()
    assert results[0]["status"] == "error"
    assert "Brak EAN" in results[0]["reason"]


def test_pricing_calculate_endpoint():
    client = _build_client()
    payload = {
        "ean": "9999999999999",
        "brand": "Michelin",
        "model": "Test",
        "size": "205/55R16",
        "purchase_price": 200,
        "production_year": 2024,
        "quantity": 4,
        "season": "winter",
    }

    response = client.post("/api/v1/pricing/calculate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["price_net"] > payload["purchase_price"]
    assert data["margin_value"] >= 50


def test_competitors_endpoint_returns_zero_offers():
    client = _build_client()
    response = client.get("/api/v1/competitors/1234567890123")
    assert response.status_code == 200
    data = response.json()
    assert data["offer_count"] == 0


def test_export_excel_not_implemented():
    _reset_upload_manager()
    client = _build_client()

    response = client.get("/api/v1/export/excel", params={"upload_id": "unknown"})
    assert response.status_code == 501
