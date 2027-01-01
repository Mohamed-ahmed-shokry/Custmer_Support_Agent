"""Tenant and Property Unit Context Grounding Engine.

Provides context extraction, structured prompt grounding blocks, and macro variable
resolution for personalized customer support in property management workflows.
"""

from __future__ import annotations

import logging
from typing import Any

from api import (
    access_control,
    accommodations,
    amenities,
    announcements,
    assets,
    evictions,
    incidents,
    insurance,
    keys,
    leasing_crm,
    move_logistics,
    owner_portal,
    packages,
    parking,
    pest_control,
    pets,
    preventative_maintenance,
    security_deposits,
    sublets,
    turnovers,
    unit_transfers,
    utilities,
    vendors,
    waste_compliance,
)
from api.db_utils import (
    get_session_tenant_context,
    get_tenant,
    get_tenant_inspections,
    get_tenant_lease_renewals,
    get_tenant_ledger_summary,
    get_tenant_work_orders,
    get_unit,
    get_unit_inspections,
    get_unit_work_orders,
)

logger = logging.getLogger(__name__)


def format_currency(value: float | int | None) -> str:
    """Format numeric amount into standard USD currency string ($X,XXX.XX)."""
    if value is None:
        return "$0.00"
    try:
        val = float(value)
        return f"${val:,.2f}"
    except (ValueError, TypeError):
        return f"${value}"


def _resolve_tenant_and_unit(
    session_id: str | None = None,
    tenant_id: str | None = None,
    unit_id: str | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Look up tenant and unit dictionaries based on session, tenant, or unit ID."""
    tenant: dict[str, Any] | None = None
    unit: dict[str, Any] | None = None

    if session_id and not tenant_id:
        ctx = get_session_tenant_context(session_id)
        if ctx:
            tenant = ctx.get("tenant")
            unit = ctx.get("unit")
            tenant_id = ctx.get("tenant_id")
            unit_id = ctx.get("unit_id")

    if tenant_id and not tenant:
        tenant = get_tenant(tenant_id)
        if tenant and not unit_id:
            unit_id = tenant.get("unit_id")

    if unit_id and not unit:
        unit = get_unit(unit_id)

    return tenant, unit


def _format_unit_lines(unit: dict[str, Any]) -> list[str]:
    """Format unit physical details and amenities."""
    lines: list[str] = []
    unit_num = unit.get("unit_number", "Unknown")
    bldg = unit.get("building") or unit.get("building_name")
    floor = unit.get("floor")
    u_type = unit.get("unit_type") or "Apartment"

    loc_parts: list[str] = []
    if bldg:
        loc_parts.append(f"Building: {bldg}")
    if floor is not None:
        loc_parts.append(f"Floor: {floor}")
    loc_parts.append(f"Type: {u_type}")
    lines.append(f"Unit: {unit_num} ({', '.join(loc_parts)})")

    amenities: list[str] = []
    if unit.get("parking_spot"):
        amenities.append(f"Parking Spot: {unit['parking_spot']}")
    gate = unit.get("access_code") or unit.get("gate_code")
    if gate:
        amenities.append(f"Gate / Access Code: {gate}")
    if unit.get("trash_day"):
        amenities.append(f"Trash Pickup: {unit['trash_day']}")
    if amenities:
        lines.append("Property Amenities & Access:")
        for a in amenities:
            lines.append(f"  - {a}")
    return lines


def _format_tenant_lines(tenant: dict[str, Any], has_unit: bool) -> list[str]:
    """Format tenant contact, lease, balance, and emergency contact details."""
    lines: list[str] = []
    full_name = f"{tenant.get('first_name', '')} {tenant.get('last_name', '')}".strip()
    lines.append(f"Resident Name: {full_name or 'Unknown'}")
    if tenant.get("email"):
        lines.append(f"Email: {tenant['email']}")
    if tenant.get("phone"):
        lines.append(f"Phone: {tenant['phone']}")
    if not has_unit and tenant.get("unit_id"):
        lines.append(f"Unit ID: {tenant['unit_id']}")

    start = tenant.get("lease_start") or "N/A"
    end = tenant.get("lease_end") or "N/A"
    status = tenant.get("status") or "active"
    lines.append(f"Lease Term: {start} to {end} (Status: {status})")

    rent_str = format_currency(tenant.get("monthly_rent"))
    balance_str = format_currency(tenant.get("balance_due"))
    lines.append(f"Monthly Rent: {rent_str} | Current Balance Due: {balance_str}")

    em_name = tenant.get("emergency_contact_name")
    em_phone = tenant.get("emergency_contact_phone")
    if em_name or em_phone:
        lines.append(f"Emergency Contact: {em_name or 'N/A'} ({em_phone or 'N/A'})")
    if tenant.get("notes"):
        lines.append(f"Tenant Account Notes: {tenant['notes']}")
    return lines


def _get_active_vendor_dispatch(
    work_order_id: str,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Retrieve active vendor dispatch and vendor profile for a work order, if any."""
    try:
        dispatches, _ = vendors.list_dispatches(work_order_id=work_order_id, limit=5)
        for d in dispatches:
            if d.get("status") == "dispatched":
                v = vendors.get_vendor(d.get("vendor_id", ""))
                return d, v
        if dispatches:
            d = dispatches[0]
            v = vendors.get_vendor(d.get("vendor_id", ""))
            return d, v
    except Exception as exc:
        logger.debug("Failed to retrieve vendor dispatch for %s: %s", work_order_id, exc)
    return None, None


def _format_work_orders_lines(work_orders: list[dict[str, Any]]) -> list[str]:
    """Format active maintenance work order tickets."""
    lines: list[str] = ["[ACTIVE MAINTENANCE WORK ORDERS]"]
    for wo in work_orders:
        wo_id = wo.get("id", "Unknown")
        title = wo.get("title", "Untitled")
        cat = wo.get("category", "general")
        prio = wo.get("priority", "medium")
        status = wo.get("status", "submitted")
        assignee = wo.get("assigned_to") or "Unassigned"
        sched = wo.get("scheduled_date")
        entry = wo.get("entry_permission") or "permission_granted"

        parts = [
            f"[{wo_id}] {title}",
            f"Category: {cat}",
            f"Priority: {prio}",
            f"Status: {status}",
            f"Assigned To: {assignee}",
        ]
        dispatch, vendor = _get_active_vendor_dispatch(wo_id)
        if vendor and dispatch:
            v_name = vendor.get("name", assignee)
            v_trade = vendor.get("trade", "")
            d_status = dispatch.get("status", "")
            parts.append(f"Vendor: {v_name} ({v_trade}) [Dispatch: {d_status}]")
            if vendor.get("phone"):
                parts.append(f"Vendor Phone: {vendor['phone']}")
        if sched:
            parts.append(f"Scheduled: {sched}")
        parts.append(f"Entry: {entry}")
        if wo.get("resolution_notes"):
            parts.append(f"Notes: {wo['resolution_notes']}")
        lines.append("  - " + " | ".join(parts))
    lines.append("[END ACTIVE MAINTENANCE WORK ORDERS]")
    return lines


def _format_billing_lines(ledger_summary: dict[str, Any]) -> list[str]:
    """Format resident billing ledger statement and overdue charges."""
    lines: list[str] = ["[RESIDENT BILLING & PAYMENT LEDGER]"]
    cur_bal = format_currency(ledger_summary.get("current_balance"))
    rent = format_currency(ledger_summary.get("monthly_rent"))
    lines.append(f"Current Balance Due: {cur_bal} | Monthly Rent: {rent}")
    if ledger_summary.get("overdue_amount", 0) > 0:
        overdue_amt = format_currency(ledger_summary.get("overdue_amount"))
        count = ledger_summary.get("overdue_count", 0)
        lines.append(f"Overdue Amount: {overdue_amt} ({count} overdue charge(s))")

    last_pay = ledger_summary.get("last_payment")
    if last_pay:
        pay_amt = format_currency(last_pay.get("amount"))
        pay_date = last_pay.get("paid_at") or last_pay.get("due_date") or "N/A"
        pay_method = last_pay.get("payment_method") or "N/A"
        pay_ref = last_pay.get("reference_number") or "N/A"
        lines.append(f"Last Payment: {pay_amt} on {pay_date} via {pay_method} (Ref: {pay_ref})")
    else:
        lines.append("Last Payment: No recorded payments")

    recent = ledger_summary.get("recent_transactions", [])
    if recent:
        lines.append("Recent Transactions:")
        for tx in recent[:3]:
            tx_id = tx.get("id", "")
            tx_type = tx.get("transaction_type", "")
            amt = format_currency(tx.get("amount"))
            st = tx.get("status", "")
            desc = tx.get("description", "")
            dt = tx.get("due_date") or tx.get("created_at") or ""
            lines.append(f"  - [{tx_id}] {dt} | {tx_type.upper()} | {amt} | Status: {st} | {desc}")
    lines.append("[END RESIDENT BILLING & PAYMENT LEDGER]")
    return lines


def _format_lease_renewal_lines(renewals: list[dict[str, Any]]) -> list[str]:
    """Format active lease renewal offers and agreement terms."""
    lines: list[str] = ["[LEASE RENEWAL OFFERS & AGREEMENTS]"]
    for lr in renewals:
        lr_id = lr.get("id", "Unknown")
        curr = format_currency(lr.get("current_rent"))
        prop = format_currency(lr.get("proposed_rent"))
        term = lr.get("term_months", 12)
        st = lr.get("status", "offered").upper()
        start = lr.get("start_date", "N/A")
        end = lr.get("end_date", "N/A")
        exp = lr.get("expires_at", "N/A")
        concession = lr.get("concession_amount", 0.0)

        parts = [
            f"[{lr_id}] Status: {st}",
            f"Term: {term} mos ({start} to {end})",
            f"Current Rent: {curr} -> Proposed Rent: {prop}",
            f"Expires: {exp}",
        ]
        if concession > 0:
            c_str = format_currency(concession)
            c_notes = lr.get("concession_notes") or "Concession credit"
            parts.append(f"Incentive: {c_str} ({c_notes})")
        if lr.get("signature_name"):
            parts.append(f"Signed By: {lr['signature_name']} on {lr.get('signed_at')}")
        lines.append("  - " + " | ".join(parts))
    lines.append("[END LEASE RENEWAL OFFERS & AGREEMENTS]")
    return lines


def _format_inspection_lines(inspections: list[dict[str, Any]]) -> list[str]:
    """Format active resident inspections, punchlist condition, and deposit settlement."""
    lines: list[str] = ["[RESIDENT INSPECTIONS, MOVE-IN/OUT & DEPOSIT SETTLEMENT]"]
    for insp in inspections:
        insp_id = insp.get("id", "Unknown")
        itype = str(insp.get("inspection_type", "move_out")).upper().replace("_", "-")
        st = str(insp.get("status", "scheduled")).upper()
        cond = str(insp.get("overall_condition", "good")).upper()
        sched = insp.get("scheduled_date", "N/A")
        comp = insp.get("completed_date") or "Pending"
        inspector = insp.get("inspector_name", "Staff")
        deductions = format_currency(insp.get("deposit_deduction_total", 0.0))
        refund = format_currency(insp.get("deposit_refund_amount", 0.0))
        key_st = str(insp.get("key_return_status", "pending")).upper().replace("_", " ")

        parts = [
            f"[{insp_id}] Type: {itype}",
            f"Status: {st}",
            f"Condition: {cond}",
            f"Scheduled: {sched} (Completed: {comp})",
            f"Inspector: {inspector}",
            f"Deductions: {deductions}",
            f"Net Refund: {refund}",
            f"Keys: {key_st}",
        ]
        items = insp.get("items") or []
        deficiencies = [
            f"{it.get('room')}:{it.get('item_name')}({it.get('action_needed')})"
            for it in items
            if it.get("action_needed") and it.get("action_needed") != "none"
        ]
        if deficiencies:
            parts.append(f"Punchlist: {', '.join(deficiencies)}")
        lines.append("  - " + " | ".join(parts))
    lines.append("[END RESIDENT INSPECTIONS, MOVE-IN/OUT & DEPOSIT SETTLEMENT]")
    return lines


def _format_package_lines(packages_list: list[dict[str, Any]]) -> list[str]:
    """Format package and parcel deliveries into context lines."""
    if not packages_list:
        return []
    lines = [
        "[RESIDENT PACKAGES & PARCEL DELIVERIES]",
        f"- Total Deliveries on Record: {len(packages_list)}",
    ]
    delivered_count = sum(1 for p in packages_list if p.get("status") == "delivered")
    lines.append(f"- Pending Locker Pickups: {delivered_count}")

    for pkg in packages_list[:5]:
        pid = pkg.get("id", "Unknown")
        carrier = pkg.get("carrier", "Carrier")
        tracking = pkg.get("tracking_number", "N/A")
        status = pkg.get("status", "delivered")
        location = pkg.get("location", "Locker Room")
        pin = pkg.get("pickup_pin", "N/A")
        del_at = pkg.get("delivered_at", "N/A")
        pu_at = pkg.get("picked_up_at")

        detail = (
            f"  - [{status.upper()}] {carrier} (ID: {pid}) | Tracking: {tracking} | "
            f"Location: {location} | Pickup PIN: {pin} | Delivered: {del_at}"
        )
        if pu_at and status == "picked_up":
            detail += f" | Picked Up: {pu_at}"
        lines.append(detail)
    lines.append("[END RESIDENT PACKAGES & PARCEL DELIVERIES]")
    return lines


def _extract_package_vars(packages_list: list[dict[str, Any]]) -> dict[str, str]:
    """Extract macro variables from resident package deliveries."""
    if not packages_list:
        return {
            "pending_packages_count": "0",
            "package_id": "",
            "package_carrier": "",
            "package_tracking_number": "",
            "package_status": "none",
            "package_pickup_pin": "",
            "package_location": "",
            "package_delivered_at": "",
        }

    pending_pkgs = [p for p in packages_list if p.get("status") == "delivered"]
    primary = pending_pkgs[0] if pending_pkgs else packages_list[0]

    return {
        "pending_packages_count": str(len(pending_pkgs)),
        "package_id": str(primary.get("id", "")),
        "package_carrier": str(primary.get("carrier", "")),
        "package_tracking_number": str(primary.get("tracking_number", "")),
        "package_status": str(primary.get("status", "none")),
        "package_pickup_pin": str(primary.get("pickup_pin", "")),
        "package_location": str(primary.get("location", "")),
        "package_delivered_at": str(primary.get("delivered_at", "")),
    }


def _format_amenity_reservation_lines(reservations: list[dict[str, Any]]) -> list[str]:
    """Format community amenity reservations into prompt context lines."""
    if not reservations:
        return []
    lines = [
        "[COMMUNITY AMENITY RESERVATIONS]",
        f"- Total Reservations on Record: {len(reservations)}",
    ]
    active_count = sum(1 for r in reservations if r.get("status") in ("pending", "confirmed"))
    lines.append(f"- Active/Upcoming Bookings: {active_count}")

    for r in reservations[:5]:
        rid = r.get("id", "Unknown")
        am_name = r.get("amenity_name", "Amenity")
        st_time = r.get("start_time", "N/A")
        end_time = r.get("end_time", "N/A")
        status = r.get("status", "confirmed")
        fee = r.get("total_fee", 0.0)
        attendees = r.get("attendees_count", 1)

        detail = (
            f"  - [{rid}] {am_name} | Status: {status.upper()} | "
            f"Time: {st_time} to {end_time} | Attendees: {attendees} | Total Fee: ${fee:.2f}"
        )
        lines.append(detail)
    lines.append("[END COMMUNITY AMENITY RESERVATIONS]")
    return lines


def _extract_amenity_vars(reservations: list[dict[str, Any]]) -> dict[str, str]:
    """Extract macro variables from resident amenity reservations."""
    if not reservations:
        return {
            "active_reservations_count": "0",
            "reservation_id": "",
            "amenity_id": "",
            "amenity_name": "",
            "reservation_start": "",
            "reservation_end": "",
            "reservation_status": "none",
            "reservation_fee": "$0.00",
            "reservation_deposit": "$0.00",
            "reservation_attendees": "0",
        }

    active_res = [r for r in reservations if r.get("status") in ("pending", "confirmed")]
    primary = active_res[0] if active_res else reservations[0]

    fee = float(primary.get("total_fee", 0.0))
    deposit = float(primary.get("deposit_paid", 0.0))

    return {
        "active_reservations_count": str(len(active_res)),
        "reservation_id": str(primary.get("id", "")),
        "amenity_id": str(primary.get("amenity_id", "")),
        "amenity_name": str(primary.get("amenity_name", "")),
        "reservation_start": str(primary.get("start_time", "")),
        "reservation_end": str(primary.get("end_time", "")),
        "reservation_status": str(primary.get("status", "none")),
        "reservation_fee": f"${fee:.2f}",
        "reservation_deposit": f"${deposit:.2f}",
        "reservation_attendees": str(primary.get("attendees_count", "0")),
    }


def _format_parking_lines(
    spots: list[dict[str, Any]],
    vehicles: list[dict[str, Any]],
    passes: list[dict[str, Any]],
) -> list[str]:
    """Format resident vehicles, assigned spots, and visitor passes into prompt context lines."""
    if not spots and not vehicles and not passes:
        return []

    lines = ["[RESIDENT VEHICLES & PARKING PASSES]"]
    if spots:
        assigned_nums = [s.get("spot_number", "") for s in spots if s.get("spot_number")]
        joined_spots = ", ".join(assigned_nums) if assigned_nums else "None"
        lines.append(f"- Assigned Parking Spot(s): {joined_spots}")
        for s in spots[:3]:
            spot_num = s.get("spot_number")
            zone = s.get("zone", "General")
            status = str(s.get("status", "assigned")).upper()
            lines.append(f"  - Spot {spot_num}: Zone {zone} | Status: {status}")

    if vehicles:
        active_vehs = [v for v in vehicles if v.get("is_active")]
        lines.append(f"- Registered Household Vehicles: {len(active_vehs)}")
        for v in vehicles[:3]:
            plate = v.get("license_plate", "N/A")
            make = v.get("make", "")
            model = v.get("model", "")
            color = v.get("color", "")
            permit = v.get("permit_number", "None")
            lines.append(f"  - [{plate}] {color} {make} {model} | Permit Decal: {permit}".strip())

    if passes:
        active_passes = [p for p in passes if p.get("status") == "active"]
        lines.append(f"- Active Visitor Passes: {len(active_passes)}")
        for p in passes[:3]:
            v_name = p.get("visitor_name", "Guest")
            v_plate = p.get("vehicle_plate", "N/A")
            code = p.get("pass_code", "")
            end_t = p.get("end_time", "")
            lines.append(f"  - [{code}] {v_name} (Plate: {v_plate}) | Valid until: {end_t}")

    lines.append("[END RESIDENT VEHICLES & PARKING PASSES]")
    return lines


def _extract_parking_vars(
    spots: list[dict[str, Any]],
    vehicles: list[dict[str, Any]],
    passes: list[dict[str, Any]],
) -> dict[str, str]:
    """Extract macro variables for parking, resident vehicles, and visitor passes."""
    assigned_spot = str(spots[0].get("spot_number", "")) if spots else ""
    parking_zone = str(spots[0].get("zone", "")) if spots else ""

    latest_veh = vehicles[0] if vehicles else None
    veh_plate = str(latest_veh.get("license_plate", "")) if latest_veh else ""
    veh_make = str(latest_veh.get("make", "")) if latest_veh else ""
    veh_model = str(latest_veh.get("model", "")) if latest_veh else ""
    veh_make_model = f"{veh_make} {veh_model}".strip() if latest_veh else ""
    permit_num = str(latest_veh.get("permit_number", "")) if latest_veh else ""

    active_passes = [p for p in passes if p.get("status") == "active"]
    latest_pass = active_passes[0] if active_passes else (passes[0] if passes else None)
    vpass_code = str(latest_pass.get("pass_code", "")) if latest_pass else ""
    vpass_expires = str(latest_pass.get("end_time", "")) if latest_pass else ""
    active_vpass = "true" if active_passes else "false"

    return {
        "assigned_parking_spot": assigned_spot,
        "parking_spot": assigned_spot,
        "parking_zone": parking_zone,
        "vehicle_plate": veh_plate,
        "vehicle_make_model": veh_make_model,
        "permit_number": permit_num,
        "active_visitor_pass": active_vpass,
        "visitor_pass_code": vpass_code,
        "visitor_pass_expires": vpass_expires,
    }


def _format_pet_lines(
    pets_list: list[dict[str, Any]],
    policy: dict[str, Any] | None = None,
) -> list[str]:
    """Format resident pets, vaccination status, and animal policy into prompt lines."""
    if not pets_list and not policy:
        return []

    lines = ["[RESIDENT PETS & ANIMAL POLICIES]"]
    if pets_list:
        lines.append(f"- Registered Household Pets: {len(pets_list)}")
        for p in pets_list[:3]:
            name = p.get("name", "Unknown")
            ptype = str(p.get("pet_type", "pet")).capitalize()
            breed = p.get("breed") or "Mixed"
            weight = f"{p.get('weight_lbs', 0.0)} lbs"
            status = str(p.get("status", "active")).upper()
            is_service = bool(p.get("is_service_animal"))
            is_esa = bool(p.get("is_esa"))
            designation = " [SERVICE ANIMAL]" if is_service else (" [ESA]" if is_esa else "")
            vacc_exp = p.get("vaccination_expires") or "Not recorded"
            tag = p.get("rabies_tag") or "None"
            lines.append(
                f"  - {name} ({ptype} - {breed}, {weight}){designation} | "
                f"Status: {status} | Rabies Tag: {tag} | Vacc Expires: {vacc_exp}"
            )
    else:
        lines.append("- Registered Household Pets: None")

    if policy:
        rent = format_currency(policy.get("monthly_pet_rent", 0.0))
        deposit = format_currency(policy.get("one_time_deposit", 0.0))
        max_wt = policy.get("max_weight_lbs", 65.0)
        lines.append(
            f"- Community Animal Policy: Rent: {rent}/mo | Deposit: {deposit} | "
            f"Max Weight: {max_wt} lbs"
        )

    return lines


def _extract_pet_vars(
    pets_list: list[dict[str, Any]],
    policy: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Extract macro template replacement variables for pets and animal policies."""
    vars_dict: dict[str, str] = {
        "registered_pets_count": str(len(pets_list)),
        "pet_names": ", ".join(p.get("name", "") for p in pets_list if p.get("name")) or "None",
        "primary_pet_breed": "",
        "pet_name": "",
        "pet_breed": "",
        "pet_vaccination_status": "none",
        "pet_rent_monthly": "$0.00",
        "pet_deposit_amount": "$0.00",
        "service_animal_verified": "false",
    }
    if policy:
        vars_dict["pet_rent_monthly"] = format_currency(policy.get("monthly_pet_rent", 0.0))
        vars_dict["pet_deposit_amount"] = format_currency(policy.get("one_time_deposit", 0.0))

    if pets_list:
        primary = pets_list[0]
        name = str(primary.get("name") or "")
        breed = str(primary.get("breed") or primary.get("pet_type") or "")
        vars_dict["pet_name"] = name
        vars_dict["pet_breed"] = breed
        vars_dict["primary_pet_breed"] = breed
        any_service = any(p.get("is_service_animal") or p.get("is_esa") for p in pets_list)
        vars_dict["service_animal_verified"] = "true" if any_service else "false"

        vacc_exp = primary.get("vaccination_expires")
        if vacc_exp:
            vars_dict["pet_vaccination_status"] = f"expires {vacc_exp}"
        else:
            vars_dict["pet_vaccination_status"] = "current"

    return vars_dict




def _format_access_control_lines(
    credentials: list[dict[str, Any]],
    guest_passes: list[dict[str, Any]],
    intercom: dict[str, Any] | None = None,
) -> list[str]:
    """Format access credentials, active guest passes, and callbox directory."""
    if not credentials and not guest_passes and not intercom:
        return []

    lines = ["[RESIDENTIAL ACCESS CREDENTIALS & GUEST PASSES]"]
    if credentials:
        active_creds = [c for c in credentials if c.get("status") == "active"]
        fob_count = sum(1 for c in active_creds if c.get("credential_type") == "key_fob")
        mobile_count = sum(1 for c in active_creds if c.get("credential_type") == "mobile_key")
        lines.append(
            f"- Active Access Credentials: {len(active_creds)} "
            f"(Key Fobs: {fob_count}, Mobile Keys: {mobile_count})"
        )
        for c in credentials[:3]:
            ctype = str(c.get("credential_type", "key_fob")).replace("_", " ").title()
            num = c.get("credential_number", "Unknown")
            status = str(c.get("status", "active")).upper()
            level = str(c.get("access_level", "standard")).replace("_", " ").title()
            assigned = c.get("assigned_to_name") or "Resident"
            lines.append(f"  - {ctype}: {num} ({level}) | Status: {status} | Holder: {assigned}")
    else:
        lines.append("- Active Access Credentials: None")

    if guest_passes:
        lines.append(f"- Active Guest Passes: {len(guest_passes)}")
        for g in guest_passes[:2]:
            guest = g.get("guest_name", "Visitor")
            ptype = str(g.get("pass_type", "visitor")).replace("_", " ").title()
            code = g.get("access_code", "")
            until = g.get("valid_until", "")
            lines.append(f"  - {guest} ({ptype}) | Code: {code} | Valid Until: {until}")

    if intercom:
        code = intercom.get("directory_code", "None")
        dname = intercom.get("display_name", "Resident")
        phone = intercom.get("forwarding_phone", "None")
        buzzer = "ENABLED" if intercom.get("buzzer_enabled") else "DISABLED"
        lines.append(
            f"- Building Callbox / Intercom: Code: {code} | Display: {dname} | "
            f"Forwarding Phone: {phone} | Buzzer: {buzzer}"
        )

    return lines


def _extract_access_control_vars(
    credentials: list[dict[str, Any]],
    guest_passes: list[dict[str, Any]],
    intercom: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Extract macro template replacement variables for access credentials and guest passes."""
    active_fobs = [
        c for c in credentials
        if c.get("credential_type") == "key_fob" and c.get("status") == "active"
    ]
    primary_fob = active_fobs[0].get("credential_number", "None") if active_fobs else "None"

    pass_code = "None"
    pass_expires = "None"
    pass_zones = "main_lobby, elevator, unit_door"
    if guest_passes:
        first_pass = guest_passes[0]
        pass_code = str(first_pass.get("access_code") or "None")
        pass_expires = str(first_pass.get("valid_until") or "None")
        allowed = first_pass.get("allowed_zones")
        if isinstance(allowed, list) and allowed:
            pass_zones = ", ".join(str(z) for z in allowed)
        elif isinstance(allowed, str):
            pass_zones = allowed

    intercom_code = str(intercom.get("directory_code", "None")) if intercom else "None"

    return {
        "active_fob_count": str(len(active_fobs)),
        "primary_fob_number": primary_fob,
        "guest_pass_code": pass_code,
        "guest_pass_expires": pass_expires,
        "access_zones": pass_zones,
        "intercom_code": intercom_code,
        "fob_replacement_fee": "$50.00",
    }


def _format_incident_lines(
    incident_items: list[dict[str, Any]],
    notice_items: list[dict[str, Any]],
    appeal_items: list[dict[str, Any]],
) -> list[str]:
    """Format community incidents, violation notices, and resident appeals for prompt context."""
    if not incident_items and not notice_items and not appeal_items:
        return []

    lines = ["[RESIDENTIAL INCIDENTS & COMMUNITY VIOLATIONS]"]

    if notice_items:
        active_notices = [
            n for n in notice_items if n.get("status") in ("issued", "escalated", "appealed")
        ]
        lines.append(
            f"- Active Violation Notices: {len(active_notices)} (Total Issued: {len(notice_items)})"
        )
        for n in notice_items[:3]:
            ntype = str(n.get("notice_type", "warning")).replace("_", " ").title()
            vtype = str(n.get("violation_type", "violation")).replace("_", " ").title()
            issued = str(n.get("issued_at", ""))[:10]
            deadline = str(n.get("cure_deadline", "None"))[:10]
            fine = format_currency(n.get("fine_amount", 0.0))
            status = str(n.get("status", "issued")).upper()
            lines.append(
                f"  - {ntype}: {vtype} | Issued: {issued} | Cure Deadline: {deadline} "
                f"| Fine: {fine} | Status: {status}"
            )
            remedy = n.get("remedy_instructions")
            if remedy:
                lines.append(f"    Remedy: {remedy}")
    else:
        lines.append("- Active Violation Notices: None")

    if incident_items:
        open_incs = [
            i for i in incident_items
            if i.get("status") in ("reported", "under_investigation", "notice_issued")
        ]
        lines.append(f"- Open Community Incidents: {len(open_incs)}")
        for inc in incident_items[:2]:
            num = inc.get("incident_number", "Unknown")
            itype = str(inc.get("incident_type", "incident")).replace("_", " ").title()
            sev = str(inc.get("severity", "low")).title()
            idate = str(inc.get("incident_date", ""))[:10]
            stat = str(inc.get("status", "reported")).upper()
            lines.append(
                f"  - Incident #{num}: {itype} (Severity: {sev}) | Date: {idate} | Status: {stat}"
            )
    else:
        lines.append("- Open Community Incidents: None")

    if appeal_items:
        pending_apps = [
            a for a in appeal_items if a.get("status") in ("submitted", "under_review")
        ]
        lines.append(f"- Active Appeals: {len(appeal_items)} (Pending Review: {len(pending_apps)})")
        for a in appeal_items[:2]:
            num = a.get("appeal_number", "Unknown")
            nid = a.get("notice_id", "Unknown")
            astat = str(a.get("status", "submitted")).upper()
            asub = str(a.get("submitted_at", ""))[:10]
            lines.append(f"  - Appeal #{num} (Notice #{nid}) | Status: {astat} | Submitted: {asub}")

    lines.append("[END INCIDENTS & VIOLATIONS]")
    return lines


def _extract_incident_vars(
    incident_items: list[dict[str, Any]],
    notice_items: list[dict[str, Any]],
    appeal_items: list[dict[str, Any]],
) -> dict[str, str]:
    """Extract macro template replacement variables for incidents and violations."""
    active_notices = [
        n for n in notice_items if n.get("status") in ("issued", "escalated", "appealed")
    ]
    open_incidents = [
        i for i in incident_items
        if i.get("status") in ("reported", "under_investigation", "notice_issued")
    ]
    pending_appeals = [a for a in appeal_items if a.get("status") in ("submitted", "under_review")]

    primary_notice = (
        active_notices[0]
        if active_notices
        else (notice_items[0] if notice_items else None)
    )
    latest_appeal = (
        pending_appeals[0]
        if pending_appeals
        else (appeal_items[0] if appeal_items else None)
    )

    v_count = str(len(active_notices))
    v_type = (
        str(primary_notice.get("violation_type", "None")).replace("_", " ").title()
        if primary_notice
        else "None"
    )
    n_type = (
        str(primary_notice.get("notice_type", "None")).replace("_", " ").title()
        if primary_notice
        else "None"
    )
    c_deadline = (
        str(primary_notice.get("cure_deadline", "None"))[:10]
        if primary_notice and primary_notice.get("cure_deadline")
        else "None"
    )
    f_amount = (
        format_currency(primary_notice.get("fine_amount", 0.0))
        if primary_notice
        else "$0.00"
    )
    remedy = primary_notice.get("remedy_instructions", "None") if primary_notice else "None"
    a_stat = (
        str(latest_appeal.get("status", "none")).lower()
        if latest_appeal
        else "none"
    )

    return {
        "active_violations_count": v_count,
        "primary_violation_type": v_type,
        "notice_type": n_type,
        "cure_deadline": c_deadline,
        "fine_amount": f_amount,
        "violation_fine_amount": f_amount,
        "violation_remedy": remedy,
        "appeal_status": a_stat,
        "active_incidents_count": str(len(open_incidents)),
    }




def _format_move_logistics_lines(
    move_events: list[dict[str, Any]],
    elevator_bookings: list[dict[str, Any]],
) -> list[str]:
    """Format resident move logistics and freight elevator reservations for prompt grounding."""
    if not move_events and not elevator_bookings:
        return []

    lines = ["[MOVE-IN / MOVE-OUT LOGISTICS & ELEVATOR RESERVATIONS]"]
    if move_events:
        lines.append(f"- Scheduled Moves & Transfers: {len(move_events)}")
        for m in move_events[:2]:
            mnum = m.get("move_number", "MOV")
            mtype = str(m.get("move_type", "move_in")).replace("_", " ").title()
            date = m.get("scheduled_date", "TBD")
            status = str(m.get("status", "scheduled")).upper()
            mover = m.get("moving_company") or "Self / Unassigned Mover"
            coi = str(m.get("coi_status", "pending")).upper()
            pct = m.get("checklist_progress_pct", 0.0)
            dock = m.get("loading_dock_assigned") or (
                "Permit Required" if m.get("loading_dock_required") else "None"
            )
            lines.append(f"  - #{mnum} [{status}] {mtype} on {date}")
            lines.append(f"    Mover: {mover} | COI: {coi} | Loading Dock: {dock}")
            lines.append(f"    Checklist Progress: {pct}% complete")
    else:
        lines.append("- Scheduled Moves & Transfers: None")

    if elevator_bookings:
        active_bookings = [
            b for b in elevator_bookings if b.get("status") == "confirmed"
        ]
        lines.append(f"- Freight Elevator Bookings: {len(active_bookings)} active")
        for b in active_bookings[:2]:
            bnum = b.get("booking_number", "ELV")
            bdate = b.get("booking_date", "")
            slot = b.get("time_slot", "")
            elev = b.get("elevator_identifier", "Freight Elevator")
            dep_status = "Collected" if b.get("deposit_collected") else "Pending"
            lines.append(f"  - #{bnum} on {bdate} ({slot}) - {elev} | Deposit: {dep_status}")

    return lines


def _extract_move_logistics_vars(
    move_events: list[dict[str, Any]],
    elevator_bookings: list[dict[str, Any]],
) -> dict[str, str]:
    """Extract template macro variables for move logistics."""
    vars_dict: dict[str, str] = {
        "move_logistics_type": "None",
        "move_date": "None",
        "elevator_slot": "None",
        "loading_dock_status": "None",
        "move_checklist_progress": "0%",
        "move_status": "None",
    }
    if move_events:
        latest_move = move_events[0]
        vars_dict["move_logistics_type"] = str(
            latest_move.get("move_type", "move_in")
        ).replace("_", " ").title()
        vars_dict["move_date"] = str(latest_move.get("scheduled_date", "None"))
        vars_dict["move_status"] = str(latest_move.get("status", "scheduled")).upper()
        vars_dict["move_checklist_progress"] = f"{latest_move.get('checklist_progress_pct', 0.0)}%"
        dock = latest_move.get("loading_dock_assigned")
        if dock:
            vars_dict["loading_dock_status"] = f"Assigned: {dock}"
        elif latest_move.get("loading_dock_required"):
            vars_dict["loading_dock_status"] = "Permit Pending"
        else:
            vars_dict["loading_dock_status"] = "Not Required"

    active_elev = [b for b in elevator_bookings if b.get("status") == "confirmed"]
    if active_elev:
        latest_elev = active_elev[0]
        b_date = latest_elev.get("booking_date", "")
        b_slot = latest_elev.get("time_slot", "")
        vars_dict["elevator_slot"] = f"{b_date} {b_slot}".strip()

    return vars_dict


def _format_announcements_lines(
    announcements_list: list[dict[str, Any]],
    concierge_requests: list[dict[str, Any]],
) -> list[str]:
    """Format community announcements, alerts, and concierge requests for prompt context."""
    if not announcements_list and not concierge_requests:
        return []

    lines = ["[COMMUNITY ANNOUNCEMENTS & ACTIVE BUILDING ALERTS]"]

    if announcements_list:
        emergency_alerts = [
            a
            for a in announcements_list
            if a.get("priority") in ("urgent", "critical_emergency")
            or a.get("category") == "emergency_alert"
        ]
        lines.append(
            f"- Active Announcements & Alerts: {len(announcements_list)} "
            f"(Emergency/Urgent: {len(emergency_alerts)})"
        )
        for a in announcements_list[:3]:
            anum = a.get("announcement_number", "ANN")
            title = a.get("title", "Notice")
            prio = str(a.get("priority", "normal")).upper()
            cat = str(a.get("category", "general_notice")).replace("_", " ").title()
            is_ack = a.get("is_acknowledged")
            ack_str = (
                " | ACKNOWLEDGED"
                if is_ack
                else (" | ACKNOWLEDGMENT REQUIRED" if a.get("require_acknowledgment") else "")
            )
            lines.append(f"  - #{anum} [{prio}] {title} ({cat}){ack_str}")
            content = str(a.get("content", ""))
            if content:
                max_summary_len = 100
                summary = (content[:97] + "...") if len(content) > max_summary_len else content
                lines.append(f"    Summary: {summary}")
    else:
        lines.append("- Active Announcements & Alerts: None")

    if concierge_requests:
        open_requests = [
            c for c in concierge_requests if c.get("status") in ("submitted", "in_progress")
        ]
        lines.append(
            f"- Resident Concierge Requests: {len(concierge_requests)} "
            f"(Open: {len(open_requests)})"
        )
        for c in concierge_requests[:2]:
            cnum = c.get("request_number", "CON")
            ctype = str(c.get("request_type", "other")).replace("_", " ").title()
            cstat = str(c.get("status", "submitted")).upper()
            staff = c.get("assigned_staff") or "Concierge Desk"
            lines.append(f"  - Request #{cnum}: {ctype} | Status: {cstat} | Staff: {staff}")
            instructions = c.get("instructions")
            if instructions:
                max_instr_len = 100
                instr_summary = (
                    (instructions[:97] + "...")
                    if len(instructions) > max_instr_len
                    else instructions
                )
                lines.append(f"    Instructions: {instr_summary}")
    else:
        lines.append("- Resident Concierge Requests: None")

    lines.append("[END ANNOUNCEMENTS & ALERTS]")
    return lines


def _extract_announcement_vars(
    announcements_list: list[dict[str, Any]],
    concierge_requests: list[dict[str, Any]],
) -> dict[str, str]:
    """Extract macro template replacement variables for announcements and concierge."""
    emergency_alerts = [
        a
        for a in announcements_list
        if a.get("priority") in ("urgent", "critical_emergency")
        or a.get("category") == "emergency_alert"
    ]
    latest_alert = (
        emergency_alerts[0]
        if emergency_alerts
        else (announcements_list[0] if announcements_list else None)
    )

    alert_headline = (
        latest_alert.get("title", "No active emergency alerts")
        if latest_alert
        else "No active emergency alerts"
    )
    alert_priority = (
        str(latest_alert.get("priority", "none")).upper() if latest_alert else "NONE"
    )
    alert_ack_status = (
        "acknowledged"
        if (latest_alert and latest_alert.get("is_acknowledged"))
        else "pending_acknowledgment"
    )

    open_concierge = [
        c for c in concierge_requests if c.get("status") in ("submitted", "in_progress")
    ]

    return {
        "active_announcements_count": str(len(announcements_list)),
        "active_emergency_alerts_count": str(len(emergency_alerts)),
        "latest_alert_headline": alert_headline,
        "latest_alert_priority": alert_priority,
        "alert_acknowledgment_status": alert_ack_status,
        "concierge_requests_count": str(len(open_concierge)),
    }


def _format_utility_lines(
    meters: list[dict[str, Any]],
    summary: dict[str, Any] | None,
) -> list[str]:
    """Format utility submetering, telemetry, and billing for prompt grounding."""
    if not meters and not summary:
        return []

    lines = ["[RESIDENT UTILITY METERS, USAGE & SUBMETERING]"]
    lines.append(f"- Active Utility Meters: {len(meters)}")
    for m in meters[:3]:
        m_type = str(m.get("meter_type", "electricity")).replace("_", " ").title()
        serial = m.get("serial_number", "Unknown")
        status = str(m.get("status", "active")).upper()
        uom = m.get("unit_of_measure", "units")
        last_val = m.get("last_reading_value")
        val_str = f"{last_val} {uom}" if last_val is not None else "No readings"
        lines.append(f"  - {m_type} (SN: {serial}) [{status}] - Last Reading: {val_str}")

    if summary:
        elec = summary.get("latest_electricity_kwh", 0.0)
        water = summary.get("latest_water_gallons", 0.0)
        gas = summary.get("latest_gas_therms", 0.0)
        usage_parts: list[str] = []
        if elec:
            usage_parts.append(f"Electricity: {elec:.1f} kWh")
        if water:
            usage_parts.append(f"Water: {water:.1f} gal")
        if gas:
            usage_parts.append(f"Gas: {gas:.1f} therms")
        if usage_parts:
            lines.append(f"- Recent Consumption: {', '.join(usage_parts)}")

        anomalies = summary.get("anomalies", [])
        if anomalies:
            lines.append(f"- ⚠️ ACTIVE UTILITY ANOMALIES DETECTED: {len(anomalies)} spike(s)")
            for a in anomalies[:2]:
                m_type = str(a.get("meter_type", "utility")).title()
                cons = a.get("consumption", 0.0)
                uom = a.get("unit_of_measure", "")
                r_date = a.get("reading_date", "")
                note = a.get("anomaly_notes") or "Consumption anomaly alert"
                lines.append(f"  - {m_type}: {cons:.1f} {uom} on {r_date} ({note})")

        inv = summary.get("latest_invoice")
        if inv:
            inv_num = inv.get("invoice_number", "INV")
            inv_stat = str(inv.get("status", "draft")).upper()
            total = format_currency(inv.get("total_amount", 0.0))
            period = f"{inv.get('billing_period_start', '')} to {inv.get('billing_period_end', '')}"
            lines.append(f"- Current Utility Statement: #{inv_num} [{inv_stat}] {total} ({period})")

    lines.append("[END RESIDENT UTILITY METERS, USAGE & SUBMETERING]")
    return lines


def _extract_utility_vars(
    meters: list[dict[str, Any]],
    summary: dict[str, Any] | None,
) -> dict[str, str]:
    """Extract template macro variables for resident utility submetering."""
    vars_dict: dict[str, str] = {
        "primary_meter_status": "none",
        "latest_electric_kwh": "0.0 kWh",
        "latest_water_gallons": "0.0 gal",
        "latest_utility_total": "$0.00",
        "utility_anomaly_alert": "none",
        "utility_invoice_status": "none",
    }
    if meters:
        primary = meters[0]
        vars_dict["primary_meter_status"] = str(primary.get("status", "active")).lower()

    if summary:
        elec = summary.get("latest_electricity_kwh", 0.0)
        water = summary.get("latest_water_gallons", 0.0)
        vars_dict["latest_electric_kwh"] = f"{elec:.1f} kWh"
        vars_dict["latest_water_gallons"] = f"{water:.1f} gal"

        anomalies = summary.get("anomalies", [])
        if anomalies:
            latest_ano = anomalies[0]
            m_type = str(latest_ano.get("meter_type", "utility")).title()
            cons = latest_ano.get("consumption", 0.0)
            uom = latest_ano.get("unit_of_measure", "")
            vars_dict["utility_anomaly_alert"] = f"Spike detected: {cons:.1f} {uom} ({m_type})"

        inv = summary.get("latest_invoice")
        if inv:
            vars_dict["latest_utility_total"] = format_currency(inv.get("total_amount", 0.0))
            vars_dict["utility_invoice_status"] = str(inv.get("status", "draft")).lower()

    return vars_dict



def _format_insurance_lines(
    policies: list[dict[str, Any]],
    claims: list[dict[str, Any]],
    summary: dict[str, Any] | None,
) -> list[str]:
    """Format renters insurance coverage, verification, and claims for prompt grounding."""
    if not policies and not claims and not summary:
        return []

    lines = ["[RESIDENT RENTERS INSURANCE & COVERAGE COMPLIANCE]"]
    is_compliant = summary.get("is_compliant", False) if summary else False
    comp_str = (
        "COMPLIANT (Active Policy on File)"
        if is_compliant
        else "⚠️ NON-COMPLIANT (Force-placed fee may apply)"
    )
    lines.append(f"- Compliance Status: {comp_str}")

    if policies:
        lines.append(f"- Submitted Insurance Policies: {len(policies)}")
        for pol in policies[:3]:
            carrier = pol.get("carrier_name", "Unknown Carrier")
            pol_num = pol.get("policy_number", "Unknown")
            status = str(pol.get("status", "pending")).replace("_", " ").upper()
            cov = format_currency(pol.get("liability_coverage_amount", 0.0))
            exp = pol.get("expiration_date") or "Unknown"
            fee_count = pol.get("non_compliance_fee_assessed", 0)
            fee_info = f" | Fees Assessed: {fee_count}" if fee_count > 0 else ""
            lines.append(
                f"  - {carrier} #{pol_num} [{status}] - Liability: {cov} | Expires: {exp}{fee_info}"
            )
    else:
        lines.append("- No renters insurance policies registered.")

    if claims:
        lines.append(f"- Insurance Claims History: {len(claims)} claim(s)")
        for clm in claims[:3]:
            clm_num = clm.get("claim_number", "CLM")
            clm_type = str(clm.get("claim_type", "damage")).replace("_", " ").title()
            clm_stat = str(clm.get("status", "submitted")).upper()
            inc_date = clm.get("incident_date", "")
            est_loss = format_currency(clm.get("estimated_loss", 0.0))
            settled = format_currency(clm.get("settled_amount", 0.0))
            lines.append(
                f"  - Claim #{clm_num} ({clm_type}) [{clm_stat}] - Incident: {inc_date} | "
                f"Est Loss: {est_loss} | Settled: {settled}"
            )

    lines.append("[END RESIDENT RENTERS INSURANCE & COVERAGE COMPLIANCE]")
    return lines


def _extract_insurance_vars(
    policies: list[dict[str, Any]],
    claims: list[dict[str, Any]],
    summary: dict[str, Any] | None,
) -> dict[str, str]:
    """Extract template macro variables for resident renters insurance and claims."""
    vars_dict: dict[str, str] = {
        "insurance_policy_status": "none",
        "insurance_carrier": "none",
        "insurance_policy_number": "none",
        "insurance_liability_coverage": "$0.00",
        "insurance_expiration_date": "none",
        "insurance_is_compliant": "false",
        "insurance_compliance_fee": "$0.00",
        "insurance_claims_count": "0",
        "insurance_latest_claim_number": "none",
        "insurance_latest_claim_status": "none",
    }
    if summary:
        vars_dict["insurance_is_compliant"] = "true" if summary.get("is_compliant") else "false"

    if policies:
        primary = policies[0]
        vars_dict["insurance_policy_status"] = str(primary.get("status", "pending_verification"))
        vars_dict["insurance_carrier"] = str(primary.get("carrier_name", "none"))
        vars_dict["insurance_policy_number"] = str(primary.get("policy_number", "none"))
        vars_dict["insurance_liability_coverage"] = format_currency(
            primary.get("liability_coverage_amount", 0.0)
        )
        vars_dict["insurance_expiration_date"] = str(primary.get("expiration_date") or "none")
        fees = primary.get("non_compliance_fee_assessed", 0)
        if fees > 0:
            vars_dict["insurance_compliance_fee"] = format_currency(fees * 25.0)

    if claims:
        vars_dict["insurance_claims_count"] = str(len(claims))
        latest = claims[0]
        vars_dict["insurance_latest_claim_number"] = str(latest.get("claim_number", "none"))
        vars_dict["insurance_latest_claim_status"] = str(latest.get("status", "none"))

    return vars_dict



def _format_sublet_lines(
    sublets_list: list[dict[str, Any]],
    occupants_list: list[dict[str, Any]],
    alerts_list: list[dict[str, Any]],
    occupancy: dict[str, Any] | None,
) -> list[str]:
    """Format resident subletting, occupants, and occupancy limits for prompt grounding."""
    if not sublets_list and not occupants_list and not alerts_list and not occupancy:
        return []

    lines = ["[RESIDENT SUBLETTING, LEASE ASSIGNMENT & GUEST OCCUPANCY]"]

    if occupancy:
        over_str = "⚠️ OVER OCCUPANCY LIMIT" if occupancy.get("is_over_capacity") else "COMPLIANT"
        lines.append(
            f"- Occupancy Status: {over_str} "
            f"(Current: {occupancy.get('total_current_occupancy', 0)} / "
            f"Max Limit: {occupancy.get('max_occupancy_limit', 0)} persons)"
        )
        lines.append(
            f"- Occupancy Breakdown: {occupancy.get('active_tenant_count', 0)} leaseholder(s), "
            f"{occupancy.get('active_occupant_count', 0)} registered guest/subtenant occupant(s)"
        )

    if sublets_list:
        lines.append(f"- Sublet Requests on File: {len(sublets_list)}")
        for sub in sublets_list[:3]:
            sub_id = sub.get("id", "")
            sub_type = sub.get("sublet_type", "full_unit")
            status = sub.get("status", "pending")
            name = sub.get("subtenant_name", "Unknown")
            start = sub.get("start_date", "")
            end = sub.get("end_date", "")
            rent = format_currency(sub.get("monthly_rent", 0.0))
            lines.append(
                f"  * Sublet {sub_id} ({sub_type}): {name} | Status: {status.upper()} | "
                f"Dates: {start} to {end} | Rent: {rent}"
            )

    if occupants_list:
        lines.append(f"- Registered Occupants & Guests: {len(occupants_list)}")
        for occ in occupants_list[:3]:
            occ_name = occ.get("full_name", "")
            occ_type = occ.get("occupant_type", "guest")
            occ_stat = occ.get("status", "active")
            check_in = occ.get("check_in_date", "")
            check_out = occ.get("expected_check_out_date") or "indefinite"
            lines.append(
                f"  * {occ_name} ({occ_type}): Status: {occ_stat} | "
                f"Stay: {check_in} to {check_out}"
            )

    if alerts_list:
        unresolved = [a for a in alerts_list if a.get("status") not in ("resolved", "cleared")]
        if unresolved:
            lines.append(f"- ⚠️ Unauthorized Short-Term Rental Alerts: {len(unresolved)}")
            for al in unresolved[:2]:
                platform = al.get("platform", "short-term rental").upper()
                al_stat = al.get("status", "suspected")
                summary = al.get("evidence_summary", "")[:80]
                lines.append(f"  * [{platform}] {summary}... (Status: {al_stat})")

    lines.append("[END RESIDENT SUBLETTING, LEASE ASSIGNMENT & GUEST OCCUPANCY]")
    return lines


def _extract_sublet_vars(
    sublets_list: list[dict[str, Any]],
    occupants_list: list[dict[str, Any]],
    alerts_list: list[dict[str, Any]],
    occupancy: dict[str, Any] | None,
) -> dict[str, str]:
    """Extract template macro variables for resident subletting and guest room occupancy."""
    vars_dict: dict[str, str] = {
        "sublet_status": "none",
        "sublet_start_date": "none",
        "sublet_end_date": "none",
        "subtenant_name": "none",
        "sublet_fee": "$0.00",
        "sublet_type": "none",
        "sublet_monthly_rent": "$0.00",
        "max_occupancy_limit": "0",
        "current_occupancy_count": "0",
        "registered_occupants_count": "0",
        "unauthorized_rental_alerts_count": "0",
    }

    if occupancy:
        vars_dict["max_occupancy_limit"] = str(occupancy.get("max_occupancy_limit", 0))
        vars_dict["current_occupancy_count"] = str(occupancy.get("total_current_occupancy", 0))

    if sublets_list:
        primary = sublets_list[0]
        vars_dict["sublet_status"] = str(primary.get("status", "pending"))
        vars_dict["sublet_start_date"] = str(primary.get("start_date", "none"))
        vars_dict["sublet_end_date"] = str(primary.get("end_date", "none"))
        vars_dict["subtenant_name"] = str(primary.get("subtenant_name", "none"))
        vars_dict["sublet_type"] = str(primary.get("sublet_type", "full_unit"))
        vars_dict["sublet_monthly_rent"] = format_currency(primary.get("monthly_rent", 0.0))
        vars_dict["sublet_fee"] = format_currency(primary.get("administrative_fee", 150.0))

    vars_dict["registered_occupants_count"] = str(len(occupants_list))
    vars_dict["unauthorized_rental_alerts_count"] = str(len(alerts_list))

    return vars_dict



def _format_pm_lines(pm_summary: dict[str, Any] | None) -> list[str]:
    """Format preventative maintenance & safety compliance context for RAG prompts."""
    if not pm_summary:
        return []

    tasks = pm_summary.get("tasks", [])
    if not tasks and pm_summary.get("compliance_status") == "compliant":
        return []

    lines: list[str] = ["[PREVENTATIVE MAINTENANCE & SAFETY COMPLIANCE]"]
    status = str(pm_summary.get("compliance_status", "compliant")).upper()
    overdue = pm_summary.get("overdue_count", 0)
    lines.append(f"- Unit PM Compliance Status: {status} (Overdue tasks: {overdue})")

    next_task = pm_summary.get("next_scheduled_task")
    if next_task:
        cat = str(next_task.get("category", "inspection")).replace("_", " ").title()
        s_date = next_task.get("scheduled_date", "N/A")
        notice = "Notice Sent" if next_task.get("entry_notice_sent") else "Notice Pending"
        consent = str(next_task.get("resident_consent_status", "pending")).upper()
        lines.append(f"- Next Inspection: {cat} on {s_date} ({notice} | Consent: {consent})")

    for t in tasks[:3]:
        t_cat = str(t.get("category", "pm")).replace("_", " ")
        t_stat = str(t.get("status", "scheduled")).upper()
        t_date = t.get("scheduled_date", "N/A")
        lines.append(f"  * Task {t.get('id')} ({t_cat}): {t_stat} | Date: {t_date}")

    lines.append("[END PREVENTATIVE MAINTENANCE & SAFETY COMPLIANCE]")
    return lines


def _extract_pm_vars(pm_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract preventative maintenance macro variables from a unit/tenant PM summary."""
    vars_dict: dict[str, str] = {
        "pm_next_inspection_date": "none",
        "pm_schedule_type": "none",
        "pm_compliance_status": "compliant",
        "pm_entry_notice_status": "not_sent",
        "pm_overdue_count": "0",
    }
    if not pm_summary:
        return vars_dict


    vars_dict["pm_compliance_status"] = str(pm_summary.get("compliance_status", "compliant"))
    vars_dict["pm_overdue_count"] = str(pm_summary.get("overdue_count", 0))

    next_task = pm_summary.get("next_scheduled_task")
    if next_task:
        vars_dict["pm_next_inspection_date"] = str(next_task.get("scheduled_date", "none"))
        vars_dict["pm_schedule_type"] = str(next_task.get("category", "none"))
        vars_dict["pm_entry_notice_status"] = (
            "sent" if next_task.get("entry_notice_sent") else "pending"
        )

    return vars_dict



def build_tenant_rag_context(  # noqa: PLR0912, PLR0913, PLR0915, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    session_id: str | None = None,
    include_work_orders: bool = True,
    include_billing: bool = True,
    include_renewals: bool = True,
    include_inspections: bool = True,
    include_packages: bool = True,
    include_amenities: bool = True,
    include_parking: bool = True,
    include_pets: bool = True,
    include_insurance: bool = True,
    include_sublets: bool = True,
) -> str:
    """Build structured Markdown block of resident, unit, work orders, billing, and renewals."""
    tenant, unit = _resolve_tenant_and_unit(session_id, tenant_id, unit_id)
    resolved_tenant_id = tenant.get("id") if tenant else tenant_id
    resolved_unit_id = unit.get("id") if unit else unit_id

    work_orders: list[dict[str, Any]] = []
    if include_work_orders:
        if resolved_tenant_id:
            work_orders = get_tenant_work_orders(resolved_tenant_id, open_only=True)
        elif resolved_unit_id:
            work_orders = get_unit_work_orders(resolved_unit_id, open_only=True)

    ledger_summary: dict[str, Any] | None = None
    if include_billing and resolved_tenant_id:
        ledger_summary = get_tenant_ledger_summary(resolved_tenant_id)

    renewals: list[dict[str, Any]] = []
    if include_renewals and resolved_tenant_id:
        renewals = get_tenant_lease_renewals(resolved_tenant_id)

    inspections: list[dict[str, Any]] = []
    if include_inspections:
        if resolved_tenant_id:
            inspections = get_tenant_inspections(resolved_tenant_id)
        elif resolved_unit_id:
            inspections = get_unit_inspections(resolved_unit_id)

    packages_list: list[dict[str, Any]] = []
    if include_packages and resolved_tenant_id:
        packages_list = packages.list_tenant_packages(resolved_tenant_id)
    amenity_reservations: list[dict[str, Any]] = []
    if include_amenities and resolved_tenant_id:
        amenity_reservations = amenities.list_reservations(tenant_id=resolved_tenant_id)

    parking_spots: list[dict[str, Any]] = []
    resident_vehicles: list[dict[str, Any]] = []
    visitor_passes: list[dict[str, Any]] = []
    if include_parking:
        if resolved_tenant_id:
            parking_spots = parking.get_tenant_parking_spots(resolved_tenant_id)
            resident_vehicles = parking.list_vehicles(tenant_id=resolved_tenant_id)
            visitor_passes = parking.list_visitor_passes(tenant_id=resolved_tenant_id)
        elif resolved_unit_id:
            parking_spots = parking.list_parking_spots(unit_id=resolved_unit_id)
            resident_vehicles = parking.list_vehicles(unit_id=resolved_unit_id)
            visitor_passes = parking.list_visitor_passes(unit_id=resolved_unit_id)

    community_incidents: list[dict[str, Any]] = []
    violation_notices: list[dict[str, Any]] = []
    violation_appeals: list[dict[str, Any]] = []
    if resolved_tenant_id:
        inc_res = incidents.list_incidents(tenant_id=resolved_tenant_id)
        community_incidents = inc_res.get("items", [])
        vn_res = incidents.list_violation_notices(tenant_id=resolved_tenant_id)
        violation_notices = vn_res.get("items", [])
        ap_res = incidents.list_violation_appeals(tenant_id=resolved_tenant_id)
        violation_appeals = ap_res.get("items", [])
    elif resolved_unit_id:
        inc_res = incidents.list_incidents(unit_id=resolved_unit_id)
        community_incidents = inc_res.get("items", [])
        vn_res = incidents.list_violation_notices(unit_id=resolved_unit_id)
        violation_notices = vn_res.get("items", [])
        ap_res = incidents.list_violation_appeals(tenant_id=resolved_unit_id)
        violation_appeals = ap_res.get("items", [])

    move_events: list[dict[str, Any]] = []
    elevator_bookings: list[dict[str, Any]] = []
    if resolved_tenant_id:
        move_events = move_logistics.list_move_events(tenant_id=resolved_tenant_id)
        elevator_bookings = move_logistics.list_freight_elevator_bookings(
            tenant_id=resolved_tenant_id
        )
    elif resolved_unit_id:
        move_events = move_logistics.list_move_events(unit_id=resolved_unit_id)
        elevator_bookings = move_logistics.list_freight_elevator_bookings(
            unit_id=resolved_unit_id
        )

    announcements_list: list[dict[str, Any]] = []
    concierge_requests: list[dict[str, Any]] = []
    if resolved_tenant_id:
        ann_res = announcements.list_tenant_announcements(
            tenant_id=resolved_tenant_id, unit_id=resolved_unit_id
        )
        announcements_list = ann_res.get("items", []) if ann_res else []
        con_res = announcements.list_tenant_concierge_requests(tenant_id=resolved_tenant_id)
        concierge_requests = con_res.get("items", []) if con_res else []
    elif resolved_unit_id:
        ann_res = announcements.list_announcements(target_unit_id=resolved_unit_id)
        announcements_list = ann_res.get("items", []) if ann_res else []
        con_res = announcements.list_concierge_requests(unit_id=resolved_unit_id)
        concierge_requests = con_res.get("items", []) if con_res else []

    access_credentials: list[dict[str, Any]] = []
    active_guest_passes: list[dict[str, Any]] = []
    intercom_entry: dict[str, Any] | None = None
    if resolved_tenant_id:
        access_credentials = access_control.list_access_credentials(tenant_id=resolved_tenant_id)
        active_guest_passes = access_control.list_guest_passes(
            tenant_id=resolved_tenant_id, status="active"
        )
        int_list = access_control.list_intercom_entries(tenant_id=resolved_tenant_id)
        if int_list:
            intercom_entry = int_list[0]
    elif resolved_unit_id:
        access_credentials = access_control.list_access_credentials(unit_id=resolved_unit_id)
        active_guest_passes = access_control.list_guest_passes(
            unit_id=resolved_unit_id, status="active"
        )
        int_list = access_control.list_intercom_entries(unit_id=resolved_unit_id)
        if int_list:
            intercom_entry = int_list[0]

    tenant_pets: list[dict[str, Any]] = []
    pet_policy: dict[str, Any] | None = None
    if include_pets:
        if resolved_tenant_id:
            tenant_pets = pets.get_tenant_pets(resolved_tenant_id)
        elif resolved_unit_id:
            tenant_pets = pets.list_resident_pets(unit_id=resolved_unit_id)
        pet_policy = pets.get_pet_policy("policy_default")

    utility_meters: list[dict[str, Any]] = []
    utility_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        utility_meters = utilities.list_utility_meters(unit_id=resolved_unit_id)
        utility_summary = utilities.get_unit_utilities_summary(resolved_unit_id)
    elif resolved_tenant_id:
        utility_summary = utilities.get_tenant_utilities_summary(resolved_tenant_id)
        if utility_summary:
            utility_meters = utility_summary.get("meters", [])

    insurance_policies: list[dict[str, Any]] = []
    insurance_claims: list[dict[str, Any]] = []
    insurance_summary: dict[str, Any] | None = None
    if include_insurance:
        if resolved_tenant_id:
            insurance_policies = insurance.list_insurance_policies(tenant_id=resolved_tenant_id)
            insurance_claims = insurance.list_insurance_claims(tenant_id=resolved_tenant_id)
            insurance_summary = insurance.get_tenant_insurance_summary(resolved_tenant_id)
        elif resolved_unit_id:
            insurance_policies = insurance.list_insurance_policies(unit_id=resolved_unit_id)
            insurance_claims = insurance.list_insurance_claims(unit_id=resolved_unit_id)
            insurance_summary = insurance.get_unit_insurance_summary(resolved_unit_id)

    sublet_requests: list[dict[str, Any]] = []
    sublet_occupants: list[dict[str, Any]] = []
    sublet_alerts: list[dict[str, Any]] = []
    unit_occupancy: dict[str, Any] | None = None
    if include_sublets:
        if resolved_tenant_id:
            sublet_requests = sublets.list_sublet_requests(tenant_id=resolved_tenant_id)
            sublet_occupants = sublets.list_occupants(tenant_id=resolved_tenant_id)
            sublet_alerts = sublets.list_unauthorized_rental_alerts(tenant_id=resolved_tenant_id)
        if resolved_unit_id:
            unit_occupancy = sublets.calculate_unit_occupancy(resolved_unit_id)
            if not sublet_requests:
                sublet_requests = sublets.list_sublet_requests(unit_id=resolved_unit_id)
            if not sublet_occupants:
                sublet_occupants = sublets.list_occupants(unit_id=resolved_unit_id)
            if not sublet_alerts:
                sublet_alerts = sublets.list_unauthorized_rental_alerts(unit_id=resolved_unit_id)

    pm_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        pm_summary = preventative_maintenance.get_unit_pm_summary(resolved_unit_id)
    elif resolved_tenant_id:
        pm_summary = preventative_maintenance.get_tenant_pm_summary(resolved_tenant_id)

    deposit_summary: dict[str, Any] | None = None
    if resolved_tenant_id:
        deposit_summary = security_deposits.get_tenant_deposit_summary(resolved_tenant_id)
    elif resolved_unit_id:
        deposit_summary = security_deposits.get_unit_deposit_summary(resolved_unit_id)

    leasing_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        leasing_summary = leasing_crm.get_unit_leasing_summary(resolved_unit_id)

    owner_approval_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        owner_approval_summary = owner_portal.get_unit_owner_approvals_summary(resolved_unit_id)

    eviction_summary: dict[str, Any] | None = None
    if resolved_tenant_id:
        eviction_summary = evictions.get_tenant_eviction_summary(resolved_tenant_id)
    elif resolved_unit_id:
        eviction_summary = evictions.get_unit_eviction_summary(resolved_unit_id)

    accommodation_summary: dict[str, Any] | None = None
    if resolved_tenant_id:
        accommodation_summary = accommodations.get_tenant_accommodations_summary(
            resolved_tenant_id
        )
    elif resolved_unit_id:
        accommodation_summary = accommodations.get_unit_accommodations_summary(resolved_unit_id)

    transfer_summary: dict[str, Any] | None = None
    if resolved_tenant_id:
        transfer_summary = unit_transfers.get_tenant_transfers_summary(resolved_tenant_id)
    elif resolved_unit_id:
        transfer_summary = unit_transfers.get_unit_transfers_summary(resolved_unit_id)

    turnover_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        turnover_summary = turnovers.get_unit_turnover_summary(resolved_unit_id)

    asset_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        asset_summary = assets.get_unit_assets_summary(resolved_unit_id)

    pest_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        pest_summary = pest_control.get_unit_pest_summary(resolved_unit_id)

    keys_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        keys_summary = keys.get_unit_keys_summary(resolved_unit_id)

    waste_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        waste_summary = waste_compliance.get_unit_waste_summary(resolved_unit_id)

    if (
        not tenant
        and not unit
        and not work_orders
        and not ledger_summary
        and not renewals
        and not inspections
        and not packages_list
        and not amenity_reservations
        and not parking_spots
        and not resident_vehicles
        and not visitor_passes
        and not tenant_pets
        and not utility_meters
        and not insurance_policies
        and not insurance_claims
    ):
        return ""

    lines: list[str] = []
    if tenant or unit:
        lines.append("[VERIFIED RESIDENT & PROPERTY UNIT PROFILE]")
        if tenant:
            lines.extend(_format_tenant_lines(tenant, has_unit=bool(unit)))
        if unit:
            lines.extend(_format_unit_lines(unit))
        lines.append("[END RESIDENT & PROPERTY UNIT PROFILE]")

    if work_orders:
        if lines:
            lines.append("")
        lines.extend(_format_work_orders_lines(work_orders))

    if ledger_summary:
        if lines:
            lines.append("")
        lines.extend(_format_billing_lines(ledger_summary))

    if renewals:
        if lines:
            lines.append("")
        lines.extend(_format_lease_renewal_lines(renewals))

    if inspections:
        if lines:
            lines.append("")
        lines.extend(_format_inspection_lines(inspections))

    if packages_list:
        if lines:
            lines.append("")
        lines.extend(_format_package_lines(packages_list))
    if amenity_reservations:
        if lines:
            lines.append("")
        lines.extend(_format_amenity_reservation_lines(amenity_reservations))

    if parking_spots or resident_vehicles or visitor_passes:
        if lines:
            lines.append("")
        lines.extend(_format_parking_lines(parking_spots, resident_vehicles, visitor_passes))

    if tenant_pets or pet_policy:
        if lines:
            lines.append("")
        lines.extend(_format_pet_lines(tenant_pets, pet_policy))

    if access_credentials or active_guest_passes or intercom_entry:
        if lines:
            lines.append("")
        lines.extend(
            _format_access_control_lines(access_credentials, active_guest_passes, intercom_entry)
        )

    if community_incidents or violation_notices or violation_appeals:
        if lines:
            lines.append("")
        lines.extend(
            _format_incident_lines(community_incidents, violation_notices, violation_appeals)
        )

    if move_events or elevator_bookings:
        if lines:
            lines.append("")
        lines.extend(
            _format_move_logistics_lines(move_events, elevator_bookings)
        )

    if announcements_list or concierge_requests:
        if lines:
            lines.append("")
        lines.extend(
            _format_announcements_lines(announcements_list, concierge_requests)
        )

    if utility_meters or utility_summary:
        if lines:
            lines.append("")
        lines.extend(_format_utility_lines(utility_meters, utility_summary))

    if insurance_policies or insurance_claims or insurance_summary:
        if lines:
            lines.append("")
        lines.extend(
            _format_insurance_lines(insurance_policies, insurance_claims, insurance_summary)
        )

    if sublet_requests or sublet_occupants or sublet_alerts or unit_occupancy:
        if lines:
            lines.append("")
        lines.extend(
            _format_sublet_lines(sublet_requests, sublet_occupants, sublet_alerts, unit_occupancy)
        )

    pm_lines = _format_pm_lines(pm_summary)
    if pm_lines:
        if lines:
            lines.append("")
        lines.extend(pm_lines)

    deposit_lines = _format_deposit_lines(deposit_summary)
    if deposit_lines:
        if lines:
            lines.append("")
        lines.extend(deposit_lines)

    leasing_lines = _format_leasing_lines(leasing_summary)
    if leasing_lines:
        if lines:
            lines.append("")
        lines.extend(leasing_lines)

    owner_approval_lines = _format_owner_approval_lines(owner_approval_summary)
    if owner_approval_lines:
        if lines:
            lines.append("")
        lines.extend(owner_approval_lines)

    eviction_lines = _format_eviction_lines(eviction_summary)
    if eviction_lines:
        if lines:
            lines.append("")
        lines.extend(eviction_lines)

    accommodation_lines = _format_accommodation_lines(accommodation_summary)
    if accommodation_lines:
        if lines:
            lines.append("")
        lines.extend(accommodation_lines)

    transfer_lines = _format_transfer_lines(transfer_summary)
    if transfer_lines:
        if lines:
            lines.append("")
        lines.extend(transfer_lines)

    turnover_lines = _format_turnover_lines(turnover_summary)
    if turnover_lines:
        if lines:
            lines.append("")
        lines.extend(turnover_lines)

    asset_lines = _format_asset_lines(asset_summary)
    if asset_lines:
        if lines:
            lines.append("")
        lines.extend(asset_lines)

    pest_lines = _format_pest_lines(pest_summary)
    if pest_lines:
        if lines:
            lines.append("")
        lines.extend(pest_lines)

    key_lines = _format_key_lines(keys_summary)
    if key_lines:
        if lines:
            lines.append("")
        lines.extend(key_lines)

    waste_lines = _format_waste_lines(waste_summary)
    if waste_lines:
        if lines:
            lines.append("")
        lines.extend(waste_lines)

    return "\n".join(lines)


def inject_tenant_context_into_prompt(
    query: str,
    session_id: str | None = None,
    tenant_id: str | None = None,
    unit_id: str | None = None,
) -> str:
    """Prepend verified resident context to a customer support user query."""
    context_block = build_tenant_rag_context(
        tenant_id=tenant_id, unit_id=unit_id, session_id=session_id
    )
    if not context_block:
        return query

    return f"{context_block}\n\nResident Inquiry / Question:\n{query}"


def _extract_tenant_vars(tenant: dict[str, Any]) -> dict[str, str]:
    """Extract string variables from tenant profile dictionary."""
    vars_dict: dict[str, str] = {}
    first = tenant.get("first_name", "")
    last = tenant.get("last_name", "")
    full_name = f"{first} {last}".strip()
    if full_name:
        vars_dict["customer_name"] = full_name
    if first:
        vars_dict["tenant_first_name"] = first
    if last:
        vars_dict["tenant_last_name"] = last

    str_fields = (
        ("email", "tenant_email"),
        ("phone", "tenant_phone"),
        ("lease_start", "lease_start"),
        ("lease_end", "lease_end"),
        ("status", "lease_status"),
        ("emergency_contact_name", "emergency_contact_name"),
        ("emergency_contact_phone", "emergency_contact_phone"),
        ("unit_id", "unit_id"),
    )
    for src, dst in str_fields:
        if tenant.get(src):
            vars_dict[dst] = str(tenant[src])

    if tenant.get("monthly_rent") is not None:
        vars_dict["monthly_rent"] = format_currency(tenant["monthly_rent"])
    if tenant.get("balance_due") is not None:
        vars_dict["balance_due"] = format_currency(tenant["balance_due"])
    return vars_dict



def _extract_unit_vars(unit: dict[str, Any]) -> dict[str, str]:
    """Extract string variables from unit profile dictionary."""
    vars_dict: dict[str, str] = {}
    unit_num = unit.get("unit_number", "")
    if unit_num:
        vars_dict["unit_id"] = unit_num
        vars_dict["unit_number"] = unit_num
    bldg = unit.get("building") or unit.get("building_name")
    if bldg:
        vars_dict["building"] = bldg
    if unit.get("floor") is not None:
        vars_dict["floor"] = str(unit["floor"])
    vars_dict["unit_type"] = unit.get("unit_type") or "Apartment"
    if unit.get("parking_spot"):
        vars_dict["parking_spot"] = unit["parking_spot"]
    gate = unit.get("access_code") or unit.get("gate_code")
    if gate:
        vars_dict["gate_code"] = gate
        vars_dict["access_code"] = gate
    if unit.get("trash_day"):
        vars_dict["trash_day"] = unit["trash_day"]
    return vars_dict


def _format_deposit_lines(deposit_summary: dict[str, Any] | None) -> list[str]:
    """Format security deposit escrow & refund disposition lines for prompt grounding."""
    if not deposit_summary or not deposit_summary.get("total_deposits"):
        return []
    lines = ["[SECURITY DEPOSIT & REFUND DISPOSITION]"]
    lines.append(
        f"Total Escrow Principal: ${deposit_summary.get('total_principal', 0.0):,.2f} "
        f"| Accrued Interest: ${deposit_summary.get('total_interest', 0.0):,.2f} "
        f"| Deductions: ${deposit_summary.get('total_deductions', 0.0):,.2f} "
        f"| Net Refundable: ${deposit_summary.get('total_net_refundable', 0.0):,.2f}"
    )
    primary = deposit_summary.get("primary_deposit")
    if primary:
        deadline = primary.get("statutory_deadline_date") or "N/A"
        lines.append(
            f"Primary Deposit ({primary.get('id')}): type={primary.get('deposit_type')}, "
            f"status={primary.get('status')}, statutory_deadline={deadline}"
        )
        for ded in (primary.get("deductions") or [])[:5]:
            lines.append(
                f"  - Deduction ({ded.get('category')}): {ded.get('description')} "
                f"(${ded.get('amount', 0.0):,.2f})"
            )
    if deposit_summary.get("open_disputes_count"):
        lines.append(f"Open Deposit Disputes: {deposit_summary['open_disputes_count']}")
    lines.append("[END SECURITY DEPOSIT & REFUND DISPOSITION]")
    return lines


def _extract_deposit_vars(deposit_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract security deposit macro variables from a unit/tenant deposit summary."""
    vars_dict: dict[str, str] = {
        "deposit_amount": "$0.00",
        "deposit_status": "none",
        "deposit_deductions_total": "$0.00",
        "deposit_net_refund": "$0.00",
        "deposit_deadline_date": "none",
    }
    if not deposit_summary or not deposit_summary.get("total_deposits"):
        return vars_dict

    vars_dict["deposit_amount"] = f"${deposit_summary.get('total_principal', 0.0):,.2f}"
    vars_dict["deposit_deductions_total"] = f"${deposit_summary.get('total_deductions', 0.0):,.2f}"
    vars_dict["deposit_net_refund"] = f"${deposit_summary.get('total_net_refundable', 0.0):,.2f}"

    primary = deposit_summary.get("primary_deposit")
    if primary:
        vars_dict["deposit_status"] = str(primary.get("status", "none"))
        vars_dict["deposit_deadline_date"] = str(
            primary.get("statutory_deadline_date") or "none"
        )
    return vars_dict


def _format_leasing_lines(leasing_summary: dict[str, Any] | None) -> list[str]:
    """Format unit leasing demand, tours, and applications for prompt grounding."""
    if not leasing_summary:
        return []
    if (
        not leasing_summary.get("prospect_count")
        and not leasing_summary.get("scheduled_tours_count")
        and not leasing_summary.get("active_applications_count")
    ):
        return []
    lines = ["[PROSPECTIVE LEASING, TOURS & APPLICATIONS]"]
    lines.append(
        f"Unit Leasing Demand: {str(leasing_summary.get('demand_status', 'available')).upper()} "
        f"| Prospects: {leasing_summary.get('prospect_count', 0)} "
        f"| Scheduled Tours: {leasing_summary.get('scheduled_tours_count', 0)} "
        f"| Active Applications: {leasing_summary.get('active_applications_count', 0)}"
    )
    min_inc = leasing_summary.get("min_monthly_income", 0.0)
    if min_inc:
        lines.append(f"Minimum Qualifying Monthly Income (3.0x): ${min_inc:,.2f}")
    next_tour = leasing_summary.get("next_tour")
    if next_tour:
        lines.append(
            f"Next Scheduled Tour: {next_tour.get('scheduled_date')} at "
            f"{next_tour.get('scheduled_time')} ({next_tour.get('tour_type')})"
        )
    lines.append("[END PROSPECTIVE LEASING, TOURS & APPLICATIONS]")
    return lines


def _extract_leasing_vars(leasing_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract leasing CRM macro variables from a unit leasing summary."""
    vars_dict: dict[str, str] = {
        "leasing_prospect_count": "0",
        "leasing_active_applications": "0",
        "leasing_next_tour_date": "none",
        "leasing_unit_demand_status": "available",
        "leasing_income_requirement": "$0.00",
    }
    if not leasing_summary:
        return vars_dict

    vars_dict["leasing_prospect_count"] = str(leasing_summary.get("prospect_count", 0))
    vars_dict["leasing_active_applications"] = str(
        leasing_summary.get("active_applications_count", 0)
    )
    vars_dict["leasing_unit_demand_status"] = str(
        leasing_summary.get("demand_status", "available")
    )
    vars_dict["leasing_income_requirement"] = (
        f"${leasing_summary.get('min_monthly_income', 0.0):,.2f}"
    )
    next_tour = leasing_summary.get("next_tour")
    if next_tour:
        vars_dict["leasing_next_tour_date"] = str(next_tour.get("scheduled_date") or "none")
    return vars_dict


def _format_owner_approval_lines(approval_summary: dict[str, Any] | None) -> list[str]:
    """Format unit-level owner CapEx & major repair approvals for prompt grounding."""
    if not approval_summary or not approval_summary.get("total_approvals"):
        return []
    lines = ["[OWNER CAPEX & MAJOR REPAIR APPROVALS]"]
    lines.append(
        f"Unit CapEx Status: {str(approval_summary.get('capex_status', 'none')).upper()} "
        f"| Pending Owner Approvals: {approval_summary.get('pending_count', 0)} "
        f"| Pending Exposure: ${approval_summary.get('pending_exposure', 0.0):,.2f}"
    )
    latest = approval_summary.get("latest_approval")
    if latest:
        lines.append(
            f"Latest Request ({latest.get('id')}): {latest.get('title')} "
            f"[{latest.get('category')}] — ${latest.get('estimated_cost', 0.0):,.2f} "
            f"(Status: {str(latest.get('status', 'pending')).upper()})"
        )
    lines.append("[END OWNER CAPEX & MAJOR REPAIR APPROVALS]")
    return lines


def _extract_owner_approval_vars(approval_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract owner CapEx approval macro variables from a unit approval summary."""
    vars_dict: dict[str, str] = {
        "owner_pending_approvals_count": "0",
        "owner_latest_approval_title": "none",
        "owner_latest_approval_status": "none",
        "owner_latest_approval_cost": "$0.00",
        "owner_capex_status": "none",
    }
    if not approval_summary:
        return vars_dict

    vars_dict["owner_pending_approvals_count"] = str(approval_summary.get("pending_count", 0))
    vars_dict["owner_capex_status"] = str(approval_summary.get("capex_status", "none"))
    latest = approval_summary.get("latest_approval")
    if latest:
        vars_dict["owner_latest_approval_title"] = str(latest.get("title") or "none")
        vars_dict["owner_latest_approval_status"] = str(latest.get("status") or "none")
        vars_dict["owner_latest_approval_cost"] = f"${latest.get('estimated_cost', 0.0):,.2f}"
    return vars_dict


def _format_eviction_lines(eviction_summary: dict[str, Any] | None) -> list[str]:
    """Format resident eviction notices and payment plan workouts for prompt grounding."""
    if not eviction_summary or (
        not eviction_summary.get("total_cases")
        and not eviction_summary.get("active_payment_plans_count")
    ):
        return []
    lines = ["[EVICTION COMPLIANCE, LEGAL NOTICES & PAYMENT PLANS]"]
    lines.append(
        f"Active Legal Cases: {eviction_summary.get('active_cases_count', 0)} "
        f"| Active Payment Plans: {eviction_summary.get('active_payment_plans_count', 0)} "
        f"| Total Active Arrears: ${eviction_summary.get('total_active_arrears', 0.0):,.2f}"
    )
    primary_case = eviction_summary.get("primary_case")
    if primary_case:
        lines.append(
            f"Primary Case ({primary_case.get('id')}): {primary_case.get('notice_type')} "
            f"| Status: {str(primary_case.get('status', 'none')).upper()} "
            f"| Cure Deadline: {primary_case.get('cure_deadline_date') or 'N/A'}"
        )
    primary_plan = eviction_summary.get("primary_payment_plan")
    if primary_plan:
        lines.append(
            f"Payment Plan ({primary_plan.get('id')}): Status={primary_plan.get('status')} "
            f"| Paid ${primary_plan.get('amount_paid', 0.0):,.2f} / "
            f"${primary_plan.get('total_arrears', 0.0):,.2f} "
            f"| Next Due: {primary_plan.get('next_due_date') or 'N/A'}"
        )
    lines.append("[END EVICTION COMPLIANCE, LEGAL NOTICES & PAYMENT PLANS]")
    return lines


def _extract_eviction_vars(eviction_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract eviction compliance and payment plan macro variables."""
    vars_dict: dict[str, str] = {
        "eviction_case_status": "none",
        "eviction_cure_deadline": "none",
        "eviction_arrears_amount": "$0.00",
        "payment_plan_status": "none",
        "payment_plan_next_due": "none",
    }
    if not eviction_summary:
        return vars_dict

    vars_dict["eviction_arrears_amount"] = (
        f"${eviction_summary.get('total_active_arrears', 0.0):,.2f}"
    )
    primary_case = eviction_summary.get("primary_case")
    if primary_case:
        vars_dict["eviction_case_status"] = str(primary_case.get("status") or "none")
        vars_dict["eviction_cure_deadline"] = str(
            primary_case.get("cure_deadline_date") or "none"
        )
    primary_plan = eviction_summary.get("primary_payment_plan")
    if primary_plan:
        vars_dict["payment_plan_status"] = str(primary_plan.get("status") or "none")
        vars_dict["payment_plan_next_due"] = str(primary_plan.get("next_due_date") or "none")
    return vars_dict


def _format_accommodation_lines(accommodation_summary: dict[str, Any] | None) -> list[str]:
    """Format resident Fair Housing & ADA accommodation requests for prompt grounding."""
    if not accommodation_summary or not accommodation_summary.get("total_requests"):
        return []
    lines = ["[FAIR HOUSING & ADA ACCOMMODATION REQUESTS]"]
    lines.append(
        f"Active Requests: {accommodation_summary.get('active_requests', 0)} "
        f"| Total Requests: {accommodation_summary.get('total_requests', 0)} "
        f"| Overdue SLAs: {accommodation_summary.get('overdue_requests', 0)}"
    )
    latest = accommodation_summary.get("latest_request")
    if latest:
        lines.append(
            f"Latest Request ({latest.get('id')}): {latest.get('title')} "
            f"| Status: {str(latest.get('status', 'none')).upper()} "
            f"| Verification: {str(latest.get('verification_status', 'none')).upper()} "
            f"| Response Due: {latest.get('response_due_date') or 'N/A'}"
        )
    lines.append("[END FAIR HOUSING & ADA ACCOMMODATION REQUESTS]")
    return lines


def _extract_accommodation_vars(
    accommodation_summary: dict[str, Any] | None,
) -> dict[str, str]:
    """Extract Fair Housing & ADA accommodation macro variables."""
    vars_dict: dict[str, str] = {
        "accommodation_active_count": "0",
        "accommodation_latest_title": "none",
        "accommodation_latest_status": "none",
        "accommodation_verification_status": "none",
        "accommodation_response_due": "none",
    }
    if not accommodation_summary:
        return vars_dict
    vars_dict["accommodation_active_count"] = str(
        accommodation_summary.get("active_requests", 0)
    )
    latest = accommodation_summary.get("latest_request")
    if latest:
        vars_dict["accommodation_latest_title"] = str(latest.get("title") or "none")
        vars_dict["accommodation_latest_status"] = str(latest.get("status") or "none")
        vars_dict["accommodation_verification_status"] = str(
            latest.get("verification_status") or "none"
        )
        vars_dict["accommodation_response_due"] = str(
            latest.get("response_due_date") or "none"
        )
    return vars_dict


def _format_transfer_lines(transfer_summary: dict[str, Any] | None) -> list[str]:
    """Format resident unit transfer and waitlist state for prompt grounding."""
    if not transfer_summary or not transfer_summary.get("total_requests"):
        return []
    lines = ["[RESIDENT UNIT TRANSFERS & INTERNAL WAITLIST]"]
    lines.append(
        f"Active Transfers: {transfer_summary.get('active_requests', 0)} "
        f"| Waitlisted: {transfer_summary.get('waitlisted_requests', 0)} "
        f"| Completed: {transfer_summary.get('completed_requests', 0)}"
    )
    latest = transfer_summary.get("latest_request")
    if latest:
        wl = latest.get("waitlist_position")
        wl_str = f"#{wl}" if wl is not None else "N/A"
        target = latest.get("target_unit_id") or "TBD"
        lines.append(
            f"Latest Transfer ({latest.get('id')}): {latest.get('transfer_reason')} "
            f"| Status: {str(latest.get('status', 'none')).upper()} "
            f"| Target Unit: {target} | Waitlist: {wl_str} "
            f"| Inspection: {latest.get('pre_transfer_inspection_status', 'not_scheduled')}"
        )
    lines.append("[END RESIDENT UNIT TRANSFERS & INTERNAL WAITLIST]")
    return lines


def _format_turnover_lines(turnover_summary: dict[str, Any] | None) -> list[str]:
    """Format unit turnover and make-ready status for conversational RAG grounding."""
    if not turnover_summary or not turnover_summary.get("total_turnovers"):
        return []
    lines = ["[UNIT TURNOVER & MAKE-READY STATUS]"]
    lines.append(
        f"Active Turnovers: {turnover_summary.get('active_turnovers', 0)} "
        f"| Overdue: {turnover_summary.get('overdue_turnovers', 0)} "
        f"| Status: {str(turnover_summary.get('latest_status', 'none')).upper()} "
        f"| Target Ready: {turnover_summary.get('latest_target_ready_date', 'N/A')} "
        f"| Tasks: {turnover_summary.get('latest_tasks_completed', '0/0')} "
        f"| QC: {turnover_summary.get('latest_qc_status', 'none')}"
    )
    lines.append("[END UNIT TURNOVER & MAKE-READY STATUS]")
    return lines


def _extract_turnover_vars(turnover_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract unit turnover and make-ready template macro variables."""
    vars_dict: dict[str, str] = {
        "turnover_active_count": "0",
        "turnover_latest_status": "none",
        "turnover_target_ready_date": "N/A",
        "turnover_tasks_completed": "0/0",
        "turnover_qc_status": "none",
    }
    if not turnover_summary:
        return vars_dict
    vars_dict["turnover_active_count"] = str(turnover_summary.get("active_turnovers", 0))
    vars_dict["turnover_latest_status"] = str(turnover_summary.get("latest_status") or "none")
    vars_dict["turnover_target_ready_date"] = str(
        turnover_summary.get("latest_target_ready_date") or "N/A"
    )
    vars_dict["turnover_tasks_completed"] = str(
        turnover_summary.get("latest_tasks_completed") or "0/0"
    )
    vars_dict["turnover_qc_status"] = str(turnover_summary.get("latest_qc_status") or "none")
    return vars_dict


def _format_asset_lines(asset_summary: dict[str, Any] | None) -> list[str]:
    """Format unit appliance & warranty summary for conversational RAG grounding."""
    if not asset_summary or not asset_summary.get("total_assets"):
        return []
    lines = ["[UNIT APPLIANCES & WARRANTIES]"]
    lines.append(
        f"Active Assets: {asset_summary.get('active_assets', 0)} "
        f"| Active Warranties: {asset_summary.get('warranty_active_count', 0)} "
        f"| Expiring Soon: {asset_summary.get('warranty_expiring_count', 0)} "
        f"| Needs Attention: {asset_summary.get('needs_attention_count', 0)} "
        f"| Replacement Candidates: {asset_summary.get('replacement_candidates', 0)} "
        f"| Next Expiry: {asset_summary.get('latest_warranty_expiry', 'N/A')}"
    )
    lines.append("[END UNIT APPLIANCES & WARRANTIES]")
    return lines


def _extract_asset_vars(asset_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract appliance & warranty template macro variables."""
    vars_dict: dict[str, str] = {
        "asset_count": "0",
        "asset_warranty_active_count": "0",
        "asset_warranty_expiring_count": "0",
        "asset_needs_attention_count": "0",
        "asset_latest_warranty_expiry": "N/A",
    }
    if not asset_summary:
        return vars_dict
    vars_dict["asset_count"] = str(asset_summary.get("active_assets", 0))
    vars_dict["asset_warranty_active_count"] = str(asset_summary.get("warranty_active_count", 0))
    vars_dict["asset_warranty_expiring_count"] = str(
        asset_summary.get("warranty_expiring_count", 0)
    )
    vars_dict["asset_needs_attention_count"] = str(asset_summary.get("needs_attention_count", 0))
    vars_dict["asset_latest_warranty_expiry"] = str(
        asset_summary.get("latest_warranty_expiry") or "N/A"
    )
    return vars_dict


def _format_pest_lines(pest_summary: dict[str, Any] | None) -> list[str]:
    """Format unit pest control summary for conversational RAG grounding."""
    if not pest_summary or not pest_summary.get("total_reports"):
        return []
    lines = ["[UNIT PEST CONTROL & TREATMENTS]"]
    lines.append(
        f"Open Reports: {pest_summary.get('open_reports', 0)} "
        f"| Critical/High: {pest_summary.get('critical_count', 0)} "
        f"| Follow-ups Pending: {pest_summary.get('follow_up_count', 0)} "
        f"| Overdue: {pest_summary.get('overdue_follow_ups', 0)} "
        f"| Next Treatment: {pest_summary.get('next_treatment_date') or 'N/A'} "
        f"| Last Resolved: {pest_summary.get('last_resolved_date') or 'N/A'}"
    )
    lines.append("[END UNIT PEST CONTROL & TREATMENTS]")
    return lines


def _extract_pest_vars(pest_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract pest control template macro variables."""
    vars_dict: dict[str, str] = {
        "pest_open_count": "0",
        "pest_critical_count": "0",
        "pest_follow_up_count": "0",
        "pest_next_treatment_date": "N/A",
        "pest_last_resolved_date": "N/A",
    }
    if not pest_summary:
        return vars_dict
    vars_dict["pest_open_count"] = str(pest_summary.get("open_reports", 0))
    vars_dict["pest_critical_count"] = str(pest_summary.get("critical_count", 0))
    vars_dict["pest_follow_up_count"] = str(pest_summary.get("follow_up_count", 0))
    vars_dict["pest_next_treatment_date"] = str(
        pest_summary.get("next_treatment_date") or "N/A"
    )
    vars_dict["pest_last_resolved_date"] = str(
        pest_summary.get("last_resolved_date") or "N/A"
    )
    return vars_dict


def _format_key_lines(keys_summary: dict[str, Any] | None) -> list[str]:
    """Format unit physical key & lockbox summary for conversational RAG grounding."""
    if not keys_summary or not keys_summary.get("total_keys"):
        return []
    lines = ["[UNIT KEYS & LOCKBOXES]"]
    lines.append(
        f"Total Keys: {keys_summary.get('total_keys', 0)} "
        f"| Available: {keys_summary.get('available_count', 0)} "
        f"| Checked Out: {keys_summary.get('checked_out_count', 0)} "
        f"| Overdue: {keys_summary.get('overdue_count', 0)} "
        f"| Lost: {keys_summary.get('lost_count', 0)} "
        f"| Rekey Pending: {keys_summary.get('rekey_pending_count', 0)}"
    )
    lines.append("[END UNIT KEYS & LOCKBOXES]")
    return lines


def _extract_key_vars(keys_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract physical key & lockbox template macro variables."""
    vars_dict: dict[str, str] = {
        "key_total_count": "0",
        "key_checked_out_count": "0",
        "key_overdue_count": "0",
        "key_lost_count": "0",
        "key_rekey_pending_count": "0",
    }
    if not keys_summary:
        return vars_dict
    vars_dict["key_total_count"] = str(keys_summary.get("total_keys", 0))
    vars_dict["key_checked_out_count"] = str(keys_summary.get("checked_out_count", 0))
    vars_dict["key_overdue_count"] = str(keys_summary.get("overdue_count", 0))
    vars_dict["key_lost_count"] = str(keys_summary.get("lost_count", 0))
    vars_dict["key_rekey_pending_count"] = str(keys_summary.get("rekey_pending_count", 0))
    return vars_dict


def _format_waste_lines(waste_summary: dict[str, Any] | None) -> list[str]:
    """Format unit waste & recycling summary for conversational RAG grounding."""
    if not waste_summary or not waste_summary.get("total_requests"):
        return []
    lines = ["[UNIT WASTE & RECYCLING COMPLIANCE]"]
    lines.append(
        f"Open Requests: {waste_summary.get('open_requests', 0)} "
        f"| Active Violations: {waste_summary.get('violation_count', 0)} "
        f"| Overdue Pickups: {waste_summary.get('overdue_pickups', 0)} "
        f"| Next Pickup: {waste_summary.get('next_pickup_date') or 'N/A'} "
        f"| Total Fines: ${float(waste_summary.get('total_fines', 0.0)):.2f}"
    )
    lines.append("[END UNIT WASTE & RECYCLING COMPLIANCE]")
    return lines


def _extract_waste_vars(waste_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract waste & recycling template macro variables."""
    vars_dict: dict[str, str] = {
        "waste_open_count": "0",
        "waste_violation_count": "0",
        "waste_overdue_count": "0",
        "waste_next_pickup_date": "N/A",
        "waste_total_fines": "0.00",
    }
    if not waste_summary:
        return vars_dict
    vars_dict["waste_open_count"] = str(waste_summary.get("open_requests", 0))
    vars_dict["waste_violation_count"] = str(waste_summary.get("violation_count", 0))
    vars_dict["waste_overdue_count"] = str(waste_summary.get("overdue_pickups", 0))
    vars_dict["waste_next_pickup_date"] = str(waste_summary.get("next_pickup_date") or "N/A")
    vars_dict["waste_total_fines"] = f"{float(waste_summary.get('total_fines', 0.0)):.2f}"
    return vars_dict


def _extract_transfer_vars(transfer_summary: dict[str, Any] | None) -> dict[str, str]:
    """Extract resident unit transfer and waitlist macro variables."""
    vars_dict: dict[str, str] = {
        "transfer_active_count": "0",
        "transfer_latest_status": "none",
        "transfer_waitlist_position": "none",
        "transfer_target_unit": "none",
        "transfer_inspection_status": "not_scheduled",
    }
    if not transfer_summary:
        return vars_dict
    vars_dict["transfer_active_count"] = str(transfer_summary.get("active_requests", 0))
    latest = transfer_summary.get("latest_request")
    if latest:
        vars_dict["transfer_latest_status"] = str(latest.get("status") or "none")
        wl = latest.get("waitlist_position")
        vars_dict["transfer_waitlist_position"] = str(wl) if wl is not None else "none"
        vars_dict["transfer_target_unit"] = str(latest.get("target_unit_id") or "none")
        vars_dict["transfer_inspection_status"] = str(
            latest.get("pre_transfer_inspection_status") or "not_scheduled"
        )
    return vars_dict


def _extract_inspection_vars(inspection: dict[str, Any] | None) -> dict[str, str]:
    """Extract string variables from active or latest resident inspection record."""
    if not inspection:
        return {
            "inspection_id": "",
            "inspection_type": "",
            "inspection_status": "none",
            "inspection_condition": "",
            "inspection_scheduled_date": "",
            "inspection_completed_date": "",
            "inspection_deposit_deductions": "$0.00",
            "inspection_deposit_refund": "$0.00",
            "key_return_status": "pending",
        }
    return {
        "inspection_id": str(inspection.get("id", "")),
        "inspection_type": str(inspection.get("inspection_type", "")),
        "inspection_status": str(inspection.get("status", "")),
        "inspection_condition": str(inspection.get("overall_condition", "")),
        "inspection_scheduled_date": str(inspection.get("scheduled_date", "")),
        "inspection_completed_date": str(inspection.get("completed_date") or ""),
        "inspection_deposit_deductions": format_currency(
            inspection.get("deposit_deduction_total", 0.0)
        ),
        "inspection_deposit_refund": format_currency(inspection.get("deposit_refund_amount", 0.0)),
        "key_return_status": str(inspection.get("key_return_status", "pending")),
    }


def extract_tenant_macro_variables(  # noqa: PLR0912, PLR0915
    session_id: str | None = None,
    tenant_id: str | None = None,
    unit_id: str | None = None,
) -> dict[str, str]:
    """Extract macro template replacement variables from linked tenant and property profiles."""
    tenant, unit = _resolve_tenant_and_unit(session_id, tenant_id, unit_id)
    variables: dict[str, str] = {}
    if tenant:
        variables.update(_extract_tenant_vars(tenant))
    if unit:
        variables.update(_extract_unit_vars(unit))

    resolved_tenant_id = tenant.get("id") if tenant else tenant_id
    resolved_unit_id = unit.get("id") if unit else unit_id
    work_orders: list[dict[str, Any]] = []
    if resolved_tenant_id:
        work_orders = get_tenant_work_orders(resolved_tenant_id, open_only=True)
    elif resolved_unit_id:
        work_orders = get_unit_work_orders(resolved_unit_id, open_only=True)

    if work_orders:
        variables["open_work_orders_count"] = str(len(work_orders))
        latest = work_orders[0]
        wo_id = str(latest.get("id", ""))
        variables["latest_work_order_id"] = wo_id
        variables["latest_work_order_title"] = str(latest.get("title", ""))
        variables["latest_work_order_status"] = str(latest.get("status", ""))
        dispatch, vendor = _get_active_vendor_dispatch(wo_id)
        if vendor and dispatch:
            variables["vendor_name"] = str(vendor.get("name", ""))
            variables["vendor_trade"] = str(vendor.get("trade", ""))
            variables["vendor_phone"] = str(vendor.get("phone", ""))
            variables["vendor_hourly_rate"] = format_currency(vendor.get("hourly_rate"))
            variables["vendor_dispatch_status"] = str(dispatch.get("status", ""))
            variables["vendor_agreed_cost"] = format_currency(dispatch.get("agreed_cost"))
        else:
            variables["vendor_name"] = str(latest.get("assigned_to") or "")
            variables["vendor_trade"] = ""
            variables["vendor_phone"] = ""
            variables["vendor_hourly_rate"] = "$0.00"
            variables["vendor_dispatch_status"] = "none"
            variables["vendor_agreed_cost"] = "$0.00"
    else:
        variables["open_work_orders_count"] = "0"
        variables["vendor_name"] = ""
        variables["vendor_trade"] = ""
        variables["vendor_phone"] = ""
        variables["vendor_hourly_rate"] = "$0.00"
        variables["vendor_dispatch_status"] = "none"
        variables["vendor_agreed_cost"] = "$0.00"

    if resolved_tenant_id:
        ledger = get_tenant_ledger_summary(resolved_tenant_id)
        if ledger:
            last_pay = ledger.get("last_payment")
            if last_pay:
                variables["last_payment_amount"] = format_currency(last_pay.get("amount"))
                variables["last_payment_date"] = str(
                    last_pay.get("paid_at") or last_pay.get("due_date") or ""
                )
                variables["last_payment_method"] = str(last_pay.get("payment_method", ""))
                variables["last_payment_reference"] = str(last_pay.get("reference_number", ""))
            else:
                variables["last_payment_amount"] = "$0.00"
                variables["last_payment_date"] = ""
                variables["last_payment_method"] = ""
                variables["last_payment_reference"] = ""

            variables["overdue_balance"] = format_currency(ledger.get("overdue_amount", 0.0))
            variables["overdue_charges_count"] = str(ledger.get("overdue_count", 0))

        renewals = get_tenant_lease_renewals(resolved_tenant_id)
        if renewals:
            latest_renewal = renewals[0]
            variables["renewal_id"] = str(latest_renewal.get("id", ""))
            variables["renewal_proposed_rent"] = format_currency(
                latest_renewal.get("proposed_rent")
            )
            variables["renewal_current_rent"] = format_currency(latest_renewal.get("current_rent"))
            variables["renewal_term_months"] = str(latest_renewal.get("term_months", 12))
            variables["renewal_status"] = str(latest_renewal.get("status", ""))
            variables["renewal_start_date"] = str(latest_renewal.get("start_date", ""))
            variables["renewal_end_date"] = str(latest_renewal.get("end_date", ""))
            variables["renewal_expires_at"] = str(latest_renewal.get("expires_at", ""))
            variables["renewal_concession"] = format_currency(
                latest_renewal.get("concession_amount", 0.0)
            )
        else:
            variables["renewal_id"] = ""
            variables["renewal_proposed_rent"] = "$0.00"
            variables["renewal_current_rent"] = "$0.00"
            variables["renewal_term_months"] = "12"
            variables["renewal_status"] = "none"
            variables["renewal_start_date"] = ""
            variables["renewal_end_date"] = ""
            variables["renewal_expires_at"] = ""
            variables["renewal_concession"] = "$0.00"

    inspections: list[dict[str, Any]] = []
    if resolved_tenant_id:
        inspections = get_tenant_inspections(resolved_tenant_id)
    elif resolved_unit_id:
        inspections = get_unit_inspections(resolved_unit_id)

    variables.update(_extract_inspection_vars(inspections[0] if inspections else None))

    packages_list: list[dict[str, Any]] = []
    if resolved_tenant_id:
        packages_list = packages.list_tenant_packages(resolved_tenant_id)
    variables.update(_extract_package_vars(packages_list))
    amenity_reservations: list[dict[str, Any]] = []
    if resolved_tenant_id:
        amenity_reservations = amenities.list_reservations(tenant_id=resolved_tenant_id)
    variables.update(_extract_amenity_vars(amenity_reservations))

    park_spots: list[dict[str, Any]] = []
    res_vehs: list[dict[str, Any]] = []
    v_passes: list[dict[str, Any]] = []
    if resolved_tenant_id:
        park_spots = parking.get_tenant_parking_spots(resolved_tenant_id)
        res_vehs = parking.list_vehicles(tenant_id=resolved_tenant_id)
        v_passes = parking.list_visitor_passes(tenant_id=resolved_tenant_id)
    elif resolved_unit_id:
        park_spots = parking.list_parking_spots(unit_id=resolved_unit_id)
        res_vehs = parking.list_vehicles(unit_id=resolved_unit_id)
        v_passes = parking.list_visitor_passes(unit_id=resolved_unit_id)
    variables.update(_extract_parking_vars(park_spots, res_vehs, v_passes))

    t_pets: list[dict[str, Any]] = []
    if resolved_tenant_id:
        t_pets = pets.get_tenant_pets(resolved_tenant_id)
    elif resolved_unit_id:
        t_pets = pets.list_resident_pets(unit_id=resolved_unit_id)
    default_policy = pets.get_pet_policy("policy_default")
    variables.update(_extract_pet_vars(t_pets, default_policy))

    t_incidents: list[dict[str, Any]] = []
    t_notices: list[dict[str, Any]] = []
    t_appeals: list[dict[str, Any]] = []
    if resolved_tenant_id:
        t_incidents = incidents.list_incidents(tenant_id=resolved_tenant_id).get("items", [])
        t_notices = incidents.list_violation_notices(tenant_id=resolved_tenant_id).get("items", [])
        t_appeals = incidents.list_violation_appeals(tenant_id=resolved_tenant_id).get("items", [])
    elif resolved_unit_id:
        t_incidents = incidents.list_incidents(unit_id=resolved_unit_id).get("items", [])
        t_notices = incidents.list_violation_notices(unit_id=resolved_unit_id).get("items", [])
        t_appeals = incidents.list_violation_appeals(unit_id=resolved_unit_id).get("items", [])

    variables.update(_extract_incident_vars(t_incidents, t_notices, t_appeals))

    t_announcements: list[dict[str, Any]] = []
    t_concierge: list[dict[str, Any]] = []
    if resolved_tenant_id:
        ann_res = announcements.list_tenant_announcements(
            tenant_id=resolved_tenant_id, unit_id=resolved_unit_id
        )
        t_announcements = ann_res.get("items", []) if ann_res else []
        con_res = announcements.list_tenant_concierge_requests(tenant_id=resolved_tenant_id)
        t_concierge = con_res.get("items", []) if con_res else []
    elif resolved_unit_id:
        ann_res = announcements.list_announcements(target_unit_id=resolved_unit_id)
        t_announcements = ann_res.get("items", []) if ann_res else []
        con_res = announcements.list_concierge_requests(unit_id=resolved_unit_id)
        t_concierge = con_res.get("items", []) if con_res else []

    variables.update(_extract_announcement_vars(t_announcements, t_concierge))

    t_moves: list[dict[str, Any]] = []
    t_elevators: list[dict[str, Any]] = []
    if resolved_tenant_id:
        t_moves = move_logistics.list_move_events(tenant_id=resolved_tenant_id)
        t_elevators = move_logistics.list_freight_elevator_bookings(tenant_id=resolved_tenant_id)
    elif resolved_unit_id:
        t_moves = move_logistics.list_move_events(unit_id=resolved_unit_id)
        t_elevators = move_logistics.list_freight_elevator_bookings(unit_id=resolved_unit_id)

    variables.update(_extract_move_logistics_vars(t_moves, t_elevators))

    t_creds: list[dict[str, Any]] = []
    t_passes: list[dict[str, Any]] = []
    t_intercom: dict[str, Any] | None = None
    if resolved_tenant_id:
        t_creds = access_control.list_access_credentials(tenant_id=resolved_tenant_id)
        t_passes = access_control.list_guest_passes(tenant_id=resolved_tenant_id, status="active")
        ic_list = access_control.list_intercom_entries(tenant_id=resolved_tenant_id)
        if ic_list:
            t_intercom = ic_list[0]
    elif resolved_unit_id:
        t_creds = access_control.list_access_credentials(unit_id=resolved_unit_id)
        t_passes = access_control.list_guest_passes(unit_id=resolved_unit_id, status="active")
        ic_list = access_control.list_intercom_entries(unit_id=resolved_unit_id)
        if ic_list:
            t_intercom = ic_list[0]

    variables.update(_extract_access_control_vars(t_creds, t_passes, t_intercom))

    t_utility_meters: list[dict[str, Any]] = []
    t_utility_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        t_utility_meters = utilities.list_utility_meters(unit_id=resolved_unit_id)
        t_utility_summary = utilities.get_unit_utilities_summary(resolved_unit_id)
    elif resolved_tenant_id:
        t_utility_summary = utilities.get_tenant_utilities_summary(resolved_tenant_id)
        if t_utility_summary:
            t_utility_meters = t_utility_summary.get("meters", [])

    variables.update(_extract_utility_vars(t_utility_meters, t_utility_summary))

    t_policies: list[dict[str, Any]] = []
    t_claims: list[dict[str, Any]] = []
    t_ins_summary: dict[str, Any] | None = None
    if resolved_tenant_id:
        t_policies = insurance.list_insurance_policies(tenant_id=resolved_tenant_id)
        t_claims = insurance.list_insurance_claims(tenant_id=resolved_tenant_id)
        t_ins_summary = insurance.get_tenant_insurance_summary(resolved_tenant_id)
    elif resolved_unit_id:
        t_policies = insurance.list_insurance_policies(unit_id=resolved_unit_id)
        t_claims = insurance.list_insurance_claims(unit_id=resolved_unit_id)
        t_ins_summary = insurance.get_unit_insurance_summary(resolved_unit_id)

    variables.update(_extract_insurance_vars(t_policies, t_claims, t_ins_summary))

    t_sublets: list[dict[str, Any]] = []
    t_occupants: list[dict[str, Any]] = []
    t_alerts: list[dict[str, Any]] = []
    t_occupancy: dict[str, Any] | None = None
    if resolved_tenant_id:
        t_sublets = sublets.list_sublet_requests(tenant_id=resolved_tenant_id)
        t_occupants = sublets.list_occupants(tenant_id=resolved_tenant_id)
        t_alerts = sublets.list_unauthorized_rental_alerts(tenant_id=resolved_tenant_id)
    if resolved_unit_id:
        t_occupancy = sublets.calculate_unit_occupancy(resolved_unit_id)
        if not t_sublets:
            t_sublets = sublets.list_sublet_requests(unit_id=resolved_unit_id)
        if not t_occupants:
            t_occupants = sublets.list_occupants(unit_id=resolved_unit_id)
        if not t_alerts:
            t_alerts = sublets.list_unauthorized_rental_alerts(unit_id=resolved_unit_id)

    variables.update(_extract_sublet_vars(t_sublets, t_occupants, t_alerts, t_occupancy))

    t_pm_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        t_pm_summary = preventative_maintenance.get_unit_pm_summary(resolved_unit_id)
    elif resolved_tenant_id:
        t_pm_summary = preventative_maintenance.get_tenant_pm_summary(resolved_tenant_id)
    variables.update(_extract_pm_vars(t_pm_summary))

    t_deposit_summary: dict[str, Any] | None = None
    if resolved_tenant_id:
        t_deposit_summary = security_deposits.get_tenant_deposit_summary(resolved_tenant_id)
    elif resolved_unit_id:
        t_deposit_summary = security_deposits.get_unit_deposit_summary(resolved_unit_id)
    variables.update(_extract_deposit_vars(t_deposit_summary))

    t_leasing_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        t_leasing_summary = leasing_crm.get_unit_leasing_summary(resolved_unit_id)
    variables.update(_extract_leasing_vars(t_leasing_summary))

    t_owner_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        t_owner_summary = owner_portal.get_unit_owner_approvals_summary(resolved_unit_id)
    variables.update(_extract_owner_approval_vars(t_owner_summary))

    t_eviction_summary: dict[str, Any] | None = None
    if resolved_tenant_id:
        t_eviction_summary = evictions.get_tenant_eviction_summary(resolved_tenant_id)
    elif resolved_unit_id:
        t_eviction_summary = evictions.get_unit_eviction_summary(resolved_unit_id)
    variables.update(_extract_eviction_vars(t_eviction_summary))

    t_accommodation_summary: dict[str, Any] | None = None
    if resolved_tenant_id:
        t_accommodation_summary = accommodations.get_tenant_accommodations_summary(
            resolved_tenant_id
        )
    elif resolved_unit_id:
        t_accommodation_summary = accommodations.get_unit_accommodations_summary(
            resolved_unit_id
        )
    variables.update(_extract_accommodation_vars(t_accommodation_summary))

    t_transfer_summary: dict[str, Any] | None = None
    if resolved_tenant_id:
        t_transfer_summary = unit_transfers.get_tenant_transfers_summary(resolved_tenant_id)
    elif resolved_unit_id:
        t_transfer_summary = unit_transfers.get_unit_transfers_summary(resolved_unit_id)
    variables.update(_extract_transfer_vars(t_transfer_summary))

    t_turnover_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        t_turnover_summary = turnovers.get_unit_turnover_summary(resolved_unit_id)
    variables.update(_extract_turnover_vars(t_turnover_summary))

    t_asset_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        t_asset_summary = assets.get_unit_assets_summary(resolved_unit_id)
    variables.update(_extract_asset_vars(t_asset_summary))

    t_pest_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        t_pest_summary = pest_control.get_unit_pest_summary(resolved_unit_id)
    variables.update(_extract_pest_vars(t_pest_summary))

    t_keys_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        t_keys_summary = keys.get_unit_keys_summary(resolved_unit_id)
    variables.update(_extract_key_vars(t_keys_summary))

    t_waste_summary: dict[str, Any] | None = None
    if resolved_unit_id:
        t_waste_summary = waste_compliance.get_unit_waste_summary(resolved_unit_id)
    variables.update(_extract_waste_vars(t_waste_summary))

    return variables
