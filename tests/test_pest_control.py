"""Unit tests for Pest Control & Extermination Compliance Engine (v0.62.0)."""

from __future__ import annotations

import datetime
from datetime import UTC
from pathlib import Path

import pytest
from api import db_utils, pest_control

EXPECTED_SEEDED = 3
EXPECTED_TOTAL_COST = 310.0
EXPECTED_TREATMENT_COUNT = 2
EXPECTED_OPEN_REPORTS = 2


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


def test_log_treatment_rollup_and_overdue(isolated_db: list[tuple[str, dict]]) -> None:
    report = pest_control.create_pest_report(
        unit_id="unit_401",
        pest_type="bed_bugs",
        severity="critical",
        description="Confirmed bed bug activity in bedroom.",
    )
    first = pest_control.log_pest_treatment(
        report["id"],
        method="heat",
        product_used="Thermal Treatment",
        area_treated="Primary bedroom",
        applied_by="Apex Exterminators",
        re_entry_hours=6,
        cost=200.0,
        follow_up_required=True,
        follow_up_date=_date_offset(-1),
    )
    assert first is not None
    assert first["status"] == "follow_up_needed"
    assert first["is_follow_up_overdue"] is True
    assert any(evt == "pest.treated" for evt, _ in isolated_db)
    assert any(evt == "pest.follow_up_overdue" for evt, _ in isolated_db)

    second = pest_control.log_pest_treatment(
        report["id"],
        method="spray",
        cost=110.0,
        follow_up_required=False,
    )
    assert second is not None
    assert second["total_treatment_cost"] == EXPECTED_TOTAL_COST
    assert len(second["treatments"]) == EXPECTED_TREATMENT_COUNT
    assert second["status"] == "treated"


def test_treatment_validation_errors(isolated_db: list[tuple[str, dict]]) -> None:
    report = pest_control.create_pest_report(unit_id="unit_402", pest_type="ants")
    with pytest.raises(ValueError, match="cost"):
        pest_control.log_pest_treatment(report["id"], cost=-10.0)
    with pytest.raises(ValueError, match="re_entry_hours"):
        pest_control.log_pest_treatment(report["id"], re_entry_hours=-1)
    assert pest_control.log_pest_treatment("pst_missing") is None


def test_resolve_cancel_summary_and_metrics(isolated_db: list[tuple[str, dict]]) -> None:
    r1 = pest_control.create_pest_report(
        unit_id="unit_501", pest_type="spiders", severity="low"
    )
    resolved = pest_control.resolve_pest_report(r1["id"], "Cleared cobwebs and sprayed.")
    assert resolved is not None
    assert resolved["status"] == "resolved"
    assert resolved["resolved_at"] is not None
    assert any(evt == "pest.resolved" for evt, _ in isolated_db)

    r2 = pest_control.create_pest_report(
        unit_id="unit_501", pest_type="fleas", severity="medium"
    )
    cancelled = pest_control.cancel_pest_report(r2["id"], "Duplicate submission.")
    assert cancelled is not None
    assert cancelled["status"] == "cancelled"

    summary = pest_control.get_unit_pest_summary("unit_102")
    assert summary["open_reports"] == 1
    assert summary["critical_count"] == 1
    assert summary["overdue_follow_ups"] == 1

    metrics = pest_control.get_pest_metrics()
    assert metrics["open_reports"] == EXPECTED_OPEN_REPORTS
    assert metrics["overdue_follow_ups"] == 1
    assert metrics["total_treatment_cost"] > 0

    overdue_only = pest_control.list_pest_reports(overdue_only=True)
    assert len(overdue_only) == 1
    assert overdue_only[0]["id"] == "pst_seed_02"
