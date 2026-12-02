"""Unit tests for Fair Housing Act & ADA accommodations engine (v0.58.0)."""

from __future__ import annotations

import datetime
from datetime import UTC
from pathlib import Path

import pytest
from api import accommodations, db_utils

EXPECTED_SEEDED_COUNT = 2
EXPECTED_TOTAL_AFTER_CREATE = 3
EXPECTED_COST = 150.0


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict]]:
    """Create an isolated SQLite DB with seeded units/tenants and captured webhook events."""
    db_path = tmp_path / "test_accommodations.db"
    monkeypatch.setattr(db_utils, "DB_NAME", str(db_path))

    events: list[tuple[str, dict]] = []
    monkeypatch.setattr(
        accommodations.webhooks,
        "dispatch_event",
        lambda event_type, payload: events.append((event_type, payload)),
    )

    db_utils.create_units()
    db_utils.create_tenants()
    db_utils.create_webhooks()
    accommodations.init_accommodations_db()
    return events


def _first_tenant_and_unit() -> tuple[str, str]:
    conn = db_utils.get_db_connection()
    try:
        row = conn.execute("SELECT id, unit_id FROM tenants LIMIT 1").fetchone()
        assert row is not None
        return str(row["id"]), str(row["unit_id"])
    finally:
        conn.close()


def test_seeded_accommodations(isolated_db: list[tuple[str, dict]]) -> None:
    items = accommodations.list_accommodation_requests()
    assert len(items) == EXPECTED_SEEDED_COUNT
    ids = {item["id"] for item in items}
    assert "acc_seed_01" in ids
    assert "acc_seed_02" in ids


def test_create_get_list_update_accommodation(isolated_db: list[tuple[str, dict]]) -> None:
    tenant_id, unit_id = _first_tenant_and_unit()
    created = accommodations.create_accommodation_request(
        unit_id=unit_id,
        tenant_id=tenant_id,
        title="Emotional Support Animal Pet-Fee Waiver",
        request_kind=accommodations.RequestKind.REASONABLE_ACCOMMODATION.value,
        category=accommodations.AccommodationCategory.ASSISTANCE_ANIMAL.value,
        description="Request waiver of monthly pet rent for documented ESA.",
        estimated_cost=0.0,
        cost_bearer=accommodations.CostBearer.LANDLORD.value,
    )
    assert created["id"].startswith("acc_")
    assert created["status"] == accommodations.AccommodationStatus.SUBMITTED.value
    assert created["verification_status"] == accommodations.VerificationStatus.NOT_REQUIRED.value
    assert created["is_response_overdue"] is False
    assert any(ev == "accommodation.submitted" for ev, _ in isolated_db)

    fetched = accommodations.get_accommodation_request(created["id"])
    assert fetched is not None
    assert fetched["title"] == "Emotional Support Animal Pet-Fee Waiver"

    filtered = accommodations.list_accommodation_requests(
        tenant_id=tenant_id,
        category=accommodations.AccommodationCategory.ASSISTANCE_ANIMAL.value,
    )
    assert len(filtered) == 1
    assert filtered[0]["id"] == created["id"]

    updated = accommodations.update_accommodation_request(
        created["id"],
        status=accommodations.AccommodationStatus.INTERACTIVE_PROCESS.value,
        interactive_notes="Scheduled call with resident to review paperwork.",
        estimated_cost=EXPECTED_COST,
        cost_bearer=accommodations.CostBearer.SHARED.value,
    )
    assert updated is not None
    assert updated["status"] == accommodations.AccommodationStatus.INTERACTIVE_PROCESS.value
    assert updated["estimated_cost"] == EXPECTED_COST
    assert updated["cost_bearer"] == accommodations.CostBearer.SHARED.value


def test_create_and_update_validation_errors(isolated_db: list[tuple[str, dict]]) -> None:
    tenant_id, unit_id = _first_tenant_and_unit()
    with pytest.raises(ValueError, match="Invalid request_kind"):
        accommodations.create_accommodation_request(
            unit_id=unit_id,
            tenant_id=tenant_id,
            title="Bad Kind",
            request_kind="invalid_kind",
        )
    with pytest.raises(ValueError, match="Invalid category"):
        accommodations.create_accommodation_request(
            unit_id=unit_id,
            tenant_id=tenant_id,
            title="Bad Category",
            category="invalid_cat",
        )
    with pytest.raises(ValueError, match="Invalid cost_bearer"):
        accommodations.create_accommodation_request(
            unit_id=unit_id,
            tenant_id=tenant_id,
            title="Bad Bearer",
            cost_bearer="nobody",
        )
    with pytest.raises(ValueError, match="title is required"):
        accommodations.create_accommodation_request(
            unit_id=unit_id,
            tenant_id=tenant_id,
            title="   ",
        )
    with pytest.raises(ValueError, match="non-negative"):
        accommodations.create_accommodation_request(
            unit_id=unit_id,
            tenant_id=tenant_id,
            title="Negative Cost",
            estimated_cost=-10.0,
        )
    with pytest.raises(ValueError, match="Unit not found"):
        accommodations.create_accommodation_request(
            unit_id="unit_missing",
            tenant_id=tenant_id,
            title="No Unit",
        )
    with pytest.raises(ValueError, match="Tenant not found"):
        accommodations.create_accommodation_request(
            unit_id=unit_id,
            tenant_id="tenant_missing",
            title="No Tenant",
        )
    assert accommodations.update_accommodation_request("acc_missing", status="submitted") is None


def test_verification_decision_and_completion_lifecycle(
    isolated_db: list[tuple[str, dict]],
) -> None:
    tenant_id, unit_id = _first_tenant_and_unit()
    req = accommodations.create_accommodation_request(
        unit_id=unit_id,
        tenant_id=tenant_id,
        title="Roll-In Shower Threshold Ramp",
        request_kind=accommodations.RequestKind.REASONABLE_MODIFICATION.value,
        category=accommodations.AccommodationCategory.PHYSICAL_UNIT_MODIFICATION.value,
    )

    verif_req = accommodations.request_verification(
        req["id"],
        verification_provider_type="licensed_therapist",
        interactive_notes="Requested standard nexus letter only (no medical diagnosis).",
    )
    assert verif_req is not None
    assert verif_req["status"] == accommodations.AccommodationStatus.VERIFICATION_REQUESTED.value
    assert verif_req["verification_status"] == accommodations.VerificationStatus.PENDING.value
    assert any(ev == "accommodation.verification_requested" for ev, _ in isolated_db)

    recorded = accommodations.record_verification(
        req["id"],
        verification_status=accommodations.VerificationStatus.VERIFIED.value,
        interactive_notes="Nexus letter verified.",
    )
    assert recorded is not None
    assert recorded["verification_status"] == accommodations.VerificationStatus.VERIFIED.value
    assert recorded["status"] == accommodations.AccommodationStatus.INTERACTIVE_PROCESS.value

    with pytest.raises(ValueError, match="Only approved requests can be completed"):
        accommodations.complete_accommodation_request(req["id"])

    with pytest.raises(ValueError, match="alternative_offered is required"):
        accommodations.decide_accommodation_request(
            req["id"],
            decision=accommodations.AccommodationStatus.APPROVED_ALTERNATIVE.value,
        )

    decided = accommodations.decide_accommodation_request(
        req["id"],
        decision=accommodations.AccommodationStatus.APPROVED_ALTERNATIVE.value,
        decision_notes="Approved removable ADA bevel threshold ramp.",
        alternative_offered="Removable rubber ADA threshold ramp installed at zero resident cost",
    )
    assert decided is not None
    assert decided["status"] == accommodations.AccommodationStatus.APPROVED_ALTERNATIVE.value
    assert decided["decided_at"] is not None
    assert any(ev == "accommodation.approved" for ev, _ in isolated_db)

    completed = accommodations.complete_accommodation_request(
        req["id"],
        completion_notes="Ramp installed and inspected with resident.",
    )
    assert completed is not None
    assert completed["status"] == accommodations.AccommodationStatus.COMPLETED.value
    assert completed["completed_at"] is not None
    assert any(ev == "accommodation.completed" for ev, _ in isolated_db)


def test_denied_decision_and_overdue_sla_and_summaries(
    isolated_db: list[tuple[str, dict]],
) -> None:
    tenant_id, unit_id = _first_tenant_and_unit()
    past_due = (datetime.datetime.now(UTC).date() - datetime.timedelta(days=3)).isoformat()
    overdue_req = accommodations.create_accommodation_request(
        unit_id=unit_id,
        tenant_id=tenant_id,
        title="Early Lease Termination Without Penalty",
        category=accommodations.AccommodationCategory.LEASE_POLICY_EXCEPTION.value,
        response_due_date=past_due,
    )
    assert overdue_req["is_response_overdue"] is True

    overdue_list = accommodations.list_accommodation_requests(overdue_only=True)
    assert len(overdue_list) == 1
    assert overdue_list[0]["id"] == overdue_req["id"]

    metrics = accommodations.get_accommodation_metrics_summary()
    assert metrics["total_requests"] == EXPECTED_TOTAL_AFTER_CREATE
    assert metrics["overdue_slas"] == 1
    assert metrics["sla_compliance_rate_pct"] < 100.0  # noqa: PLR2004

    tenant_summary = accommodations.get_tenant_accommodations_summary(tenant_id)
    assert tenant_summary["tenant_id"] == tenant_id
    assert tenant_summary["overdue_requests"] == 1
    assert tenant_summary["latest_request"] is not None

    unit_summary = accommodations.get_unit_accommodations_summary(unit_id)
    assert unit_summary["unit_id"] == unit_id
    assert unit_summary["total_requests"] >= 1

    denied = accommodations.decide_accommodation_request(
        overdue_req["id"],
        decision=accommodations.AccommodationStatus.DENIED.value,
        decision_notes="Requested unit transfer offered instead; resident declined.",
    )
    assert denied is not None
    assert denied["status"] == accommodations.AccommodationStatus.DENIED.value
    assert denied["is_response_overdue"] is False
    assert any(ev == "accommodation.denied" for ev, _ in isolated_db)
