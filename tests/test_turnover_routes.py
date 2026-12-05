"""Integration tests for Unit Turnovers & Make-Ready FastAPI routes (v0.60.0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from api import db_utils, turnovers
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
    db_path = tmp_path / "test_trn_routes.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))
    monkeypatch.setattr(turnovers.webhooks, "dispatch_event", lambda *a, **kw: None)

    db_utils.create_application_logs()
    db_utils.create_session_labels()
    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    turnovers.init_turnovers_db()
    return TestClient(app)


def _sample_unit_and_tenant() -> tuple[str, str]:
    conn = db_utils.get_db_connection()
    try:
        t_row = conn.execute("SELECT id, unit_id FROM tenants LIMIT 1").fetchone()
        assert t_row is not None
        return str(t_row["unit_id"]), str(t_row["id"])
    finally:
        conn.close()


def test_turnover_crud_and_workflow_routes(client: TestClient) -> None:
    unit_id, tenant_id = _sample_unit_and_tenant()

    list_resp = client.get("/turnovers")
    assert list_resp.status_code == HTTP_OK
    assert list_resp.json()["total"] >= EXPECTED_SEEDED

    create_resp = client.post(
        "/turnovers",
        json={
            "unit_id": unit_id,
            "turnover_reason": "lease_end",
            "outgoing_tenant_id": tenant_id,
            "notes": "API route turn",
            "auto_populate_tasks": False,
        },
    )
    assert create_resp.status_code == HTTP_CREATED
    trn_id = create_resp.json()["id"]

    get_resp = client.get(f"/turnovers/{trn_id}")
    assert get_resp.status_code == HTTP_OK
    assert get_resp.json()["unit_id"] == unit_id

    patch_resp = client.patch(f"/turnovers/{trn_id}", json={"status": "vacated"})
    assert patch_resp.status_code == HTTP_OK
    assert patch_resp.json()["status"] == "vacated"

    add_task = client.post(
        f"/turnovers/{trn_id}/tasks",
        json={
            "title": "Deep clean",
            "trade": "cleaning",
            "assigned_vendor": "Sparkle Pro",
            "estimated_cost": 200.0,
        },
    )
    assert add_task.status_code == HTTP_CREATED
    task_id = add_task.json()["id"]

    upd_task = client.patch(
        f"/turnovers/{trn_id}/tasks/{task_id}",
        json={"status": "completed", "actual_cost": 190.0},
    )
    assert upd_task.status_code == HTTP_OK
    assert upd_task.json()["status"] == "completed"

    qc_resp = client.post(
        f"/turnovers/{trn_id}/qc",
        json={"qc_status": "passed", "qc_inspector": "Alex", "qc_notes": "Clean"},
    )
    assert qc_resp.status_code == HTTP_OK
    assert qc_resp.json()["status"] == "rent_ready"

    occ_resp = client.post(
        f"/turnovers/{trn_id}/mark-occupied",
        json={"incoming_tenant_id": tenant_id, "notes": "Moved in"},
    )
    assert occ_resp.status_code == HTTP_OK
    assert occ_resp.json()["status"] == "occupied"

    summary_resp = client.get(f"/units/{unit_id}/turnovers/summary")
    assert summary_resp.status_code == HTTP_OK
    assert summary_resp.json()["total_turnovers"] >= 1

    metrics_resp = client.get("/turnovers/metrics")
    assert metrics_resp.status_code == HTTP_OK
    assert metrics_resp.json()["occupied_count"] >= 1

    del_resp = client.delete(f"/turnovers/{trn_id}")
    assert del_resp.status_code == HTTP_OK
    assert client.get(f"/turnovers/{trn_id}").status_code == HTTP_NOT_FOUND


def test_session_submit_turnover_and_error_paths(client: TestClient) -> None:
    _, tenant_id = _sample_unit_and_tenant()

    bad_sess = client.post("/sessions/unlinked_sess/turnovers/submit", json={})
    assert bad_sess.status_code == HTTP_BAD_REQUEST

    db_utils.link_session_tenant("sess_trn_01", tenant_id)
    ok_sess = client.post(
        "/sessions/sess_trn_01/turnovers/submit",
        json={"turnover_reason": "unit_transfer", "notes": "1-click session turn"},
    )
    assert ok_sess.status_code == HTTP_CREATED
    assert ok_sess.json()["outgoing_tenant_id"] == tenant_id

    assert client.get("/turnovers/trn_missing").status_code == HTTP_NOT_FOUND
    assert (
        client.post(
            "/turnovers/trn_missing/qc",
            json={"qc_status": "passed"},
        ).status_code
        == HTTP_NOT_FOUND
    )
    assert (
        client.post(
            "/turnovers",
            json={"unit_id": "unit_missing"},
        ).status_code
        == HTTP_NOT_FOUND
    )
    assert client.get("/turnovers", params={"status": "invalid"}).status_code == HTTP_BAD_REQUEST
