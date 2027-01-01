"""Integration tests for Pest Control & Compliance FastAPI routes (v0.62.0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from api import db_utils, pest_control
from api.main import app
from fastapi.testclient import TestClient

HTTP_OK = 200
HTTP_CREATED = 201
HTTP_BAD_REQUEST = 400
HTTP_NOT_FOUND = 404
EXPECTED_SEEDED = 3
EXPECTED_TREATMENT_COST = 240.0


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """FastAPI TestClient backed by an isolated SQLite DB with webhooks stubbed."""
    db_path = tmp_path / "test_pest_routes.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))
    monkeypatch.setattr(pest_control.webhooks, "dispatch_event", lambda *a, **kw: None)

    db_utils.create_application_logs()
    db_utils.create_session_labels()
    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    pest_control.init_pest_control_tables()
    return TestClient(app)


def test_list_and_metrics_routes(client: TestClient) -> None:
    res = client.get("/pest-control")
    assert res.status_code == HTTP_OK
    data = res.json()
    assert data["total"] == EXPECTED_SEEDED

    m_res = client.get("/pest-control/metrics")
    assert m_res.status_code == HTTP_OK
    assert m_res.json()["total_reports"] == EXPECTED_SEEDED


def test_crud_and_treatment_lifecycle_routes(client: TestClient) -> None:
    create_res = client.post(
        "/pest-control",
        json={
            "unit_id": "unit_701",
            "pest_type": "roaches",
            "severity": "high",
            "description": "Kitchen sightings near sink.",
            "reported_by": "Resident",
        },
    )
    assert create_res.status_code == HTTP_CREATED
    report_id = create_res.json()["id"]

    get_res = client.get(f"/pest-control/{report_id}")
    assert get_res.status_code == HTTP_OK
    assert get_res.json()["unit_id"] == "unit_701"

    patch_res = client.patch(
        f"/pest-control/{report_id}",
        json={"status": "scheduled", "entry_notice_sent": True},
    )
    assert patch_res.status_code == HTTP_OK
    assert patch_res.json()["status"] == "scheduled"

    treat_res = client.post(
        f"/pest-control/{report_id}/treatments",
        json={
            "method": "gel_bait",
            "product_used": "Advion",
            "area_treated": "Kitchen",
            "applied_by": "Apex",
            "re_entry_hours": 2,
            "cost": EXPECTED_TREATMENT_COST,
        },
    )
    assert treat_res.status_code == HTTP_OK
    assert treat_res.json()["total_treatment_cost"] == EXPECTED_TREATMENT_COST

    sum_res = client.get("/units/unit_701/pest-control/summary")
    assert sum_res.status_code == HTTP_OK
    assert sum_res.json()["total_treatment_cost"] == EXPECTED_TREATMENT_COST

    res_res = client.post(
        f"/pest-control/{report_id}/resolve",
        json={"resolution_notes": "All clear after inspection."},
    )
    assert res_res.status_code == HTTP_OK
    assert res_res.json()["status"] == "resolved"

    del_res = client.delete(f"/pest-control/{report_id}")
    assert del_res.status_code == HTTP_OK
    assert del_res.json()["deleted"] is True


def test_cancel_session_submit_and_errors(client: TestClient) -> None:
    sess_res = client.post(
        "/sessions/sess_pest_01/pest-control/submit",
        json={
            "unit_id": "unit_702",
            "pest_type": "ants",
            "severity": "low",
            "description": "Ants on patio door.",
        },
    )
    assert sess_res.status_code == HTTP_CREATED
    report_id = sess_res.json()["id"]
    assert sess_res.json()["session_id"] == "sess_pest_01"

    cancel_res = client.post(
        f"/pest-control/{report_id}/cancel",
        json={"reason": "Resolved by resident."},
    )
    assert cancel_res.status_code == HTTP_OK
    assert cancel_res.json()["status"] == "cancelled"

    bad_res = client.post("/pest-control", json={"unit_id": "unit_702", "pest_type": "yeti"})
    assert bad_res.status_code == HTTP_BAD_REQUEST

    miss_res = client.get("/pest-control/pst_missing")
    assert miss_res.status_code == HTTP_NOT_FOUND
