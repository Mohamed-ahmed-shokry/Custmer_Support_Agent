"""Pest control, treatment schedules, and extermination compliance engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum
from typing import cast

from api import db_utils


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
        conn.commit()
