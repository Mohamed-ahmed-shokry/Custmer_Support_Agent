"""Unit tests for Appliance & Asset Warranty Registry Engine (v0.61.0)."""

from __future__ import annotations

import datetime
from datetime import UTC
from pathlib import Path

import pytest
from api import assets, db_utils

EXPECTED_SEEDED = 3
EXPECTED_UNIT_4B_ASSETS = 2
EXPECTED_FIRST_REPAIR_COST = 300.0
EXPECTED_TOTAL_REPAIR_COST = 550.0
EXPECTED_SERVICE_COUNT = 2


def _date_offset(days: int) -> str:
    return (datetime.datetime.now(UTC).date() + datetime.timedelta(days=days)).isoformat()


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict]]:
    """Create an isolated SQLite DB and capture dispatched webhook events."""
    db_path = tmp_path / "test_assets.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))

    events: list[tuple[str, dict]] = []
    monkeypatch.setattr(
        assets.webhooks,
        "dispatch_event",
        lambda event_type, payload: events.append((event_type, payload)),
    )

    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    assets.init_assets_tables()
    return events


def test_warranty_status_classification() -> None:
    assert assets.compute_warranty_status(None) == "none"
    assert assets.compute_warranty_status("") == "none"
    assert assets.compute_warranty_status("not-a-date") == "none"
    assert assets.compute_warranty_status(_date_offset(-5)) == "expired"
    assert assets.compute_warranty_status(_date_offset(10)) == "expiring_soon"
    assert assets.compute_warranty_status(_date_offset(120)) == "active"


def test_recommend_replace_logic() -> None:
    assert assets.compute_recommend_replace("good", 1000.0, 200.0) is False
    assert assets.compute_recommend_replace("good", 1000.0, 500.0) is True
    assert assets.compute_recommend_replace("end_of_life", 1000.0, 0.0) is True
    assert assets.compute_recommend_replace("decommissioned", 1000.0, 900.0) is False


def test_seed_and_crud_lifecycle(isolated_db: list[tuple[str, dict]]) -> None:
    seeded = assets.list_assets()
    assert len(seeded) == EXPECTED_SEEDED

    created = assets.create_asset(
        unit_id="unit_9c",
        name="Dishwasher Pro",
        category="dishwasher",
        manufacturer="Bosch",
        model_number="SHPM88Z75N",
        serial_number="BSH-9921",
        purchase_price=900.0,
        expected_lifespan_years=10,
        warranty_provider="Bosch Care",
        warranty_expires_at=_date_offset(15),
        condition="good",
        notes="Installed during remodel",
    )
    assert created["id"].startswith("ast_")
    assert created["warranty_status"] == "expiring_soon"
    assert created["recommend_replace"] is False
    event_names = [e[0] for e in isolated_db]
    assert "asset.created" in event_names
    assert "asset.warranty_expiring" in event_names

    fetched = assets.get_asset(created["id"])
    assert fetched is not None
    assert fetched["name"] == "Dishwasher Pro"

    updated = assets.update_asset(
        created["id"],
        condition="needs_repair",
        notes="Leak under door gasket",
    )
    assert updated is not None
    assert updated["condition"] == "needs_repair"
    assert "asset.updated" in [e[0] for e in isolated_db]

    filtered = assets.list_assets(unit_id="unit_9c", category="dishwasher")
    assert len(filtered) == 1
    assert filtered[0]["id"] == created["id"]

    assert assets.delete_asset(created["id"]) is True
    assert assets.get_asset(created["id"]) is None
    assert assets.delete_asset("ast_missing") is False


def test_service_logs_cost_rollup_and_replacement_flag(
    isolated_db: list[tuple[str, dict]],
) -> None:
    created = assets.create_asset(
        unit_id="unit_5a",
        name="Tank Water Heater",
        category="water_heater",
        purchase_price=1000.0,
        condition="good",
    )
    isolated_db.clear()

    after_first = assets.log_asset_service(
        created["id"],
        service_type="repair",
        vendor_name="Metro Plumbing",
        cost=300.0,
        description="Replaced thermostat",
    )
    assert after_first is not None
    assert after_first["total_repair_cost"] == EXPECTED_FIRST_REPAIR_COST
    assert after_first["service_count"] == 1
    assert after_first["recommend_replace"] is False
    assert [e[0] for e in isolated_db] == ["asset.service_logged"]

    isolated_db.clear()
    after_second = assets.log_asset_service(
        created["id"],
        service_type="repair",
        vendor_name="Metro Plumbing",
        cost=250.0,
        description="Replaced anode rod and relief valve",
        new_condition="needs_repair",
    )
    assert after_second is not None
    assert after_second["total_repair_cost"] == EXPECTED_TOTAL_REPAIR_COST
    assert after_second["service_count"] == EXPECTED_SERVICE_COUNT
    assert after_second["condition"] == "needs_repair"
    assert after_second["recommend_replace"] is True
    event_names = [e[0] for e in isolated_db]
    assert "asset.service_logged" in event_names
    assert "asset.flagged_replacement" in event_names

    assert assets.log_asset_service("ast_missing", cost=50.0) is None


def test_decommission_unit_summary_and_metrics(isolated_db: list[tuple[str, dict]]) -> None:
    summary_4b = assets.get_unit_assets_summary("unit_4b")
    assert summary_4b["total_assets"] == EXPECTED_UNIT_4B_ASSETS
    assert summary_4b["warranty_active_count"] == 1
    assert summary_4b["warranty_expiring_count"] == 1

    decomm = assets.decommission_asset("ast_seed_washer_2a", reason="Replaced with new unit")
    assert decomm is not None
    assert decomm["condition"] == "decommissioned"
    assert decomm["decommissioned_at"] is not None
    assert decomm["recommend_replace"] is False
    assert "asset.decommissioned" in [e[0] for e in isolated_db]

    assert assets.decommission_asset("ast_missing") is None

    metrics = assets.get_asset_metrics()
    assert metrics["total_assets"] == EXPECTED_SEEDED
    assert metrics["decommissioned_count"] == 1
    assert metrics["active_assets"] == EXPECTED_SEEDED - 1
    assert metrics["total_purchase_value"] > 0
    assert metrics["by_category"]["hvac"] == 1


def test_validation_errors(isolated_db: list[tuple[str, dict]]) -> None:
    with pytest.raises(ValueError, match="unit_id is required"):
        assets.create_asset(unit_id="", name="Test")
    with pytest.raises(ValueError, match="name is required"):
        assets.create_asset(unit_id="unit_1", name=" ")
    with pytest.raises(ValueError, match="purchase_price"):
        assets.create_asset(unit_id="unit_1", name="Test", purchase_price=-10.0)
    with pytest.raises(ValueError, match="expected_lifespan_years"):
        assets.create_asset(unit_id="unit_1", name="Test", expected_lifespan_years=0)
    with pytest.raises(ValueError, match="Invalid category"):
        assets.create_asset(unit_id="unit_1", name="Test", category="spaceship")
    with pytest.raises(ValueError, match="cost must be non-negative"):
        assets.log_asset_service("ast_seed_hvac_4b", cost=-5.0)
