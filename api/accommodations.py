"""Fair Housing Act (FHA) & ADA reasonable accommodation and modification requests engine."""

from __future__ import annotations

import datetime
import secrets
from datetime import UTC
from enum import StrEnum


class RequestKind(StrEnum):
    REASONABLE_ACCOMMODATION = "reasonable_accommodation"
    REASONABLE_MODIFICATION = "reasonable_modification"


class AccommodationCategory(StrEnum):
    ASSISTANCE_ANIMAL = "assistance_animal"
    ACCESSIBLE_PARKING = "accessible_parking"
    PHYSICAL_UNIT_MODIFICATION = "physical_unit_modification"
    LEASE_POLICY_EXCEPTION = "lease_policy_exception"
    COMMUNICATION_AID = "communication_aid"
    TRANSFER_ACCESSIBLE_UNIT = "transfer_accessible_unit"
    OTHER = "other"


class AccommodationStatus(StrEnum):
    SUBMITTED = "submitted"
    INTERACTIVE_PROCESS = "interactive_process"
    VERIFICATION_REQUESTED = "verification_requested"
    APPROVED = "approved"
    APPROVED_ALTERNATIVE = "approved_alternative"
    DENIED = "denied"
    COMPLETED = "completed"
    WITHDRAWN = "withdrawn"


class VerificationStatus(StrEnum):
    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    RECEIVED = "received"
    VERIFIED = "verified"
    INSUFFICIENT = "insufficient"


class CostBearer(StrEnum):
    LANDLORD = "landlord"
    RESIDENT = "resident"
    SHARED = "shared"
    NA = "na"


DEFAULT_RESPONSE_SLA_DAYS = 10
MIN_SEEDED_REQUESTS = 2


def _generate_request_id() -> str:
    return f"acc_{secrets.token_hex(4)}"


def _now_iso() -> str:
    return datetime.datetime.now(UTC).isoformat()


def _today_str() -> str:
    return datetime.datetime.now(UTC).strftime("%Y-%m-%d")


def _compute_due_date(days: int = DEFAULT_RESPONSE_SLA_DAYS) -> str:
    return (datetime.datetime.now(UTC).date() + datetime.timedelta(days=max(1, days))).isoformat()
