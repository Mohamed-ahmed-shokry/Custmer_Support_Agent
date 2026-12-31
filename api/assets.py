"""Appliance & asset warranty registry, lifecycle tracking, and replacement planning engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum
from typing import Any, cast

from api import db_utils, webhooks


class AssetCategory(StrEnum):
    HVAC = "hvac"
    REFRIGERATOR = "refrigerator"
    WASHER_DRYER = "washer_dryer"
    DISHWASHER = "dishwasher"
    WATER_HEATER = "water_heater"
    OVEN_RANGE = "oven_range"
    MICROWAVE = "microwave"
    GARBAGE_DISPOSAL = "garbage_disposal"
    SMART_THERMOSTAT = "smart_thermostat"
    OTHER = "other"


class AssetCondition(StrEnum):
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    NEEDS_REPAIR = "needs_repair"
    END_OF_LIFE = "end_of_life"
    DECOMMISSIONED = "decommissioned"


class WarrantyStatus(StrEnum):
    ACTIVE = "active"
    EXPIRING_SOON = "expiring_soon"
    EXPIRED = "expired"
    NONE = "none"


WARRANTY_EXPIRING_DAYS = 30
REPLACEMENT_COST_RATIO = 0.5
MIN_SEEDED_ASSETS = 3

ATTENTION_CONDITIONS = {
    AssetCondition.NEEDS_REPAIR.value,
    AssetCondition.END_OF_LIFE.value,
}


def _generate_asset_id() -> str:
    return f"ast_{secrets.token_hex(4)}"


def _generate_service_id() -> str:
    return f"srv_{secrets.token_hex(4)}"


def _now_iso() -> str:
    return datetime.datetime.now(UTC).isoformat()


def _today() -> datetime.date:
    return datetime.datetime.now(UTC).date()


def _date_offset_str(days: int) -> str:
    return (_today() + datetime.timedelta(days=days)).isoformat()


def compute_warranty_status(warranty_expires_at: str | None) -> str:
    """Classify warranty status based on expiration date (ISO YYYY-MM-DD)."""
    if not warranty_expires_at or not warranty_expires_at.strip():
        return WarrantyStatus.NONE.value
    try:
        expiry = datetime.date.fromisoformat(warranty_expires_at.strip()[:10])
    except ValueError:
        return WarrantyStatus.NONE.value
    days_left = (expiry - _today()).days
    if days_left < 0:
        return WarrantyStatus.EXPIRED.value
    if days_left <= WARRANTY_EXPIRING_DAYS:
        return WarrantyStatus.EXPIRING_SOON.value
    return WarrantyStatus.ACTIVE.value


def compute_recommend_replace(
    condition: str, purchase_price: float, total_repair_cost: float
) -> bool:
    """Return True when repair spend hits threshold or asset is end-of-life."""
    if condition == AssetCondition.DECOMMISSIONED.value:
        return False
    if condition == AssetCondition.END_OF_LIFE.value:
        return True
    return bool(
        purchase_price > 0 and total_repair_cost >= purchase_price * REPLACEMENT_COST_RATIO
    )


def _get_conn() -> sqlite3.Connection:
    conn = cast(sqlite3.Connection, db_utils.get_db_connection())
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_assets_tables() -> None:
    """Create unit_assets and asset_service_logs tables, indexes, and deterministic seeds."""
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS unit_assets (
                id TEXT PRIMARY KEY,
                unit_id TEXT NOT NULL,
                name TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'other',
                manufacturer TEXT NOT NULL DEFAULT '',
                model_number TEXT NOT NULL DEFAULT '',
                serial_number TEXT NOT NULL DEFAULT '',
                install_date TEXT,
                purchase_price REAL NOT NULL DEFAULT 0.0,
                expected_lifespan_years INTEGER NOT NULL DEFAULT 10,
                warranty_provider TEXT NOT NULL DEFAULT '',
                warranty_expires_at TEXT,
                condition TEXT NOT NULL DEFAULT 'good',
                total_repair_cost REAL NOT NULL DEFAULT 0.0,
                notes TEXT NOT NULL DEFAULT '',
                decommissioned_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS asset_service_logs (
                id TEXT PRIMARY KEY,
                asset_id TEXT NOT NULL,
                service_date TEXT NOT NULL,
                service_type TEXT NOT NULL DEFAULT 'repair',
                vendor_name TEXT NOT NULL DEFAULT '',
                cost REAL NOT NULL DEFAULT 0.0,
                description TEXT NOT NULL DEFAULT '',
                performed_by TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (asset_id) REFERENCES unit_assets (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_unit_assets_unit ON unit_assets(unit_id)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_unit_assets_category ON unit_assets(category)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_unit_assets_condition ON unit_assets(condition)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_asset_service_logs_asset "
            "ON asset_service_logs(asset_id)"
        )
        _seed_default_assets(conn)
        conn.commit()


def _seed_default_assets(conn: sqlite3.Connection) -> None:
    count = conn.execute("SELECT COUNT(*) FROM unit_assets").fetchone()[0]
    if count >= MIN_SEEDED_ASSETS:
        return
    now = _now_iso()
    seeds = [
        (
            "ast_seed_hvac_4b",
            "unit_4b",
            "Central HVAC Heat Pump",
            AssetCategory.HVAC.value,
            "Carrier",
            "25VNA8",
            "CAR-4B-8812",
            _date_offset_str(-700),
            4800.0,
            15,
            "Carrier ComfortShield",
            _date_offset_str(20),
            AssetCondition.GOOD.value,
            320.0,
            "Annual filter service completed; warranty expiring soon.",
        ),
        (
            "ast_seed_fridge_4b",
            "unit_4b",
            "Stainless French-Door Refrigerator",
            AssetCategory.REFRIGERATOR.value,
            "Whirlpool",
            "WRF535SWHZ",
            "WHP-4B-3304",
            _date_offset_str(-365),
            1650.0,
            12,
            "Whirlpool Extended Care",
            _date_offset_str(365),
            AssetCondition.EXCELLENT.value,
            0.0,
            "Covered under active extended warranty.",
        ),
        (
            "ast_seed_washer_2a",
            "unit_2a",
            "Stacked Washer/Dryer Unit",
            AssetCategory.WASHER_DRYER.value,
            "LG",
            "WKEX200HBA",
            "LGE-2A-1190",
            _date_offset_str(-1900),
            1200.0,
            10,
            "LG Care+",
            _date_offset_str(-90),
            AssetCondition.NEEDS_REPAIR.value,
            680.0,
            "Drain pump replaced twice; replacement recommended.",
        ),
    ]
    for seed in seeds:
        conn.execute(
            """
            INSERT OR IGNORE INTO unit_assets (
                id, unit_id, name, category, manufacturer, model_number, serial_number,
                install_date, purchase_price, expected_lifespan_years, warranty_provider,
                warranty_expires_at, condition, total_repair_cost, notes,
                decommissioned_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
            """,
            (*seed, now, now),
        )


def _validate_enum(value: str, enum_cls: type[StrEnum], label: str) -> str:
    try:
        return enum_cls(value).value
    except ValueError as exc:
        allowed = ", ".join(item.value for item in enum_cls)
        raise ValueError(f"Invalid {label} '{value}'. Allowed: {allowed}") from exc


def _row_to_service_log(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "asset_id": row["asset_id"],
        "service_date": row["service_date"],
        "service_type": row["service_type"],
        "vendor_name": row["vendor_name"],
        "cost": float(row["cost"] or 0.0),
        "description": row["description"],
        "performed_by": row["performed_by"],
        "created_at": row["created_at"],
    }


def _row_to_asset(
    row: sqlite3.Row, service_logs: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    purchase_price = float(row["purchase_price"] or 0.0)
    total_repair_cost = float(row["total_repair_cost"] or 0.0)
    condition = str(row["condition"])
    warranty_status = compute_warranty_status(row["warranty_expires_at"])
    recommend_replace = compute_recommend_replace(condition, purchase_price, total_repair_cost)
    return {
        "id": row["id"],
        "unit_id": row["unit_id"],
        "name": row["name"],
        "category": row["category"],
        "manufacturer": row["manufacturer"],
        "model_number": row["model_number"],
        "serial_number": row["serial_number"],
        "install_date": row["install_date"],
        "purchase_price": round(purchase_price, 2),
        "expected_lifespan_years": int(row["expected_lifespan_years"] or 10),
        "warranty_provider": row["warranty_provider"],
        "warranty_expires_at": row["warranty_expires_at"],
        "warranty_status": warranty_status,
        "condition": condition,
        "total_repair_cost": round(total_repair_cost, 2),
        "recommend_replace": recommend_replace,
        "notes": row["notes"],
        "decommissioned_at": row["decommissioned_at"],
        "service_logs": service_logs if service_logs is not None else [],
        "service_count": len(service_logs) if service_logs is not None else 0,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_asset(  # noqa: PLR0913, PLR0917
    unit_id: str,
    name: str,
    category: str = AssetCategory.OTHER.value,
    manufacturer: str = "",
    model_number: str = "",
    serial_number: str = "",
    install_date: str | None = None,
    purchase_price: float = 0.0,
    expected_lifespan_years: int = 10,
    warranty_provider: str = "",
    warranty_expires_at: str | None = None,
    condition: str = AssetCondition.GOOD.value,
    notes: str = "",
) -> dict[str, Any]:
    """Register a new appliance or capital asset for a unit."""
    init_assets_tables()
    if not unit_id or not unit_id.strip():
        raise ValueError("unit_id is required")
    if not name or not name.strip():
        raise ValueError("name is required")
    if purchase_price < 0:
        raise ValueError("purchase_price must be non-negative")
    if expected_lifespan_years <= 0:
        raise ValueError("expected_lifespan_years must be positive")
    validated_category = _validate_enum(category, AssetCategory, "category")
    validated_condition = _validate_enum(condition, AssetCondition, "condition")
    asset_id = _generate_asset_id()
    now = _now_iso()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO unit_assets (
                id, unit_id, name, category, manufacturer, model_number, serial_number,
                install_date, purchase_price, expected_lifespan_years, warranty_provider,
                warranty_expires_at, condition, total_repair_cost, notes,
                decommissioned_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.0, ?, NULL, ?, ?)
            """,
            (
                asset_id,
                unit_id.strip(),
                name.strip(),
                validated_category,
                manufacturer.strip(),
                model_number.strip(),
                serial_number.strip(),
                install_date.strip() if install_date else None,
                round(float(purchase_price), 2),
                int(expected_lifespan_years),
                warranty_provider.strip(),
                warranty_expires_at.strip() if warranty_expires_at else None,
                validated_condition,
                notes.strip(),
                now,
                now,
            ),
        )
        conn.commit()
    asset = get_asset(asset_id)
    assert asset is not None
    webhooks.dispatch_event("asset.created", asset)
    if asset["warranty_status"] == WarrantyStatus.EXPIRING_SOON.value:
        webhooks.dispatch_event("asset.warranty_expiring", asset)
    if asset["recommend_replace"]:
        webhooks.dispatch_event("asset.flagged_replacement", asset)
    return asset


def get_asset(asset_id: str) -> dict[str, Any] | None:
    """Fetch a single asset with its service history logs."""
    init_assets_tables()
    with _get_conn() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM unit_assets WHERE id = ?", (asset_id,)).fetchone()
        if row is None:
            return None
        log_rows = conn.execute(
            "SELECT * FROM asset_service_logs WHERE asset_id = ? "
            "ORDER BY service_date DESC, created_at DESC",
            (asset_id,),
        ).fetchall()
    return _row_to_asset(row, [_row_to_service_log(r) for r in log_rows])


def list_assets(
    unit_id: str | None = None,
    category: str | None = None,
    condition: str | None = None,
    warranty_status: str | None = None,
    recommend_replace: bool | None = None,
) -> list[dict[str, Any]]:
    """List unit assets with optional filters."""
    init_assets_tables()
    clauses: list[str] = []
    params: list[Any] = []
    if unit_id:
        clauses.append("unit_id = ?")
        params.append(unit_id.strip())
    if category:
        validated_cat = _validate_enum(category, AssetCategory, "category")
        clauses.append("category = ?")
        params.append(validated_cat)
    if condition:
        validated_cond = _validate_enum(condition, AssetCondition, "condition")
        clauses.append("condition = ?")
        params.append(validated_cond)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with _get_conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            f"SELECT * FROM unit_assets {where} ORDER BY updated_at DESC, created_at DESC",
            params,
        ).fetchall()
        items: list[dict[str, Any]] = []
        for row in rows:
            log_rows = conn.execute(
                "SELECT * FROM asset_service_logs WHERE asset_id = ? "
                "ORDER BY service_date DESC, created_at DESC",
                (row["id"],),
            ).fetchall()
            asset = _row_to_asset(row, [_row_to_service_log(r) for r in log_rows])
            if warranty_status and asset["warranty_status"] != warranty_status:
                continue
            if recommend_replace is not None and asset["recommend_replace"] != recommend_replace:
                continue
            items.append(asset)
    return items


def _normalize_asset_update(key: str, raw_value: Any) -> Any:
    if key == "category":
        return _validate_enum(str(raw_value), AssetCategory, "category")
    if key == "condition":
        return _validate_enum(str(raw_value), AssetCondition, "condition")
    if key == "purchase_price":
        if float(raw_value) < 0:
            raise ValueError("purchase_price must be non-negative")
        return round(float(raw_value), 2)
    if key == "expected_lifespan_years":
        if int(raw_value) <= 0:
            raise ValueError("expected_lifespan_years must be positive")
        return int(raw_value)
    return raw_value.strip() if isinstance(raw_value, str) else raw_value


def update_asset(asset_id: str, **updates: Any) -> dict[str, Any] | None:
    """Partially update an asset record and emit webhook events if status changes."""
    init_assets_tables()
    existing = get_asset(asset_id)
    if existing is None:
        return None
    allowed_fields = {
        "name",
        "category",
        "manufacturer",
        "model_number",
        "serial_number",
        "install_date",
        "purchase_price",
        "expected_lifespan_years",
        "warranty_provider",
        "warranty_expires_at",
        "condition",
        "notes",
    }
    sets: list[str] = []
    params: list[Any] = []
    for key, raw_value in updates.items():
        if key not in allowed_fields or raw_value is None:
            continue
        sets.append(f"{key} = ?")
        params.append(_normalize_asset_update(key, raw_value))
    if not sets:
        return existing
    sets.append("updated_at = ?")
    params.append(_now_iso())
    params.append(asset_id)
    with _get_conn() as conn:
        conn.execute(f"UPDATE unit_assets SET {', '.join(sets)} WHERE id = ?", params)
        conn.commit()
    updated = get_asset(asset_id)
    assert updated is not None
    webhooks.dispatch_event("asset.updated", updated)
    if updated["recommend_replace"] and not existing["recommend_replace"]:
        webhooks.dispatch_event("asset.flagged_replacement", updated)
    if (
        updated["warranty_status"] == WarrantyStatus.EXPIRING_SOON.value
        and existing["warranty_status"] != WarrantyStatus.EXPIRING_SOON.value
    ):
        webhooks.dispatch_event("asset.warranty_expiring", updated)
    return updated


def delete_asset(asset_id: str) -> bool:
    """Delete an asset and its cascaded service logs."""
    init_assets_tables()
    with _get_conn() as conn:
        cursor = conn.execute("DELETE FROM unit_assets WHERE id = ?", (asset_id,))
        conn.commit()
        return cursor.rowcount > 0


def log_asset_service(  # noqa: PLR0913, PLR0917
    asset_id: str,
    service_date: str | None = None,
    service_type: str = "repair",
    vendor_name: str = "",
    cost: float = 0.0,
    description: str = "",
    performed_by: str = "",
    new_condition: str | None = None,
) -> dict[str, Any] | None:
    """Record a service/repair log on an asset, roll up repair spend, and emit webhooks."""
    init_assets_tables()
    existing = get_asset(asset_id)
    if existing is None:
        return None
    if cost < 0:
        raise ValueError("cost must be non-negative")
    validated_condition = (
        _validate_enum(new_condition, AssetCondition, "condition") if new_condition else None
    )
    service_id = _generate_service_id()
    resolved_date = (service_date or _today().isoformat()).strip()
    now = _now_iso()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO asset_service_logs (
                id, asset_id, service_date, service_type, vendor_name,
                cost, description, performed_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                service_id,
                asset_id,
                resolved_date,
                service_type.strip() or "repair",
                vendor_name.strip(),
                round(float(cost), 2),
                description.strip(),
                performed_by.strip(),
                now,
            ),
        )
        total_cost = conn.execute(
            "SELECT COALESCE(SUM(cost), 0.0) FROM asset_service_logs WHERE asset_id = ?",
            (asset_id,),
        ).fetchone()[0]
        if validated_condition:
            conn.execute(
                "UPDATE unit_assets SET total_repair_cost = ?, condition = ?, updated_at = ? "
                "WHERE id = ?",
                (round(float(total_cost), 2), validated_condition, now, asset_id),
            )
        else:
            conn.execute(
                "UPDATE unit_assets SET total_repair_cost = ?, updated_at = ? WHERE id = ?",
                (round(float(total_cost), 2), now, asset_id),
            )
        conn.commit()
    updated = get_asset(asset_id)
    assert updated is not None
    webhooks.dispatch_event(
        "asset.service_logged",
        {"asset_id": asset_id, "service_id": service_id, "cost": round(float(cost), 2)},
    )
    if updated["recommend_replace"] and not existing["recommend_replace"]:
        webhooks.dispatch_event("asset.flagged_replacement", updated)
    return updated


def decommission_asset(asset_id: str, reason: str = "") -> dict[str, Any] | None:
    """Mark an asset as decommissioned with timestamp and optional reason."""
    init_assets_tables()
    existing = get_asset(asset_id)
    if existing is None:
        return None
    now = _now_iso()
    notes = existing["notes"]
    if reason and reason.strip():
        suffix = f"Decommissioned: {reason.strip()}"
        notes = f"{notes}\n{suffix}".strip() if notes else suffix
    with _get_conn() as conn:
        conn.execute(
            "UPDATE unit_assets SET condition = ?, decommissioned_at = ?, notes = ?, "
            "updated_at = ? WHERE id = ?",
            (AssetCondition.DECOMMISSIONED.value, now, notes, now, asset_id),
        )
        conn.commit()
    updated = get_asset(asset_id)
    assert updated is not None
    webhooks.dispatch_event("asset.decommissioned", updated)
    return updated


def get_unit_assets_summary(unit_id: str) -> dict[str, Any]:
    """Return unit-scoped appliance and warranty readiness summary."""
    assets = list_assets(unit_id=unit_id)
    active_assets = [a for a in assets if a["condition"] != AssetCondition.DECOMMISSIONED.value]
    warranty_active = sum(
        1 for a in active_assets if a["warranty_status"] == WarrantyStatus.ACTIVE.value
    )
    warranty_expiring = sum(
        1 for a in active_assets if a["warranty_status"] == WarrantyStatus.EXPIRING_SOON.value
    )
    needs_attention = sum(
        1 for a in active_assets if a["condition"] in ATTENTION_CONDITIONS
    )
    replacement_candidates = sum(1 for a in active_assets if a["recommend_replace"])
    expiry_dates = sorted(
        a["warranty_expires_at"]
        for a in active_assets
        if a["warranty_expires_at"]
        and a["warranty_status"]
        in {WarrantyStatus.ACTIVE.value, WarrantyStatus.EXPIRING_SOON.value}
    )
    latest_expiry = expiry_dates[0] if expiry_dates else "N/A"
    return {
        "unit_id": unit_id,
        "total_assets": len(assets),
        "active_assets": len(active_assets),
        "warranty_active_count": warranty_active,
        "warranty_expiring_count": warranty_expiring,
        "needs_attention_count": needs_attention,
        "replacement_candidates": replacement_candidates,
        "latest_warranty_expiry": latest_expiry,
        "total_repair_cost": round(sum(float(a["total_repair_cost"]) for a in assets), 2),
        "assets": assets,
    }


def get_asset_metrics() -> dict[str, Any]:
    """Compute portfolio-wide appliance & asset warranty KPIs."""
    assets = list_assets()
    active_assets = [a for a in assets if a["condition"] != AssetCondition.DECOMMISSIONED.value]
    by_category: dict[str, int] = {}
    by_condition: dict[str, int] = {}
    for a in assets:
        by_category[a["category"]] = by_category.get(a["category"], 0) + 1
        by_condition[a["condition"]] = by_condition.get(a["condition"], 0) + 1
    return {
        "total_assets": len(assets),
        "active_assets": len(active_assets),
        "decommissioned_count": len(assets) - len(active_assets),
        "warranty_active_count": sum(
            1 for a in active_assets if a["warranty_status"] == WarrantyStatus.ACTIVE.value
        ),
        "warranty_expiring_count": sum(
            1 for a in active_assets if a["warranty_status"] == WarrantyStatus.EXPIRING_SOON.value
        ),
        "warranty_expired_count": sum(
            1 for a in active_assets if a["warranty_status"] == WarrantyStatus.EXPIRED.value
        ),
        "replacement_candidates": sum(1 for a in active_assets if a["recommend_replace"]),
        "total_purchase_value": round(sum(float(a["purchase_price"]) for a in active_assets), 2),
        "total_repair_cost": round(sum(float(a["total_repair_cost"]) for a in assets), 2),
        "by_category": by_category,
        "by_condition": by_condition,
    }

