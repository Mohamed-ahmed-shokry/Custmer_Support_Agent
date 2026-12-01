"""Fair Housing Act (FHA) & ADA reasonable accommodation and modification requests engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum
from typing import Any

from api import db_utils, webhooks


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

OPEN_RESPONSE_STATUSES = {
    AccommodationStatus.SUBMITTED.value,
    AccommodationStatus.INTERACTIVE_PROCESS.value,
    AccommodationStatus.VERIFICATION_REQUESTED.value,
}
ACTIVE_ACCOMMODATION_STATUSES = OPEN_RESPONSE_STATUSES | {
    AccommodationStatus.APPROVED.value,
    AccommodationStatus.APPROVED_ALTERNATIVE.value,
}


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


def _row_to_request(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite row into a response dict with computed SLA overdue flag."""
    d = dict(row)
    today = _today_str()
    due_date = str(d.get("response_due_date") or "")
    status = str(d.get("status") or "")
    d["estimated_cost"] = float(d.get("estimated_cost") or 0.0)
    d["is_response_overdue"] = bool(
        status in OPEN_RESPONSE_STATUSES and due_date and due_date < today
    )
    return d


def create_accommodation_request(  # noqa: PLR0913
    *,
    unit_id: str,
    tenant_id: str,
    title: str,
    request_kind: str = RequestKind.REASONABLE_ACCOMMODATION.value,
    category: str = AccommodationCategory.OTHER.value,
    description: str = "",
    estimated_cost: float = 0.0,
    cost_bearer: str = CostBearer.NA.value,
    response_due_date: str | None = None,
    interactive_notes: str = "",
) -> dict[str, Any]:
    """Create a new Fair Housing / ADA reasonable accommodation or modification request."""
    valid_kinds = {k.value for k in RequestKind}
    if request_kind not in valid_kinds:
        raise ValueError(f"Invalid request_kind: {request_kind}")

    valid_categories = {c.value for c in AccommodationCategory}
    if category not in valid_categories:
        raise ValueError(f"Invalid category: {category}")

    valid_bearers = {b.value for b in CostBearer}
    if cost_bearer not in valid_bearers:
        raise ValueError(f"Invalid cost_bearer: {cost_bearer}")

    clean_title = title.strip()
    if not clean_title:
        raise ValueError("title is required")

    if estimated_cost < 0:
        raise ValueError("estimated_cost must be non-negative")

    conn = db_utils.get_db_connection()
    try:
        init_accommodations_db(conn)
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM units WHERE id = ?", (unit_id,))
        if not cursor.fetchone():
            raise ValueError(f"Unit not found: {unit_id}")

        cursor.execute("SELECT id FROM tenants WHERE id = ?", (tenant_id,))
        if not cursor.fetchone():
            raise ValueError(f"Tenant not found: {tenant_id}")

        req_id = _generate_request_id()
        now_iso = _now_iso()
        due_str = (response_due_date or "").strip() or _compute_due_date(DEFAULT_RESPONSE_SLA_DAYS)

        cursor.execute(
            """
            INSERT INTO accommodation_requests (
                id, unit_id, tenant_id, request_kind, category, title, description,
                status, verification_status, interactive_notes, estimated_cost,
                cost_bearer, response_due_date, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                req_id,
                unit_id,
                tenant_id,
                request_kind,
                category,
                clean_title,
                description.strip(),
                AccommodationStatus.SUBMITTED.value,
                VerificationStatus.NOT_REQUIRED.value,
                interactive_notes.strip(),
                float(estimated_cost),
                cost_bearer,
                due_str,
                now_iso,
                now_iso,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (req_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    result = _row_to_request(row)
    webhooks.dispatch_event(
        "accommodation.submitted",
        {
            "request_id": req_id,
            "tenant_id": tenant_id,
            "unit_id": unit_id,
            "request_kind": request_kind,
            "category": category,
            "title": clean_title,
            "response_due_date": due_str,
        },
    )
    return result


def get_accommodation_request(request_id: str) -> dict[str, Any] | None:
    """Retrieve a single accommodation request by ID."""
    conn = db_utils.get_db_connection()
    try:
        init_accommodations_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()
    return _row_to_request(row) if row else None


def list_accommodation_requests(  # noqa: PLR0913
    *,
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    request_kind: str | None = None,
    category: str | None = None,
    overdue_only: bool = False,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List accommodation requests with optional filters."""
    conn = db_utils.get_db_connection()
    try:
        init_accommodations_db(conn)
        cursor = conn.cursor()
        clauses: list[str] = []
        params: list[Any] = []

        if unit_id:
            clauses.append("unit_id = ?")
            params.append(unit_id)
        if tenant_id:
            clauses.append("tenant_id = ?")
            params.append(tenant_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if request_kind:
            clauses.append("request_kind = ?")
            params.append(request_kind)
        if category:
            clauses.append("category = ?")
            params.append(category)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM accommodation_requests {where_sql} ORDER BY created_at DESC LIMIT ?"
        params.append(max(1, min(limit, 500)))
        cursor.execute(sql, params)
        rows = cursor.fetchall()
    finally:
        conn.close()

    items = [_row_to_request(r) for r in rows]
    if overdue_only:
        items = [item for item in items if item["is_response_overdue"]]
    return items


def update_accommodation_request(  # noqa: PLR0913
    request_id: str,
    *,
    status: str | None = None,
    interactive_notes: str | None = None,
    estimated_cost: float | None = None,
    cost_bearer: str | None = None,
    response_due_date: str | None = None,
) -> dict[str, Any] | None:
    """Update editable fields on an accommodation request."""
    valid_statuses = {s.value for s in AccommodationStatus}
    if status is not None and status not in valid_statuses:
        raise ValueError(f"Invalid status: {status}")

    valid_bearers = {b.value for b in CostBearer}
    if cost_bearer is not None and cost_bearer not in valid_bearers:
        raise ValueError(f"Invalid cost_bearer: {cost_bearer}")

    if estimated_cost is not None and estimated_cost < 0:
        raise ValueError("estimated_cost must be non-negative")

    conn = db_utils.get_db_connection()
    try:
        init_accommodations_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        updates: list[str] = []
        params: list[Any] = []
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        if interactive_notes is not None:
            updates.append("interactive_notes = ?")
            params.append(interactive_notes.strip())
        if estimated_cost is not None:
            updates.append("estimated_cost = ?")
            params.append(float(estimated_cost))
        if cost_bearer is not None:
            updates.append("cost_bearer = ?")
            params.append(cost_bearer)
        if response_due_date is not None:
            updates.append("response_due_date = ?")
            params.append(response_due_date.strip())

        if updates:
            updates.append("updated_at = ?")
            params.append(_now_iso())
            params.append(request_id)
            cursor.execute(
                f"UPDATE accommodation_requests SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            conn.commit()

        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    return _row_to_request(row) if row else None


def request_verification(
    request_id: str,
    *,
    verification_provider_type: str = "",
    interactive_notes: str = "",
) -> dict[str, Any] | None:
    """Request third-party disability/nexus verification (without collecting medical diagnoses)."""
    conn = db_utils.get_db_connection()
    try:
        init_accommodations_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        now_iso = _now_iso()
        merged_notes = interactive_notes.strip() or str(existing["interactive_notes"] or "")
        provider = verification_provider_type.strip() or str(
            existing["verification_provider_type"] or ""
        )

        cursor.execute(
            """
            UPDATE accommodation_requests
            SET status = ?, verification_status = ?, verification_provider_type = ?,
                interactive_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                AccommodationStatus.VERIFICATION_REQUESTED.value,
                VerificationStatus.PENDING.value,
                provider,
                merged_notes,
                now_iso,
                request_id,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    result = _row_to_request(row)
    webhooks.dispatch_event(
        "accommodation.verification_requested",
        {
            "request_id": request_id,
            "tenant_id": result["tenant_id"],
            "unit_id": result["unit_id"],
            "verification_provider_type": result["verification_provider_type"],
        },
    )
    return result


def record_verification(
    request_id: str,
    *,
    verification_status: str,
    verification_provider_type: str = "",
    interactive_notes: str = "",
) -> dict[str, Any] | None:
    """Record third-party verification receipt/outcome and advance interactive process."""
    valid_v = {v.value for v in VerificationStatus}
    if verification_status not in valid_v:
        raise ValueError(f"Invalid verification_status: {verification_status}")

    conn = db_utils.get_db_connection()
    try:
        init_accommodations_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        now_iso = _now_iso()
        provider = verification_provider_type.strip() or str(
            existing["verification_provider_type"] or ""
        )
        merged_notes = interactive_notes.strip() or str(existing["interactive_notes"] or "")
        next_status = str(existing["status"])
        if verification_status in {
            VerificationStatus.RECEIVED.value,
            VerificationStatus.VERIFIED.value,
        } and next_status in {
            AccommodationStatus.SUBMITTED.value,
            AccommodationStatus.VERIFICATION_REQUESTED.value,
        }:
            next_status = AccommodationStatus.INTERACTIVE_PROCESS.value

        cursor.execute(
            """
            UPDATE accommodation_requests
            SET status = ?, verification_status = ?, verification_provider_type = ?,
                interactive_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                next_status,
                verification_status,
                provider,
                merged_notes,
                now_iso,
                request_id,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    return _row_to_request(row) if row else None


def decide_accommodation_request(
    request_id: str,
    *,
    decision: str,
    decision_notes: str = "",
    alternative_offered: str = "",
) -> dict[str, Any] | None:
    """Record a Fair Housing determination (approved, approved_alternative, or denied)."""
    allowed = {
        AccommodationStatus.APPROVED.value,
        AccommodationStatus.APPROVED_ALTERNATIVE.value,
        AccommodationStatus.DENIED.value,
    }
    if decision not in allowed:
        raise ValueError(f"Invalid decision: {decision}")

    if (
        decision == AccommodationStatus.APPROVED_ALTERNATIVE.value
        and not alternative_offered.strip()
    ):
        raise ValueError("alternative_offered is required when decision is approved_alternative")

    conn = db_utils.get_db_connection()
    try:
        init_accommodations_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        now_iso = _now_iso()
        cursor.execute(
            """
            UPDATE accommodation_requests
            SET status = ?, decision_notes = ?, alternative_offered = ?,
                decided_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                decision,
                decision_notes.strip(),
                alternative_offered.strip(),
                now_iso,
                now_iso,
                request_id,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    result = _row_to_request(row)
    event_type = (
        "accommodation.denied"
        if decision == AccommodationStatus.DENIED.value
        else "accommodation.approved"
    )
    webhooks.dispatch_event(
        event_type,
        {
            "request_id": request_id,
            "tenant_id": result["tenant_id"],
            "unit_id": result["unit_id"],
            "decision": decision,
            "alternative_offered": result["alternative_offered"],
        },
    )
    return result


def complete_accommodation_request(
    request_id: str,
    *,
    completion_notes: str = "",
) -> dict[str, Any] | None:
    """Mark an approved accommodation or physical modification as completed."""
    conn = db_utils.get_db_connection()
    try:
        init_accommodations_db(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        existing = cursor.fetchone()
        if not existing:
            return None

        current_status = str(existing["status"])
        if current_status not in {
            AccommodationStatus.APPROVED.value,
            AccommodationStatus.APPROVED_ALTERNATIVE.value,
        }:
            raise ValueError(
                f"Only approved requests can be completed (current status: {current_status})"
            )

        now_iso = _now_iso()
        notes = completion_notes.strip() or str(existing["decision_notes"] or "")
        cursor.execute(
            """
            UPDATE accommodation_requests
            SET status = ?, decision_notes = ?, completed_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                AccommodationStatus.COMPLETED.value,
                notes,
                now_iso,
                now_iso,
                request_id,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM accommodation_requests WHERE id = ?", (request_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    result = _row_to_request(row)
    webhooks.dispatch_event(
        "accommodation.completed",
        {
            "request_id": request_id,
            "tenant_id": result["tenant_id"],
            "unit_id": result["unit_id"],
            "completed_at": result["completed_at"],
        },
    )
    return result


def _summarize_entity_requests(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute common summary counts for a tenant or unit's accommodation requests."""
    active = [i for i in items if i["status"] in ACTIVE_ACCOMMODATION_STATUSES]
    overdue = [i for i in items if i["is_response_overdue"]]
    approved = [
        i
        for i in items
        if i["status"]
        in {
            AccommodationStatus.APPROVED.value,
            AccommodationStatus.APPROVED_ALTERNATIVE.value,
            AccommodationStatus.COMPLETED.value,
        }
    ]
    return {
        "total_requests": len(items),
        "active_requests": len(active),
        "overdue_requests": len(overdue),
        "approved_or_completed": len(approved),
        "latest_request": items[0] if items else None,
        "requests": items,
    }


def get_tenant_accommodations_summary(tenant_id: str) -> dict[str, Any]:
    """Return Fair Housing / ADA accommodation summary for a specific tenant."""
    items = list_accommodation_requests(tenant_id=tenant_id, limit=200)
    summary = _summarize_entity_requests(items)
    summary["tenant_id"] = tenant_id
    return summary


def get_unit_accommodations_summary(unit_id: str) -> dict[str, Any]:
    """Return Fair Housing / ADA accommodation summary for a specific unit."""
    items = list_accommodation_requests(unit_id=unit_id, limit=200)
    summary = _summarize_entity_requests(items)
    summary["unit_id"] = unit_id
    return summary


def get_accommodation_metrics_summary() -> dict[str, Any]:
    """Compute portfolio-wide Fair Housing / ADA compliance KPIs."""
    items = list_accommodation_requests(limit=500)
    total = len(items)
    open_items = [i for i in items if i["status"] in OPEN_RESPONSE_STATUSES]
    overdue_items = [i for i in items if i["is_response_overdue"]]
    pending_verif = [
        i for i in items if i["verification_status"] == VerificationStatus.PENDING.value
    ]
    approved_items = [
        i
        for i in items
        if i["status"]
        in {
            AccommodationStatus.APPROVED.value,
            AccommodationStatus.APPROVED_ALTERNATIVE.value,
            AccommodationStatus.COMPLETED.value,
        }
    ]
    denied_items = [i for i in items if i["status"] == AccommodationStatus.DENIED.value]
    completed_items = [i for i in items if i["status"] == AccommodationStatus.COMPLETED.value]
    decided_total = len(approved_items) + len(denied_items)

    approval_rate_pct = (
        round((len(approved_items) / decided_total) * 100.0, 1) if decided_total > 0 else 0.0
    )
    sla_compliant_count = total - len(overdue_items)
    sla_compliance_rate_pct = (
        round((sla_compliant_count / total) * 100.0, 1) if total > 0 else 100.0
    )

    by_category: dict[str, int] = {}
    by_status: dict[str, int] = {}
    for item in items:
        cat = str(item["category"])
        st = str(item["status"])
        by_category[cat] = by_category.get(cat, 0) + 1
        by_status[st] = by_status.get(st, 0) + 1

    return {
        "total_requests": total,
        "open_requests": len(open_items),
        "overdue_slas": len(overdue_items),
        "pending_verifications": len(pending_verif),
        "approved_requests": len(approved_items),
        "denied_requests": len(denied_items),
        "completed_requests": len(completed_items),
        "approval_rate_pct": approval_rate_pct,
        "sla_compliance_rate_pct": sla_compliance_rate_pct,
        "by_category": by_category,
        "by_status": by_status,
    }
