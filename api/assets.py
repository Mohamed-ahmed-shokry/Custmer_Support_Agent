"""Appliance & asset warranty registry, lifecycle tracking, and replacement planning engine."""

from __future__ import annotations

import datetime
import secrets
import sqlite3
from datetime import UTC
from enum import StrEnum

from api import db_utils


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
    conn = db_utils.get_db_connection()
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

