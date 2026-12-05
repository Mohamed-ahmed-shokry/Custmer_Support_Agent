"""Unit turnovers, make-ready checklists, and vacancy readiness engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum
from typing import Any

from api import db_utils, webhooks


class TurnoverReason(StrEnum):
    LEASE_END = "lease_end"
    UNIT_TRANSFER = "unit_transfer"
    EVICTION = "eviction"
    EARLY_TERMINATION = "early_termination"
    RENOVATION = "renovation"


class TurnoverStatus(StrEnum):
    SCHEDULED = "scheduled"
    VACATED = "vacated"
    IN_MAKE_READY = "in_make_ready"
    QC_INSPECTION = "qc_inspection"
    RENT_READY = "rent_ready"
    OCCUPIED = "occupied"
    ON_HOLD = "on_hold"
    CANCELLED = "cancelled"


class MakeReadyTrade(StrEnum):
    CLEANING = "cleaning"
    PAINTING = "painting"
    FLOORING = "flooring"
    APPLIANCES = "appliances"
    PLUMBING_HVAC = "plumbing_hvac"
    LOCKS_REKEY = "locks_rekey"
    SAFETY_DETECTORS = "safety_detectors"
    FINAL_WALKTHROUGH = "final_walkthrough"


class TurnoverTaskStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class TurnoverQCStatus(StrEnum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"


DEFAULT_TURNAROUND_DAYS = 7
MIN_SEEDED_TURNOVERS = 2

ACTIVE_TURNOVER_STATUSES = {
    TurnoverStatus.SCHEDULED.value,
    TurnoverStatus.VACATED.value,
    TurnoverStatus.IN_MAKE_READY.value,
    TurnoverStatus.QC_INSPECTION.value,
    TurnoverStatus.ON_HOLD.value,
}

DEFAULT_MAKE_READY_TASKS: list[tuple[str, str, float]] = [
    (MakeReadyTrade.CLEANING.value, "Deep clean kitchen, bath, windows, and floors", 250.0),
    (MakeReadyTrade.PAINTING.value, "Patch drywall and repaint interior walls", 450.0),
    (MakeReadyTrade.LOCKS_REKEY.value, "Rekey entry locks and verify smart access codes", 95.0),
    (MakeReadyTrade.SAFETY_DETECTORS.value, "Test smoke/CO detectors and replace batteries", 45.0),
    (
        MakeReadyTrade.FINAL_WALKTHROUGH.value,
        "Supervisor rent-ready walkthrough and photo sign-off",
        0.0,
    ),
]


def _generate_turnover_id() -> str:
    return f"trn_{secrets.token_hex(4)}"


def _generate_task_id() -> str:
    return f"tsk_{secrets.token_hex(4)}"


def _now_iso() -> str:
    return datetime.datetime.now(UTC).isoformat()


def _today_str() -> str:
    return datetime.datetime.now(UTC).date().isoformat()


def _date_offset_str(days: int) -> str:
    return (datetime.datetime.now(UTC).date() + datetime.timedelta(days=days)).isoformat()


def init_turnovers_db(conn: sqlite3.Connection | None = None) -> None:
    """Initialize SQLite tables, indexes, and deterministic seed data for unit turnovers."""
    close_conn = False
    if conn is None:
        conn = db_utils.get_db_connection()
        close_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS unit_turnovers (
                id TEXT PRIMARY KEY,
                unit_id TEXT NOT NULL REFERENCES units(id) ON DELETE CASCADE,
                outgoing_tenant_id TEXT REFERENCES tenants(id) ON DELETE SET NULL,
                incoming_tenant_id TEXT REFERENCES tenants(id) ON DELETE SET NULL,
                turnover_reason TEXT NOT NULL DEFAULT 'lease_end',
                status TEXT NOT NULL DEFAULT 'scheduled',
                move_out_date TEXT NOT NULL,
                target_ready_date TEXT NOT NULL,
                actual_ready_date TEXT,
                projected_move_in_date TEXT,
                estimated_cost REAL NOT NULL DEFAULT 0.0,
                actual_cost REAL NOT NULL DEFAULT 0.0,
                qc_status TEXT NOT NULL DEFAULT 'pending',
                qc_inspector TEXT NOT NULL DEFAULT '',
                qc_notes TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS turnover_tasks (
                id TEXT PRIMARY KEY,
                turnover_id TEXT NOT NULL REFERENCES unit_turnovers(id) ON DELETE CASCADE,
                trade TEXT NOT NULL DEFAULT 'cleaning',
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                assigned_vendor TEXT NOT NULL DEFAULT '',
                estimated_cost REAL NOT NULL DEFAULT 0.0,
                actual_cost REAL NOT NULL DEFAULT 0.0,
                notes TEXT NOT NULL DEFAULT '',
                completed_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_turnovers_unit_status "
            "ON unit_turnovers(unit_id, status)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_turnover_tasks_turnover "
            "ON turnover_tasks(turnover_id, status)"
        )
        _seed_turnovers_data(cursor)
        conn.commit()
    finally:
        if close_conn:
            conn.close()


def _seed_turnovers_data(cursor: sqlite3.Cursor) -> None:
    """Seed initial unit turnover and make-ready checklist records if empty."""
    cursor.execute("SELECT COUNT(*) FROM unit_turnovers")
    if cursor.fetchone()[0] >= MIN_SEEDED_TURNOVERS:
        return

    cursor.execute("SELECT id FROM units ORDER BY id ASC LIMIT 3")
    unit_rows = [str(r[0]) for r in cursor.fetchall()]
    if not unit_rows:
        return

    cursor.execute("SELECT id, unit_id FROM tenants ORDER BY id ASC LIMIT 2")
    tenants = cursor.fetchall()
    t1_id = str(tenants[0][0]) if tenants else None
    u1_id = str(tenants[0][1]) if tenants else unit_rows[0]
    u2_id = next((u for u in unit_rows if u != u1_id), unit_rows[0])

    now_iso = _now_iso()
    cursor.execute(
        """
        INSERT OR IGNORE INTO unit_turnovers (
            id, unit_id, outgoing_tenant_id, incoming_tenant_id, turnover_reason,
            status, move_out_date, target_ready_date, actual_ready_date,
            projected_move_in_date, estimated_cost, actual_cost, qc_status,
            qc_inspector, qc_notes, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "trn_seed_01",
            u1_id,
            t1_id,
            None,
            TurnoverReason.LEASE_END.value,
            TurnoverStatus.IN_MAKE_READY.value,
            _date_offset_str(-2),
            _date_offset_str(5),
            None,
            _date_offset_str(9),
            795.0,
            250.0,
            TurnoverQCStatus.PENDING.value,
            "",
            "",
            "Standard 7-day make-ready turn after lease completion.",
            now_iso,
            now_iso,
        ),
    )
    seed_tasks = [
        (
            "tsk_seed_01",
            "trn_seed_01",
            MakeReadyTrade.CLEANING.value,
            "Deep clean kitchen, bath, windows, and floors",
            TurnoverTaskStatus.COMPLETED.value,
            "Sparkle Pro Cleaners",
            250.0,
            250.0,
            "Completed on schedule.",
            now_iso,
        ),
        (
            "tsk_seed_02",
            "trn_seed_01",
            MakeReadyTrade.PAINTING.value,
            "Patch drywall and repaint interior walls",
            TurnoverTaskStatus.IN_PROGRESS.value,
            "Premier Coatings LLC",
            450.0,
            0.0,
            "Primer coat applied.",
            None,
        ),
        (
            "tsk_seed_03",
            "trn_seed_01",
            MakeReadyTrade.LOCKS_REKEY.value,
            "Rekey entry locks and verify smart access codes",
            TurnoverTaskStatus.PENDING.value,
            "Metro Locksmiths",
            95.0,
            0.0,
            "",
            None,
        ),
    ]
    for task in seed_tasks:
        cursor.execute(
            """
            INSERT OR IGNORE INTO turnover_tasks (
                id, turnover_id, trade, title, status, assigned_vendor,
                estimated_cost, actual_cost, notes, completed_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*task, now_iso, now_iso),
        )

    cursor.execute(
        """
        INSERT OR IGNORE INTO unit_turnovers (
            id, unit_id, outgoing_tenant_id, incoming_tenant_id, turnover_reason,
            status, move_out_date, target_ready_date, actual_ready_date,
            projected_move_in_date, estimated_cost, actual_cost, qc_status,
            qc_inspector, qc_notes, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "trn_seed_02",
            u2_id,
            None,
            None,
            TurnoverReason.UNIT_TRANSFER.value,
            TurnoverStatus.RENT_READY.value,
            _date_offset_str(-8),
            _date_offset_str(-1),
            _date_offset_str(-2),
            _date_offset_str(4),
            345.0,
            340.0,
            TurnoverQCStatus.PASSED.value,
            "Alex Rivera",
            "All fixtures, paint, and detectors passed rent-ready QC.",
            "Completed 1 day ahead of target readiness SLA.",
            now_iso,
            now_iso,
        ),
    )
    cursor.execute(
        """
        INSERT OR IGNORE INTO turnover_tasks (
            id, turnover_id, trade, title, status, assigned_vendor,
            estimated_cost, actual_cost, notes, completed_at, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "tsk_seed_04",
            "trn_seed_02",
            MakeReadyTrade.CLEANING.value,
            "Full unit sanitization and carpet steam",
            TurnoverTaskStatus.COMPLETED.value,
            "Sparkle Pro Cleaners",
            345.0,
            340.0,
            "Passed supervisor inspection.",
            now_iso,
            now_iso,
            now_iso,
        ),
    )


def _is_turnover_overdue(status: str, target_ready_date: str) -> bool:
    """Return True if an active turnover is past its target_ready_date."""
    if status not in ACTIVE_TURNOVER_STATUSES:
        return False
    try:
        target = datetime.date.fromisoformat(target_ready_date[:10])
    except ValueError:
        return False
    return target < datetime.datetime.now(UTC).date()


def _serialize_task(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "turnover_id": row["turnover_id"],
        "trade": row["trade"],
        "title": row["title"],
        "status": row["status"],
        "assigned_vendor": row["assigned_vendor"],
        "estimated_cost": round(float(row["estimated_cost"]), 2),
        "actual_cost": round(float(row["actual_cost"]), 2),
        "notes": row["notes"],
        "completed_at": row["completed_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _fetch_tasks_for_turnover(cursor: sqlite3.Cursor, turnover_id: str) -> list[dict[str, Any]]:
    cursor.execute(
        "SELECT * FROM turnover_tasks WHERE turnover_id = ? ORDER BY created_at ASC, id ASC",
        (turnover_id,),
    )
    return [_serialize_task(r) for r in cursor.fetchall()]


def _serialize_turnover(
    row: sqlite3.Row,
    tasks: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    task_list = tasks if tasks is not None else []
    completed_count = sum(
        1
        for t in task_list
        if t["status"] in (TurnoverTaskStatus.COMPLETED.value, TurnoverTaskStatus.SKIPPED.value)
    )
    return {
        "id": row["id"],
        "unit_id": row["unit_id"],
        "outgoing_tenant_id": row["outgoing_tenant_id"],
        "incoming_tenant_id": row["incoming_tenant_id"],
        "turnover_reason": row["turnover_reason"],
        "status": row["status"],
        "move_out_date": row["move_out_date"],
        "target_ready_date": row["target_ready_date"],
        "actual_ready_date": row["actual_ready_date"],
        "projected_move_in_date": row["projected_move_in_date"],
        "estimated_cost": round(float(row["estimated_cost"]), 2),
        "actual_cost": round(float(row["actual_cost"]), 2),
        "qc_status": row["qc_status"],
        "qc_inspector": row["qc_inspector"],
        "qc_notes": row["qc_notes"],
        "notes": row["notes"],
        "is_overdue": _is_turnover_overdue(str(row["status"]), str(row["target_ready_date"])),
        "tasks_total": len(task_list),
        "tasks_completed": completed_count,
        "tasks": task_list,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _recompute_turnover_costs(cursor: sqlite3.Cursor, turnover_id: str) -> None:
    """Recompute estimated_cost and actual_cost on unit_turnovers from its tasks."""
    cursor.execute(
        """
        SELECT COALESCE(SUM(estimated_cost), 0.0), COALESCE(SUM(actual_cost), 0.0)
        FROM turnover_tasks
        WHERE turnover_id = ?
        """,
        (turnover_id,),
    )
    est_sum, act_sum = cursor.fetchone()
    cursor.execute(
        """
        UPDATE unit_turnovers
        SET estimated_cost = ?, actual_cost = ?, updated_at = ?
        WHERE id = ?
        """,
        (round(float(est_sum), 2), round(float(act_sum), 2), _now_iso(), turnover_id),
    )


def create_turnover(  # noqa: PLR0913
    unit_id: str,
    *,
    turnover_reason: str = TurnoverReason.LEASE_END.value,
    move_out_date: str | None = None,
    target_ready_date: str | None = None,
    projected_move_in_date: str | None = None,
    outgoing_tenant_id: str | None = None,
    incoming_tenant_id: str | None = None,
    notes: str = "",
    auto_populate_tasks: bool = True,
) -> dict[str, Any]:
    """Create a unit turnover record and optionally seed default make-ready tasks."""
    init_turnovers_db()

    if turnover_reason not in {r.value for r in TurnoverReason}:
        raise ValueError(f"Invalid turnover_reason: {turnover_reason}")

    move_out = move_out_date or _today_str()
    if target_ready_date:
        target_ready = target_ready_date
    else:
        try:
            base = datetime.date.fromisoformat(move_out[:10])
        except ValueError:
            base = datetime.datetime.now(UTC).date()
        target_ready = (base + datetime.timedelta(days=DEFAULT_TURNAROUND_DAYS)).isoformat()

    now_iso = _now_iso()
    turnover_id = _generate_turnover_id()

    conn = db_utils.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM units WHERE id = ?", (unit_id,))
        if not cursor.fetchone():
            raise ValueError(f"Unit not found: {unit_id}")

        for label, tid in (
            ("Outgoing tenant", outgoing_tenant_id),
            ("Incoming tenant", incoming_tenant_id),
        ):
            if tid:
                cursor.execute("SELECT id FROM tenants WHERE id = ?", (tid,))
                if not cursor.fetchone():
                    raise ValueError(f"{label} not found: {tid}")

        cursor.execute(
            """
            INSERT INTO unit_turnovers (
                id, unit_id, outgoing_tenant_id, incoming_tenant_id, turnover_reason,
                status, move_out_date, target_ready_date, actual_ready_date,
                projected_move_in_date, estimated_cost, actual_cost, qc_status,
                qc_inspector, qc_notes, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                turnover_id,
                unit_id,
                outgoing_tenant_id,
                incoming_tenant_id,
                turnover_reason,
                TurnoverStatus.SCHEDULED.value,
                move_out,
                target_ready,
                None,
                projected_move_in_date,
                0.0,
                0.0,
                TurnoverQCStatus.PENDING.value,
                "",
                "",
                notes.strip(),
                now_iso,
                now_iso,
            ),
        )

        if auto_populate_tasks:
            for trade, title, est in DEFAULT_MAKE_READY_TASKS:
                cursor.execute(
                    """
                    INSERT INTO turnover_tasks (
                        id, turnover_id, trade, title, status, assigned_vendor,
                        estimated_cost, actual_cost, notes, completed_at,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        _generate_task_id(),
                        turnover_id,
                        trade,
                        title,
                        TurnoverTaskStatus.PENDING.value,
                        "",
                        est,
                        0.0,
                        "",
                        None,
                        now_iso,
                        now_iso,
                    ),
                )
            _recompute_turnover_costs(cursor, turnover_id)

        conn.commit()
        cursor.execute("SELECT * FROM unit_turnovers WHERE id = ?", (turnover_id,))
        row = cursor.fetchone()
        tasks = _fetch_tasks_for_turnover(cursor, turnover_id)
        result = _serialize_turnover(row, tasks)
    finally:
        conn.close()

    webhooks.dispatch_event(
        "turnover.created",
        {
            "turnover_id": result["id"],
            "unit_id": result["unit_id"],
            "status": result["status"],
            "target_ready_date": result["target_ready_date"],
        },
    )
    if result["is_overdue"]:
        webhooks.dispatch_event(
            "turnover.overdue",
            {
                "turnover_id": result["id"],
                "unit_id": result["unit_id"],
                "target_ready_date": result["target_ready_date"],
            },
        )
    return result


def list_turnovers(
    unit_id: str | None = None,
    status: str | None = None,
    overdue_only: bool = False,
) -> list[dict[str, Any]]:
    """List unit turnovers with optional unit, status, and overdue filters."""
    init_turnovers_db()
    if status and status not in {s.value for s in TurnoverStatus}:
        raise ValueError(f"Invalid turnover status: {status}")

    clauses: list[str] = []
    params: list[Any] = []
    if unit_id:
        clauses.append("unit_id = ?")
        params.append(unit_id)
    if status:
        clauses.append("status = ?")
        params.append(status)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    conn = db_utils.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT * FROM unit_turnovers {where_sql} "
            "ORDER BY target_ready_date ASC, created_at DESC",
            params,
        )
        rows = cursor.fetchall()
        results = [
            _serialize_turnover(row, _fetch_tasks_for_turnover(cursor, str(row["id"])))
            for row in rows
        ]
    finally:
        conn.close()

    if overdue_only:
        results = [item for item in results if item["is_overdue"]]
    return results


def get_turnover(turnover_id: str) -> dict[str, Any] | None:
    """Fetch a single unit turnover record with its make-ready tasks."""
    init_turnovers_db()
    conn = db_utils.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_turnovers WHERE id = ?", (turnover_id,))
        row = cursor.fetchone()
        if not row:
            return None
        tasks = _fetch_tasks_for_turnover(cursor, turnover_id)
        return _serialize_turnover(row, tasks)
    finally:
        conn.close()


def update_turnover(  # noqa: PLR0913
    turnover_id: str,
    *,
    status: str | None = None,
    target_ready_date: str | None = None,
    projected_move_in_date: str | None = None,
    incoming_tenant_id: str | None = None,
    notes: str | None = None,
) -> dict[str, Any] | None:
    """Update metadata, schedule dates, or status of an existing turnover."""
    init_turnovers_db()
    if status is not None and status not in {s.value for s in TurnoverStatus}:
        raise ValueError(f"Invalid turnover status: {status}")

    conn = db_utils.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_turnovers WHERE id = ?", (turnover_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        if incoming_tenant_id:
            cursor.execute("SELECT id FROM tenants WHERE id = ?", (incoming_tenant_id,))
            if not cursor.fetchone():
                raise ValueError(f"Incoming tenant not found: {incoming_tenant_id}")

        updates: list[str] = []
        params: list[Any] = []
        if status is not None:
            updates.append("status = ?")
            params.append(status)
            if status == TurnoverStatus.RENT_READY.value and not existing["actual_ready_date"]:
                updates.append("actual_ready_date = ?")
                params.append(_today_str())
        if target_ready_date is not None:
            updates.append("target_ready_date = ?")
            params.append(target_ready_date)
        if projected_move_in_date is not None:
            updates.append("projected_move_in_date = ?")
            params.append(projected_move_in_date)
        if incoming_tenant_id is not None:
            updates.append("incoming_tenant_id = ?")
            params.append(incoming_tenant_id or None)
        if notes is not None:
            updates.append("notes = ?")
            params.append(notes.strip())

        if updates:
            updates.append("updated_at = ?")
            params.append(_now_iso())
            params.append(turnover_id)
            cursor.execute(
                f"UPDATE unit_turnovers SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            conn.commit()

        cursor.execute("SELECT * FROM unit_turnovers WHERE id = ?", (turnover_id,))
        row = cursor.fetchone()
        tasks = _fetch_tasks_for_turnover(cursor, turnover_id)
        return _serialize_turnover(row, tasks)
    finally:
        conn.close()


def delete_turnover(turnover_id: str) -> bool:
    """Delete a unit turnover and cascade-remove its make-ready tasks."""
    init_turnovers_db()
    conn = db_utils.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM unit_turnovers WHERE id = ?", (turnover_id,))
        deleted = bool(cursor.rowcount and cursor.rowcount > 0)
        conn.commit()
        return deleted
    finally:
        conn.close()


def add_turnover_task(  # noqa: PLR0913
    turnover_id: str,
    title: str,
    *,
    trade: str = MakeReadyTrade.CLEANING.value,
    assigned_vendor: str = "",
    estimated_cost: float = 0.0,
    notes: str = "",
) -> dict[str, Any] | None:
    """Add a make-ready checklist task to a turnover and recompute cost rollups."""
    init_turnovers_db()
    if trade not in {t.value for t in MakeReadyTrade}:
        raise ValueError(f"Invalid make-ready trade: {trade}")
    if not title.strip():
        raise ValueError("Task title cannot be empty")
    if estimated_cost < 0:
        raise ValueError("estimated_cost must be non-negative")

    now_iso = _now_iso()
    task_id = _generate_task_id()

    conn = db_utils.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM unit_turnovers WHERE id = ?", (turnover_id,))
        if not cursor.fetchone():
            return None

        cursor.execute(
            """
            INSERT INTO turnover_tasks (
                id, turnover_id, trade, title, status, assigned_vendor,
                estimated_cost, actual_cost, notes, completed_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                turnover_id,
                trade,
                title.strip(),
                TurnoverTaskStatus.PENDING.value,
                assigned_vendor.strip(),
                round(float(estimated_cost), 2),
                0.0,
                notes.strip(),
                None,
                now_iso,
                now_iso,
            ),
        )
        _recompute_turnover_costs(cursor, turnover_id)
        conn.commit()
        cursor.execute("SELECT * FROM turnover_tasks WHERE id = ?", (task_id,))
        return _serialize_task(cursor.fetchone())
    finally:
        conn.close()


def _build_task_update_fields(  # noqa: PLR0913
    existing_status: str,
    now_iso: str,
    *,
    status: str | None,
    assigned_vendor: str | None,
    estimated_cost: float | None,
    actual_cost: float | None,
    notes: str | None,
) -> tuple[list[str], list[Any], bool]:
    updates: list[str] = []
    params: list[Any] = []
    dispatch_completed = False
    if status is not None:
        updates.append("status = ?")
        params.append(status)
        if status == TurnoverTaskStatus.COMPLETED.value:
            updates.append("completed_at = ?")
            params.append(now_iso)
            dispatch_completed = existing_status != TurnoverTaskStatus.COMPLETED.value
    if assigned_vendor is not None:
        updates.append("assigned_vendor = ?")
        params.append(assigned_vendor.strip())
    if estimated_cost is not None:
        updates.append("estimated_cost = ?")
        params.append(round(float(estimated_cost), 2))
    if actual_cost is not None:
        updates.append("actual_cost = ?")
        params.append(round(float(actual_cost), 2))
    if notes is not None:
        updates.append("notes = ?")
        params.append(notes.strip())
    return updates, params, dispatch_completed


def update_turnover_task(  # noqa: PLR0913
    turnover_id: str,
    task_id: str,
    *,
    status: str | None = None,
    assigned_vendor: str | None = None,
    estimated_cost: float | None = None,
    actual_cost: float | None = None,
    notes: str | None = None,
) -> dict[str, Any] | None:
    """Update a make-ready task, recompute turnover cost rollups, and advance status."""
    init_turnovers_db()
    if status is not None and status not in {s.value for s in TurnoverTaskStatus}:
        raise ValueError(f"Invalid task status: {status}")
    if (estimated_cost is not None and estimated_cost < 0) or (
        actual_cost is not None and actual_cost < 0
    ):
        raise ValueError("Task costs must be non-negative")

    now_iso = _now_iso()
    dispatch_completed = False

    conn = db_utils.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM turnover_tasks WHERE id = ? AND turnover_id = ?",
            (task_id, turnover_id),
        )
        existing = cursor.fetchone()
        if not existing:
            return None

        updates, params, dispatch_completed = _build_task_update_fields(
            str(existing["status"]),
            now_iso,
            status=status,
            assigned_vendor=assigned_vendor,
            estimated_cost=estimated_cost,
            actual_cost=actual_cost,
            notes=notes,
        )
        if updates:
            updates.append("updated_at = ?")
            params.extend([now_iso, task_id])
            cursor.execute(
                f"UPDATE turnover_tasks SET {', '.join(updates)} WHERE id = ?",
                params,
            )

        if status in (TurnoverTaskStatus.IN_PROGRESS.value, TurnoverTaskStatus.COMPLETED.value):
            cursor.execute(
                """
                UPDATE unit_turnovers
                SET status = ?, updated_at = ?
                WHERE id = ? AND status IN (?, ?)
                """,
                (
                    TurnoverStatus.IN_MAKE_READY.value,
                    now_iso,
                    turnover_id,
                    TurnoverStatus.SCHEDULED.value,
                    TurnoverStatus.VACATED.value,
                ),
            )

        _recompute_turnover_costs(cursor, turnover_id)
        conn.commit()
        cursor.execute("SELECT * FROM turnover_tasks WHERE id = ?", (task_id,))
        task = _serialize_task(cursor.fetchone())
    finally:
        conn.close()

    if dispatch_completed:
        webhooks.dispatch_event(
            "turnover.task_completed",
            {
                "turnover_id": turnover_id,
                "task_id": task["id"],
                "trade": task["trade"],
                "actual_cost": task["actual_cost"],
            },
        )
    return task


def record_qc_inspection(
    turnover_id: str,
    qc_status: str,
    *,
    qc_inspector: str = "",
    qc_notes: str = "",
) -> dict[str, Any] | None:
    """Record rent-ready QC inspection outcome and auto-promote passed turns to rent_ready."""
    init_turnovers_db()
    if qc_status not in {s.value for s in TurnoverQCStatus}:
        raise ValueError(f"Invalid qc_status: {qc_status}")

    now_iso = _now_iso()
    today_str = _today_str()
    promoted_ready = False

    conn = db_utils.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_turnovers WHERE id = ?", (turnover_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        new_status = str(existing["status"])
        actual_ready = existing["actual_ready_date"]
        if qc_status == TurnoverQCStatus.PASSED.value:
            if new_status in ACTIVE_TURNOVER_STATUSES:
                new_status = TurnoverStatus.RENT_READY.value
                actual_ready = actual_ready or today_str
                promoted_ready = True
        elif qc_status == TurnoverQCStatus.FAILED.value and new_status in (
            TurnoverStatus.QC_INSPECTION.value,
            TurnoverStatus.RENT_READY.value,
        ):
            new_status = TurnoverStatus.IN_MAKE_READY.value

        cursor.execute(
            """
            UPDATE unit_turnovers
            SET qc_status = ?, qc_inspector = ?, qc_notes = ?,
                status = ?, actual_ready_date = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                qc_status,
                qc_inspector.strip(),
                qc_notes.strip(),
                new_status,
                actual_ready,
                now_iso,
                turnover_id,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM unit_turnovers WHERE id = ?", (turnover_id,))
        row = cursor.fetchone()
        tasks = _fetch_tasks_for_turnover(cursor, turnover_id)
        result = _serialize_turnover(row, tasks)
    finally:
        conn.close()

    if qc_status == TurnoverQCStatus.PASSED.value:
        webhooks.dispatch_event(
            "turnover.qc_passed",
            {
                "turnover_id": result["id"],
                "unit_id": result["unit_id"],
                "qc_inspector": result["qc_inspector"],
            },
        )
        if promoted_ready:
            webhooks.dispatch_event(
                "turnover.rent_ready",
                {
                    "turnover_id": result["id"],
                    "unit_id": result["unit_id"],
                    "actual_ready_date": result["actual_ready_date"],
                },
            )
    elif qc_status == TurnoverQCStatus.FAILED.value:
        webhooks.dispatch_event(
            "turnover.qc_failed",
            {
                "turnover_id": result["id"],
                "unit_id": result["unit_id"],
                "qc_notes": result["qc_notes"],
            },
        )
    return result


def mark_turnover_occupied(
    turnover_id: str,
    *,
    incoming_tenant_id: str | None = None,
    notes: str | None = None,
) -> dict[str, Any] | None:
    """Mark a rent-ready unit turnover as occupied by an incoming resident."""
    init_turnovers_db()
    now_iso = _now_iso()

    conn = db_utils.get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_turnovers WHERE id = ?", (turnover_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        if existing["status"] not in (
            TurnoverStatus.RENT_READY.value,
            TurnoverStatus.OCCUPIED.value,
        ):
            raise ValueError(
                f"Cannot mark turnover occupied from status '{existing['status']}'; "
                "must be 'rent_ready' first"
            )

        if incoming_tenant_id:
            cursor.execute("SELECT id FROM tenants WHERE id = ?", (incoming_tenant_id,))
            if not cursor.fetchone():
                raise ValueError(f"Incoming tenant not found: {incoming_tenant_id}")

        next_tenant = (
            incoming_tenant_id if incoming_tenant_id is not None else existing["incoming_tenant_id"]
        )
        next_notes = notes.strip() if notes is not None else existing["notes"]

        cursor.execute(
            """
            UPDATE unit_turnovers
            SET status = ?, incoming_tenant_id = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (TurnoverStatus.OCCUPIED.value, next_tenant, next_notes, now_iso, turnover_id),
        )
        conn.commit()
        cursor.execute("SELECT * FROM unit_turnovers WHERE id = ?", (turnover_id,))
        row = cursor.fetchone()
        tasks = _fetch_tasks_for_turnover(cursor, turnover_id)
        return _serialize_turnover(row, tasks)
    finally:
        conn.close()


def get_unit_turnover_summary(unit_id: str) -> dict[str, Any]:
    """Return turnover readiness summary for a specific unit."""
    turnovers = list_turnovers(unit_id=unit_id)
    active = [t for t in turnovers if t["status"] in ACTIVE_TURNOVER_STATUSES]
    latest = active[0] if active else (turnovers[0] if turnovers else None)
    return {
        "unit_id": unit_id,
        "total_turnovers": len(turnovers),
        "active_turnovers": len(active),
        "overdue_turnovers": sum(1 for t in active if t["is_overdue"]),
        "latest_status": latest["status"] if latest else "none",
        "latest_target_ready_date": latest["target_ready_date"] if latest else "N/A",
        "latest_qc_status": latest["qc_status"] if latest else "none",
        "latest_tasks_completed": (
            f"{latest['tasks_completed']}/{latest['tasks_total']}" if latest else "0/0"
        ),
        "turnovers": turnovers,
    }


def _days_between(start_iso: str | None, end_iso: str | None) -> int | None:
    if not start_iso or not end_iso:
        return None
    try:
        start = datetime.date.fromisoformat(start_iso[:10])
        end = datetime.date.fromisoformat(end_iso[:10])
    except ValueError:
        return None
    return max(0, (end - start).days)


def get_turnover_metrics() -> dict[str, Any]:
    """Compute portfolio-level unit turnover and make-ready readiness KPIs."""
    turnovers = list_turnovers()
    active = [t for t in turnovers if t["status"] in ACTIVE_TURNOVER_STATUSES]
    rent_ready = [t for t in turnovers if t["status"] == TurnoverStatus.RENT_READY.value]
    occupied = [t for t in turnovers if t["status"] == TurnoverStatus.OCCUPIED.value]
    overdue = [t for t in active if t["is_overdue"]]

    completed_turns = [t for t in turnovers if t["actual_ready_date"]]
    turnaround_days = [
        d
        for t in completed_turns
        if (d := _days_between(t["move_out_date"], t["actual_ready_date"])) is not None
    ]
    avg_turnaround = (
        round(sum(turnaround_days) / len(turnaround_days), 1) if turnaround_days else 0.0
    )

    on_time_count = sum(
        1
        for t in completed_turns
        if t["actual_ready_date"] and t["actual_ready_date"][:10] <= t["target_ready_date"][:10]
    )
    on_time_rate = (
        round((on_time_count / len(completed_turns)) * 100.0, 1) if completed_turns else 100.0
    )

    total_estimated = round(sum(float(t["estimated_cost"]) for t in turnovers), 2)
    total_actual = round(sum(float(t["actual_cost"]) for t in turnovers), 2)

    by_status: dict[str, int] = {}
    for t in turnovers:
        by_status[t["status"]] = by_status.get(t["status"], 0) + 1

    return {
        "total_turnovers": len(turnovers),
        "active_turnovers": len(active),
        "rent_ready_count": len(rent_ready),
        "occupied_count": len(occupied),
        "overdue_count": len(overdue),
        "avg_turnaround_days": avg_turnaround,
        "on_time_readiness_rate_pct": on_time_rate,
        "total_estimated_cost": total_estimated,
        "total_actual_cost": total_actual,
        "by_status": by_status,
    }
