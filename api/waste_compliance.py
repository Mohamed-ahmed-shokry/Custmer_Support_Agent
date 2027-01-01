"""Trash, recycling, and bulk pickup compliance engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum
from typing import cast

from api import db_utils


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
        conn.commit()
