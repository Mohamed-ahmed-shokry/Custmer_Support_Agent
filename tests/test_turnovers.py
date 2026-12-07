"""Unit tests for Unit Turnovers, Make-Ready Checklists & Vacancy Readiness Engine (v0.60.0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from api import db_utils, turnovers

EXPECTED_SEEDED = 2
EXPECTED_DEFAULT_TASKS = 5
EXPECTED_DEFAULT_EST_COST = 840.0


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict]]:
    """Create an isolated SQLite DB with seeded units/tenants and captured webhooks."""
    db_path = tmp_path / "test_turnovers.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))

    events: list[tuple[str, dict]] = []
    monkeypatch.setattr(
        turnovers.webhooks,
        "dispatch_event",
        lambda event_type, payload: events.append((event_type, payload)),
    )

    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    turnovers.init_turnovers_db()
    return events


def _sample_unit_and_tenant() -> tuple[str, str]:
    conn = db_utils.get_db_connection()
    try:
        t_row = conn.execute("SELECT id, unit_id FROM tenants LIMIT 1").fetchone()
        assert t_row is not None
        return str(t_row["unit_id"]), str(t_row["id"])
    finally:
        conn.close()


def test_seed_and_crud_lifecycle(isolated_db: list[tuple[str, dict]]) -> None:
    seeded = turnovers.list_turnovers()
    assert len(seeded) >= EXPECTED_SEEDED
    unit_id, tenant_id = _sample_unit_and_tenant()

    created = turnovers.create_turnover(
        unit_id,
        turnover_reason="lease_end",
        outgoing_tenant_id=tenant_id,
        notes="Post-lease make-ready",
    )
    assert created["id"].startswith("trn_")
    assert created["status"] == "scheduled"
    assert created["tasks_total"] == EXPECTED_DEFAULT_TASKS
    assert created["estimated_cost"] == EXPECTED_DEFAULT_EST_COST
    assert any(ev[0] == "turnover.created" for ev in isolated_db)

    fetched = turnovers.get_turnover(created["id"])
    assert fetched is not None
    assert fetched["unit_id"] == unit_id

    updated = turnovers.update_turnover(
        created["id"],
        status="vacated",
        notes="Keys returned",
    )
    assert updated is not None
    assert updated["status"] == "vacated"
    assert updated["notes"] == "Keys returned"

    assert turnovers.delete_turnover(created["id"]) is True
    assert turnovers.get_turnover(created["id"]) is None


def test_create_validation_and_overdue_alert(isolated_db: list[tuple[str, dict]]) -> None:
    unit_id, _ = _sample_unit_and_tenant()
    with pytest.raises(ValueError, match="Invalid turnover_reason"):
        turnovers.create_turnover(unit_id, turnover_reason="bad_reason")
    with pytest.raises(ValueError, match="Unit not found"):
        turnovers.create_turnover("unit_missing")
    with pytest.raises(ValueError, match="Outgoing tenant not found"):
        turnovers.create_turnover(unit_id, outgoing_tenant_id="tenant_missing")

    overdue_turn = turnovers.create_turnover(
        unit_id,
        move_out_date="2020-01-01",
        target_ready_date="2020-01-05",
        auto_populate_tasks=False,
    )
    assert overdue_turn["is_overdue"] is True
    assert overdue_turn["tasks_total"] == 0
    assert any(ev[0] == "turnover.overdue" for ev in isolated_db)
    assert any(t["id"] == overdue_turn["id"] for t in turnovers.list_turnovers(overdue_only=True))


def test_make_ready_tasks_cost_rollups_and_qc_gate(
    isolated_db: list[tuple[str, dict]],
) -> None:
    unit_id, _ = _sample_unit_and_tenant()
    turn = turnovers.create_turnover(unit_id, auto_populate_tasks=False)
    task = turnovers.add_turnover_task(
        turn["id"],
        "Replace kitchen faucet",
        trade="plumbing_hvac",
        assigned_vendor="Rapid Plumbing",
        estimated_cost=180.0,
    )
    assert task is not None
    assert task["id"].startswith("tsk_")

    completed_task = turnovers.update_turnover_task(
        turn["id"],
        task["id"],
        status="completed",
        actual_cost=165.0,
        notes="Installed Moen fixture",
    )
    assert completed_task is not None
    assert completed_task["status"] == "completed"
    assert completed_task["completed_at"] is not None
    assert any(ev[0] == "turnover.task_completed" for ev in isolated_db)

    refreshed = turnovers.get_turnover(turn["id"])
    assert refreshed is not None
    assert refreshed["status"] == "in_make_ready"
    assert refreshed["estimated_cost"] == 180.0  # noqa: PLR2004
    assert refreshed["actual_cost"] == 165.0  # noqa: PLR2004
    assert refreshed["tasks_completed"] == 1

    failed_qc = turnovers.record_qc_inspection(
        turn["id"],
        "failed",
        qc_inspector="Dana Park",
        qc_notes="Touch up hallway baseboard",
    )
    assert failed_qc is not None
    assert failed_qc["qc_status"] == "failed"
    assert any(ev[0] == "turnover.qc_failed" for ev in isolated_db)

    passed_qc = turnovers.record_qc_inspection(
        turn["id"],
        "passed",
        qc_inspector="Dana Park",
        qc_notes="Ready for move-in",
    )
    assert passed_qc is not None
    assert passed_qc["status"] == "rent_ready"
    assert passed_qc["actual_ready_date"] is not None
    assert any(ev[0] == "turnover.qc_passed" for ev in isolated_db)
    assert any(ev[0] == "turnover.rent_ready" for ev in isolated_db)


def test_mark_occupied_summary_and_portfolio_metrics(
    isolated_db: list[tuple[str, dict]],
) -> None:
    unit_id, tenant_id = _sample_unit_and_tenant()
    turn = turnovers.create_turnover(unit_id, auto_populate_tasks=False)

    with pytest.raises(ValueError, match="must be 'rent_ready' first"):
        turnovers.mark_turnover_occupied(turn["id"], incoming_tenant_id=tenant_id)

    turnovers.record_qc_inspection(turn["id"], "passed", qc_inspector="Supervisor")
    occupied = turnovers.mark_turnover_occupied(
        turn["id"],
        incoming_tenant_id=tenant_id,
        notes="Keys handed over to incoming resident",
    )
    assert occupied is not None
    assert occupied["status"] == "occupied"
    assert occupied["incoming_tenant_id"] == tenant_id

    summary = turnovers.get_unit_turnover_summary(unit_id)
    assert summary["unit_id"] == unit_id
    assert summary["total_turnovers"] >= 1

    metrics = turnovers.get_turnover_metrics()
    assert metrics["total_turnovers"] >= EXPECTED_SEEDED + 1
    assert metrics["occupied_count"] >= 1
    assert "on_time_readiness_rate_pct" in metrics
    assert "avg_turnaround_days" in metrics
