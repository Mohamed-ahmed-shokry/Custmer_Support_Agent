"""Resident unit transfers, internal upgrades, and waitlist management engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum
from typing import Any

from api import db_utils, webhooks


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


def _row_to_transfer(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite row to a response dictionary with computed rent_delta."""
    d = dict(row)
    current_rent = float(d.get("current_rent") or 0.0)
    target_rent = float(d.get("target_rent") or 0.0)
    d["desired_bedrooms"] = int(d.get("desired_bedrooms") or 1)
    d["transfer_fee"] = float(d.get("transfer_fee") or 0.0)
    d["fee_waived"] = bool(d.get("fee_waived"))
    d["current_rent"] = current_rent
    d["target_rent"] = target_rent
    d["rent_delta"] = round(target_rent - current_rent, 2)
    return d


def _next_waitlist_position(cursor: sqlite3.Cursor) -> int:
    cursor.execute(
        "SELECT COALESCE(MAX(waitlist_position), 0) FROM unit_transfer_requests "
        "WHERE status = ?",
        (TransferStatus.WAITLISTED.value,),
    )
    return int(cursor.fetchone()[0]) + 1


def create_transfer_request(  # noqa: PLR0913
    *,
    tenant_id: str,
    current_unit_id: str,
    target_unit_id: str | None = None,
    desired_bedrooms: int = 2,
    transfer_reason: str = TransferReason.UPGRADE.value,
    preferred_move_date: str | None = None,
    waitlist_priority: str = WaitlistPriority.STANDARD.value,
    transfer_fee: float = DEFAULT_TRANSFER_FEE,
    fee_waived: bool = False,
    current_rent: float = 0.0,
    target_rent: float = 0.0,
    notes: str = "",
) -> dict[str, Any]:
    """Create a resident unit transfer or internal waitlist request."""
    valid_reasons = {r.value for r in TransferReason}
    if transfer_reason not in valid_reasons:
        raise ValueError(f"Invalid transfer_reason: {transfer_reason}")

    valid_priorities = {p.value for p in WaitlistPriority}
    if waitlist_priority not in valid_priorities:
        raise ValueError(f"Invalid waitlist_priority: {waitlist_priority}")

    if desired_bedrooms < 0:
        raise ValueError("desired_bedrooms must be non-negative")
    if transfer_fee < 0:
        raise ValueError("transfer_fee must be non-negative")
    if current_rent < 0 or target_rent < 0:
        raise ValueError("rent amounts must be non-negative")

    clean_target = (target_unit_id or "").strip() or None
    if clean_target and clean_target == current_unit_id:
        raise ValueError("target_unit_id must differ from current_unit_id")

    conn = db_utils.get_db_connection()
    try:
        init_unit_transfers_db(conn)
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM tenants WHERE id = ?", (tenant_id,))
        if not cursor.fetchone():
            raise ValueError(f"Tenant not found: {tenant_id}")

        cursor.execute("SELECT id FROM units WHERE id = ?", (current_unit_id,))
        if not cursor.fetchone():
            raise ValueError(f"Unit not found: {current_unit_id}")

        if clean_target:
            cursor.execute("SELECT id FROM units WHERE id = ?", (clean_target,))
            if not cursor.fetchone():
                raise ValueError(f"Target unit not found: {clean_target}")

        req_id = _generate_transfer_id()
        now_iso = _now_iso()
        move_str = (preferred_move_date or "").strip() or _future_date_str(30)
        status = (
            TransferStatus.REQUESTED.value
            if clean_target
            else TransferStatus.WAITLISTED.value
        )
        waitlist_pos = None if clean_target else _next_waitlist_position(cursor)

        cursor.execute(
            """
            INSERT INTO unit_transfer_requests (
                id, tenant_id, current_unit_id, target_unit_id, desired_bedrooms,
                transfer_reason, preferred_move_date, status, waitlist_priority,
                waitlist_position, transfer_fee, fee_waived, pre_transfer_inspection_status,
                current_rent, target_rent, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req_id,
                tenant_id,
                current_unit_id,
                clean_target,
                int(desired_bedrooms),
                transfer_reason,
                move_str,
                status,
                waitlist_priority,
                waitlist_pos,
                float(transfer_fee),
                1 if fee_waived else 0,
                PreTransferInspectionStatus.NOT_SCHEDULED.value,
                float(current_rent),
                float(target_rent),
                notes.strip(),
                now_iso,
                now_iso,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (req_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    result = _row_to_transfer(row)
    webhooks.dispatch_event(
        "transfer.requested",
        {
            "request_id": req_id,
            "tenant_id": tenant_id,
            "current_unit_id": current_unit_id,
            "target_unit_id": clean_target,
            "status": status,
            "waitlist_position": waitlist_pos,
            "transfer_reason": transfer_reason,
        },
    )
    return result


def get_transfer_request(request_id: str) -> dict[str, Any] | None:
    """Retrieve a single unit transfer request by ID."""
    conn = db_utils.get_db_connection()
    try:
        init_unit_transfers_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()
    return _row_to_transfer(row) if row else None


def list_transfer_requests(  # noqa: PLR0913
    *,
    tenant_id: str | None = None,
    current_unit_id: str | None = None,
    target_unit_id: str | None = None,
    status: str | None = None,
    waitlist_priority: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List unit transfer requests with optional filters."""
    conn = db_utils.get_db_connection()
    try:
        init_unit_transfers_db(conn)
        cursor = conn.cursor()
        clauses: list[str] = []
        params: list[Any] = []
        if tenant_id:
            clauses.append("tenant_id = ?")
            params.append(tenant_id)
        if current_unit_id:
            clauses.append("current_unit_id = ?")
            params.append(current_unit_id)
        if target_unit_id:
            clauses.append("target_unit_id = ?")
            params.append(target_unit_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if waitlist_priority:
            clauses.append("waitlist_priority = ?")
            params.append(waitlist_priority)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM unit_transfer_requests {where_sql} ORDER BY created_at DESC LIMIT ?"
        params.append(max(1, min(limit, 500)))
        cursor.execute(sql, params)
        rows = cursor.fetchall()
    finally:
        conn.close()
    return [_row_to_transfer(r) for r in rows]


def update_transfer_request(  # noqa: PLR0913
    request_id: str,
    *,
    status: str | None = None,
    waitlist_priority: str | None = None,
    preferred_move_date: str | None = None,
    transfer_fee: float | None = None,
    fee_waived: bool | None = None,
    notes: str | None = None,
) -> dict[str, Any] | None:
    """Update editable fields on a unit transfer request."""
    valid_statuses = {s.value for s in TransferStatus}
    if status is not None and status not in valid_statuses:
        raise ValueError(f"Invalid status: {status}")

    valid_priorities = {p.value for p in WaitlistPriority}
    if waitlist_priority is not None and waitlist_priority not in valid_priorities:
        raise ValueError(f"Invalid waitlist_priority: {waitlist_priority}")

    if transfer_fee is not None and transfer_fee < 0:
        raise ValueError("transfer_fee must be non-negative")

    conn = db_utils.get_db_connection()
    try:
        init_unit_transfers_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        if not cursor.fetchone():
            return None

        updates: list[str] = []
        params: list[Any] = []
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        if waitlist_priority is not None:
            updates.append("waitlist_priority = ?")
            params.append(waitlist_priority)
        if preferred_move_date is not None:
            updates.append("preferred_move_date = ?")
            params.append(preferred_move_date.strip())
        if transfer_fee is not None:
            updates.append("transfer_fee = ?")
            params.append(float(transfer_fee))
        if fee_waived is not None:
            updates.append("fee_waived = ?")
            params.append(1 if fee_waived else 0)
        if notes is not None:
            updates.append("notes = ?")
            params.append(notes.strip())

        if updates:
            updates.append("updated_at = ?")
            params.append(_now_iso())
            params.append(request_id)
            cursor.execute(
                f"UPDATE unit_transfer_requests SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            conn.commit()

        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()
    return _row_to_transfer(row) if row else None


def offer_transfer_unit(
    request_id: str,
    *,
    target_unit_id: str,
    target_rent: float | None = None,
    notes: str = "",
) -> dict[str, Any] | None:
    """Offer an available target unit to a waitlisted or requested transfer resident."""
    clean_target = target_unit_id.strip()
    if not clean_target:
        raise ValueError("target_unit_id is required")
    if target_rent is not None and target_rent < 0:
        raise ValueError("target_rent must be non-negative")

    conn = db_utils.get_db_connection()
    try:
        init_unit_transfers_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        existing = cursor.fetchone()
        if not existing:
            return None
        if clean_target == str(existing["current_unit_id"]):
            raise ValueError("target_unit_id must differ from current_unit_id")

        cursor.execute("SELECT id FROM units WHERE id = ?", (clean_target,))
        if not cursor.fetchone():
            raise ValueError(f"Target unit not found: {clean_target}")

        now_iso = _now_iso()
        rent_val = (
            float(target_rent)
            if target_rent is not None
            else float(existing["target_rent"] or 0.0)
        )
        merged_notes = notes.strip() or str(existing["notes"] or "")
        cursor.execute(
            """
            UPDATE unit_transfer_requests
            SET target_unit_id = ?, target_rent = ?, status = ?, waitlist_position = NULL,
                offered_at = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                clean_target,
                rent_val,
                TransferStatus.UNIT_OFFERED.value,
                now_iso,
                merged_notes,
                now_iso,
                request_id,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    result = _row_to_transfer(row)
    webhooks.dispatch_event(
        "transfer.unit_offered",
        {
            "request_id": request_id,
            "tenant_id": result["tenant_id"],
            "current_unit_id": result["current_unit_id"],
            "target_unit_id": clean_target,
            "target_rent": rent_val,
        },
    )
    return result


def respond_transfer_offer(
    request_id: str,
    *,
    accepted: bool,
    notes: str = "",
) -> dict[str, Any] | None:
    """Record resident acceptance or decline of an offered transfer unit."""
    conn = db_utils.get_db_connection()
    try:
        init_unit_transfers_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        existing = cursor.fetchone()
        if not existing:
            return None
        if str(existing["status"]) != TransferStatus.UNIT_OFFERED.value:
            raise ValueError(
                f"Offer response only allowed when status is unit_offered "
                f"(current: {existing['status']})"
            )

        now_iso = _now_iso()
        next_status = (
            TransferStatus.OFFER_ACCEPTED.value if accepted else TransferStatus.DECLINED.value
        )
        merged_notes = notes.strip() or str(existing["notes"] or "")
        cursor.execute(
            """
            UPDATE unit_transfer_requests
            SET status = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (next_status, merged_notes, now_iso, request_id),
        )
        conn.commit()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    result = _row_to_transfer(row)
    webhooks.dispatch_event(
        "transfer.offer_accepted" if accepted else "transfer.declined",
        {
            "request_id": request_id,
            "tenant_id": result["tenant_id"],
            "target_unit_id": result["target_unit_id"],
            "accepted": accepted,
        },
    )
    return result


def record_transfer_inspection(
    request_id: str,
    *,
    inspection_status: str,
    notes: str = "",
) -> dict[str, Any] | None:
    """Record pre-transfer unit inspection outcome; passed auto-approves accepted offers."""
    valid_insp = {s.value for s in PreTransferInspectionStatus}
    if inspection_status not in valid_insp:
        raise ValueError(f"Invalid inspection_status: {inspection_status}")

    conn = db_utils.get_db_connection()
    try:
        init_unit_transfers_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        now_iso = _now_iso()
        current_status = str(existing["status"])
        next_status = current_status
        became_approved = False

        if inspection_status == PreTransferInspectionStatus.SCHEDULED.value and current_status in {
            TransferStatus.OFFER_ACCEPTED.value,
            TransferStatus.REQUESTED.value,
        }:
            next_status = TransferStatus.INSPECTION_PENDING.value
        elif inspection_status == PreTransferInspectionStatus.PASSED.value and current_status in {
            TransferStatus.OFFER_ACCEPTED.value,
            TransferStatus.INSPECTION_PENDING.value,
        }:
            next_status = TransferStatus.APPROVED.value
            became_approved = True

        merged_notes = notes.strip() or str(existing["notes"] or "")
        cursor.execute(
            """
            UPDATE unit_transfer_requests
            SET pre_transfer_inspection_status = ?, status = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (inspection_status, next_status, merged_notes, now_iso, request_id),
        )
        conn.commit()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    result = _row_to_transfer(row)
    if became_approved:
        webhooks.dispatch_event(
            "transfer.approved",
            {
                "request_id": request_id,
                "tenant_id": result["tenant_id"],
                "target_unit_id": result["target_unit_id"],
            },
        )
    return result


def complete_transfer_request(
    request_id: str,
    *,
    waive_fee: bool | None = None,
    notes: str = "",
) -> dict[str, Any] | None:
    """Complete an approved or offer-accepted resident unit transfer."""
    conn = db_utils.get_db_connection()
    try:
        init_unit_transfers_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        current_status = str(existing["status"])
        if current_status not in {
            TransferStatus.APPROVED.value,
            TransferStatus.OFFER_ACCEPTED.value,
        }:
            raise ValueError(
                f"Only approved or offer_accepted transfers can be completed "
                f"(current: {current_status})"
            )

        now_iso = _now_iso()
        fee_waived_int = (
            (1 if waive_fee else 0) if waive_fee is not None else int(existing["fee_waived"] or 0)
        )
        merged_notes = notes.strip() or str(existing["notes"] or "")
        cursor.execute(
            """
            UPDATE unit_transfer_requests
            SET status = ?, fee_waived = ?, notes = ?, completed_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                TransferStatus.COMPLETED.value,
                fee_waived_int,
                merged_notes,
                now_iso,
                now_iso,
                request_id,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM unit_transfer_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    result = _row_to_transfer(row)
    webhooks.dispatch_event(
        "transfer.completed",
        {
            "request_id": request_id,
            "tenant_id": result["tenant_id"],
            "current_unit_id": result["current_unit_id"],
            "target_unit_id": result["target_unit_id"],
            "fee_waived": result["fee_waived"],
            "completed_at": result["completed_at"],
        },
    )
    return result


def _summarize_entity_transfers(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute summary counts for a tenant or unit's transfer requests."""
    active = [i for i in items if i["status"] in ACTIVE_TRANSFER_STATUSES]
    waitlisted = [i for i in items if i["status"] == TransferStatus.WAITLISTED.value]
    completed = [i for i in items if i["status"] == TransferStatus.COMPLETED.value]
    return {
        "total_requests": len(items),
        "active_requests": len(active),
        "waitlisted_requests": len(waitlisted),
        "completed_requests": len(completed),
        "latest_request": items[0] if items else None,
        "requests": items,
    }


def get_tenant_transfers_summary(tenant_id: str) -> dict[str, Any]:
    """Return resident unit transfer and waitlist summary."""
    items = list_transfer_requests(tenant_id=tenant_id, limit=200)
    summary = _summarize_entity_transfers(items)
    summary["tenant_id"] = tenant_id
    return summary


def get_unit_transfers_summary(unit_id: str) -> dict[str, Any]:
    """Return unit-scoped transfer summary (inbound target or outbound current unit)."""
    all_items = list_transfer_requests(limit=500)
    matched = [
        i
        for i in all_items
        if i["current_unit_id"] == unit_id or i.get("target_unit_id") == unit_id
    ]
    summary = _summarize_entity_transfers(matched)
    summary["unit_id"] = unit_id
    return summary


def get_transfer_metrics_summary() -> dict[str, Any]:
    """Compute portfolio-wide resident transfer and retention KPIs."""
    items = list_transfer_requests(limit=500)
    total = len(items)
    active_items = [i for i in items if i["status"] in ACTIVE_TRANSFER_STATUSES]
    waitlisted_items = [i for i in items if i["status"] == TransferStatus.WAITLISTED.value]
    offered_items = [i for i in items if i["status"] == TransferStatus.UNIT_OFFERED.value]
    approved_items = [i for i in items if i["status"] == TransferStatus.APPROVED.value]
    completed_items = [i for i in items if i["status"] == TransferStatus.COMPLETED.value]
    declined_items = [
        i
        for i in items
        if i["status"] in {TransferStatus.DECLINED.value, TransferStatus.CANCELLED.value}
    ]
    closed_total = len(completed_items) + len(declined_items)
    conversion_rate_pct = (
        round((len(completed_items) / closed_total) * 100.0, 1) if closed_total > 0 else 0.0
    )

    deltas = [
        float(i["rent_delta"])
        for i in items
        if i["current_rent"] > 0 and i["target_rent"] > 0
    ]
    avg_rent_delta = round(sum(deltas) / len(deltas), 2) if deltas else 0.0
    fees_collected = round(
        sum(float(i["transfer_fee"]) for i in completed_items if not i["fee_waived"]),
        2,
    )

    by_reason: dict[str, int] = {}
    by_status: dict[str, int] = {}
    for item in items:
        r = str(item["transfer_reason"])
        s = str(item["status"])
        by_reason[r] = by_reason.get(r, 0) + 1
        by_status[s] = by_status.get(s, 0) + 1

    return {
        "total_requests": total,
        "active_requests": len(active_items),
        "waitlisted_requests": len(waitlisted_items),
        "offered_requests": len(offered_items),
        "approved_requests": len(approved_items),
        "completed_requests": len(completed_items),
        "conversion_rate_pct": conversion_rate_pct,
        "avg_rent_delta": avg_rent_delta,
        "total_transfer_fees_collected": fees_collected,
        "by_reason": by_reason,
        "by_status": by_status,
    }
