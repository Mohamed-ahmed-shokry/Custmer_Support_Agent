"""Integration tests for Appliance & Asset Warranty FastAPI routes (v0.61.0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from api import assets, db_utils
from api.main import app
from fastapi.testclient import TestClient

HTTP_OK = 200
HTTP_CREATED = 201
HTTP_BAD_REQUEST = 400
HTTP_NOT_FOUND = 404
EXPECTED_SEEDED = 3
EXPECTED_SERVICE_COST = 420.0


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """FastAPI TestClient backed by an isolated SQLite DB with webhooks stubbed."""
    db_path = tmp_path / "test_asset_routes.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))
    monkeypatch.setattr(assets.webhooks, "dispatch_event", lambda *a, **kw: None)

    db_utils.create_application_logs()
    db_utils.create_session_labels()
    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    assets.init_assets_tables()
    return TestClient(app)


def _sample_unit_and_tenant() -> tuple[str, str]:
    conn = db_utils.get_db_connection()
    try:
        t_row = conn.execute("SELECT id, unit_id FROM tenants LIMIT 1").fetchone()
        assert t_row is not None
        return str(t_row["unit_id"]), str(t_row["id"])
    finally:
        conn.close()


def test_asset_crud_and_metrics_routes(client: TestClient) -> None:
    resp = client.get("/assets")
    assert resp.status_code == HTTP_OK
    assert resp.json()["total"] == EXPECTED_SEEDED

    metrics_resp = client.get("/assets/metrics")
    assert metrics_resp.status_code == HTTP_OK
    assert metrics_resp.json()["total_assets"] == EXPECTED_SEEDED

    create_resp = client.post(
        "/assets",
        json={
            "unit_id": "unit_7a",
            "name": "Electric Range",
            "category": "oven_range",
            "manufacturer": "GE",
            "purchase_price": 800.0,
            "condition": "good",
        },
    )
    assert create_resp.status_code == HTTP_CREATED
    asset_id = create_resp.json()["id"]

    get_resp = client.get(f"/assets/{asset_id}")
    assert get_resp.status_code == HTTP_OK
    assert get_resp.json()["name"] == "Electric Range"

    patch_resp = client.patch(f"/assets/{asset_id}", json={"notes": "Burner checked"})
    assert patch_resp.status_code == HTTP_OK
    assert patch_resp.json()["notes"] == "Burner checked"

    log_resp = client.post(
        f"/assets/{asset_id}/service-logs",
        json={
            "service_type": "repair",
            "vendor_name": "Apex Appliance",
            "cost": EXPECTED_SERVICE_COST,
            "description": "Replaced heating element",
            "new_condition": "needs_repair",
        },
    )
    assert log_resp.status_code == HTTP_CREATED
    assert log_resp.json()["total_repair_cost"] == EXPECTED_SERVICE_COST
    assert log_resp.json()["recommend_replace"] is True

    summary_resp = client.get("/units/unit_7a/assets/summary")
    assert summary_resp.status_code == HTTP_OK
    assert summary_resp.json()["replacement_candidates"] == 1

    decomm_resp = client.post(
        f"/assets/{asset_id}/decommission",
        json={"reason": "Replaced with induction range"},
    )
    assert decomm_resp.status_code == HTTP_OK
    assert decomm_resp.json()["condition"] == "decommissioned"

    del_resp = client.delete(f"/assets/{asset_id}")
    assert del_resp.status_code == HTTP_OK
    assert del_resp.json()["deleted"] is True


def test_asset_error_and_session_submit_routes(client: TestClient) -> None:
    assert client.get("/assets/ast_missing").status_code == HTTP_NOT_FOUND
    assert client.delete("/assets/ast_missing").status_code == HTTP_NOT_FOUND
    assert (
        client.patch("/assets/ast_missing", json={"notes": "x"}).status_code == HTTP_NOT_FOUND
    )
    assert (
        client.post("/assets/ast_missing/decommission", json={}).status_code == HTTP_NOT_FOUND
    )
    assert (
        client.post("/assets/ast_missing/service-logs", json={"cost": 10.0}).status_code
        == HTTP_NOT_FOUND
    )
    assert (
        client.post(
            "/assets",
            json={"unit_id": "unit_1", "name": "Bad", "category": "unknown_cat"},
        ).status_code
        == HTTP_BAD_REQUEST
    )

    unit_id, tenant_id = _sample_unit_and_tenant()
    session_id = "sess_asset_test"
    db_utils.link_session_tenant(session_id, tenant_id)

    submit_resp = client.post(
        f"/sessions/{session_id}/assets/submit",
        json={"name": "Garbage Disposal", "category": "garbage_disposal"},
    )
    assert submit_resp.status_code == HTTP_CREATED
    assert submit_resp.json()["unit_id"] == unit_id

    unlinked_resp = client.post(
        "/sessions/sess_no_tenant/assets/submit",
        json={"name": "Microwave", "category": "microwave"},
    )
    assert unlinked_resp.status_code == HTTP_BAD_REQUEST
