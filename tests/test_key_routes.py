"""Integration tests for Key & Lockbox Inventory FastAPI routes (v0.63.0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from api import db_utils, keys
from api.main import app
from fastapi.testclient import TestClient

HTTP_OK = 200
HTTP_CREATED = 201
HTTP_BAD_REQUEST = 400
HTTP_NOT_FOUND = 404
EXPECTED_SEEDED = 3
EXPECTED_REKEY_COST = 160.0


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """FastAPI TestClient backed by an isolated SQLite DB with webhooks stubbed."""
    db_path = tmp_path / "test_key_routes.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))
    monkeypatch.setattr(keys.webhooks, "dispatch_event", lambda *a, **kw: None)

    db_utils.create_application_logs()
    db_utils.create_session_labels()
    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    keys.init_keys_tables()
    return TestClient(app)


def test_list_and_metrics_routes(client: TestClient) -> None:
    res = client.get("/keys")
    assert res.status_code == HTTP_OK
    assert res.json()["total"] == EXPECTED_SEEDED

    m_res = client.get("/keys/metrics")
    assert m_res.status_code == HTTP_OK
    assert m_res.json()["total_keys"] == EXPECTED_SEEDED


def test_crud_checkout_return_lost_rekey_routes(client: TestClient) -> None:
    create_res = client.post(
        "/keys",
        json={
            "unit_id": "unit_801",
            "key_tag": "K-801-A",
            "key_type": "unit",
            "lockbox_location": "Board D-1",
        },
    )
    assert create_res.status_code == HTTP_CREATED
    key_id = create_res.json()["id"]

    assert client.get(f"/keys/{key_id}").status_code == HTTP_OK

    patch_res = client.patch(f"/keys/{key_id}", json={"lockbox_location": "Board D-2"})
    assert patch_res.status_code == HTTP_OK
    assert patch_res.json()["lockbox_location"] == "Board D-2"

    co_res = client.post(
        f"/keys/{key_id}/checkout",
        json={"borrower_name": "Jordan Vendor", "purpose": "Lock inspection"},
    )
    assert co_res.status_code == HTTP_OK
    assert co_res.json()["status"] == "checked_out"

    ret_res = client.post(f"/keys/{key_id}/return", json={"notes": "Returned."})
    assert ret_res.status_code == HTTP_OK
    assert ret_res.json()["status"] == "available"

    lost_res = client.post(f"/keys/{key_id}/report-lost", json={"notes": "Missing."})
    assert lost_res.status_code == HTTP_OK
    assert lost_res.json()["status"] == "rekey_pending"

    rekey_res = client.post(
        f"/keys/{key_id}/rekey",
        json={"rekey_cost": EXPECTED_REKEY_COST, "new_serial_ref": "KW1-801-R"},
    )
    assert rekey_res.status_code == HTTP_OK
    assert rekey_res.json()["rekey_cost"] == EXPECTED_REKEY_COST

    sum_res = client.get("/units/unit_801/keys/summary")
    assert sum_res.status_code == HTTP_OK
    assert sum_res.json()["total_rekey_cost"] == EXPECTED_REKEY_COST

    del_res = client.delete(f"/keys/{key_id}")
    assert del_res.status_code == HTTP_OK
    assert del_res.json()["deleted"] is True


def test_session_report_lost_and_error_routes(client: TestClient) -> None:
    sess_res = client.post(
        "/sessions/sess_key_01/keys/report-lost",
        json={"unit_id": "unit_802", "key_tag": "K-802-LOST", "key_type": "unit"},
    )
    assert sess_res.status_code == HTTP_CREATED
    assert sess_res.json()["status"] == "rekey_pending"
    assert sess_res.json()["session_id"] == "sess_key_01"

    bad_res = client.post("/keys", json={"unit_id": "unit_802", "key_tag": "X", "key_type": "bad"})
    assert bad_res.status_code == HTTP_BAD_REQUEST
    assert client.get("/keys/key_missing").status_code == HTTP_NOT_FOUND
