"""Key & lockbox inventory, master-key audit, and rekeying compliance engine."""

from __future__ import annotations

import datetime
import secrets
from datetime import UTC
from enum import StrEnum


class KeyType(StrEnum):
    UNIT = "unit"
    MAILBOX = "mailbox"
    STORAGE = "storage"
    MASTER = "master"
    GATE = "gate"
    LOCKBOX = "lockbox"
    OTHER = "other"


class KeyStatus(StrEnum):
    AVAILABLE = "available"
    CHECKED_OUT = "checked_out"
    LOST = "lost"
    REKEY_PENDING = "rekey_pending"
    RETIRED = "retired"


CLOSED_STATUSES = {KeyStatus.RETIRED.value}
REKEYABLE_TYPES = {KeyType.UNIT.value, KeyType.MASTER.value, KeyType.STORAGE.value}
MIN_SEEDED_KEYS = 3


def _generate_key_id() -> str:
    return f"key_{secrets.token_hex(4)}"


def _generate_checkout_id() -> str:
    return f"kco_{secrets.token_hex(4)}"


def _now_iso() -> str:
    return datetime.datetime.now(UTC).isoformat()


def _today() -> datetime.date:
    return datetime.datetime.now(UTC).date()


def _date_offset_str(days: int) -> str:
    return (_today() + datetime.timedelta(days=days)).isoformat()


def compute_is_checkout_overdue(due_date: str | None, returned_at: str | None) -> bool:
    """Return True when an unreturned checkout is past its due date."""
    if returned_at or not due_date or not due_date.strip():
        return False
    try:
        due = datetime.date.fromisoformat(due_date.strip()[:10])
    except ValueError:
        return False
    return due < _today()
