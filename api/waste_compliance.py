"""Trash, recycling, and bulk pickup compliance engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum
from typing import Any, cast

from api import db_utils, webhooks


class WasteCategory(StrEnum):
    BULK_PICKUP = "bulk_pickup"
    MISSED_PICKUP = "missed_pickup"
    VALET_VIOLATION = "valet_violation"
    CONTAMINATION = "contamination"
    ILLEGAL_DUMPING = "illegal_dumping"
    BIN_REPLACEMENT = "bin_replacement"
    RECYCLING_INQUIRY = "recycling_inquiry"
    OTHER = "other"


class WasteSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class WasteStatus(StrEnum):
    OPEN = "open"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FINED = "fined"
    CANCELLED = "cancelled"


CLOSED_STATUSES = {WasteStatus.COMPLETED.value, WasteStatus.CANCELLED.value}
VIOLATION_CATEGORIES = {
    WasteCategory.VALET_VIOLATION.value,
    WasteCategory.CONTAMINATION.value,
    WasteCategory.ILLEGAL_DUMPING.value,
}
MIN_SEEDED_REQUESTS = 3


def _generate_request_id() -> str:
    return f"wst_{secrets.token_hex(4)}"


def _generate_log_id() -> str:
    return f"wlg_{secrets.token_hex(4)}"


def _now_iso() -> str:
    return datetime.datetime.now(UTC).isoformat()


def _today() -> datetime.date:
    return datetime.datetime.now(UTC).date()


def _date_offset_str(days: int) -> str:
    return (_today() + datetime.timedelta(days=days)).isoformat()


def compute_is_pickup_overdue(status: str, scheduled_date: str | None) -> bool:
    """Return True when an active request's scheduled pickup date is in the past."""
    if status in CLOSED_STATUSES or not scheduled_date or not scheduled_date.strip():
        return False
    try:
        scheduled = datetime.date.fromisoformat(scheduled_date.strip()[:10])
    except ValueError:
        return False
    return scheduled < _today()


def _get_conn() -> sqlite3.Connection:
    conn = cast(sqlite3.Connection, db_utils.get_db_connection())
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_waste_tables() -> None:
    """Create waste_requests and waste_logs tables and indexes."""
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS waste_requests (
                id TEXT PRIMARY KEY,
                unit_id TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'other',
                severity TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'open',
                description TEXT NOT NULL DEFAULT '',
                reported_by TEXT NOT NULL DEFAULT '',
                scheduled_date TEXT,
                hauler_name TEXT NOT NULL DEFAULT '',
                total_disposal_fee REAL NOT NULL DEFAULT 0.0,
                fine_amount REAL NOT NULL DEFAULT 0.0,
                resolution_notes TEXT NOT NULL DEFAULT '',
                completed_at TEXT,
                session_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS waste_logs (
                id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                action_date TEXT NOT NULL,
                action_type TEXT NOT NULL DEFAULT 'pickup',
                vendor_name TEXT NOT NULL DEFAULT '',
                volume_desc TEXT NOT NULL DEFAULT '',
                fee REAL NOT NULL DEFAULT 0.0,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (request_id) REFERENCES waste_requests (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_waste_requests_unit ON waste_requests(unit_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_waste_requests_category ON waste_requests(category)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_waste_requests_status ON waste_requests(status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_waste_logs_request ON waste_logs(request_id)"
        )
        _seed_default_waste_requests(conn)
        conn.commit()


def _seed_default_waste_requests(conn: sqlite3.Connection) -> None:
    """Seed deterministic waste/recycling requests and logs when empty."""
    existing = conn.execute("SELECT COUNT(*) FROM waste_requests").fetchone()[0]
    if existing >= MIN_SEEDED_REQUESTS:
        return
    now = _now_iso()
    seeds = [
        (
            "wst_seed_01",
            "unit_101",
            WasteCategory.BULK_PICKUP.value,
            WasteSeverity.LOW.value,
            WasteStatus.SCHEDULED.value,
            "Queen mattress and bed frame scheduled for curbside bulk pickup.",
            "Resident (Unit 101)",
            _date_offset_str(3),
            "Metro Waste Haulers",
            45.0,
            0.0,
            "",
            None,
        ),
        (
            "wst_seed_02",
            "unit_102",
            WasteCategory.CONTAMINATION.value,
            WasteSeverity.HIGH.value,
            WasteStatus.FINED.value,
            "Non-recyclable bags placed in blue recycling bin after prior warning.",
            "Porter Team",
            _date_offset_str(-2),
            "City Recycling Corp",
            35.0,
            50.0,
            "First contamination fine assessed.",
            None,
        ),
        (
            "wst_seed_03",
            "unit_201",
            WasteCategory.MISSED_PICKUP.value,
            WasteSeverity.MEDIUM.value,
            WasteStatus.COMPLETED.value,
            "Valet trash bag missed on Thursday route; picked up next morning.",
            "Resident (Unit 201)",
            _date_offset_str(-5),
            "Valet Living",
            0.0,
            0.0,
            "Cleared on follow-up morning route.",
            _date_offset_str(-4),
        ),
    ]
    conn.executemany(
        """
        INSERT OR IGNORE INTO waste_requests (
            id, unit_id, category, severity, status, description, reported_by,
            scheduled_date, hauler_name, total_disposal_fee, fine_amount,
            resolution_notes, completed_at, session_id, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
        """,
        [(*row, now, now) for row in seeds],
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO waste_logs (
            id, request_id, action_date, action_type, vendor_name,
            volume_desc, fee, notes, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "wlg_seed_01",
            "wst_seed_01",
            _date_offset_str(-1),
            "bulk_fee",
            "Metro Waste Haulers",
            "1 queen mattress + frame",
            45.0,
            "Pre-booked bulk disposal fee.",
            now,
        ),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO waste_logs (
            id, request_id, action_date, action_type, vendor_name,
            volume_desc, fee, notes, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "wlg_seed_02",
            "wst_seed_02",
            _date_offset_str(-2),
            "sorting_fee",
            "City Recycling Corp",
            "2 contaminated bins",
            35.0,
            "Manual sorting surcharge.",
            now,
        ),
    )


def _validate_enum(value: str, enum_cls: type[StrEnum], label: str) -> str:
    cleaned = value.strip().lower()
    valid = {m.value for m in enum_cls}
    if cleaned not in valid:
        raise ValueError(f"Invalid {label} '{value}'. Must be one of: {sorted(valid)}")
    return cleaned


def _row_to_log(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "request_id": row["request_id"],
        "action_date": row["action_date"],
        "action_type": row["action_type"],
        "vendor_name": row["vendor_name"],
        "volume_desc": row["volume_desc"],
        "fee": float(row["fee"]),
        "notes": row["notes"],
        "created_at": row["created_at"],
    }


def _row_to_request(
    row: sqlite3.Row, logs: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    status = row["status"]
    scheduled_date = row["scheduled_date"]
    return {
        "id": row["id"],
        "unit_id": row["unit_id"],
        "category": row["category"],
        "severity": row["severity"],
        "status": status,
        "description": row["description"],
        "reported_by": row["reported_by"],
        "scheduled_date": scheduled_date,
        "is_pickup_overdue": compute_is_pickup_overdue(status, scheduled_date),
        "is_violation": row["category"] in VIOLATION_CATEGORIES,
        "hauler_name": row["hauler_name"],
        "total_disposal_fee": float(row["total_disposal_fee"]),
        "fine_amount": float(row["fine_amount"]),
        "resolution_notes": row["resolution_notes"],
        "completed_at": row["completed_at"],
        "session_id": row["session_id"],
        "logs": logs if logs is not None else [],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_waste_request(  # noqa: PLR0913, PLR0917
    unit_id: str,
    category: str = "other",
    severity: str = "medium",
    description: str = "",
    reported_by: str = "",
    scheduled_date: str | None = None,
    hauler_name: str = "",
    session_id: str | None = None,
) -> dict[str, Any]:
    """Create a waste/recycling request or violation and emit waste.created webhook."""
    if not unit_id or not unit_id.strip():
        raise ValueError("unit_id is required")
    valid_cat = _validate_enum(category, WasteCategory, "category")
    valid_sev = _validate_enum(severity, WasteSeverity, "severity")
    init_waste_tables()
    req_id = _generate_request_id()
    now = _now_iso()
    status = WasteStatus.SCHEDULED.value if scheduled_date else WasteStatus.OPEN.value
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO waste_requests (
                id, unit_id, category, severity, status, description, reported_by,
                scheduled_date, hauler_name, total_disposal_fee, fine_amount,
                resolution_notes, completed_at, session_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0.0, 0.0, '', NULL, ?, ?, ?)
            """,
            (
                req_id,
                unit_id.strip(),
                valid_cat,
                valid_sev,
                status,
                description.strip(),
                reported_by.strip(),
                scheduled_date,
                hauler_name.strip(),
                session_id,
                now,
                now,
            ),
        )
        conn.commit()
    created = get_waste_request(req_id)
    assert created is not None
    webhooks.dispatch_event(
        "waste.created",
        {
            "request_id": req_id,
            "unit_id": created["unit_id"],
            "category": valid_cat,
            "is_violation": created["is_violation"],
        },
    )
    return created


def get_waste_request(request_id: str) -> dict[str, Any] | None:
    """Retrieve a single waste request with its itemized action/fee logs."""
    init_waste_tables()
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM waste_requests WHERE id = ?", (request_id,)).fetchone()
        if not row:
            return None
        logs = conn.execute(
            "SELECT * FROM waste_logs WHERE request_id = ? "
            "ORDER BY action_date DESC, created_at DESC",
            (request_id,),
        ).fetchall()
    return _row_to_request(row, [_row_to_log(log) for log in logs])


def list_waste_requests(
    unit_id: str | None = None,
    category: str | None = None,
    status: str | None = None,
    violations_only: bool = False,
    overdue_only: bool = False,
) -> list[dict[str, Any]]:
    """List waste & recycling requests with optional filters."""
    clauses: list[str] = []
    params: list[Any] = []
    if unit_id:
        clauses.append("unit_id = ?")
        params.append(unit_id.strip())
    if category:
        clauses.append("category = ?")
        params.append(_validate_enum(category, WasteCategory, "category"))
    if status:
        clauses.append("status = ?")
        params.append(_validate_enum(status, WasteStatus, "status"))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    init_waste_tables()
    with _get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM waste_requests {where} ORDER BY created_at DESC", params
        ).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            logs = conn.execute(
                "SELECT * FROM waste_logs WHERE request_id = ? ORDER BY action_date DESC",
                (row["id"],),
            ).fetchall()
            item = _row_to_request(row, [_row_to_log(log) for log in logs])
            if violations_only and not item["is_violation"]:
                continue
            if overdue_only and not item["is_pickup_overdue"]:
                continue
            results.append(item)
    return results


_UPDATABLE_FIELDS = {
    "category",
    "severity",
    "status",
    "description",
    "scheduled_date",
    "hauler_name",
    "resolution_notes",
}


def _normalize_waste_update(key: str, raw_value: Any) -> Any:
    if key == "category":
        return _validate_enum(str(raw_value), WasteCategory, "category")
    if key == "severity":
        return _validate_enum(str(raw_value), WasteSeverity, "severity")
    if key == "status":
        return _validate_enum(str(raw_value), WasteStatus, "status")
    if isinstance(raw_value, str):
        return raw_value.strip()
    return raw_value


def update_waste_request(request_id: str, **updates: Any) -> dict[str, Any] | None:
    """Update mutable fields on a waste request and emit waste.updated/scheduled webhook."""
    existing = get_waste_request(request_id)
    if not existing:
        return None
    set_clauses: list[str] = []
    params: list[Any] = []
    for key, raw_value in updates.items():
        if key not in _UPDATABLE_FIELDS or raw_value is None:
            continue
        set_clauses.append(f"{key} = ?")
        params.append(_normalize_waste_update(key, raw_value))
    if not set_clauses:
        return existing
    event = (
        "waste.scheduled"
        if updates.get("status") == WasteStatus.SCHEDULED.value
        else "waste.updated"
    )
    set_clauses.append("updated_at = ?")
    params.append(_now_iso())
    params.append(request_id)
    with _get_conn() as conn:
        conn.execute(f"UPDATE waste_requests SET {', '.join(set_clauses)} WHERE id = ?", params)
        conn.commit()
    updated = get_waste_request(request_id)
    if updated:
        webhooks.dispatch_event(
            event,
            {
                "request_id": request_id,
                "unit_id": updated["unit_id"],
                "status": updated["status"],
            },
        )
    return updated


def delete_waste_request(request_id: str) -> bool:
    """Delete a waste request (cascades logs)."""
    init_waste_tables()
    with _get_conn() as conn:
        cur = conn.execute("DELETE FROM waste_requests WHERE id = ?", (request_id,))
        conn.commit()
    return cur.rowcount > 0


def log_waste_action(  # noqa: PLR0913, PLR0917
    request_id: str,
    action_date: str | None = None,
    action_type: str = "pickup",
    vendor_name: str = "",
    volume_desc: str = "",
    fee: float = 0.0,
    notes: str = "",
) -> dict[str, Any] | None:
    """Record a hauler/disposal action log and roll up disposal fees onto the request."""
    existing = get_waste_request(request_id)
    if not existing:
        return None
    if fee < 0:
        raise ValueError("fee cannot be negative")
    log_id = _generate_log_id()
    a_date = action_date.strip() if action_date and action_date.strip() else _today().isoformat()
    now = _now_iso()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO waste_logs (
                id, request_id, action_date, action_type, vendor_name,
                volume_desc, fee, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                log_id,
                request_id,
                a_date,
                action_type.strip() or "pickup",
                vendor_name.strip(),
                volume_desc.strip(),
                float(fee),
                notes.strip(),
                now,
            ),
        )
        total_row = conn.execute(
            "SELECT COALESCE(SUM(fee), 0.0) FROM waste_logs WHERE request_id = ?",
            (request_id,),
        ).fetchone()
        new_total = float(total_row[0]) if total_row else 0.0
        conn.execute(
            "UPDATE waste_requests SET total_disposal_fee = ?, updated_at = ? WHERE id = ?",
            (new_total, now, request_id),
        )
        conn.commit()
    updated = get_waste_request(request_id)
    if updated:
        webhooks.dispatch_event(
            "waste.log_added",
            {
                "request_id": request_id,
                "log_id": log_id,
                "unit_id": updated["unit_id"],
                "total_disposal_fee": updated["total_disposal_fee"],
            },
        )
    return updated


def assess_waste_fine(
    request_id: str, fine_amount: float, notes: str = ""
) -> dict[str, Any] | None:
    """Assess a compliance fine on a waste/recycling request and emit waste.fined."""
    existing = get_waste_request(request_id)
    if not existing:
        return None
    if fine_amount < 0:
        raise ValueError("fine_amount cannot be negative")
    now = _now_iso()
    merged_notes = notes.strip() or existing["resolution_notes"]
    new_fine = round(float(existing["fine_amount"]) + float(fine_amount), 2)
    with _get_conn() as conn:
        conn.execute(
            """
            UPDATE waste_requests
            SET status = ?, fine_amount = ?, resolution_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (WasteStatus.FINED.value, new_fine, merged_notes, now, request_id),
        )
        conn.commit()
    updated = get_waste_request(request_id)
    if updated:
        webhooks.dispatch_event(
            "waste.fined",
            {
                "request_id": request_id,
                "unit_id": updated["unit_id"],
                "fine_amount": new_fine,
            },
        )
    return updated


def complete_waste_request(request_id: str, resolution_notes: str = "") -> dict[str, Any] | None:
    """Mark a waste/recycling request as completed and emit waste.completed."""
    existing = get_waste_request(request_id)
    if not existing:
        return None
    now = _now_iso()
    notes = resolution_notes.strip() or existing["resolution_notes"]
    with _get_conn() as conn:
        conn.execute(
            """
            UPDATE waste_requests
            SET status = ?, resolution_notes = ?, completed_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (WasteStatus.COMPLETED.value, notes, _today().isoformat(), now, request_id),
        )
        conn.commit()
    updated = get_waste_request(request_id)
    if updated:
        webhooks.dispatch_event(
            "waste.completed",
            {"request_id": request_id, "unit_id": updated["unit_id"]},
        )
    return updated


def cancel_waste_request(request_id: str, reason: str = "") -> dict[str, Any] | None:
    """Cancel a waste/recycling request."""
    existing = get_waste_request(request_id)
    if not existing:
        return None
    now = _now_iso()
    notes = reason.strip() or existing["resolution_notes"]
    with _get_conn() as conn:
        conn.execute(
            """
            UPDATE waste_requests
            SET status = ?, resolution_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (WasteStatus.CANCELLED.value, notes, now, request_id),
        )
        conn.commit()
    updated = get_waste_request(request_id)
    if updated:
        webhooks.dispatch_event(
            "waste.updated",
            {
                "request_id": request_id,
                "unit_id": updated["unit_id"],
                "status": WasteStatus.CANCELLED.value,
            },
        )
    return updated


def get_unit_waste_summary(unit_id: str) -> dict[str, Any]:
    """Summarize waste/recycling requests, violations, and fines for a unit."""
    items = list_waste_requests(unit_id=unit_id)
    open_items = [r for r in items if r["status"] not in CLOSED_STATUSES]
    future_pickups = sorted(
        r["scheduled_date"]
        for r in open_items
        if r.get("scheduled_date") and r["scheduled_date"] >= _today().isoformat()
    )
    return {
        "unit_id": unit_id,
        "total_requests": len(items),
        "open_requests": len(open_items),
        "violation_count": sum(1 for r in open_items if r["is_violation"]),
        "overdue_pickups": sum(1 for r in open_items if r["is_pickup_overdue"]),
        "next_pickup_date": future_pickups[0] if future_pickups else None,
        "total_disposal_fee": round(sum(r["total_disposal_fee"] for r in items), 2),
        "total_fines": round(sum(r["fine_amount"] for r in items), 2),
    }


def get_waste_metrics() -> dict[str, Any]:
    """Compute portfolio-wide waste, recycling, and bulk pickup KPIs."""
    items = list_waste_requests()
    open_items = [r for r in items if r["status"] not in CLOSED_STATUSES]
    return {
        "total_requests": len(items),
        "open_requests": len(open_items),
        "completed_requests": sum(1 for r in items if r["status"] == WasteStatus.COMPLETED.value),
        "active_violations": sum(1 for r in open_items if r["is_violation"]),
        "overdue_pickups": sum(1 for r in open_items if r["is_pickup_overdue"]),
        "bulk_pickups_scheduled": sum(
            1
            for r in open_items
            if r["category"] == WasteCategory.BULK_PICKUP.value
            and r["status"] == WasteStatus.SCHEDULED.value
        ),
        "total_disposal_fees": round(sum(r["total_disposal_fee"] for r in items), 2),
        "total_fines": round(sum(r["fine_amount"] for r in items), 2),
    }
