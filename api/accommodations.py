"""Fair Housing Act (FHA) & ADA reasonable accommodation and modification requests engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum

from api import db_utils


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


def init_accommodations_db(conn: sqlite3.Connection | None = None) -> None:
    """Initialize SQLite table, indexes, and deterministic seed data for accommodations."""
    close_conn = False
    if conn is None:
        conn = db_utils.get_db_connection()
        close_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS accommodation_requests (
                id TEXT PRIMARY KEY,
                unit_id TEXT NOT NULL REFERENCES units(id) ON DELETE CASCADE,
                tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                request_kind TEXT NOT NULL DEFAULT 'reasonable_accommodation',
                category TEXT NOT NULL DEFAULT 'other',
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'submitted',
                verification_status TEXT NOT NULL DEFAULT 'not_required',
                verification_provider_type TEXT NOT NULL DEFAULT '',
                interactive_notes TEXT NOT NULL DEFAULT '',
                decision_notes TEXT NOT NULL DEFAULT '',
                alternative_offered TEXT NOT NULL DEFAULT '',
                estimated_cost REAL NOT NULL DEFAULT 0.0,
                cost_bearer TEXT NOT NULL DEFAULT 'na',
                response_due_date TEXT NOT NULL,
                decided_at TEXT,
                completed_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_acc_tenant_status "
            "ON accommodation_requests(tenant_id, status)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_acc_unit ON accommodation_requests(unit_id)"
        )

        _seed_accommodations_data(cursor)
        conn.commit()
    finally:
        if close_conn:
            conn.close()


def _seed_accommodations_data(cursor: sqlite3.Cursor) -> None:
    """Seed initial Fair Housing / ADA accommodation & modification requests if empty."""
    cursor.execute("SELECT COUNT(*) FROM accommodation_requests")
    if cursor.fetchone()[0] >= MIN_SEEDED_REQUESTS:
        return

    cursor.execute("SELECT id, unit_id FROM tenants LIMIT 2")
    tenants = cursor.fetchall()
    if not tenants:
        return

    now_iso = _now_iso()
    due_str = _compute_due_date(10)

    t1_id, u1_id = str(tenants[0][0]), str(tenants[0][1])
    cursor.execute(
        """
        INSERT OR IGNORE INTO accommodation_requests (
            id, unit_id, tenant_id, request_kind, category, title, description,
            status, verification_status, verification_provider_type, interactive_notes,
            estimated_cost, cost_bearer, response_due_date, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "acc_seed_01",
            u1_id,
            t1_id,
            RequestKind.REASONABLE_ACCOMMODATION.value,
            AccommodationCategory.ACCESSIBLE_PARKING.value,
            "Reserved Accessible Parking Space Near Elevator",
            "Request reserved ADA-width parking stall closest to Main Tower elevator lobby.",
            AccommodationStatus.INTERACTIVE_PROCESS.value,
            VerificationStatus.VERIFIED.value,
            "licensed_healthcare_provider",
            "Verified disability nexus; reviewing garage stall A-01 availability.",
            0.0,
            CostBearer.LANDLORD.value,
            due_str,
            now_iso,
            now_iso,
        ),
    )

    if len(tenants) > 1:
        t2_id, u2_id = str(tenants[1][0]), str(tenants[1][1])
        cursor.execute(
            """
            INSERT OR IGNORE INTO accommodation_requests (
                id, unit_id, tenant_id, request_kind, category, title, description,
                status, verification_status, decision_notes, estimated_cost, cost_bearer,
                response_due_date, decided_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "acc_seed_02",
                u2_id,
                t2_id,
                RequestKind.REASONABLE_MODIFICATION.value,
                AccommodationCategory.PHYSICAL_UNIT_MODIFICATION.value,
                "Install Bathroom Grab Bars",
                "Install stainless steel ADA-compliant grab bars in primary shower stall.",
                AccommodationStatus.APPROVED.value,
                VerificationStatus.NOT_REQUIRED.value,
                "Approved promptly; maintenance scheduled for installation.",
                275.0,
                CostBearer.RESIDENT.value,
                due_str,
                now_iso,
                now_iso,
                now_iso,
            ),
        )
