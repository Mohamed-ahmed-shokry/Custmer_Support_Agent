"""Appliance & asset warranty registry, lifecycle tracking, and replacement planning engine."""

from __future__ import annotations

import datetime
import secrets
from datetime import UTC
from enum import StrEnum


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
