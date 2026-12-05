"""Integration tests for Resident Unit Transfers & Waitlist FastAPI routes (v0.59.0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from api import db_utils, unit_transfers
from api.main import app
from fastapi.testclient import TestClient

HTTP_OK = 200
HTTP_CREATED = 201
HTTP_BAD_REQUEST = 400
HTTP_NOT_FOUND = 404
EXPECTED_SEEDED = 2


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """FastAPI TestClient backed by an isolated SQLite DB with webhooks stubbed."""
    db_path = tmp_path / "test_xfr_routes.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))
    monkeypatch.setattr(unit_transfers.webhooks, "dispatch_event", lambda *a, **kw: None)

    db_utils.create_application_logs()
    db_utils.create_session_labels()
    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    unit_transfers.init_unit_transfers_db()
    return TestClient(app)


def _sample_tenant_and_units() -> tuple[str, str, str]:
    conn = db_utils.get_db_connection()
    try:
        t_row = conn.execute("SELECT id, unit_id FROM tenants LIMIT 1").fetchone()
        assert t_row is not None
        tenant_id, current_unit_id = str(t_row["id"]), str(t_row["unit_id"])
        other_u = conn.execute(
            "SELECT id FROM units WHERE id != ? LIMIT 1", (current_unit_id,)
        ).fetchone()
        assert other_u is not None
        return tenant_id, current_unit_id, str(other_u["id"])
    finally:
        conn.close()


def test_transfer_crud_and_metrics_routes(client: TestClient) -> None:
    metrics_resp = client.get("/transfers/metrics")
    assert metrics_resp.status_code == HTTP_OK
    assert metrics_resp.json()["total_requests"] == EXPECTED_SEEDED

    list_resp = client.get("/transfers")
    assert list_resp.status_code == HTTP_OK
    assert list_resp.json()["total"] == EXPECTED_SEEDED

    tenant_id, current_unit_id, _ = _sample_tenant_and_units()
    create_resp = client.post(
        "/transfers",
        json={
            "tenant_id": tenant_id,
            "current_unit_id": current_unit_id,
            "desired_bedrooms": 2,
            "transfer_reason": "upgrade",
            "waitlist_priority": "renewal_loyalty",
            "current_rent": 2200.0,
            "target_rent": 2700.0,
        },
    )
    assert create_resp.status_code == HTTP_CREATED
    req_id = create_resp.json()["id"]
    assert create_resp.json()["status"] == "waitlisted"

    get_resp = client.get(f"/transfers/{req_id}")
    assert get_resp.status_code == HTTP_OK
    assert get_resp.json()["id"] == req_id

    patch_resp = client.patch(
        f"/transfers/{req_id}",
        json={"fee_waived": True, "notes": "Loyalty transfer fee waived"},
    )
    assert patch_resp.status_code == HTTP_OK
    assert patch_resp.json()["fee_waived"] is True

    assert client.get("/transfers/xfr_missing").status_code == HTTP_NOT_FOUND
    assert (
        client.patch("/transfers/xfr_missing", json={"fee_waived": True}).status_code
        == HTTP_NOT_FOUND
    )
    assert (
        client.post(
            "/transfers",
            json={"tenant_id": "tenant_missing", "current_unit_id": current_unit_id},
        ).status_code
        == HTTP_NOT_FOUND
    )


def test_transfer_workflow_summary_and_session_routes(client: TestClient) -> None:
    tenant_id, current_unit_id, target_unit_id = _sample_tenant_and_units()
    created = client.post(
        "/transfers",
        json={
            "tenant_id": tenant_id,
            "current_unit_id": current_unit_id,
            "desired_bedrooms": 2,
            "transfer_reason": "upgrade",
        },
    ).json()
    req_id = created["id"]

    offer_resp = client.post(
        f"/transfers/{req_id}/offer-unit",
        json={"target_unit_id": target_unit_id, "target_rent": 2650.0},
    )
    assert offer_resp.status_code == HTTP_OK
    assert offer_resp.json()["status"] == "unit_offered"

    accept_resp = client.post(
        f"/transfers/{req_id}/respond-offer",
        json={"accepted": True, "notes": "Resident accepted unit offer"},
    )
    assert accept_resp.status_code == HTTP_OK
    assert accept_resp.json()["status"] == "offer_accepted"

    insp_resp = client.post(
        f"/transfers/{req_id}/inspection",
        json={"inspection_status": "passed", "notes": "Walkthrough passed"},
    )
    assert insp_resp.status_code == HTTP_OK
    assert insp_resp.json()["status"] == "approved"

    comp_resp = client.post(
        f"/transfers/{req_id}/complete",
        json={"waive_fee": False, "notes": "Move completed"},
    )
    assert comp_resp.status_code == HTTP_OK
    assert comp_resp.json()["status"] == "completed"

    t_summary = client.get(f"/tenants/{tenant_id}/transfers/summary")
    assert t_summary.status_code == HTTP_OK
    assert t_summary.json()["tenant_id"] == tenant_id
    assert t_summary.json()["completed_requests"] >= 1

    u_summary = client.get(f"/units/{target_unit_id}/transfers/summary")
    assert u_summary.status_code == HTTP_OK
    assert u_summary.json()["unit_id"] == target_unit_id

    # 1-click session submission
    unlinked = client.post(
        "/sessions/sess_xfr_unlinked/transfers/submit",
        json={"desired_bedrooms": 2, "transfer_reason": "upgrade"},
    )
    assert unlinked.status_code == HTTP_BAD_REQUEST

    db_utils.insert_application_logs(
        "sess_xfr_01", "Want 2BR unit", "Adding you to internal waitlist", "gpt-4o"
    )
    db_utils.link_session_tenant("sess_xfr_01", tenant_id=tenant_id)
    linked = client.post(
        "/sessions/sess_xfr_01/transfers/submit",
        json={"desired_bedrooms": 2, "transfer_reason": "upgrade"},
    )
    assert linked.status_code == HTTP_CREATED
    assert linked.json()["tenant_id"] == tenant_id
    assert linked.json()["current_unit_id"] == current_unit_id
