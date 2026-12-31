"""Pest control, treatment schedules, and extermination compliance engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum
from typing import Any, cast

from api import db_utils, webhooks


class PestType(StrEnum):
    ANTS = "ants"
    ROACHES = "roaches"
    RODENTS = "rodents"
    BED_BUGS = "bed_bugs"
    TERMITES = "termites"
    WASPS = "wasps"
    SPIDERS = "spiders"
    FLEAS = "fleas"
    OTHER = "other"


class PestSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PestStatus(StrEnum):
    REPORTED = "reported"
    INSPECTING = "inspecting"
    SCHEDULED = "scheduled"
    TREATED = "treated"
    FOLLOW_UP_NEEDED = "follow_up_needed"
    RESOLVED = "resolved"
    CANCELLED = "cancelled"


CLOSED_STATUSES = {PestStatus.RESOLVED.value, PestStatus.CANCELLED.value}
CRITICAL_SEVERITIES = {PestSeverity.HIGH.value, PestSeverity.CRITICAL.value}
MIN_SEEDED_REPORTS = 3


def _generate_report_id() -> str:
    return f"pst_{secrets.token_hex(4)}"


def _generate_treatment_id() -> str:
    return f"trt_{secrets.token_hex(4)}"


def _now_iso() -> str:
    return datetime.datetime.now(UTC).isoformat()


def _today() -> datetime.date:
    return datetime.datetime.now(UTC).date()


def _date_offset_str(days: int) -> str:
    return (_today() + datetime.timedelta(days=days)).isoformat()


def compute_is_follow_up_overdue(
    status: str, follow_up_required: bool, follow_up_date: str | None
) -> bool:
    """Return True when an open report has a required follow-up date in the past."""
    if status in CLOSED_STATUSES or not follow_up_required:
        return False
    if not follow_up_date or not follow_up_date.strip():
        return False
    try:
        due = datetime.date.fromisoformat(follow_up_date.strip()[:10])
    except ValueError:
        return False
    return due < _today()


def _get_conn() -> sqlite3.Connection:
    conn = cast(sqlite3.Connection, db_utils.get_db_connection())
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_pest_control_tables() -> None:
    """Create pest_reports and pest_treatments tables and indexes."""
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pest_reports (
                id TEXT PRIMARY KEY,
                unit_id TEXT NOT NULL,
                pest_type TEXT NOT NULL DEFAULT 'other',
                severity TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'reported',
                description TEXT NOT NULL DEFAULT '',
                reported_by TEXT NOT NULL DEFAULT '',
                reported_at TEXT NOT NULL,
                inspection_date TEXT,
                treatment_date TEXT,
                follow_up_required INTEGER NOT NULL DEFAULT 0,
                follow_up_date TEXT,
                entry_notice_sent INTEGER NOT NULL DEFAULT 0,
                resident_prep_confirmed INTEGER NOT NULL DEFAULT 0,
                vendor_name TEXT NOT NULL DEFAULT '',
                total_treatment_cost REAL NOT NULL DEFAULT 0.0,
                resolution_notes TEXT NOT NULL DEFAULT '',
                resolved_at TEXT,
                session_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pest_treatments (
                id TEXT PRIMARY KEY,
                report_id TEXT NOT NULL,
                treatment_date TEXT NOT NULL,
                method TEXT NOT NULL DEFAULT 'spray',
                product_used TEXT NOT NULL DEFAULT '',
                area_treated TEXT NOT NULL DEFAULT '',
                applied_by TEXT NOT NULL DEFAULT '',
                re_entry_hours INTEGER NOT NULL DEFAULT 4,
                cost REAL NOT NULL DEFAULT 0.0,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (report_id) REFERENCES pest_reports (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pest_reports_unit ON pest_reports(unit_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_pest_reports_status ON pest_reports(status)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_pest_reports_severity ON pest_reports(severity)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_pest_treatments_report ON pest_treatments(report_id)"
        )
        _seed_default_pest_reports(conn)
        conn.commit()


def _seed_default_pest_reports(conn: sqlite3.Connection) -> None:
    """Seed deterministic pest reports and treatments when the table is empty."""
    existing = conn.execute("SELECT COUNT(*) FROM pest_reports").fetchone()[0]
    if existing >= MIN_SEEDED_REPORTS:
        return
    now = _now_iso()
    seeds = [
        (
            "pst_seed_01",
            "unit_101",
            PestType.ANTS.value,
            PestSeverity.MEDIUM.value,
            PestStatus.SCHEDULED.value,
            "Sugar ants reported near kitchen sink and pantry baseboards.",
            "Resident (Unit 101)",
            _date_offset_str(-3),
            _date_offset_str(-1),
            _date_offset_str(2),
            1,
            _date_offset_str(16),
            1,
            1,
            "EcoShield Pest Control",
            0.0,
            "",
            None,
        ),
        (
            "pst_seed_02",
            "unit_102",
            PestType.ROACHES.value,
            PestSeverity.HIGH.value,
            PestStatus.FOLLOW_UP_NEEDED.value,
            "German roach sighting behind refrigerator; initial gel treatment applied.",
            "Maintenance Tech",
            _date_offset_str(-14),
            _date_offset_str(-13),
            _date_offset_str(-10),
            1,
            _date_offset_str(-2),
            1,
            0,
            "Apex Exterminators",
            185.0,
            "Initial gel baiting complete; follow-up inspection required.",
            None,
        ),
        (
            "pst_seed_03",
            "unit_201",
            PestType.WASPS.value,
            PestSeverity.LOW.value,
            PestStatus.RESOLVED.value,
            "Small wasp nest removed from balcony railing.",
            "Property Manager",
            _date_offset_str(-25),
            _date_offset_str(-24),
            _date_offset_str(-22),
            0,
            None,
            1,
            1,
            "EcoShield Pest Control",
            120.0,
            "Nest safely removed and perimeter sprayed.",
            _date_offset_str(-20),
        ),
    ]
    conn.executemany(
        """
        INSERT OR IGNORE INTO pest_reports (
            id, unit_id, pest_type, severity, status, description, reported_by,
            reported_at, inspection_date, treatment_date, follow_up_required,
            follow_up_date, entry_notice_sent, resident_prep_confirmed,
            vendor_name, total_treatment_cost, resolution_notes, resolved_at,
            session_id, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
        """,
        [(*row, now, now) for row in seeds],
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO pest_treatments (
            id, report_id, treatment_date, method, product_used, area_treated,
            applied_by, re_entry_hours, cost, notes, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "trt_seed_01",
            "pst_seed_02",
            _date_offset_str(-10),
            "gel_bait",
            "Advion Cockroach Gel",
            "Kitchen behind appliances",
            "Apex Exterminators",
            2,
            185.0,
            "Applied gel in cracks, crevices, and behind fridge.",
            now,
        ),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO pest_treatments (
            id, report_id, treatment_date, method, product_used, area_treated,
            applied_by, re_entry_hours, cost, notes, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "trt_seed_02",
            "pst_seed_03",
            _date_offset_str(-22),
            "nest_removal",
            "Wasp Freeze Aerosol",
            "Exterior balcony railing",
            "EcoShield Pest Control",
            1,
            120.0,
            "Removed nest and applied residual barrier.",
            now,
        ),
    )


def _validate_enum(value: str, enum_cls: type[StrEnum], label: str) -> str:
    cleaned = value.strip().lower()
    valid = {m.value for m in enum_cls}
    if cleaned not in valid:
        raise ValueError(f"Invalid {label} '{value}'. Must be one of: {sorted(valid)}")
    return cleaned


def _row_to_treatment(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "report_id": row["report_id"],
        "treatment_date": row["treatment_date"],
        "method": row["method"],
        "product_used": row["product_used"],
        "area_treated": row["area_treated"],
        "applied_by": row["applied_by"],
        "re_entry_hours": int(row["re_entry_hours"]),
        "cost": float(row["cost"]),
        "notes": row["notes"],
        "created_at": row["created_at"],
    }


def _row_to_report(
    row: sqlite3.Row, treatments: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    status = row["status"]
    follow_up_required = bool(row["follow_up_required"])
    follow_up_date = row["follow_up_date"]
    return {
        "id": row["id"],
        "unit_id": row["unit_id"],
        "pest_type": row["pest_type"],
        "severity": row["severity"],
        "status": status,
        "description": row["description"],
        "reported_by": row["reported_by"],
        "reported_at": row["reported_at"],
        "inspection_date": row["inspection_date"],
        "treatment_date": row["treatment_date"],
        "follow_up_required": follow_up_required,
        "follow_up_date": follow_up_date,
        "is_follow_up_overdue": compute_is_follow_up_overdue(
            status, follow_up_required, follow_up_date
        ),
        "entry_notice_sent": bool(row["entry_notice_sent"]),
        "resident_prep_confirmed": bool(row["resident_prep_confirmed"]),
        "vendor_name": row["vendor_name"],
        "total_treatment_cost": float(row["total_treatment_cost"]),
        "resolution_notes": row["resolution_notes"],
        "resolved_at": row["resolved_at"],
        "session_id": row["session_id"],
        "treatments": treatments if treatments is not None else [],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_pest_report(  # noqa: PLR0913, PLR0917
    unit_id: str,
    pest_type: str = "other",
    severity: str = "medium",
    description: str = "",
    reported_by: str = "",
    inspection_date: str | None = None,
    treatment_date: str | None = None,
    follow_up_required: bool = False,
    follow_up_date: str | None = None,
    entry_notice_sent: bool = False,
    resident_prep_confirmed: bool = False,
    vendor_name: str = "",
    session_id: str | None = None,
) -> dict[str, Any]:
    """Create a new pest control report and emit pest.reported webhook."""
    if not unit_id or not unit_id.strip():
        raise ValueError("unit_id is required")
    valid_type = _validate_enum(pest_type, PestType, "pest_type")
    valid_severity = _validate_enum(severity, PestSeverity, "severity")
    init_pest_control_tables()
    report_id = _generate_report_id()
    now = _now_iso()
    reported_at = _today().isoformat()
    status = PestStatus.SCHEDULED.value if treatment_date else PestStatus.REPORTED.value
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO pest_reports (
                id, unit_id, pest_type, severity, status, description, reported_by,
                reported_at, inspection_date, treatment_date, follow_up_required,
                follow_up_date, entry_notice_sent, resident_prep_confirmed,
                vendor_name, total_treatment_cost, resolution_notes, resolved_at,
                session_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.0, '', NULL, ?, ?, ?)
            """,
            (
                report_id,
                unit_id.strip(),
                valid_type,
                valid_severity,
                status,
                description.strip(),
                reported_by.strip(),
                reported_at,
                inspection_date,
                treatment_date,
                int(follow_up_required),
                follow_up_date,
                int(entry_notice_sent),
                int(resident_prep_confirmed),
                vendor_name.strip(),
                session_id,
                now,
                now,
            ),
        )
        conn.commit()
    created = get_pest_report(report_id)
    assert created is not None
    webhooks.dispatch_event(
        "pest.reported",
        {"report_id": report_id, "unit_id": created["unit_id"], "severity": valid_severity},
    )
    return created


def get_pest_report(report_id: str) -> dict[str, Any] | None:
    """Retrieve a single pest report with its treatment logs."""
    init_pest_control_tables()
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM pest_reports WHERE id = ?", (report_id,)).fetchone()
        if not row:
            return None
        logs = conn.execute(
            "SELECT * FROM pest_treatments WHERE report_id = ? "
            "ORDER BY treatment_date DESC, created_at DESC",
            (report_id,),
        ).fetchall()
    return _row_to_report(row, [_row_to_treatment(log) for log in logs])


def list_pest_reports(
    unit_id: str | None = None,
    status: str | None = None,
    severity: str | None = None,
    pest_type: str | None = None,
    overdue_only: bool = False,
) -> list[dict[str, Any]]:
    """List pest control reports with optional filters."""
    clauses: list[str] = []
    params: list[Any] = []
    if unit_id:
        clauses.append("unit_id = ?")
        params.append(unit_id.strip())
    if status:
        clauses.append("status = ?")
        params.append(_validate_enum(status, PestStatus, "status"))
    if severity:
        clauses.append("severity = ?")
        params.append(_validate_enum(severity, PestSeverity, "severity"))
    if pest_type:
        clauses.append("pest_type = ?")
        params.append(_validate_enum(pest_type, PestType, "pest_type"))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    init_pest_control_tables()
    with _get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM pest_reports {where} ORDER BY created_at DESC", params
        ).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            logs = conn.execute(
                "SELECT * FROM pest_treatments WHERE report_id = ? ORDER BY treatment_date DESC",
                (row["id"],),
            ).fetchall()
            item = _row_to_report(row, [_row_to_treatment(log) for log in logs])
            if overdue_only and not item["is_follow_up_overdue"]:
                continue
            results.append(item)
    return results


def _normalize_report_update(key: str, raw_value: Any) -> Any:
    if key == "pest_type":
        return _validate_enum(str(raw_value), PestType, "pest_type")
    if key == "severity":
        return _validate_enum(str(raw_value), PestSeverity, "severity")
    if key == "status":
        return _validate_enum(str(raw_value), PestStatus, "status")
    if key in {"follow_up_required", "entry_notice_sent", "resident_prep_confirmed"}:
        return int(bool(raw_value))
    if isinstance(raw_value, str):
        return raw_value.strip()
    return raw_value


_UPDATABLE_FIELDS = {
    "pest_type",
    "severity",
    "status",
    "description",
    "inspection_date",
    "treatment_date",
    "follow_up_required",
    "follow_up_date",
    "entry_notice_sent",
    "resident_prep_confirmed",
    "vendor_name",
    "resolution_notes",
}


def update_pest_report(report_id: str, **updates: Any) -> dict[str, Any] | None:
    """Update mutable fields on a pest report and emit pest.updated webhook."""
    existing = get_pest_report(report_id)
    if not existing:
        return None
    set_clauses: list[str] = []
    params: list[Any] = []
    for key, raw_value in updates.items():
        if key not in _UPDATABLE_FIELDS or raw_value is None:
            continue
        set_clauses.append(f"{key} = ?")
        params.append(_normalize_report_update(key, raw_value))
    if not set_clauses:
        return existing
    if "status" in updates and updates["status"] == PestStatus.SCHEDULED.value:
        event = "pest.scheduled"
    else:
        event = "pest.updated"
    set_clauses.append("updated_at = ?")
    params.append(_now_iso())
    params.append(report_id)
    with _get_conn() as conn:
        conn.execute(f"UPDATE pest_reports SET {', '.join(set_clauses)} WHERE id = ?", params)
        conn.commit()
    updated = get_pest_report(report_id)
    if updated:
        webhooks.dispatch_event(
            event,
            {
                "report_id": report_id,
                "unit_id": updated["unit_id"],
                "status": updated["status"],
            },
        )
    return updated


def delete_pest_report(report_id: str) -> bool:
    """Delete a pest control report (cascades treatments)."""
    init_pest_control_tables()
    with _get_conn() as conn:
        cur = conn.execute("DELETE FROM pest_reports WHERE id = ?", (report_id,))
        conn.commit()
    return cur.rowcount > 0


def log_pest_treatment(  # noqa: PLR0913, PLR0917
    report_id: str,
    treatment_date: str | None = None,
    method: str = "spray",
    product_used: str = "",
    area_treated: str = "",
    applied_by: str = "",
    re_entry_hours: int = 4,
    cost: float = 0.0,
    follow_up_required: bool = False,
    follow_up_date: str | None = None,
    notes: str = "",
) -> dict[str, Any] | None:
    """Log an extermination treatment, roll up cost, and update report status."""
    existing = get_pest_report(report_id)
    if not existing:
        return None
    if cost < 0:
        raise ValueError("cost cannot be negative")
    if re_entry_hours < 0:
        raise ValueError("re_entry_hours cannot be negative")
    treatment_id = _generate_treatment_id()
    t_date = treatment_date.strip() if treatment_date and treatment_date.strip() else (
        _today().isoformat()
    )
    now = _now_iso()
    new_status = (
        PestStatus.FOLLOW_UP_NEEDED.value if follow_up_required else PestStatus.TREATED.value
    )
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO pest_treatments (
                id, report_id, treatment_date, method, product_used, area_treated,
                applied_by, re_entry_hours, cost, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                treatment_id,
                report_id,
                t_date,
                method.strip() or "spray",
                product_used.strip(),
                area_treated.strip(),
                applied_by.strip(),
                int(re_entry_hours),
                float(cost),
                notes.strip(),
                now,
            ),
        )
        total_row = conn.execute(
            "SELECT COALESCE(SUM(cost), 0.0) FROM pest_treatments WHERE report_id = ?",
            (report_id,),
        ).fetchone()
        new_total = float(total_row[0]) if total_row else 0.0
        conn.execute(
            """
            UPDATE pest_reports
            SET total_treatment_cost = ?, treatment_date = ?, status = ?,
                follow_up_required = ?, follow_up_date = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                new_total,
                t_date,
                new_status,
                int(follow_up_required),
                follow_up_date if follow_up_required else existing["follow_up_date"],
                now,
                report_id,
            ),
        )
        conn.commit()
    updated = get_pest_report(report_id)
    if updated:
        webhooks.dispatch_event(
            "pest.treated",
            {
                "report_id": report_id,
                "treatment_id": treatment_id,
                "unit_id": updated["unit_id"],
                "total_treatment_cost": updated["total_treatment_cost"],
            },
        )
        if updated["is_follow_up_overdue"]:
            webhooks.dispatch_event(
                "pest.follow_up_overdue",
                {"report_id": report_id, "unit_id": updated["unit_id"]},
            )
    return updated


def resolve_pest_report(report_id: str, resolution_notes: str = "") -> dict[str, Any] | None:
    """Mark a pest control report as resolved and emit pest.resolved webhook."""
    existing = get_pest_report(report_id)
    if not existing:
        return None
    now = _now_iso()
    notes = resolution_notes.strip() or existing["resolution_notes"]
    with _get_conn() as conn:
        conn.execute(
            """
            UPDATE pest_reports
            SET status = ?, follow_up_required = 0, resolution_notes = ?,
                resolved_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (PestStatus.RESOLVED.value, notes, _today().isoformat(), now, report_id),
        )
        conn.commit()
    updated = get_pest_report(report_id)
    if updated:
        webhooks.dispatch_event(
            "pest.resolved",
            {"report_id": report_id, "unit_id": updated["unit_id"]},
        )
    return updated


def cancel_pest_report(report_id: str, reason: str = "") -> dict[str, Any] | None:
    """Cancel a pest control report."""
    existing = get_pest_report(report_id)
    if not existing:
        return None
    now = _now_iso()
    notes = reason.strip() or existing["resolution_notes"]
    with _get_conn() as conn:
        conn.execute(
            """
            UPDATE pest_reports
            SET status = ?, follow_up_required = 0, resolution_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (PestStatus.CANCELLED.value, notes, now, report_id),
        )
        conn.commit()
    updated = get_pest_report(report_id)
    if updated:
        webhooks.dispatch_event(
            "pest.updated",
            {
                "report_id": report_id,
                "unit_id": updated["unit_id"],
                "status": PestStatus.CANCELLED.value,
            },
        )
    return updated


def get_unit_pest_summary(unit_id: str) -> dict[str, Any]:
    """Summarize pest control activity and upcoming treatments for a single unit."""
    items = list_pest_reports(unit_id=unit_id)
    open_items = [r for r in items if r["status"] not in CLOSED_STATUSES]
    critical_count = sum(1 for r in open_items if r["severity"] in CRITICAL_SEVERITIES)
    follow_up_count = sum(
        1 for r in open_items if r["follow_up_required"] or r["is_follow_up_overdue"]
    )
    overdue_count = sum(1 for r in open_items if r["is_follow_up_overdue"])
    future_treatments = sorted(
        r["treatment_date"]
        for r in open_items
        if r.get("treatment_date") and r["treatment_date"] >= _today().isoformat()
    )
    resolved_dates = sorted(
        (r["resolved_at"] for r in items if r.get("resolved_at")),
        reverse=True,
    )
    total_cost = round(sum(r["total_treatment_cost"] for r in items), 2)
    return {
        "unit_id": unit_id,
        "total_reports": len(items),
        "open_reports": len(open_items),
        "critical_count": critical_count,
        "follow_up_count": follow_up_count,
        "overdue_follow_ups": overdue_count,
        "next_treatment_date": future_treatments[0] if future_treatments else None,
        "last_resolved_date": resolved_dates[0] if resolved_dates else None,
        "total_treatment_cost": total_cost,
    }


def _compute_avg_resolution_days(items: list[dict[str, Any]]) -> float:
    deltas: list[int] = []
    for r in items:
        if r["status"] != PestStatus.RESOLVED.value or not r.get("resolved_at"):
            continue
        try:
            start = datetime.date.fromisoformat(str(r["reported_at"])[:10])
            end = datetime.date.fromisoformat(str(r["resolved_at"])[:10])
            deltas.append(max(0, (end - start).days))
        except ValueError:
            continue
    return round(sum(deltas) / len(deltas), 1) if deltas else 0.0


def get_pest_metrics() -> dict[str, Any]:
    """Compute portfolio-wide pest control and extermination compliance KPIs."""
    items = list_pest_reports()
    open_items = [r for r in items if r["status"] not in CLOSED_STATUSES]
    pending_entry_notices = sum(
        1
        for r in open_items
        if r["status"] in {PestStatus.SCHEDULED.value, PestStatus.INSPECTING.value}
        and not r["entry_notice_sent"]
    )
    return {
        "total_reports": len(items),
        "open_reports": len(open_items),
        "resolved_reports": sum(1 for r in items if r["status"] == PestStatus.RESOLVED.value),
        "critical_open_count": sum(
            1 for r in open_items if r["severity"] in CRITICAL_SEVERITIES
        ),
        "overdue_follow_ups": sum(1 for r in open_items if r["is_follow_up_overdue"]),
        "pending_entry_notices": pending_entry_notices,
        "total_treatment_cost": round(sum(r["total_treatment_cost"] for r in items), 2),
        "avg_resolution_days": _compute_avg_resolution_days(items),
    }
