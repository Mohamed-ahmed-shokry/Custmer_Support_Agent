"""Unit tests for Resident Unit Transfers & Waitlist Management Engine (v0.59.0)."""

from __future__ import annotations

from pathlib import Path

import pytest
from api import db_utils, unit_transfers

EXPECTED_SEEDED = 2
EXPECTED_WAITLIST_NEXT = 2
EXPECTED_RENT_DELTA = 550.0
EXPECTED_FEE = 250.0


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict]]:
    """Create an isolated SQLite DB with seeded units/tenants and captured webhooks."""
    db_path = tmp_path / "test_unit_transfers.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))

    events: list[tuple[str, dict]] = []
    monkeypatch.setattr(
        unit_transfers.webhooks,
        "dispatch_event",
        lambda event_type, payload: events.append((event_type, payload)),
    )

    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    unit_transfers.init_unit_transfers_db()
    return events


def _sample_tenant_and_units() -> tuple[str, str, str]:
    conn = db_utils.get_db_connection()
    try:
        t_row = conn.execute("SELECT id, unit_id FROM tenants LIMIT 1").fetchone()
        assert t_row is not None
        tenant_id, current_unit_id = str(t_row["id"]), str(t_row["unit_id"])
        other_u = conn.execute(
            "SELECT id FROM units WHERE id != ? LIMIT 1", (current_unit_id,)
        ).fetchone()
        assert other_u is not None
        return tenant_id, current_unit_id, str(other_u["id"])
    finally:
        conn.close()


def test_seeded_transfers(isolated_db: list[tuple[str, dict]]) -> None:
    items = unit_transfers.list_transfer_requests()
    assert len(items) == EXPECTED_SEEDED
    ids = {i["id"] for i in items}
    assert "xfr_seed_01" in ids
    assert "xfr_seed_02" in ids


def test_create_get_list_update_transfer(isolated_db: list[tuple[str, dict]]) -> None:
    tenant_id, current_unit_id, _ = _sample_tenant_and_units()
    created = unit_transfers.create_transfer_request(
        tenant_id=tenant_id,
        current_unit_id=current_unit_id,
        desired_bedrooms=2,
        transfer_reason=unit_transfers.TransferReason.UPGRADE.value,
        waitlist_priority=unit_transfers.WaitlistPriority.RENEWAL_LOYALTY.value,
        current_rent=2200.0,
        target_rent=2750.0,
        notes="Prefer top floor",
    )
    assert created["id"].startswith("xfr_")
    assert created["status"] == unit_transfers.TransferStatus.WAITLISTED.value
    assert created["waitlist_position"] == EXPECTED_WAITLIST_NEXT
    assert created["rent_delta"] == EXPECTED_RENT_DELTA
    assert any(ev == "transfer.requested" for ev, _ in isolated_db)

    fetched = unit_transfers.get_transfer_request(created["id"])
    assert fetched is not None
    assert fetched["tenant_id"] == tenant_id

    filtered = unit_transfers.list_transfer_requests(
        tenant_id=tenant_id,
        waitlist_priority=unit_transfers.WaitlistPriority.RENEWAL_LOYALTY.value,
    )
    assert any(i["id"] == created["id"] for i in filtered)

    updated = unit_transfers.update_transfer_request(
        created["id"],
        transfer_fee=EXPECTED_FEE,
        fee_waived=True,
        notes="Loyalty fee waived",
    )
    assert updated is not None
    assert updated["transfer_fee"] == EXPECTED_FEE
    assert updated["fee_waived"] is True


def test_transfer_validation_errors(isolated_db: list[tuple[str, dict]]) -> None:
    tenant_id, current_unit_id, _ = _sample_tenant_and_units()
    with pytest.raises(ValueError, match="Invalid transfer_reason"):
        unit_transfers.create_transfer_request(
            tenant_id=tenant_id,
            current_unit_id=current_unit_id,
            transfer_reason="bad_reason",
        )
    with pytest.raises(ValueError, match="Invalid waitlist_priority"):
        unit_transfers.create_transfer_request(
            tenant_id=tenant_id,
            current_unit_id=current_unit_id,
            waitlist_priority="vip_invalid",
        )
    with pytest.raises(ValueError, match="must differ"):
        unit_transfers.create_transfer_request(
            tenant_id=tenant_id,
            current_unit_id=current_unit_id,
            target_unit_id=current_unit_id,
        )
    with pytest.raises(ValueError, match="Tenant not found"):
        unit_transfers.create_transfer_request(
            tenant_id="tenant_missing",
            current_unit_id=current_unit_id,
        )
    with pytest.raises(ValueError, match="Target unit not found"):
        unit_transfers.create_transfer_request(
            tenant_id=tenant_id,
            current_unit_id=current_unit_id,
            target_unit_id="unit_missing",
        )
    assert unit_transfers.update_transfer_request("xfr_missing", notes="none") is None


def test_offer_response_inspection_and_completion_lifecycle(
    isolated_db: list[tuple[str, dict]],
) -> None:
    tenant_id, current_unit_id, target_unit_id = _sample_tenant_and_units()
    req = unit_transfers.create_transfer_request(
        tenant_id=tenant_id,
        current_unit_id=current_unit_id,
        current_rent=2000.0,
        target_rent=2400.0,
        transfer_fee=350.0,
    )

    with pytest.raises(ValueError, match="Only approved or offer_accepted"):
        unit_transfers.complete_transfer_request(req["id"])

    offered = unit_transfers.offer_transfer_unit(
        req["id"],
        target_unit_id=target_unit_id,
        target_rent=2450.0,
        notes="Unit ready for move-in",
    )
    assert offered is not None
    assert offered["status"] == unit_transfers.TransferStatus.UNIT_OFFERED.value
    assert offered["waitlist_position"] is None
    assert offered["target_unit_id"] == target_unit_id
    assert any(ev == "transfer.unit_offered" for ev, _ in isolated_db)

    accepted = unit_transfers.respond_transfer_offer(
        req["id"],
        accepted=True,
        notes="Resident signed transfer addendum",
    )
    assert accepted is not None
    assert accepted["status"] == unit_transfers.TransferStatus.OFFER_ACCEPTED.value
    assert any(ev == "transfer.offer_accepted" for ev, _ in isolated_db)

    scheduled = unit_transfers.record_transfer_inspection(
        req["id"],
        inspection_status=unit_transfers.PreTransferInspectionStatus.SCHEDULED.value,
    )
    assert scheduled is not None
    assert scheduled["status"] == unit_transfers.TransferStatus.INSPECTION_PENDING.value

    passed = unit_transfers.record_transfer_inspection(
        req["id"],
        inspection_status=unit_transfers.PreTransferInspectionStatus.PASSED.value,
        notes="Current unit passed pre-transfer walkthrough",
    )
    assert passed is not None
    assert passed["status"] == unit_transfers.TransferStatus.APPROVED.value
    assert any(ev == "transfer.approved" for ev, _ in isolated_db)

    completed = unit_transfers.complete_transfer_request(
        req["id"],
        waive_fee=False,
        notes="Keys handed over",
    )
    assert completed is not None
    assert completed["status"] == unit_transfers.TransferStatus.COMPLETED.value
    assert completed["completed_at"] is not None
    assert any(ev == "transfer.completed" for ev, _ in isolated_db)

    metrics = unit_transfers.get_transfer_metrics_summary()
    assert metrics["completed_requests"] == 1
    assert metrics["total_transfer_fees_collected"] == 350.0  # noqa: PLR2004
    assert metrics["conversion_rate_pct"] == 100.0  # noqa: PLR2004

    t_sum = unit_transfers.get_tenant_transfers_summary(tenant_id)
    assert t_sum["tenant_id"] == tenant_id
    assert t_sum["completed_requests"] == 1

    u_sum = unit_transfers.get_unit_transfers_summary(target_unit_id)
    assert u_sum["unit_id"] == target_unit_id
    assert u_sum["total_requests"] >= 1


def test_decline_transfer_offer(isolated_db: list[tuple[str, dict]]) -> None:
    tenant_id, current_unit_id, target_unit_id = _sample_tenant_and_units()
    req = unit_transfers.create_transfer_request(
        tenant_id=tenant_id,
        current_unit_id=current_unit_id,
    )
    unit_transfers.offer_transfer_unit(req["id"], target_unit_id=target_unit_id)
    declined = unit_transfers.respond_transfer_offer(
        req["id"], accepted=False, notes="Resident prefers higher floor"
    )
    assert declined is not None
    assert declined["status"] == unit_transfers.TransferStatus.DECLINED.value
    assert any(ev == "transfer.declined" for ev, _ in isolated_db)
