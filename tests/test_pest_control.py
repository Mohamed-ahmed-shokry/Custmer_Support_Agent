"""Unit tests for Pest Control & Extermination Compliance Engine (v0.62.0)."""

from __future__ import annotations

import datetime
from datetime import UTC
from pathlib import Path

import pytest
from api import db_utils, pest_control

EXPECTED_SEEDED = 3


def _date_offset(days: int) -> str:
    return (datetime.datetime.now(UTC).date() + datetime.timedelta(days=days)).isoformat()


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict]]:
    """Create an isolated SQLite DB and capture dispatched webhook events."""
    db_path = tmp_path / "test_pest_control.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))

    events: list[tuple[str, dict]] = []
    monkeypatch.setattr(
        pest_control.webhooks,
        "dispatch_event",
        lambda event_type, payload: events.append((event_type, payload)),
    )

    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    pest_control.init_pest_control_tables()
    return events


def test_follow_up_overdue_helper() -> None:
    assert (
        pest_control.compute_is_follow_up_overdue("follow_up_needed", True, _date_offset(-2))
        is True
    )
    assert (
        pest_control.compute_is_follow_up_overdue("follow_up_needed", True, _date_offset(5))
        is False
    )
    assert pest_control.compute_is_follow_up_overdue("resolved", True, _date_offset(-5)) is False
    assert pest_control.compute_is_follow_up_overdue("reported", False, _date_offset(-5)) is False
    assert pest_control.compute_is_follow_up_overdue("reported", True, "not-a-date") is False


def test_seed_idempotency(isolated_db: list[tuple[str, dict]]) -> None:
    items = pest_control.list_pest_reports()
    assert len(items) == EXPECTED_SEEDED
    pest_control.init_pest_control_tables()
    assert len(pest_control.list_pest_reports()) == EXPECTED_SEEDED


def test_create_get_update_delete_report(isolated_db: list[tuple[str, dict]]) -> None:
    created = pest_control.create_pest_report(
        unit_id="unit_301",
        pest_type="rodents",
        severity="high",
        description="Scratching sound in pantry wall.",
        reported_by="Resident",
    )
    assert created["unit_id"] == "unit_301"
    assert created["status"] == "reported"
    assert any(evt == "pest.reported" for evt, _ in isolated_db)

    fetched = pest_control.get_pest_report(created["id"])
    assert fetched is not None
    assert fetched["pest_type"] == "rodents"

    updated = pest_control.update_pest_report(
        created["id"],
        status="scheduled",
        treatment_date=_date_offset(3),
        entry_notice_sent=True,
    )
    assert updated is not None
    assert updated["status"] == "scheduled"
    assert updated["entry_notice_sent"] is True
    assert any(evt == "pest.scheduled" for evt, _ in isolated_db)

    assert pest_control.delete_pest_report(created["id"]) is True
    assert pest_control.get_pest_report(created["id"]) is None
    assert pest_control.delete_pest_report("pst_missing") is False


def test_validation_errors(isolated_db: list[tuple[str, dict]]) -> None:
    with pytest.raises(ValueError, match="unit_id"):
        pest_control.create_pest_report(unit_id="  ")
    with pytest.raises(ValueError, match="pest_type"):
        pest_control.create_pest_report(unit_id="unit_301", pest_type="dragons")
    with pytest.raises(ValueError, match="severity"):
        pest_control.create_pest_report(unit_id="unit_301", severity="extreme")
