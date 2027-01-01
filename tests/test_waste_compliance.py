"""Unit tests for Trash, Recycling & Bulk Pickup Compliance Engine (v0.64.0)."""

from __future__ import annotations

import datetime
from datetime import UTC
from pathlib import Path

import pytest
from api import db_utils, waste_compliance

EXPECTED_SEEDED = 3


def _date_offset(days: int) -> str:
    return (datetime.datetime.now(UTC).date() + datetime.timedelta(days=days)).isoformat()


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict]]:
    """Create an isolated SQLite DB and capture dispatched webhook events."""
    db_path = tmp_path / "test_waste.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))

    events: list[tuple[str, dict]] = []
    monkeypatch.setattr(
        waste_compliance.webhooks,
        "dispatch_event",
        lambda event_type, payload: events.append((event_type, payload)),
    )

    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    waste_compliance.init_waste_tables()
    return events


def test_pickup_overdue_helper() -> None:
    assert waste_compliance.compute_is_pickup_overdue("scheduled", _date_offset(-2)) is True
    assert waste_compliance.compute_is_pickup_overdue("scheduled", _date_offset(4)) is False
    assert waste_compliance.compute_is_pickup_overdue("completed", _date_offset(-4)) is False
    assert waste_compliance.compute_is_pickup_overdue("open", None) is False
    assert waste_compliance.compute_is_pickup_overdue("open", "bad-date") is False


def test_seed_idempotency(isolated_db: list[tuple[str, dict]]) -> None:
    assert len(waste_compliance.list_waste_requests()) == EXPECTED_SEEDED
    waste_compliance.init_waste_tables()
    assert len(waste_compliance.list_waste_requests()) == EXPECTED_SEEDED


def test_create_get_update_delete_request(isolated_db: list[tuple[str, dict]]) -> None:
    created = waste_compliance.create_waste_request(
        unit_id="unit_301",
        category="bulk_pickup",
        severity="low",
        description="Old sofa for bulk pickup.",
        reported_by="Resident",
    )
    assert created["unit_id"] == "unit_301"
    assert created["status"] == "open"
    assert created["is_violation"] is False
    assert any(evt == "waste.created" for evt, _ in isolated_db)

    fetched = waste_compliance.get_waste_request(created["id"])
    assert fetched is not None
    assert fetched["category"] == "bulk_pickup"

    updated = waste_compliance.update_waste_request(
        created["id"],
        status="scheduled",
        scheduled_date=_date_offset(2),
        hauler_name="Metro Waste",
    )
    assert updated is not None
    assert updated["status"] == "scheduled"
    assert any(evt == "waste.scheduled" for evt, _ in isolated_db)

    assert waste_compliance.delete_waste_request(created["id"]) is True
    assert waste_compliance.get_waste_request(created["id"]) is None
    assert waste_compliance.delete_waste_request("wst_missing") is False


def test_validation_errors(isolated_db: list[tuple[str, dict]]) -> None:
    with pytest.raises(ValueError, match="unit_id"):
        waste_compliance.create_waste_request(unit_id="  ")
    with pytest.raises(ValueError, match="category"):
        waste_compliance.create_waste_request(unit_id="unit_301", category="spaceship")
    with pytest.raises(ValueError, match="severity"):
        waste_compliance.create_waste_request(unit_id="unit_301", severity="extreme")
