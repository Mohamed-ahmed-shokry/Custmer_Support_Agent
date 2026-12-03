"""Resident unit transfers, internal upgrades, and waitlist management engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum

from api import db_utils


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


def init_unit_transfers_db(conn: sqlite3.Connection | None = None) -> None:
    """Initialize SQLite table, indexes, and deterministic seed data for unit transfers."""
    close_conn = False
    if conn is None:
        conn = db_utils.get_db_connection()
        close_conn = True

    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS unit_transfer_requests (
                id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                current_unit_id TEXT NOT NULL REFERENCES units(id) ON DELETE CASCADE,
                target_unit_id TEXT REFERENCES units(id) ON DELETE SET NULL,
                desired_bedrooms INTEGER NOT NULL DEFAULT 2,
                transfer_reason TEXT NOT NULL DEFAULT 'upgrade',
                preferred_move_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'waitlisted',
                waitlist_priority TEXT NOT NULL DEFAULT 'standard',
                waitlist_position INTEGER,
                transfer_fee REAL NOT NULL DEFAULT 350.0,
                fee_waived INTEGER NOT NULL DEFAULT 0,
                pre_transfer_inspection_status TEXT NOT NULL DEFAULT 'not_scheduled',
                current_rent REAL NOT NULL DEFAULT 0.0,
                target_rent REAL NOT NULL DEFAULT 0.0,
                notes TEXT NOT NULL DEFAULT '',
                offered_at TEXT,
                completed_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_xfr_tenant_status "
            "ON unit_transfer_requests(tenant_id, status)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_xfr_target_unit "
            "ON unit_transfer_requests(target_unit_id)"
        )

        _seed_unit_transfers_data(cursor)
        conn.commit()
    finally:
        if close_conn:
            conn.close()


def _seed_unit_transfers_data(cursor: sqlite3.Cursor) -> None:
    """Seed initial resident unit transfer and waitlist records if empty."""
    cursor.execute("SELECT COUNT(*) FROM unit_transfer_requests")
    if cursor.fetchone()[0] >= MIN_SEEDED_TRANSFERS:
        return

    cursor.execute("SELECT id, unit_id FROM tenants LIMIT 2")
    tenants = cursor.fetchall()
    if not tenants:
        return

    cursor.execute("SELECT id FROM units ORDER BY id ASC LIMIT 5")
    unit_rows = [str(r[0]) for r in cursor.fetchall()]

    now_iso = _now_iso()
    move_str = _future_date_str(30)

    t1_id, u1_id = str(tenants[0][0]), str(tenants[0][1])
    cursor.execute(
        """
        INSERT OR IGNORE INTO unit_transfer_requests (
            id, tenant_id, current_unit_id, target_unit_id, desired_bedrooms,
            transfer_reason, preferred_move_date, status, waitlist_priority,
            waitlist_position, transfer_fee, fee_waived, pre_transfer_inspection_status,
            current_rent, target_rent, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "xfr_seed_01",
            t1_id,
            u1_id,
            None,
            2,
            TransferReason.UPGRADE.value,
            move_str,
            TransferStatus.WAITLISTED.value,
            WaitlistPriority.RENEWAL_LOYALTY.value,
            1,
            DEFAULT_TRANSFER_FEE,
            0,
            PreTransferInspectionStatus.NOT_SCHEDULED.value,
            2200.0,
            2750.0,
            "Long-term resident requesting upgrade to 2BR south-facing floorplan.",
            now_iso,
            now_iso,
        ),
    )

    if len(tenants) > 1:
        t2_id, u2_id = str(tenants[1][0]), str(tenants[1][1])
        target_u = next((u for u in unit_rows if u != u2_id), u1_id)
        cursor.execute(
            """
            INSERT OR IGNORE INTO unit_transfer_requests (
                id, tenant_id, current_unit_id, target_unit_id, desired_bedrooms,
                transfer_reason, preferred_move_date, status, waitlist_priority,
                waitlist_position, transfer_fee, fee_waived, pre_transfer_inspection_status,
                current_rent, target_rent, notes, offered_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "xfr_seed_02",
                t2_id,
                u2_id,
                target_u,
                1,
                TransferReason.ACCESSIBILITY.value,
                _future_date_str(15),
                TransferStatus.UNIT_OFFERED.value,
                WaitlistPriority.MEDICAL_ADA.value,
                None,
                DEFAULT_TRANSFER_FEE,
                1,
                PreTransferInspectionStatus.NOT_SCHEDULED.value,
                2100.0,
                2100.0,
                "Offered ground-floor accessible unit with transfer fee waived.",
                now_iso,
                now_iso,
                now_iso,
            ),
        )
