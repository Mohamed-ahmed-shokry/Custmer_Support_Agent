"""Pest control, treatment schedules, and extermination compliance engine."""

from __future__ import annotations

import datetime
import secrets
from datetime import UTC
from enum import StrEnum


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
