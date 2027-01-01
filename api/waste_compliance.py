"""Trash, recycling, and bulk pickup compliance engine."""

from __future__ import annotations

import datetime
import secrets
from datetime import UTC
from enum import StrEnum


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
