"""Integration tests for Waste & Recycling Compliance FastAPI routes (v0.64.0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from api import db_utils, waste_compliance
from api.main import app
from fastapi.testclient import TestClient

HTTP_OK = 200
HTTP_CREATED = 201
HTTP_BAD_REQUEST = 400
HTTP_NOT_FOUND = 404
EXPECTED_SEEDED = 3
EXPECTED_FEE = 85.0
EXPECTED_FINE = 60.0


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """FastAPI TestClient backed by an isolated SQLite DB with webhooks stubbed."""
    db_path = tmp_path / "test_waste_routes.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))
    monkeypatch.setattr(waste_compliance.webhooks, "dispatch_event", lambda *a, **kw: None)

    db_utils.create_application_logs()
    db_utils.create_session_labels()
    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    waste_compliance.init_waste_tables()
    return TestClient(app)


def test_list_and_metrics_routes(client: TestClient) -> None:
    res = client.get("/waste")
    assert res.status_code == HTTP_OK
    assert res.json()["total"] == EXPECTED_SEEDED

    m_res = client.get("/waste/metrics")
    assert m_res.status_code == HTTP_OK
    assert m_res.json()["total_requests"] == EXPECTED_SEEDED


def test_crud_log_fine_complete_routes(client: TestClient) -> None:
    create_res = client.post(
        "/waste",
        json={
            "unit_id": "unit_901",
            "category": "illegal_dumping",
            "severity": "high",
            "description": "Mattress left beside compactor.",
        },
    )
    assert create_res.status_code == HTTP_CREATED
    req_id = create_res.json()["id"]

    assert client.get(f"/waste/{req_id}").status_code == HTTP_OK

    patch_res = client.patch(f"/waste/{req_id}", json={"hauler_name": "Metro Waste"})
    assert patch_res.status_code == HTTP_OK
    assert patch_res.json()["hauler_name"] == "Metro Waste"

    log_res = client.post(
        f"/waste/{req_id}/logs",
        json={"action_type": "hauling", "vendor_name": "Metro", "fee": EXPECTED_FEE},
    )
    assert log_res.status_code == HTTP_OK
    assert log_res.json()["total_disposal_fee"] == EXPECTED_FEE

    fine_res = client.post(
        f"/waste/{req_id}/fine",
        json={"fine_amount": EXPECTED_FINE, "notes": "Illegal dumping fine."},
    )
    assert fine_res.status_code == HTTP_OK
    assert fine_res.json()["fine_amount"] == EXPECTED_FINE

    sum_res = client.get("/units/unit_901/waste/summary")
    assert sum_res.status_code == HTTP_OK
    assert sum_res.json()["total_fines"] == EXPECTED_FINE

    comp_res = client.post(
        f"/waste/{req_id}/complete",
        json={"resolution_notes": "Removed and fined."},
    )
    assert comp_res.status_code == HTTP_OK
    assert comp_res.json()["status"] == "completed"

    del_res = client.delete(f"/waste/{req_id}")
    assert del_res.status_code == HTTP_OK
    assert del_res.json()["deleted"] is True


def test_cancel_session_submit_and_errors(client: TestClient) -> None:
    sess_res = client.post(
        "/sessions/sess_waste_01/waste/submit",
        json={
            "unit_id": "unit_902",
            "category": "bulk_pickup",
            "severity": "low",
            "description": "Bulk pickup for desk.",
        },
    )
    assert sess_res.status_code == HTTP_CREATED
    req_id = sess_res.json()["id"]
    assert sess_res.json()["session_id"] == "sess_waste_01"

    cancel_res = client.post(f"/waste/{req_id}/cancel", json={"reason": "Not needed."})
    assert cancel_res.status_code == HTTP_OK
    assert cancel_res.json()["status"] == "cancelled"

    bad_res = client.post("/waste", json={"unit_id": "unit_902", "category": "invalid"})
    assert bad_res.status_code == HTTP_BAD_REQUEST
    assert client.get("/waste/wst_missing").status_code == HTTP_NOT_FOUND
