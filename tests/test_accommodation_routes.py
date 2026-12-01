"""Integration tests for Fair Housing & ADA accommodation FastAPI routes (v0.58.0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from api import accommodations, db_utils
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
    db_path = tmp_path / "test_acc_routes.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))
    monkeypatch.setattr(accommodations.webhooks, "dispatch_event", lambda *a, **kw: None)

    db_utils.create_application_logs()
    db_utils.create_session_labels()
    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    accommodations.init_accommodations_db()
    return TestClient(app)


def _first_tenant_and_unit() -> tuple[str, str]:
    conn = db_utils.get_db_connection()
    try:
        row = conn.execute("SELECT id, unit_id FROM tenants LIMIT 1").fetchone()
        assert row is not None
        return str(row["id"]), str(row["unit_id"])
    finally:
        conn.close()


def test_accommodation_crud_and_metrics_routes(client: TestClient) -> None:
    metrics_resp = client.get("/accommodations/metrics")
    assert metrics_resp.status_code == HTTP_OK
    assert metrics_resp.json()["total_requests"] == EXPECTED_SEEDED

    list_resp = client.get("/accommodations")
    assert list_resp.status_code == HTTP_OK
    assert list_resp.json()["total"] == EXPECTED_SEEDED

    tenant_id, unit_id = _first_tenant_and_unit()
    create_resp = client.post(
        "/accommodations",
        json={
            "unit_id": unit_id,
            "tenant_id": tenant_id,
            "title": "Large-Print Lease Renewal Packet",
            "request_kind": "reasonable_accommodation",
            "category": "communication_aid",
            "description": "Provide 18pt font lease renewal documents.",
        },
    )
    assert create_resp.status_code == HTTP_CREATED
    req_id = create_resp.json()["id"]

    get_resp = client.get(f"/accommodations/{req_id}")
    assert get_resp.status_code == HTTP_OK
    assert get_resp.json()["title"] == "Large-Print Lease Renewal Packet"

    patch_resp = client.patch(
        f"/accommodations/{req_id}",
        json={"status": "interactive_process", "interactive_notes": "Formatting documents"},
    )
    assert patch_resp.status_code == HTTP_OK
    assert patch_resp.json()["status"] == "interactive_process"

    assert client.get("/accommodations/acc_missing").status_code == HTTP_NOT_FOUND
    assert (
        client.patch("/accommodations/acc_missing", json={"status": "submitted"}).status_code
        == HTTP_NOT_FOUND
    )
    assert (
        client.post(
            "/accommodations",
            json={"unit_id": "unit_missing", "tenant_id": tenant_id, "title": "Invalid Unit"},
        ).status_code
        == HTTP_NOT_FOUND
    )


def test_accommodation_workflow_summary_and_session_routes(client: TestClient) -> None:
    tenant_id, unit_id = _first_tenant_and_unit()
    created = client.post(
        "/accommodations",
        json={
            "unit_id": unit_id,
            "tenant_id": tenant_id,
            "title": "Service Animal Documentation Review",
            "category": "assistance_animal",
        },
    ).json()
    req_id = created["id"]

    verif_req = client.post(
        f"/accommodations/{req_id}/request-verification",
        json={"verification_provider_type": "licensed_healthcare_provider"},
    )
    assert verif_req.status_code == HTTP_OK
    assert verif_req.json()["status"] == "verification_requested"

    verify_resp = client.post(
        f"/accommodations/{req_id}/verify",
        json={"verification_status": "verified", "interactive_notes": "Confirmed"},
    )
    assert verify_resp.status_code == HTTP_OK
    assert verify_resp.json()["verification_status"] == "verified"

    bad_complete = client.post(f"/accommodations/{req_id}/complete", json={})
    assert bad_complete.status_code == HTTP_BAD_REQUEST

    decision_resp = client.post(
        f"/accommodations/{req_id}/decision",
        json={"decision": "approved", "decision_notes": "Approved promptly"},
    )
    assert decision_resp.status_code == HTTP_OK
    assert decision_resp.json()["status"] == "approved"

    complete_resp = client.post(
        f"/accommodations/{req_id}/complete",
        json={"completion_notes": "Pet fee waived in ledger"},
    )
    assert complete_resp.status_code == HTTP_OK
    assert complete_resp.json()["status"] == "completed"

    t_summary = client.get(f"/tenants/{tenant_id}/accommodations/summary")
    assert t_summary.status_code == HTTP_OK
    assert t_summary.json()["tenant_id"] == tenant_id
    assert t_summary.json()["total_requests"] >= 1

    u_summary = client.get(f"/units/{unit_id}/accommodations/summary")
    assert u_summary.status_code == HTTP_OK
    assert u_summary.json()["unit_id"] == unit_id

    # 1-click session submission (unlinked fails 400, linked succeeds 201)
    unlinked = client.post(
        "/sessions/sess_unlinked/accommodations/submit",
        json={"title": "Unlinked Request"},
    )
    assert unlinked.status_code == HTTP_BAD_REQUEST

    db_utils.insert_application_logs(
        "sess_acc_01", "Need alarm strobe", "Checking ADA modification", "gpt-4o"
    )
    db_utils.link_session_tenant("sess_acc_01", tenant_id=tenant_id)
    linked = client.post(
        "/sessions/sess_acc_01/accommodations/submit",
        json={
            "title": "Audio/Visual Fire Alarm Strobe",
            "request_kind": "reasonable_modification",
            "category": "communication_aid",
        },
    )
    assert linked.status_code == HTTP_CREATED
    assert linked.json()["tenant_id"] == tenant_id
    assert linked.json()["unit_id"] == unit_id
