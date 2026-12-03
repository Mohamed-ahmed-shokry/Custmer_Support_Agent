"""Resident unit transfers, internal upgrades, and waitlist management engine."""

from __future__ import annotations

import datetime
import secrets
from datetime import UTC
from enum import StrEnum


class TransferReason(StrEnum):
    UPGRADE = "upgrade"
    DOWNSIZE = "downsize"
    ACCESSIBILITY = "accessibility"
    RELOCATION = "relocation"
    NOISE_OR_NEIGHBOR = "noise_or_neighbor"
    LEASE_RENEWAL_SWITCH = "lease_renewal_switch"
    OTHER = "other"


class TransferStatus(StrEnum):
    REQUESTED = "requested"
    WAITLISTED = "waitlisted"
    UNIT_OFFERED = "unit_offered"
    OFFER_ACCEPTED = "offer_accepted"
    INSPECTION_PENDING = "inspection_pending"
    APPROVED = "approved"
    COMPLETED = "completed"
    DECLINED = "declined"
    CANCELLED = "cancelled"


class WaitlistPriority(StrEnum):
    STANDARD = "standard"
    MEDICAL_ADA = "medical_ada"
    RENEWAL_LOYALTY = "renewal_loyalty"
    URGENT_HABITABILITY = "urgent_habitability"


class PreTransferInspectionStatus(StrEnum):
    NOT_SCHEDULED = "not_scheduled"
    SCHEDULED = "scheduled"
    PASSED = "passed"
    FAILED = "failed"


DEFAULT_TRANSFER_FEE = 350.0
MIN_SEEDED_TRANSFERS = 2

ACTIVE_TRANSFER_STATUSES = {
    TransferStatus.REQUESTED.value,
    TransferStatus.WAITLISTED.value,
    TransferStatus.UNIT_OFFERED.value,
    TransferStatus.OFFER_ACCEPTED.value,
    TransferStatus.INSPECTION_PENDING.value,
    TransferStatus.APPROVED.value,
}


def _generate_transfer_id() -> str:
    return f"xfr_{secrets.token_hex(4)}"


def _now_iso() -> str:
    return datetime.datetime.now(UTC).isoformat()


def _future_date_str(days: int = 30) -> str:
    return (datetime.datetime.now(UTC).date() + datetime.timedelta(days=max(1, days))).isoformat()
