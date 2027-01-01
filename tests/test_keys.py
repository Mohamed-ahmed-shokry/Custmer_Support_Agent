"""Unit tests for Key & Lockbox Inventory Engine (v0.63.0)."""

from __future__ import annotations

import datetime
from datetime import UTC
from pathlib import Path

import pytest
from api import db_utils, keys

EXPECTED_SEEDED = 3
EXPECTED_REKEY_COST = 145.0


def _date_offset(days: int) -> str:
    return (datetime.datetime.now(UTC).date() + datetime.timedelta(days=days)).isoformat()


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict]]:
    """Create an isolated SQLite DB and capture dispatched webhook events."""
    db_path = tmp_path / "test_keys.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))

    events: list[tuple[str, dict]] = []
    monkeypatch.setattr(
        keys.webhooks,
        "dispatch_event",
        lambda event_type, payload: events.append((event_type, payload)),
    )

    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    keys.init_keys_tables()
    return events


def test_checkout_overdue_helper() -> None:
    assert keys.compute_is_checkout_overdue(_date_offset(-2), None) is True
    assert keys.compute_is_checkout_overdue(_date_offset(3), None) is False
    assert keys.compute_is_checkout_overdue(_date_offset(-2), _date_offset(0)) is False
    assert keys.compute_is_checkout_overdue(None, None) is False
    assert keys.compute_is_checkout_overdue("bad-date", None) is False


def test_seed_idempotency(isolated_db: list[tuple[str, dict]]) -> None:
    assert len(keys.list_keys()) == EXPECTED_SEEDED
    keys.init_keys_tables()
    assert len(keys.list_keys()) == EXPECTED_SEEDED


def test_create_get_update_delete_key(isolated_db: list[tuple[str, dict]]) -> None:
    created = keys.create_key(
        unit_id="unit_301",
        key_tag="K-301-A",
        key_type="unit",
        serial_ref="KW1-12345",
        lockbox_location="Board B-2",
    )
    assert created["unit_id"] == "unit_301"
    assert created["status"] == "available"
    assert any(evt == "key.created" for evt, _ in isolated_db)

    fetched = keys.get_key(created["id"])
    assert fetched is not None
    assert fetched["key_tag"] == "K-301-A"

    updated = keys.update_key(created["id"], lockbox_location="Board C-1", rekey_cost=75.0)
    assert updated is not None
    assert updated["lockbox_location"] == "Board C-1"
    assert any(evt == "key.updated" for evt, _ in isolated_db)

    assert keys.delete_key(created["id"]) is True
    assert keys.get_key(created["id"]) is None
    assert keys.delete_key("key_missing") is False


def test_create_validation_errors(isolated_db: list[tuple[str, dict]]) -> None:
    with pytest.raises(ValueError, match="unit_id"):
        keys.create_key(unit_id="  ", key_tag="K-1")
    with pytest.raises(ValueError, match="key_tag"):
        keys.create_key(unit_id="unit_301", key_tag=" ")
    with pytest.raises(ValueError, match="key_type"):
        keys.create_key(unit_id="unit_301", key_tag="K-1", key_type="laser")


def test_checkout_and_return_workflow(isolated_db: list[tuple[str, dict]]) -> None:
    key = keys.create_key(unit_id="unit_401", key_tag="K-401-M", key_type="master")
    checked_out = keys.checkout_key(
        key["id"],
        borrower_name="Alex Tech",
        borrower_role="maintenance",
        purpose="HVAC filter swap",
        due_date=_date_offset(-1),
    )
    assert checked_out is not None
    assert checked_out["status"] == "checked_out"
    assert checked_out["has_overdue_checkout"] is True
    assert any(evt == "key.checked_out" for evt, _ in isolated_db)

    with pytest.raises(ValueError, match="already checked out"):
        keys.checkout_key(key["id"], borrower_name="Other")

    returned = keys.return_key(key["id"], notes="Returned intact.")
    assert returned is not None
    assert returned["status"] == "available"
    assert returned["has_overdue_checkout"] is False
    assert any(evt == "key.returned" for evt, _ in isolated_db)


def test_lost_rekey_summary_and_metrics(isolated_db: list[tuple[str, dict]]) -> None:
    unit_key = keys.create_key(unit_id="unit_501", key_tag="K-501-A", key_type="unit")
    lost_unit = keys.report_key_lost(unit_key["id"], notes="Lost during move-out.")
    assert lost_unit is not None
    assert lost_unit["status"] == "rekey_pending"
    assert lost_unit["rekey_required"] is True
    assert any(evt == "key.lost" for evt, _ in isolated_db)

    rekeyed = keys.complete_rekey(
        unit_key["id"], rekey_cost=EXPECTED_REKEY_COST, new_serial_ref="KW1-NEW-501"
    )
    assert rekeyed is not None
    assert rekeyed["status"] == "available"
    assert rekeyed["rekey_required"] is False
    assert rekeyed["rekey_cost"] == EXPECTED_REKEY_COST
    assert any(evt == "key.rekeyed" for evt, _ in isolated_db)

    gate_key = keys.create_key(unit_id="unit_501", key_tag="K-501-G", key_type="gate")
    lost_gate = keys.report_key_lost(gate_key["id"], notes="Misplaced.")
    assert lost_gate is not None
    assert lost_gate["status"] == "lost"

    with pytest.raises(ValueError, match="rekey_cost"):
        keys.complete_rekey(gate_key["id"], rekey_cost=-5.0)

    summary = keys.get_unit_keys_summary("unit_501")
    assert summary["lost_count"] == 1
    assert summary["total_rekey_cost"] == EXPECTED_REKEY_COST

    metrics = keys.get_key_metrics()
    assert metrics["master_keys_count"] >= 1
    assert metrics["overdue_checkouts"] == 1
    assert metrics["rekey_pending_count"] == 1

    overdue_only = keys.list_keys(overdue_only=True)
    assert len(overdue_only) == 1
    assert overdue_only[0]["id"] == "key_seed_02"
