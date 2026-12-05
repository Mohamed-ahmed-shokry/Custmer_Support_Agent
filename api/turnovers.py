"""Unit turnovers, make-ready checklists, and vacancy readiness engine."""

from __future__ import annotations

import datetime
import secrets
from datetime import UTC
from enum import StrEnum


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
