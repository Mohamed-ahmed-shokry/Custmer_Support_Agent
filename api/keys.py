"""Key & lockbox inventory, master-key audit, and rekeying compliance engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum
from typing import Any, cast

from api import db_utils, webhooks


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


def _get_conn() -> sqlite3.Connection:
    conn = cast(sqlite3.Connection, db_utils.get_db_connection())
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_keys_tables() -> None:
    """Create key_inventory and key_checkouts tables and indexes."""
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS key_inventory (
                id TEXT PRIMARY KEY,
                unit_id TEXT NOT NULL,
                key_tag TEXT NOT NULL,
                key_type TEXT NOT NULL DEFAULT 'unit',
                status TEXT NOT NULL DEFAULT 'available',
                serial_ref TEXT NOT NULL DEFAULT '',
                lockbox_location TEXT NOT NULL DEFAULT '',
                current_holder TEXT NOT NULL DEFAULT '',
                rekey_required INTEGER NOT NULL DEFAULT 0,
                rekey_cost REAL NOT NULL DEFAULT 0.0,
                notes TEXT NOT NULL DEFAULT '',
                session_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS key_checkouts (
                id TEXT PRIMARY KEY,
                key_id TEXT NOT NULL,
                borrower_name TEXT NOT NULL,
                borrower_role TEXT NOT NULL DEFAULT 'vendor',
                purpose TEXT NOT NULL DEFAULT '',
                checked_out_at TEXT NOT NULL,
                due_date TEXT,
                returned_at TEXT,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (key_id) REFERENCES key_inventory (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_key_inventory_unit ON key_inventory(unit_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_key_inventory_type ON key_inventory(key_type)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_key_inventory_status ON key_inventory(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_key_checkouts_key ON key_checkouts(key_id)")
        _seed_default_keys(conn)
        conn.commit()


def _seed_default_keys(conn: sqlite3.Connection) -> None:
    """Seed deterministic physical keys and checkout logs when empty."""
    existing = conn.execute("SELECT COUNT(*) FROM key_inventory").fetchone()[0]
    if existing >= MIN_SEEDED_KEYS:
        return
    now = _now_iso()
    seeds = [
        (
            "key_seed_01",
            "unit_101",
            "K-101-A",
            KeyType.UNIT.value,
            KeyStatus.AVAILABLE.value,
            "KW1-88421",
            "Office Board A-1",
            "",
            0,
            0.0,
            "Primary spare unit key.",
        ),
        (
            "key_seed_02",
            "unit_102",
            "K-102-M",
            KeyType.MASTER.value,
            KeyStatus.CHECKED_OUT.value,
            "SC1-00102",
            "Safe Box M-1",
            "Apex Plumbing",
            0,
            0.0,
            "Checked out for riser inspection.",
        ),
        (
            "key_seed_03",
            "unit_201",
            "K-201-S",
            KeyType.STORAGE.value,
            KeyStatus.REKEY_PENDING.value,
            "KW1-90210",
            "Lockbox West-3",
            "",
            1,
            0.0,
            "Reported lost by departing resident; rekey scheduled.",
        ),
    ]
    conn.executemany(
        """
        INSERT OR IGNORE INTO key_inventory (
            id, unit_id, key_tag, key_type, status, serial_ref, lockbox_location,
            current_holder, rekey_required, rekey_cost, notes, session_id,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
        """,
        [(*row, now, now) for row in seeds],
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO key_checkouts (
            id, key_id, borrower_name, borrower_role, purpose,
            checked_out_at, due_date, returned_at, notes, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
        """,
        (
            "kco_seed_01",
            "key_seed_02",
            "Apex Plumbing",
            "vendor",
            "Emergency valve inspection",
            _date_offset_str(-4),
            _date_offset_str(-1),
            "Vendor notified to return master key.",
            now,
        ),
    )


def _validate_enum(value: str, enum_cls: type[StrEnum], label: str) -> str:
    cleaned = value.strip().lower()
    valid = {m.value for m in enum_cls}
    if cleaned not in valid:
        raise ValueError(f"Invalid {label} '{value}'. Must be one of: {sorted(valid)}")
    return cleaned


def _row_to_checkout(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "key_id": row["key_id"],
        "borrower_name": row["borrower_name"],
        "borrower_role": row["borrower_role"],
        "purpose": row["purpose"],
        "checked_out_at": row["checked_out_at"],
        "due_date": row["due_date"],
        "returned_at": row["returned_at"],
        "is_overdue": compute_is_checkout_overdue(row["due_date"], row["returned_at"]),
        "notes": row["notes"],
        "created_at": row["created_at"],
    }


def _row_to_key(
    row: sqlite3.Row, checkouts: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    co_list = checkouts if checkouts is not None else []
    has_overdue = any(c["is_overdue"] for c in co_list)
    return {
        "id": row["id"],
        "unit_id": row["unit_id"],
        "key_tag": row["key_tag"],
        "key_type": row["key_type"],
        "status": row["status"],
        "serial_ref": row["serial_ref"],
        "lockbox_location": row["lockbox_location"],
        "current_holder": row["current_holder"],
        "rekey_required": bool(row["rekey_required"]),
        "rekey_cost": float(row["rekey_cost"]),
        "has_overdue_checkout": has_overdue,
        "notes": row["notes"],
        "session_id": row["session_id"],
        "checkouts": co_list,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_key(  # noqa: PLR0913, PLR0917
    unit_id: str,
    key_tag: str,
    key_type: str = "unit",
    serial_ref: str = "",
    lockbox_location: str = "",
    notes: str = "",
    session_id: str | None = None,
) -> dict[str, Any]:
    """Register a physical key or lockbox and emit key.created webhook."""
    if not unit_id or not unit_id.strip():
        raise ValueError("unit_id is required")
    if not key_tag or not key_tag.strip():
        raise ValueError("key_tag is required")
    valid_type = _validate_enum(key_type, KeyType, "key_type")
    init_keys_tables()
    key_id = _generate_key_id()
    now = _now_iso()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO key_inventory (
                id, unit_id, key_tag, key_type, status, serial_ref,
                lockbox_location, current_holder, rekey_required, rekey_cost,
                notes, session_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, '', 0, 0.0, ?, ?, ?, ?)
            """,
            (
                key_id,
                unit_id.strip(),
                key_tag.strip(),
                valid_type,
                KeyStatus.AVAILABLE.value,
                serial_ref.strip(),
                lockbox_location.strip(),
                notes.strip(),
                session_id,
                now,
                now,
            ),
        )
        conn.commit()
    created = get_key(key_id)
    assert created is not None
    webhooks.dispatch_event(
        "key.created",
        {"key_id": key_id, "unit_id": created["unit_id"], "key_type": valid_type},
    )
    return created


def get_key(key_id: str) -> dict[str, Any] | None:
    """Retrieve a single key record with its checkout history."""
    init_keys_tables()
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM key_inventory WHERE id = ?", (key_id,)).fetchone()
        if not row:
            return None
        logs = conn.execute(
            "SELECT * FROM key_checkouts WHERE key_id = ? "
            "ORDER BY checked_out_at DESC, created_at DESC",
            (key_id,),
        ).fetchall()
    return _row_to_key(row, [_row_to_checkout(log) for log in logs])


def list_keys(
    unit_id: str | None = None,
    key_type: str | None = None,
    status: str | None = None,
    overdue_only: bool = False,
) -> list[dict[str, Any]]:
    """List physical keys and lockboxes with optional filters."""
    clauses: list[str] = []
    params: list[Any] = []
    if unit_id:
        clauses.append("unit_id = ?")
        params.append(unit_id.strip())
    if key_type:
        clauses.append("key_type = ?")
        params.append(_validate_enum(key_type, KeyType, "key_type"))
    if status:
        clauses.append("status = ?")
        params.append(_validate_enum(status, KeyStatus, "status"))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    init_keys_tables()
    with _get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM key_inventory {where} ORDER BY created_at DESC", params
        ).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            logs = conn.execute(
                "SELECT * FROM key_checkouts WHERE key_id = ? ORDER BY checked_out_at DESC",
                (row["id"],),
            ).fetchall()
            item = _row_to_key(row, [_row_to_checkout(log) for log in logs])
            if overdue_only and not item["has_overdue_checkout"]:
                continue
            results.append(item)
    return results


_UPDATABLE_FIELDS = {
    "key_tag",
    "key_type",
    "status",
    "serial_ref",
    "lockbox_location",
    "notes",
    "rekey_required",
    "rekey_cost",
}


def _normalize_key_update(key: str, raw_value: Any) -> Any:
    if key == "key_type":
        return _validate_enum(str(raw_value), KeyType, "key_type")
    if key == "status":
        return _validate_enum(str(raw_value), KeyStatus, "status")
    if key == "rekey_required":
        return int(bool(raw_value))
    if key == "rekey_cost":
        val = float(raw_value)
        if val < 0:
            raise ValueError("rekey_cost cannot be negative")
        return val
    if isinstance(raw_value, str):
        return raw_value.strip()
    return raw_value


def update_key(key_id: str, **updates: Any) -> dict[str, Any] | None:
    """Update mutable fields on a key record and emit key.updated webhook."""
    existing = get_key(key_id)
    if not existing:
        return None
    set_clauses: list[str] = []
    params: list[Any] = []
    for key, raw_value in updates.items():
        if key not in _UPDATABLE_FIELDS or raw_value is None:
            continue
        set_clauses.append(f"{key} = ?")
        params.append(_normalize_key_update(key, raw_value))
    if not set_clauses:
        return existing
    set_clauses.append("updated_at = ?")
    params.append(_now_iso())
    params.append(key_id)
    with _get_conn() as conn:
        conn.execute(f"UPDATE key_inventory SET {', '.join(set_clauses)} WHERE id = ?", params)
        conn.commit()
    updated = get_key(key_id)
    if updated:
        webhooks.dispatch_event(
            "key.updated",
            {"key_id": key_id, "unit_id": updated["unit_id"], "status": updated["status"]},
        )
    return updated


def delete_key(key_id: str) -> bool:
    """Delete a key inventory record (cascades checkouts)."""
    init_keys_tables()
    with _get_conn() as conn:
        cur = conn.execute("DELETE FROM key_inventory WHERE id = ?", (key_id,))
        conn.commit()
    return cur.rowcount > 0


def checkout_key(  # noqa: PLR0913, PLR0917
    key_id: str,
    borrower_name: str,
    borrower_role: str = "vendor",
    purpose: str = "",
    due_date: str | None = None,
    notes: str = "",
) -> dict[str, Any] | None:
    """Check out an available key and record a chain-of-custody audit entry."""
    existing = get_key(key_id)
    if not existing:
        return None
    if not borrower_name or not borrower_name.strip():
        raise ValueError("borrower_name is required")
    if existing["status"] == KeyStatus.CHECKED_OUT.value:
        raise ValueError(f"Key '{key_id}' is already checked out")
    if existing["status"] in {KeyStatus.LOST.value, KeyStatus.RETIRED.value}:
        raise ValueError(f"Key '{key_id}' cannot be checked out while '{existing['status']}'")
    co_id = _generate_checkout_id()
    now = _now_iso()
    today_str = _today().isoformat()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO key_checkouts (
                id, key_id, borrower_name, borrower_role, purpose,
                checked_out_at, due_date, returned_at, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
            """,
            (
                co_id,
                key_id,
                borrower_name.strip(),
                borrower_role.strip() or "vendor",
                purpose.strip(),
                today_str,
                due_date,
                notes.strip(),
                now,
            ),
        )
        conn.execute(
            """
            UPDATE key_inventory
            SET status = ?, current_holder = ?, updated_at = ?
            WHERE id = ?
            """,
            (KeyStatus.CHECKED_OUT.value, borrower_name.strip(), now, key_id),
        )
        conn.commit()
    updated = get_key(key_id)
    if updated:
        webhooks.dispatch_event(
            "key.checked_out",
            {
                "key_id": key_id,
                "checkout_id": co_id,
                "unit_id": updated["unit_id"],
                "borrower_name": borrower_name.strip(),
            },
        )
    return updated


def return_key(key_id: str, notes: str = "") -> dict[str, Any] | None:
    """Return a checked-out key and close the active checkout entry."""
    existing = get_key(key_id)
    if not existing:
        return None
    now = _now_iso()
    today_str = _today().isoformat()
    with _get_conn() as conn:
        if notes.strip():
            conn.execute(
                """
                UPDATE key_checkouts
                SET returned_at = ?, notes = ?
                WHERE key_id = ? AND returned_at IS NULL
                """,
                (today_str, notes.strip(), key_id),
            )
        else:
            conn.execute(
                """
                UPDATE key_checkouts
                SET returned_at = ?
                WHERE key_id = ? AND returned_at IS NULL
                """,
                (today_str, key_id),
            )
        next_status = (
            KeyStatus.REKEY_PENDING.value
            if existing["rekey_required"]
            else KeyStatus.AVAILABLE.value
        )
        conn.execute(
            """
            UPDATE key_inventory
            SET status = ?, current_holder = '', updated_at = ?
            WHERE id = ?
            """,
            (next_status, now, key_id),
        )
        conn.commit()
    updated = get_key(key_id)
    if updated:
        webhooks.dispatch_event(
            "key.returned",
            {"key_id": key_id, "unit_id": updated["unit_id"], "status": updated["status"]},
        )
    return updated


def report_key_lost(key_id: str, notes: str = "") -> dict[str, Any] | None:
    """Mark a key as lost and flag rekey_required for rekeyable key types."""
    existing = get_key(key_id)
    if not existing:
        return None
    rekey_needed = existing["key_type"] in REKEYABLE_TYPES
    next_status = KeyStatus.REKEY_PENDING.value if rekey_needed else KeyStatus.LOST.value
    merged_notes = notes.strip() or existing["notes"]
    now = _now_iso()
    with _get_conn() as conn:
        conn.execute(
            """
            UPDATE key_inventory
            SET status = ?, current_holder = '', rekey_required = ?,
                notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (next_status, int(rekey_needed), merged_notes, now, key_id),
        )
        conn.commit()
    updated = get_key(key_id)
    if updated:
        webhooks.dispatch_event(
            "key.lost",
            {
                "key_id": key_id,
                "unit_id": updated["unit_id"],
                "rekey_required": rekey_needed,
            },
        )
    return updated


def complete_rekey(
    key_id: str, rekey_cost: float = 0.0, new_serial_ref: str = "", notes: str = ""
) -> dict[str, Any] | None:
    """Complete a pending rekey, record cost, and return the key to available status."""
    existing = get_key(key_id)
    if not existing:
        return None
    if rekey_cost < 0:
        raise ValueError("rekey_cost cannot be negative")
    now = _now_iso()
    serial = new_serial_ref.strip() or existing["serial_ref"]
    merged_notes = notes.strip() or existing["notes"]
    total_cost = round(float(existing["rekey_cost"]) + float(rekey_cost), 2)
    with _get_conn() as conn:
        conn.execute(
            """
            UPDATE key_inventory
            SET status = ?, rekey_required = 0, rekey_cost = ?,
                serial_ref = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (KeyStatus.AVAILABLE.value, total_cost, serial, merged_notes, now, key_id),
        )
        conn.commit()
    updated = get_key(key_id)
    if updated:
        webhooks.dispatch_event(
            "key.rekeyed",
            {
                "key_id": key_id,
                "unit_id": updated["unit_id"],
                "rekey_cost": total_cost,
            },
        )
    return updated


def get_unit_keys_summary(unit_id: str) -> dict[str, Any]:
    """Summarize physical keys, checkouts, and rekey needs for a single unit."""
    items = list_keys(unit_id=unit_id)
    active_items = [k for k in items if k["status"] not in CLOSED_STATUSES]
    return {
        "unit_id": unit_id,
        "total_keys": len(active_items),
        "available_count": sum(1 for k in active_items if k["status"] == KeyStatus.AVAILABLE.value),
        "checked_out_count": sum(
            1 for k in active_items if k["status"] == KeyStatus.CHECKED_OUT.value
        ),
        "overdue_count": sum(1 for k in active_items if k["has_overdue_checkout"]),
        "lost_count": sum(1 for k in active_items if k["status"] == KeyStatus.LOST.value),
        "rekey_pending_count": sum(
            1 for k in active_items if k["status"] == KeyStatus.REKEY_PENDING.value
        ),
        "total_rekey_cost": round(sum(k["rekey_cost"] for k in items), 2),
    }


def get_key_metrics() -> dict[str, Any]:
    """Compute portfolio-wide physical key, master-key, and rekey KPIs."""
    items = list_keys()
    active_items = [k for k in items if k["status"] not in CLOSED_STATUSES]
    return {
        "total_keys": len(active_items),
        "master_keys_count": sum(
            1 for k in active_items if k["key_type"] == KeyType.MASTER.value
        ),
        "available_count": sum(1 for k in active_items if k["status"] == KeyStatus.AVAILABLE.value),
        "checked_out_count": sum(
            1 for k in active_items if k["status"] == KeyStatus.CHECKED_OUT.value
        ),
        "overdue_checkouts": sum(1 for k in active_items if k["has_overdue_checkout"]),
        "lost_count": sum(1 for k in active_items if k["status"] == KeyStatus.LOST.value),
        "rekey_pending_count": sum(
            1 for k in active_items if k["status"] == KeyStatus.REKEY_PENDING.value
        ),
        "total_rekey_cost": round(sum(k["rekey_cost"] for k in items), 2),
    }
