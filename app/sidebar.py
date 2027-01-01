import datetime
from datetime import UTC
from datetime import datetime as dt
from typing import Any

import streamlit as st
from api.macros import extract_template_variables
from api.pydantic_models import ModelName, model_from_value
from api.settings import settings

from app.api_utils import (
    API_BASE_URL,
    add_deposit_deduction_api,
    apply_macro_to_session,
    approve_sublet_request_api,
    assess_insurance_fee_api,
    assess_unauthorized_rental_fine_api,
    assign_session,
    auto_assign_session,
    book_freight_elevator_api,
    cancel_freight_elevator_booking_api,
    cancel_leasing_tour_api,
    close_eviction_case_api,
    complete_accommodation_request_api,
    complete_inspection,
    complete_leasing_tour_api,
    complete_pm_task_api,
    complete_rekey_api,
    complete_transfer_request_api,
    complete_vendor_dispatch,
    complete_waste_request_api,
    convert_inspection_item_to_work_order,
    create_access_credential_api,
    create_accommodation_request_api,
    create_announcement_api,
    create_asset_api,
    create_billing_transaction,
    create_deposit_api,
    create_eviction_case_api,
    create_guest_pass_api,
    create_incident_api,
    create_inspection,
    create_insurance_claim_api,
    create_insurance_policy_api,
    create_intercom_entry_api,
    create_key_api,
    create_lease_renewal,
    create_leasing_prospect_api,
    create_macro,
    create_owner_approval_api,
    create_package_api,
    create_parking_spot_api,
    create_payment_plan_api,
    create_pest_report_api,
    create_pet_api,
    create_pet_policy_api,
    create_pm_schedule_api,
    create_property_owner_api,
    create_reservation_api,
    create_session_inspection,
    create_session_lease_renewal,
    create_sla_policy,
    create_support_agent,
    create_tenant,
    create_transfer_request_api,
    create_turnover_api,
    create_unit,
    create_utility_invoice_api,
    create_vendor,
    create_violation_notice_api,
    create_waste_request_api,
    create_webhook,
    create_work_order,
    create_work_order_from_session,
    decide_accommodation_request_api,
    decide_owner_approval_api,
    decide_rental_application_api,
    decommission_asset_api,
    default_payment_plan_api,
    delete_announcement_api,
    delete_billing_transaction,
    delete_collection,
    delete_concierge_request_api,
    delete_deposit_deduction_api,
    delete_document,
    delete_documents,
    delete_inspection,
    delete_lease_renewal,
    delete_macro,
    delete_reservation_api,
    delete_session,
    delete_sessions,
    delete_sla_policy,
    delete_tenant,
    delete_unit,
    delete_vendor,
    delete_webhook,
    delete_work_order,
    disburse_owner_statement_api,
    dispatch_vendor_to_work_order,
    draft_article_from_session,
    evaluate_sla_alerts,
    export_session,
    generate_owner_statement_api,
    get_access_control_metrics_api,
    get_accommodation_metrics_api,
    get_agent_scorecards,
    get_agent_workload_analytics,
    get_amenity_metrics_api,
    get_announcements_metrics_api,
    get_asset_metrics_api,
    get_billing_metrics,
    get_business_hours_status,
    get_collection_analytics,
    get_collections_details,
    get_config,
    get_csat_summary,
    get_deposit_metrics_api,
    get_document_details,
    get_eviction_metrics_api,
    get_feedback_analytics,
    get_health,
    get_incident_metrics_api,
    get_inspection_metrics,
    get_insurance_metrics_api,
    get_key_metrics_api,
    get_knowledge_analytics,
    get_lease_renewal_metrics,
    get_leasing_metrics_api,
    get_metrics,
    get_move_logistics_metrics_api,
    get_owner_portal_metrics_api,
    get_package_metrics_api,
    get_parking_metrics_api,
    get_pest_metrics_api,
    get_pet_metrics_api,
    get_pm_metrics_api,
    get_quota,
    get_session_assignment_history,
    get_session_history,
    get_session_macro_suggestions,
    get_session_sla_status,
    get_session_tenant_context,
    get_sla_compliance_analytics,
    get_stats,
    get_sublet_metrics_api,
    get_support_triage_analytics,
    get_tenant_accommodations_summary_api,
    get_tenant_deposit_summary_api,
    get_tenant_eviction_summary_api,
    get_tenant_inspections,
    get_tenant_insurance_summary_api,
    get_tenant_lease_renewals,
    get_tenant_ledger,
    get_tenant_pm_summary_api,
    get_tenant_sublet_summary_api,
    get_tenant_support_history,
    get_tenant_transfers_summary_api,
    get_tenant_utilities_summary_api,
    get_transfer_metrics_api,
    get_turnover_metrics_api,
    get_unit_assets_summary_api,
    get_unit_insurance_summary_api,
    get_unit_leasing_summary_api,
    get_unit_owner_approvals_summary_api,
    get_unit_turnovers_summary_api,
    get_unit_utilities_summary_api,
    get_unit_work_orders,
    get_utility_metrics_api,
    get_vendor_metrics,
    get_waste_metrics_api,
    get_work_order_metrics,
    issue_deposit_refund_api,
    issue_deposit_statement_api,
    issue_visitor_pass_api,
    link_session_tenant,
    list_access_credentials_api,
    list_accommodation_requests_api,
    list_amenities_api,
    list_announcements_api,
    list_assets_api,
    list_billing_transactions,
    list_collections,
    list_concierge_requests_api,
    list_deposit_disputes_api,
    list_deposits_api,
    list_documents,
    list_eviction_cases_api,
    list_feedback,
    list_feedback_review_queue,
    list_freight_elevator_bookings_api,
    list_guest_passes_api,
    list_incidents_api,
    list_inspections,
    list_insurance_claims_api,
    list_insurance_policies_api,
    list_intercom_entries_api,
    list_keys_api,
    list_knowledge_articles,
    list_knowledge_gaps,
    list_lease_renewals,
    list_leasing_prospects_api,
    list_leasing_tours_api,
    list_macro_categories,
    list_macros,
    list_meter_readings_api,
    list_move_events_api,
    list_occupants_api,
    list_owner_approvals_api,
    list_owner_statements_api,
    list_packages_api,
    list_parking_spots_api,
    list_parking_violations_api,
    list_payment_plans_api,
    list_pest_reports_api,
    list_pet_incidents_api,
    list_pet_policies_api,
    list_pets_api,
    list_pm_schedules_api,
    list_pm_tasks_api,
    list_property_owners_api,
    list_rental_applications_api,
    list_reservations_api,
    list_sessions,
    list_sla_policies,
    list_sublet_requests_api,
    list_support_agents,
    list_tenant_announcements_api,
    list_tenant_credentials_api,
    list_tenant_guest_passes_api,
    list_tenant_packages_api,
    list_tenant_pets_api,
    list_tenant_reservations_api,
    list_tenant_vehicles_api,
    list_tenant_violation_notices_api,
    list_tenants,
    list_transfer_requests_api,
    list_turnovers_api,
    list_unauthorized_rental_alerts_api,
    list_units,
    list_utility_invoices_api,
    list_vehicles_api,
    list_vendors,
    list_violation_appeals_api,
    list_violation_notices_api,
    list_visitor_passes_api,
    list_waste_requests_api,
    list_webhook_deliveries,
    list_webhooks,
    list_work_order_dispatches,
    list_work_orders,
    log_asset_service_api,
    log_pest_treatment_api,
    mark_turnover_occupied_api,
    offer_transfer_unit_api,
    open_deposit_dispute_api,
    pickup_package_api,
    ping_webhook,
    post_utility_invoice_to_ledger_api,
    publish_inspection_document,
    publish_knowledge_article,
    publish_lease_renewal_document,
    rechunk_collection,
    rechunk_document,
    record_accommodation_verification_api,
    record_court_filing_api,
    record_meter_reading_api,
    record_parking_violation_api,
    record_payment_plan_installment_api,
    record_pet_incident_api,
    record_session_payment,
    record_tenant_payment,
    record_transfer_inspection_api,
    record_turnover_qc_api,
    register_vehicle_api,
    reject_sublet_request_api,
    rename_collection,
    rename_session,
    render_macro,
    request_accommodation_verification_api,
    resolve_deposit_dispute_api,
    resolve_pest_report_api,
    respond_transfer_offer_api,
    return_key_api,
    scan_knowledge_gaps,
    schedule_leasing_tour_api,
    screen_rental_application_api,
    search_sessions,
    send_pm_entry_notice_api,
    session_acknowledge_alert_api,
    session_add_deposit_deduction_api,
    session_create_payment_plan_api,
    session_create_reservation_api,
    session_file_insurance_claim_api,
    session_generate_guest_pass_api,
    session_intake_package_api,
    session_issue_violation_notice_api,
    session_issue_visitor_pass_api,
    session_open_deposit_dispute_api,
    session_record_meter_reading_api,
    session_register_pet_api,
    session_report_lost_fob_api,
    session_report_lost_key_api,
    session_report_unauthorized_rental_api,
    session_report_utility_leak_api,
    session_request_concierge_api,
    session_request_owner_approval_api,
    session_reserve_elevator_api,
    session_schedule_move_api,
    session_schedule_pm_task_api,
    session_schedule_tour_api,
    session_send_pm_entry_notice_api,
    session_serve_notice_api,
    session_submit_accommodation_api,
    session_submit_application_api,
    session_submit_asset_api,
    session_submit_insurance_api,
    session_submit_pest_report_api,
    session_submit_sublet_api,
    session_submit_transfer_api,
    session_submit_turnover_api,
    session_submit_violation_appeal_api,
    session_submit_waste_api,
    sign_lease_renewal,
    submit_rental_application_api,
    suggest_macros,
    summarize_session,
    toggle_move_checklist_api,
    update_announcement_api,
    update_billing_transaction,
    update_concierge_request_api,
    update_feedback_review,
    update_inspection,
    update_insurance_claim_api,
    update_knowledge_gap,
    update_move_event_api,
    update_occupant_api,
    update_pm_schedule_api,
    update_reservation_api,
    update_session,
    update_support_agent,
    update_unauthorized_rental_alert_api,
    update_vendor,
    update_violation_appeal_api,
    update_webhook,
    update_work_order,
    upload_document,
    upload_documents,
    verify_insurance_policy_api,
)

MODEL_OPTIONS = [model.value for model in ModelName]
AGENT_TIER_OPTIONS = ["tier_1", "tier_2", "tier_3"]
AGENT_TIER_LABELS = {
    "tier_1": "Tier 1: Frontline & Leasing Concierge",
    "tier_2": "Tier 2: Maintenance & Operations Specialist",
    "tier_3": "Tier 3: Property Leadership & Escalation Management",
}
TIER_BADGES = {
    "tier_1": "T1",
    "tier_2": "T2",
    "tier_3": "T3",
}
SESSION_STATUS_OPTIONS = ["active", "resolved", "escalated", "closed"]
SESSION_STATUS_FILTER_OPTIONS = ["All statuses", *SESSION_STATUS_OPTIONS]
SESSION_STATUS_ICONS = {
    "active": "🟢",
    "resolved": "✅",
    "escalated": "⚠️",
    "closed": "🔒",
}

SESSION_PRIORITY_OPTIONS = ["urgent", "high", "medium", "low"]
SESSION_PRIORITY_FILTER_OPTIONS = ["All priorities", *SESSION_PRIORITY_OPTIONS]
PRIORITY_BADGES = {
    "urgent": "🔴 [Urgent]",
    "high": "🟠 [High]",
    "medium": "🟡 [Med]",
    "low": "🔵 [Low]",
}
PRIORITY_EMOJIS = {
    "urgent": "🔴 Urgent",
    "high": "🟠 High",
    "medium": "🟡 Medium",
    "low": "🔵 Low",
}


def _init_config():
    if "config" not in st.session_state or st.session_state.config is None:
        st.session_state.config = get_config()
    return st.session_state.config


def get_model_options(config=None):
    if config and config.get("supported_models"):
        return list(config["supported_models"])
    return MODEL_OPTIONS


def get_default_model_index(options=None, config=None):
    if options is None:
        options = MODEL_OPTIONS
    if config and config.get("default_model"):
        default_model = config["default_model"]
    else:
        default_model = model_from_value(settings.default_model).value
    if default_model in options:
        return options.index(default_model)
    return 0


def _render_health_status():
    health = get_health()
    if health:
        st.sidebar.success(f"Backend: {health['status']} ({health['version']})")
    else:
        st.sidebar.error("Backend unavailable")

    biz_status = get_business_hours_status()
    if biz_status:
        if biz_status.get("is_open"):
            st.sidebar.markdown("🟢 **Support Hours:** Open (Mon-Fri 09:00 - 18:00 UTC)")
        else:
            next_open = biz_status.get("next_open_at")
            next_txt = f" (Opens: {next_open[:16].replace('T', ' ')})" if next_open else ""
            st.sidebar.markdown(f"🌙 **Support Hours:** Closed / After-Hours{next_txt}")


def _render_reset_chat():
    if st.sidebar.button("Reset Chat"):
        st.session_state.messages = []
        st.session_state.session_id = None
        st.rerun()


def _filter_sessions(sessions):
    queue_filter = st.sidebar.selectbox(
        "Queue view",
        options=["All sessions", "Unassigned only", "Escalated only (Tier 2/3)"],
        key="session_queue_filter",
    )
    if queue_filter == "Unassigned only":
        sessions = [s for s in sessions if not s.get("assigned_agent")]
    elif queue_filter == "Escalated only (Tier 2/3)":
        sessions = [s for s in sessions if s.get("escalation_tier") in ("tier_2", "tier_3")]

    status_filter = st.sidebar.selectbox(
        "Filter by status",
        options=SESSION_STATUS_FILTER_OPTIONS,
        key="session_status_filter",
    )
    if status_filter != "All statuses":
        sessions = [s for s in sessions if (s.get("status") or "active") == status_filter]

    priority_filter = st.sidebar.selectbox(
        "Filter by priority",
        options=SESSION_PRIORITY_FILTER_OPTIONS,
        key="session_priority_filter",
    )
    if priority_filter != "All priorities":
        sessions = [s for s in sessions if (s.get("priority") or "medium") == priority_filter]

    search_query = st.sidebar.text_input(
        "Search conversations", key="session_search_query", placeholder="Filter by keyword..."
    )
    if not search_query.strip():
        return sessions
    search_hits = search_sessions(search_query.strip())
    matching_ids = {h["session_id"] for h in search_hits}
    return [s for s in sessions if s["session_id"] in matching_ids]


def _handle_session_actions(selected, new_label):
    rename_col, load_col, delete_col = st.sidebar.columns(3)
    if rename_col.button("Rename") and new_label.strip():
        with st.spinner("Renaming session..."):
            if rename_session(selected, new_label.strip()):
                st.session_state.sessions = list_sessions()
                st.rerun()
    if load_col.button("Load Session"):
        with st.spinner("Loading session..."):
            history = get_session_history(selected)
            st.session_state.session_id = selected
            st.session_state.messages = [
                {"role": m["role"], "content": m["content"]} for m in history
            ]
            st.rerun()
    if delete_col.button("Delete"):
        with st.spinner("Deleting session..."):
            if delete_session(selected):
                st.sidebar.success("Session deleted.")
                st.session_state.sessions = list_sessions()
                if st.session_state.session_id == selected:
                    st.session_state.session_id = None
                    st.session_state.messages = []
                st.session_state.pop("export_text", None)
                st.session_state.pop("export_session_id", None)
                st.rerun()


def _render_session_history():
    st.sidebar.header("Past Sessions")
    if st.sidebar.button("Refresh Sessions"):
        st.session_state.sessions = list_sessions()

    if "sessions" not in st.session_state:
        st.session_state.sessions = list_sessions()

    sessions = st.session_state.sessions
    if not sessions:
        st.sidebar.caption("No past sessions yet.")
        return

    sessions = _filter_sessions(sessions)
    if not sessions:
        st.sidebar.caption("No matching conversations found.")
        return

    labels = {"(current)": "(current)"}
    for session in sessions:
        title = session.get("label") or session.get("preview") or session["session_id"][:8]
        status = session.get("status") or "active"
        icon = SESSION_STATUS_ICONS.get(status, "🟢")
        prio = session.get("priority") or "medium"
        prio_badge = f" {PRIORITY_BADGES.get(prio, '')}" if prio != "medium" else ""
        tier = session.get("escalation_tier") or "tier_1"
        tier_tag = f" [{TIER_BADGES.get(tier, 'T1')}]"
        assigned = session.get("assigned_agent")
        assigned_tag = f" (@{assigned})" if assigned else " (Unassigned)"
        tags = session.get("tags") or []
        tags_str = f" [{', '.join(tags)}]" if tags else ""
        msg_cnt = session["message_count"]
        labels[session["session_id"]] = (
            f"{icon}{prio_badge}{tier_tag} {title} ({msg_cnt} msgs){assigned_tag}{tags_str}"
        )

    bulk_delete = st.sidebar.checkbox(
        "Bulk delete sessions", value=False, key="bulk_delete_sessions_mode"
    )
    if bulk_delete:
        to_delete = st.sidebar.multiselect(
            "Select sessions to delete",
            options=[s["session_id"] for s in sessions],
            format_func=lambda sid: labels.get(sid, sid),
            key="bulk_delete_session_ids",
        )
        if st.sidebar.button("Delete Selected Sessions") and to_delete:
            with st.spinner("Deleting sessions..."):
                res = delete_sessions(to_delete)
                if res and res.get("deleted", 0) > 0:
                    st.sidebar.success(f"Deleted {res['deleted']} session(s).")
                    st.session_state.sessions = list_sessions()
                    if st.session_state.session_id in to_delete:
                        st.session_state.session_id = None
                        st.session_state.messages = []
                    if st.session_state.get("export_session_id") in to_delete:
                        st.session_state.pop("export_text", None)
                        st.session_state.pop("export_session_id", None)
                    st.rerun()
                else:
                    st.sidebar.error("Failed to delete sessions.")
        return

    options = ["(current)"] + [s["session_id"] for s in sessions]
    selected = st.sidebar.selectbox(
        "Open a session",
        options=options,
        format_func=lambda session_id: labels.get(session_id, session_id),
        key="session_picker",
    )
    if selected == "(current)":
        return
    new_label = st.sidebar.text_input("Rename session", key="rename_session", max_chars=80)
    _handle_session_actions(selected, new_label)
    _render_session_metadata(selected, sessions)
    _render_session_export(selected)


def _render_session_assignment_controls(selected, current):
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 👤 Agent Assignment & Tier")
    curr_agent = current.get("assigned_agent") if current else None
    curr_tier = (current.get("escalation_tier") or "tier_1") if current else "tier_1"

    all_agents = list_support_agents() or []
    agent_choices = ["(Unassigned)"] + [a["agent_id"] for a in all_agents]
    agent_display_names = {"(Unassigned)": "Unassigned"}
    for a in all_agents:
        agent_display_names[a["agent_id"]] = (
            f"{a['name']} ({a['tier'].upper()} - {a['department']})"
        )

    agent_idx = 0
    if curr_agent and curr_agent in agent_choices:
        agent_idx = agent_choices.index(curr_agent)

    selected_agent = st.sidebar.selectbox(
        "Assigned Agent",
        options=agent_choices,
        index=agent_idx,
        format_func=lambda x: agent_display_names.get(x, x),
        key=f"assign_agent_select_{selected}",
    )

    tier_idx = AGENT_TIER_OPTIONS.index(curr_tier) if curr_tier in AGENT_TIER_OPTIONS else 0
    selected_tier = st.sidebar.selectbox(
        "Escalation Tier",
        options=AGENT_TIER_OPTIONS,
        index=tier_idx,
        format_func=lambda t: AGENT_TIER_LABELS.get(t, t),
        key=f"escalation_tier_select_{selected}",
    )

    assign_col1, assign_col2 = st.sidebar.columns(2)
    if assign_col1.button("Assign / Route", key=f"btn_manual_assign_{selected}"):
        with st.spinner("Updating assignment..."):
            target_agent = None if selected_agent == "(Unassigned)" else selected_agent
            res = assign_session(
                selected,
                agent_id=target_agent,
                tier=selected_tier,
                reason="Manual assignment in sidebar UI",
                assigned_by="operator",
            )
            if res:
                st.sidebar.success("Assigned successfully!")
                st.session_state.sessions = list_sessions()
                st.rerun()
            else:
                st.sidebar.error("Failed to update assignment.")

    if assign_col2.button("⚡ Auto-Assign", key=f"btn_auto_assign_{selected}"):
        with st.spinner("Running auto-assignment routing..."):
            res = auto_assign_session(
                selected,
                target_tier=selected_tier,
                assigned_by="auto_router",
            )
            if res and res.get("assigned_agent"):
                agent_name = res["assigned_agent"]
                tier_val = res.get("escalation_tier")
                st.sidebar.success(f"Assigned to {agent_name} ({tier_val})")
                st.session_state.sessions = list_sessions()
                st.rerun()
            else:
                st.sidebar.warning("No eligible active agent found for this tier.")

    _render_session_assignment_history(selected)


def _render_session_assignment_history(selected):
    with st.sidebar.expander("📜 Assignment Audit History"):
        history = get_session_assignment_history(selected)
        if not history:
            st.caption("No assignment events recorded.")
            return

        for item in history[:5]:
            from_ag = item.get("from_agent_id") or "None"
            to_ag = item.get("to_agent_id") or "Unassigned"
            t_label = item.get("escalation_tier")
            tier_info = f"[{t_label}]" if t_label else ""
            ts = (item.get("assigned_at") or "")[:19].replace("T", " ")
            st.markdown(f"**{ts}** {tier_info}")
            assigned_by = item.get("assigned_by") or "system"
            st.caption(f"{from_ag} ➔ **{to_ag}** ({assigned_by})")
            if item.get("reason"):
                st.caption(f"_{item['reason']}_")
            st.markdown("---")


def _render_session_metadata(selected, sessions):
    current = next((s for s in sessions if s.get("session_id") == selected), None)
    curr_status = (current.get("status") or "active") if current else "active"
    status_idx = (
        SESSION_STATUS_OPTIONS.index(curr_status) if curr_status in SESSION_STATUS_OPTIONS else 0
    )
    new_status = st.sidebar.selectbox(
        "Session status",
        options=SESSION_STATUS_OPTIONS,
        index=status_idx,
        key=f"session_status_{selected}",
    )

    curr_prio = (current.get("priority") or "medium") if current else "medium"
    prio_idx = (
        SESSION_PRIORITY_OPTIONS.index(curr_prio) if curr_prio in SESSION_PRIORITY_OPTIONS else 2
    )
    new_priority = st.sidebar.selectbox(
        "Session priority",
        options=SESSION_PRIORITY_OPTIONS,
        index=prio_idx,
        format_func=lambda p: PRIORITY_EMOJIS.get(p, p.title()),
        key=f"session_priority_{selected}",
    )

    raw_tags = current.get("tags") if current else ""
    if isinstance(raw_tags, list):
        curr_tags = ", ".join(raw_tags)
    elif isinstance(raw_tags, str):
        curr_tags = raw_tags
    else:
        curr_tags = ""

    new_tags_str = st.sidebar.text_input(
        "Tags (comma-separated)",
        value=curr_tags,
        key=f"session_tags_{selected}",
        placeholder="e.g. billing, urgent",
    )

    curr_summary = current.get("summary") if current else None
    if curr_summary:
        st.sidebar.caption(f"**Summary:** {curr_summary}")

    if st.sidebar.button("Auto-Summarize Dialogue", key=f"btn_summarize_{selected}"):
        with st.spinner("Summarizing dialogue..."):
            summary_res = summarize_session(selected, save_summary=True)
            if summary_res:
                st.sidebar.success("Session summarized!")
                if summary_res.get("sentiment"):
                    st.sidebar.info(f"Sentiment: {summary_res['sentiment']}")
                st.session_state.sessions = list_sessions()
                st.rerun()
            else:
                st.sidebar.error("Failed to summarize session.")

    curr_notes = (current.get("resolution_notes") or "") if current else ""
    new_notes = st.sidebar.text_area(
        "Resolution Notes",
        value=curr_notes,
        key=f"session_notes_{selected}",
        placeholder="Add resolution or follow-up notes...",
    )

    _render_session_metadata_actions(selected, new_status, new_priority, new_tags_str, new_notes)
    _render_session_assignment_controls(selected, current)
    _render_session_sla_card(selected)
    _render_session_tenant_card(selected)


def _render_session_metadata_actions(
    selected,
    new_status,
    new_priority,
    new_tags_str,
    new_notes,
):
    col_meta1, col_meta2 = st.sidebar.columns(2)
    with col_meta1:
        if st.button("Update Metadata", key=f"btn_update_meta_{selected}"):
            tag_list = [t.strip() for t in new_tags_str.split(",") if t.strip()]
            with st.spinner("Updating session metadata..."):
                if update_session(
                    selected,
                    status=new_status,
                    priority=new_priority,
                    tags=tag_list,
                    resolution_notes=new_notes.strip() if new_notes.strip() else None,
                ):
                    st.sidebar.success("Session metadata updated.")
                    st.session_state.sessions = list_sessions()
                    st.rerun()
                else:
                    st.sidebar.error("Failed to update session metadata.")

    with col_meta2:
        if st.button("📝 Draft Article", key=f"btn_draft_kb_{selected}"):
            with st.spinner("Drafting FAQ article..."):
                draft = draft_article_from_session(selected)
                if draft:
                    st.sidebar.success(f"Article #{draft['id']} drafted!")
                    st.rerun()


def _render_session_sla_card(selected):
    sla_info = get_session_sla_status(selected)
    if not sla_info:
        return

    st.sidebar.markdown("---")
    st.sidebar.markdown("### ⏱️ SLA Status")
    breach_status = sla_info.get("breach_status", "healthy")
    policy_name = sla_info.get("policy_name") or "Standard Policy"
    st.sidebar.caption(f"**Policy:** {policy_name}")

    if breach_status == "breached":
        st.sidebar.error("🚨 **SLA Breached**")
    elif breach_status == "approaching_breach":
        st.sidebar.warning("⚠️ **Approaching Breach (<30m)**")
    elif breach_status == "met":
        st.sidebar.success("✅ **SLA Met**")
    else:
        st.sidebar.info("⏱️ **SLA Healthy**")

    resp_rem = sla_info.get("minutes_to_response_deadline")
    resp_text = (
        f"{resp_rem:.0f}m remaining"
        if resp_rem is not None and resp_rem > 0
        else ("Met" if sla_info.get("response_met") else "Overdue")
    )
    resol_rem = sla_info.get("minutes_to_resolution_deadline")
    resol_text = (
        f"{resol_rem:.0f}m remaining"
        if resol_rem is not None and resol_rem > 0
        else ("Resolved" if sla_info.get("resolution_met") else "Overdue")
    )

    col1, col2 = st.sidebar.columns(2)
    col1.metric("First Response", resp_text)
    col2.metric("Resolution", resol_text)


def _render_session_work_order_dispatch(selected: str):
    with st.sidebar.expander("🛠️ Dispatch Work Order"):
        wo_title = st.text_input(
            "Issue Title",
            key=f"wo_title_{selected}",
            placeholder="e.g. Leaking kitchen faucet",
        )
        wo_desc = st.text_area(
            "Issue Description",
            key=f"wo_desc_{selected}",
            placeholder="Describe problem details, symptoms, and urgency",
        )
        c_cat, c_prio = st.columns(2)
        wo_cat = c_cat.selectbox(
            "Category",
            [
                "plumbing",
                "electrical",
                "hvac",
                "appliance",
                "pest_control",
                "structural",
                "general",
            ],
            key=f"wo_cat_{selected}",
        )
        wo_prio = c_prio.selectbox(
            "Priority",
            ["low", "medium", "high", "emergency"],
            index=1,
            key=f"wo_prio_{selected}",
        )
        wo_perm = st.selectbox(
            "Entry Permission",
            ["permission_granted", "call_first", "resident_must_be_present"],
            key=f"wo_perm_{selected}",
        )
        wo_est = st.number_input(
            "Est. Cost ($)",
            min_value=0.0,
            step=25.0,
            value=0.0,
            key=f"wo_est_{selected}",
        )

        if st.button("🚀 Create Work Order", key=f"btn_create_wo_{selected}"):
            if not wo_title.strip() or not wo_desc.strip():
                st.error("Title and description are required.")
            else:
                wo_payload = {
                    "title": wo_title.strip(),
                    "description": wo_desc.strip(),
                    "category": wo_cat,
                    "priority": wo_prio,
                    "entry_permission": wo_perm,
                    "estimated_cost": float(wo_est) if wo_est > 0 else None,
                }
                res = create_work_order_from_session(selected, wo_payload)
                if res:
                    st.success(f"Work order created! ID: {res.get('work_order', {}).get('id', '')}")
                    st.rerun()
                else:
                    st.error("Failed to create work order.")


def _render_session_billing_widget(selected: str, tenant: dict):
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    ledger = get_tenant_ledger(tenant_id)
    if ledger:
        cur_bal = ledger.get("current_balance", 0.0)
        overdue_amt = ledger.get("overdue_amount", 0.0)
        overdue_cnt = ledger.get("overdue_count", 0)
        last_pay = ledger.get("last_payment")

        st.sidebar.markdown("---")
        st.sidebar.markdown("### 💰 Resident Financial Ledger")
        bc1, bc2 = st.sidebar.columns(2)
        bc1.metric("Balance Due", f"${cur_bal:,.2f}")
        bc2.metric("Overdue", f"${overdue_amt:,.2f}")

        if overdue_cnt > 0:
            st.sidebar.error(f"🚨 {overdue_cnt} Overdue Charge(s) (${overdue_amt:,.2f})")
        else:
            st.sidebar.success("✅ Account Current / Paid Up")

        if last_pay:
            last_date = (last_pay.get("paid_at") or "")[:10]
            st.sidebar.caption(
                f"**Last Payment:** ${last_pay.get('amount', 0):,.2f} on {last_date} "
                f"({last_pay.get('payment_method', 'portal')})"
            )

    with st.sidebar.expander("💳 Record Resident Payment"):
        default_pay = float(tenant.get("balance_due", 0.0))
        if default_pay <= 0.0:
            default_pay = float(tenant.get("monthly_rent", 1000.0))

        pay_amount = st.number_input(
            "Payment Amount ($)",
            min_value=1.0,
            value=default_pay,
            step=50.0,
            key=f"pay_amt_{selected}",
        )
        pay_method = st.selectbox(
            "Method",
            ["online_portal", "ach", "credit_card", "debit_card", "check", "cashier_check"],
            key=f"pay_meth_{selected}",
        )
        pay_ref = st.text_input(
            "Reference # (Auth/Check #)",
            placeholder="e.g. AUTH-88231",
            key=f"pay_ref_{selected}",
        )
        pay_desc = st.text_input(
            "Payment Memo",
            value="Resident Rent Payment",
            key=f"pay_desc_{selected}",
        )

        if st.button("💵 Submit Payment", key=f"btn_pay_{selected}"):
            with st.spinner("Processing resident payment..."):
                pay_payload = {
                    "amount": float(pay_amount),
                    "payment_method": pay_method,
                    "reference_number": pay_ref.strip(),
                    "description": pay_desc.strip(),
                }
                res = record_session_payment(selected, pay_payload)
                if res:
                    new_bal_val = res.get("new_balance", 0.0)
                    st.success(
                        f"Payment of ${pay_amount:,.2f} recorded! New balance: ${new_bal_val:,.2f}"
                    )
                    st.rerun()
                else:
                    st.error("Failed to record payment.")


def _render_session_lease_renewal_widget(selected: str, tenant: dict):  # noqa: PLR0915
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    renewals_resp = get_tenant_lease_renewals(tenant_id)
    renewals = renewals_resp.get("items", []) if renewals_resp else []
    active_renewals = [r for r in renewals if r.get("status") in ("draft", "offered", "accepted")]

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📝 Lease Renewal & Agreements")

    if active_renewals:
        for lr in active_renewals:
            status_val = lr.get("status", "")
            status_badge = "📄 Offered" if status_val == "offered" else f"📌 {status_val.title()}"
            prop_rent = lr.get("proposed_rent", 0.0)
            diff_rent = prop_rent - lr.get("current_rent", 0.0)
            sign_str = f"+${diff_rent:,.2f}" if diff_rent >= 0 else f"-${abs(diff_rent):,.2f}"

            st.sidebar.info(
                f"**Active Offer ({lr.get('id')}):** {status_badge}\n\n"
                f"- **New Rent:** ${prop_rent:,.2f}/mo ({sign_str})\n"
                f"- **Term:** {lr.get('term_months', 12)} mos "
                f"({lr.get('start_date', '')} to {lr.get('end_date', '')})\n"
                f"- **Expires:** {lr.get('expires_at', '')[:10]}"
            )

            if status_val in ("offered", "accepted"):
                with st.sidebar.expander(f"✍️ E-Sign Offer {lr.get('id')}"):
                    t_full_name = (
                        f"{tenant.get('first_name', '')} {tenant.get('last_name', '')}".strip()
                    )
                    sig_name = st.text_input(
                        "Resident Signature Name",
                        value=t_full_name,
                        key=f"lr_sign_name_{selected}_{lr.get('id')}",
                    )
                    sig_notes = st.text_input(
                        "Signature Audit Notes",
                        value="Signed during active concierge support session",
                        key=f"lr_sign_notes_{selected}_{lr.get('id')}",
                    )
                    if st.button(
                        "Confirm Digital E-Signature",
                        key=f"btn_sign_lr_{selected}_{lr.get('id')}",
                    ):
                        if not sig_name.strip():
                            st.error("Signature name is required to execute agreement.")
                        else:
                            with st.spinner("Executing digital signature..."):
                                sign_res = sign_lease_renewal(
                                    lr["id"],
                                    {
                                        "signature_name": sig_name.strip(),
                                        "signature_ip": "127.0.0.1",
                                        "notes": sig_notes.strip(),
                                    },
                                )
                                if sign_res:
                                    st.success("Lease renewal digitally executed!")
                                    st.rerun()
                                else:
                                    st.error("Failed to sign renewal offer.")

    with st.sidebar.expander("📄 Generate 1-Click Renewal Offer"):
        curr_rent = float(tenant.get("monthly_rent", 1000.0))
        calc_default_prop = round(curr_rent * 1.05, 2)
        prop_rent_in = st.number_input(
            "Proposed Monthly Rent ($)",
            min_value=1.0,
            value=calc_default_prop,
            step=25.0,
            key=f"sess_prop_rent_{selected}",
        )
        term_in = st.selectbox(
            "Renewal Term",
            [6, 12, 18, 24],
            index=1,
            format_func=lambda x: f"{x} Months",
            key=f"sess_term_{selected}",
        )
        c_conc, c_dep = st.columns(2)
        conc_amt = c_conc.number_input(
            "Concession ($)",
            min_value=0.0,
            value=0.0,
            step=50.0,
            key=f"sess_conc_amt_{selected}",
        )
        dep_chg = c_dep.number_input(
            "Sec. Dep. Change ($)",
            value=0.0,
            step=50.0,
            key=f"sess_dep_chg_{selected}",
        )
        conc_notes_in = st.text_input(
            "Concession Notes",
            placeholder="e.g. First month $100 off incentive",
            key=f"sess_conc_notes_{selected}",
        )
        offer_notes_in = st.text_area(
            "Offer Notes",
            value="Standard renewal offer generated during support session",
            key=f"sess_offer_notes_{selected}",
        )

        if st.button("🚀 Create Renewal Offer", key=f"btn_create_lr_{selected}"):
            with st.spinner("Creating renewal offer..."):
                payload = {
                    "tenant_id": tenant_id,
                    "unit_id": tenant.get("unit_id"),
                    "proposed_rent": float(prop_rent_in),
                    "current_rent": curr_rent,
                    "term_months": int(term_in),
                    "concession_amount": float(conc_amt),
                    "concession_notes": conc_notes_in.strip(),
                    "security_deposit_change": float(dep_chg),
                    "notes": offer_notes_in.strip(),
                    "status": "offered",
                }
                res = create_session_lease_renewal(selected, payload)
                if res:
                    new_id = res.get("renewal", {}).get("id", "")
                    st.success(f"Renewal offer created! ID: {new_id}")
                    st.rerun()
                else:
                    st.error("Failed to create renewal offer.")


def _render_session_inspection_widget(selected: str, tenant: dict):
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    try:
        inspections_resp = get_tenant_inspections(tenant_id)
        inspections = inspections_resp.get("items", []) if inspections_resp else []
        active_insps = [
            insp for insp in inspections if insp.get("status") in ("scheduled", "in_progress")
        ]

        st.sidebar.markdown("---")
        st.sidebar.markdown("### 📋 Move-In/Out Inspections")

        if active_insps:
            for insp in active_insps:
                insp_id = insp.get("id") or insp.get("inspection_id", "")
                itype = insp.get("inspection_type", "move_out").replace("_", " ").title()
                istatus = insp.get("status", "scheduled")
                badge = "🔍 In Progress" if istatus == "in_progress" else "📅 Scheduled"
                date_str = insp.get("scheduled_date") or "Pending"
                ded_est = insp.get(
                    "deposit_deduction_total",
                    insp.get("total_estimated_deductions", 0.0),
                )

                st.sidebar.info(
                    f"**{badge} ({insp_id}):** {itype}\n\n"
                    f"- **Scheduled:** {date_str}\n"
                    f"- **Inspector:** {insp.get('inspector_name') or 'Unassigned'}\n"
                    f"- **Est. Deductions:** ${ded_est:,.2f}"
                )

        with st.sidebar.expander("📋 Schedule Move-In/Out Inspection"):
            insp_type_sel = st.selectbox(
                "Inspection Type",
                ["move_in", "move_out", "pre_move_out", "annual", "turnover_punchlist"],
                format_func=lambda x: x.replace("_", " ").title(),
                key=f"sess_insp_type_{selected}",
            )
            insp_date_in = st.text_input(
                "Scheduled Date (YYYY-MM-DD)",
                value="2026-10-25",
                key=f"sess_insp_date_{selected}",
            )
            inspector_in = st.text_input(
                "Inspector Name",
                value="Property Operations Specialist",
                key=f"sess_insp_agent_{selected}",
            )
            notes_in = st.text_area(
                "Inspection Notes",
                value="Scheduled during resident support session",
                key=f"sess_insp_notes_{selected}",
            )

            if st.button("🚀 Schedule Inspection", key=f"btn_create_insp_{selected}"):
                with st.spinner("Scheduling inspection..."):
                    insp_payload = {
                        "unit_id": tenant.get("unit_id"),
                        "inspection_type": insp_type_sel,
                        "scheduled_date": insp_date_in.strip() if insp_date_in.strip() else None,
                        "inspector_name": inspector_in.strip() if inspector_in.strip() else None,
                        "notes": notes_in.strip(),
                        "status": "scheduled",
                    }
                    res = create_session_inspection(selected, insp_payload)
                    if res:
                        new_insp_id = res.get("inspection", {}).get("id") or res.get(
                            "inspection", {}
                        ).get("inspection_id", "")
                        st.success(f"Inspection scheduled! ID: {new_insp_id}")
                        st.rerun()
                    else:
                        st.error("Failed to schedule inspection.")
    except Exception as e:
        st.sidebar.caption(f"Inspection scheduling unavailable: {e}")


def _render_session_package_intake_widget(selected: str, tenant: dict):
    """Render 1-click package intake widget for the resident linked to current session."""
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    try:
        pkgs_resp = list_tenant_packages_api(tenant_id, pending_only=True)
        pending_pkgs = pkgs_resp.get("items", []) if pkgs_resp else []
        if pending_pkgs:
            st.sidebar.markdown("**📦 Pending Deliveries:**")
            for pkg in pending_pkgs[:3]:
                st.sidebar.info(
                    f"**{pkg.get('carrier')}** ({pkg.get('location')}):\n\n"
                    f"- **Tracking:** `{pkg.get('tracking_number')}`\n"
                    f"- **🔑 Pickup PIN:** `{pkg.get('pickup_pin')}`"
                )

        with st.sidebar.expander("📦 Quick Package Intake"):
            carrier_sel = st.selectbox(
                "Carrier",
                ["Amazon", "UPS", "FedEx", "USPS", "DHL", "OnTrac", "Other"],
                key=f"sess_pkg_carrier_{selected}",
            )
            tracking_in = st.text_input(
                "Tracking Number",
                placeholder="e.g. TBA123456789",
                key=f"sess_pkg_track_{selected}",
            )
            location_in = st.text_input(
                "Storage / Locker Location",
                value="Locker Bay 1",
                key=f"sess_pkg_loc_{selected}",
            )
            pin_in = st.text_input(
                "Custom PIN (optional)",
                placeholder="Leave blank to auto-generate",
                key=f"sess_pkg_pin_{selected}",
            )
            notes_in = st.text_area(
                "Intake Notes",
                placeholder="Optional delivery details...",
                key=f"sess_pkg_notes_{selected}",
            )

            if st.button("📥 Log Package Intake", key=f"btn_sess_intake_pkg_{selected}"):
                if not tracking_in.strip():
                    st.error("Tracking number is required.")
                else:
                    payload = {
                        "carrier": carrier_sel,
                        "tracking_number": tracking_in.strip(),
                        "location": location_in.strip() if location_in.strip() else "Locker Bay 1",
                        "notes": notes_in.strip(),
                    }
                    if pin_in.strip():
                        payload["pickup_pin"] = pin_in.strip()
                    res = session_intake_package_api(selected, payload)
                    if res:
                        st.success("Package logged! Resident notified.")
                        st.rerun()
                    else:
                        st.error("Failed to intake package.")
    except Exception as e:
        st.sidebar.caption(f"Package intake unavailable: {e}")


def _render_linked_tenant_details(selected, tenant, unit):  # noqa: PLR0915
    t_name = f"{tenant.get('first_name', '')} {tenant.get('last_name', '')}".strip()
    st.sidebar.markdown(f"**Resident:** {t_name}")
    st.sidebar.caption(f"📧 {tenant.get('email', 'N/A')} | 📞 {tenant.get('phone', 'N/A')}")
    if unit:
        u_info = f"Unit {unit.get('unit_number')} - {unit.get('property_name')}"
        st.sidebar.markdown(f"**Unit:** {u_info}")
        if unit.get("parking_spot"):
            st.sidebar.caption(f"🅿️ Spot: {unit['parking_spot']}")
        gate = unit.get("gate_code") or unit.get("access_code")
        if gate:
            st.sidebar.caption(f"🔑 Gate: {gate}")

    status = tenant.get("status") or "active"
    badge = "🟢" if status == "active" else "🔴"
    start_date = tenant.get("lease_start")
    end_date = tenant.get("lease_end")
    st.sidebar.markdown(f"**Lease:** {start_date} to {end_date} ({badge} {status})")
    rent_val = tenant.get("monthly_rent", 0.0)
    bal_val = tenant.get("balance_due", 0.0)
    bal_warn = " ⚠️" if bal_val > 0 else ""
    st.sidebar.caption(f"Rent: ${rent_val:,.2f}/mo | Balance: ${bal_val:,.2f}{bal_warn}")

    if unit and unit.get("id"):
        unit_wos = get_unit_work_orders(unit["id"], open_only=True)
        open_count = len(unit_wos.get("items", [])) if unit_wos else 0
        if open_count > 0:
            st.sidebar.warning(f"⚠️ {open_count} Open Work Order(s) for Unit")

    _render_session_billing_widget(selected, tenant)
    _render_session_lease_renewal_widget(selected, tenant)
    _render_session_inspection_widget(selected, tenant)
    _render_session_package_intake_widget(selected, tenant)
    _render_session_amenity_widget(selected, tenant)
    _render_session_parking_widget(selected, tenant)
    _render_session_pet_widget(selected, tenant)
    _render_session_access_widget(selected, tenant)
    _render_session_incident_widget(selected, tenant)
    _render_session_announcement_widget(selected, tenant)
    _render_session_move_logistics_widget(selected, tenant)
    _render_session_utilities_widget(selected, tenant)
    _render_session_insurance_widget(selected, tenant)
    _render_session_sublets_widget(selected, tenant)
    _render_session_pm_widget(selected, tenant)
    _render_session_deposit_widget(selected, tenant)
    _render_session_leasing_widget(selected, tenant)
    _render_session_owner_approval_widget(selected, tenant)
    _render_session_eviction_widget(selected, tenant)
    _render_session_accommodation_widget(selected, tenant)
    _render_session_transfer_widget(selected, tenant)
    _render_session_turnover_widget(selected, tenant)
    _render_session_asset_widget(selected, tenant)
    _render_session_pest_widget(selected, tenant)
    _render_session_key_widget(selected, tenant)
    _render_session_waste_widget(selected, tenant)
    _render_session_work_order_dispatch(selected)

    if st.sidebar.button("Unlink Resident", key=f"btn_unlink_tenant_{selected}"):
        with st.spinner("Unlinking tenant..."):
            res = link_session_tenant(selected, tenant_id=None, unit_id=None)
            if res:
                st.sidebar.success("Resident unlinked.")
                st.rerun()
            else:
                st.sidebar.error("Failed to unlink resident.")


def _render_link_tenant_selector(selected):
    st.sidebar.caption("No resident profile linked to this session.")
    all_tenants_resp = list_tenants(limit=100)
    tenants_list = all_tenants_resp.get("items", []) if all_tenants_resp else []
    if not tenants_list:
        return

    tenant_opts = ["(Select Tenant)"] + [t["id"] for t in tenants_list]
    tenant_names = {
        t["id"]: f"{t['first_name']} {t['last_name']} (Unit: {t.get('unit_id', 'None')})"
        for t in tenants_list
    }
    tenant_names["(Select Tenant)"] = "-- Select a resident to link --"
    chosen_tenant = st.sidebar.selectbox(
        "Link Resident",
        options=tenant_opts,
        format_func=lambda x: tenant_names.get(x, x),
        key=f"select_link_tenant_{selected}",
    )
    if st.sidebar.button("🔗 Link to Session", key=f"btn_link_tenant_{selected}"):
        if chosen_tenant != "(Select Tenant)":
            with st.spinner("Linking resident..."):
                res = link_session_tenant(selected, tenant_id=chosen_tenant)
                if res:
                    st.sidebar.success("Resident linked to session!")
                    st.rerun()
                else:
                    st.sidebar.error("Failed to link resident.")
        else:
            st.sidebar.warning("Please choose a resident to link.")


def _render_session_tenant_card(selected):
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🏢 Resident Context & Lease")
    ctx = get_session_tenant_context(selected)
    tenant = ctx.get("tenant") if ctx else None
    unit = ctx.get("unit") if ctx else None

    if tenant:
        _render_linked_tenant_details(selected, tenant, unit)
    else:
        _render_link_tenant_selector(selected)


EXPORT_FORMAT_META = {
    "markdown": {"ext": ".md", "mime": "text/markdown", "label": "Markdown (.md)"},
    "json": {"ext": ".json", "mime": "application/json", "label": "JSON (.json)"},
    "csv": {"ext": ".csv", "mime": "text/csv", "label": "CSV (.csv)"},
}


def get_export_formats(config=None):
    if config and config.get("supported_export_formats"):
        return list(config["supported_export_formats"])
    return list(EXPORT_FORMAT_META.keys())


def _render_session_export(selected):
    config = st.session_state.get("config")
    formats = get_export_formats(config)
    selected_format = st.sidebar.selectbox(
        "Export format",
        options=formats,
        format_func=lambda fmt: EXPORT_FORMAT_META.get(fmt, {}).get("label", fmt),
        key="export_format_selector",
    )
    if st.sidebar.button("Prepare Export"):
        with st.spinner("Preparing export..."):
            try:
                text = export_session(selected, format=selected_format)
            except TypeError:
                text = export_session(selected)
            if text is not None:
                st.session_state.export_text = text
                st.session_state.export_session_id = selected
                st.session_state.export_format = selected_format
    if st.session_state.get("export_session_id") == selected and st.session_state.get(
        "export_text"
    ):
        active_fmt = st.session_state.get("export_format", "markdown")
        meta = EXPORT_FORMAT_META.get(
            active_fmt, {"ext": ".md", "mime": "text/markdown", "label": "Markdown"}
        )
        ext = meta["ext"]
        mime = meta["mime"]
        st.sidebar.download_button(
            f"Download ({ext})",
            data=st.session_state.export_text,
            file_name=f"{selected}{ext}",
            mime=mime,
            key="download_export",
        )


def _render_model_selector():
    config = st.session_state.get("config")
    options = get_model_options(config)
    default_idx = get_default_model_index(options, config)
    st.sidebar.selectbox("Select Model", options=options, index=default_idx, key="model")


ALL_COLLECTIONS = "All collections"


def _render_collection_picker():
    st.sidebar.header("Collection")
    if st.sidebar.button("Refresh Collections"):
        st.session_state.collections = list_collections()

    if "collections" not in st.session_state:
        st.session_state.collections = list_collections()

    known = st.session_state.collections or ["default"]
    options = [ALL_COLLECTIONS] + [c for c in known if c != ALL_COLLECTIONS]
    selected = st.sidebar.selectbox("Active collection", options=options, key="collection_picker")
    active = None if selected == ALL_COLLECTIONS else selected
    if st.session_state.get("docs_collection") != active:
        st.session_state.documents = list_documents(active)
        st.session_state.docs_collection = active
        st.session_state.selected_doc_ids = []
    st.session_state.active_collection = active
    if active and active != "default":
        new_name = st.sidebar.text_input(
            "Rename collection", key="rename_collection", placeholder="e.g. clients-globex"
        )
        rename_col, delete_col = st.sidebar.columns(2)
        if rename_col.button("Rename") and new_name.strip():
            with st.spinner("Renaming collection..."):
                renamed = rename_collection(active, new_name.strip())
                if renamed:
                    st.sidebar.success(f"Renamed to '{renamed['collection']}'.")
                    st.session_state.collections = list_collections()
                    st.session_state.documents = list_documents(renamed["collection"])
                    st.session_state.docs_collection = renamed["collection"]
                    st.session_state.active_collection = renamed["collection"]
                    st.rerun()
        if delete_col.button("Delete"):
            with st.spinner("Deleting collection..."):
                if delete_collection(active):
                    st.sidebar.success(f"Collection '{active}' deleted.")
                    st.session_state.collections = list_collections()
                    st.session_state.documents = list_documents(None)
                    st.session_state.docs_collection = None
                    st.session_state.active_collection = None
                    st.rerun()
    return active


def _render_collection_insights(active_collection):
    """Render collection metadata and chunk distribution statistics."""
    if not active_collection:
        return
    with st.sidebar.expander("Collection Insights"):
        try:
            details = get_collections_details()
            collection_detail = next(
                (d for d in details if d["collection"] == active_collection), None
            )
            if not collection_detail:
                st.caption("No details available.")
                return
            st.metric("Documents", collection_detail.get("document_count", 0))
            st.metric("Chunks", collection_detail.get("chunk_count", 0))

            analytics = get_collection_analytics(active_collection)
            if analytics and analytics.get("total_chunks", 0) > 0:
                avg_len = analytics.get("avg_chunk_length", 0)
                st.metric("Avg Chunk Length", f"{avg_len:.0f} chars")
                min_len = analytics.get("min_chunk_length", 0)
                max_len = analytics.get("max_chunk_length", 0)
                st.caption(f"Min / Max chunk size: {min_len} / {max_len} chars")

                strategies = analytics.get("strategy_distribution", {})
                if strategies:
                    strat_pills = " · ".join(f"{k}: {v}" for k, v in sorted(strategies.items()))
                    st.caption(f"Strategies: {strat_pills}")

                histogram = analytics.get("length_histogram", {})
                if histogram and any(v > 0 for v in histogram.values()):
                    st.caption("Length distribution:")
                    for bucket, count in histogram.items():
                        if count > 0:
                            st.write(f"  {bucket} chars: {count}")

            file_formats = collection_detail.get("file_formats", {})
            if file_formats:
                st.caption("File formats:")
                for fmt, count in file_formats.items():
                    st.write(f"  {fmt}: {count}")
            earliest = collection_detail.get("earliest_upload")
            latest = collection_detail.get("latest_upload")
            if earliest:
                st.caption(f"First upload: {earliest}")
            if latest:
                st.caption(f"Last upload: {latest}")
        except Exception as e:
            st.caption(f"Error loading collection details: {e}")


def _render_batch_rechunk(active_collection):
    """Render batch collection re-chunking controls in the sidebar."""
    if not active_collection:
        return
    with st.sidebar.expander("Batch Re-chunk Collection"):
        rechunk_strategy_options = ["recursive", "semantic", "markdown"]
        col_strat = st.selectbox(
            "Collection Strategy",
            options=rechunk_strategy_options,
            index=0,
            format_func=lambda s: s.capitalize(),
            key=f"batch_rechunk_strat_{active_collection}",
        )
        col_size = st.number_input(
            "Batch Chunk Size",
            min_value=100,
            max_value=4000,
            value=1000,
            step=50,
            key=f"batch_rechunk_size_{active_collection}",
        )
        max_col_overlap = max(0, int(col_size) - 1)
        col_overlap = st.number_input(
            "Batch Chunk Overlap",
            min_value=0,
            max_value=max_col_overlap,
            value=min(200, max_col_overlap),
            step=20,
            key=f"batch_rechunk_overlap_{active_collection}",
        )
        if st.button("Re-chunk Entire Collection", key=f"btn_batch_rechunk_{active_collection}"):
            with st.spinner(f"Re-chunking all documents in '{active_collection}'..."):
                res = rechunk_collection(
                    active_collection,
                    chunking_strategy=col_strat,
                    chunk_size=int(col_size),
                    chunk_overlap=int(col_overlap),
                )
                if res:
                    msg = (
                        f"Collection '{active_collection}' re-chunked: "
                        f"{res.get('rechunked_documents', 0)} re-chunked, "
                        f"{res.get('skipped_documents', 0)} skipped."
                    )
                    st.success(msg)
                    st.session_state.documents = list_documents(active_collection)
                    st.rerun()
                else:
                    st.error("Batch re-chunking failed.")


def _render_ops_metrics():
    st.sidebar.header("Backend Metrics")
    metrics = get_metrics()
    if not metrics:
        st.sidebar.caption("Metrics unavailable.")
        return

    stats = get_stats()
    if stats:
        st.sidebar.caption(
            f"Library: {stats.get('documents', 0)} docs · "
            f"{stats.get('collections', 0)} collections · "
            f"{stats.get('sessions', 0)} sessions"
        )

    requests_total = (
        metrics.get("chat_requests", 0)
        + metrics.get("stream_requests", 0)
        + metrics.get("uploads", 0)
        + metrics.get("deletes", 0)
    )
    errors_total = metrics.get("chat_errors", 0) + metrics.get("upload_errors", 0)
    st.sidebar.metric("Requests", requests_total)
    st.sidebar.metric("Errors", errors_total)
    st.sidebar.metric("Prompt tokens (est.)", metrics.get("prompt_tokens_est", 0))
    st.sidebar.metric("Completion tokens (est.)", metrics.get("completion_tokens_est", 0))

    quota = get_quota()
    if quota and not quota.get("unlimited", True):
        st.sidebar.metric(
            "Daily token quota left (est.)",
            quota.get("remaining", 0),
            delta=None,
        )

    with st.sidebar.expander("Latency averages (s)"):
        latency_keys = sorted(key for key in metrics if key.startswith("latency_avg_seconds_"))
        if not latency_keys:
            st.caption("No latency data yet.")
        for key in latency_keys:
            group = key.removeprefix("latency_avg_seconds_")
            st.write(f"{group}: {metrics[key]}")


def _render_upload_document(active_collection):
    st.sidebar.header("Upload Document")
    config = st.session_state.get("config")
    if config and "max_upload_size_bytes" in config:
        max_mb = config["max_upload_size_bytes"] // (1024 * 1024)
    else:
        max_mb = settings.max_upload_mb
    max_files = (
        config.get("max_bulk_upload_files", settings.max_bulk_files)
        if config
        else settings.max_bulk_files
    )
    st.sidebar.caption(f"Max {max_mb} MB per file · Up to {max_files} files per batch")
    uploaded_files = st.sidebar.file_uploader(
        "Choose file(s)",
        type=["pdf", "docx", "html", "md", "txt", "csv"],
        accept_multiple_files=True,
    )
    new_collection = st.sidebar.text_input(
        "New collection (optional)", key="new_collection", placeholder="e.g. clients-acme"
    )
    if uploaded_files and st.sidebar.button("Upload"):
        if len(uploaded_files) > max_files:
            st.sidebar.error(f"Cannot upload more than {max_files} files at once.")
            return
        target = (new_collection or "").strip() or active_collection or "default"
        with st.spinner("Uploading..."):
            if len(uploaded_files) == 1:
                upload_response = upload_document(uploaded_files[0], target)
                if upload_response:
                    st.sidebar.success(
                        f"File '{uploaded_files[0].name}' uploaded successfully with ID "
                        f"{upload_response['file_id']}."
                    )
            else:
                bulk_response = upload_documents(uploaded_files, target)
                if bulk_response:
                    st.sidebar.success(
                        f"Uploaded {bulk_response['uploaded']} of "
                        f"{bulk_response['uploaded'] + bulk_response['failed']} files."
                    )
                    for item in bulk_response["results"]:
                        if item["status"] == "error":
                            st.sidebar.error(f"{item['filename']}: {item['detail']}")
            st.session_state.collections = list_collections()
            st.session_state.documents = list_documents(active_collection)


def _render_refresh_documents(active_collection):
    st.sidebar.header("Uploaded Documents")
    if st.sidebar.button("Refresh Document List"):
        with st.spinner("Refreshing..."):
            st.session_state.documents = list_documents(active_collection)

    if "documents" not in st.session_state:
        st.session_state.documents = list_documents(active_collection)


def _render_document_list():
    documents = st.session_state.documents
    if not documents:
        return

    for doc in documents:
        st.sidebar.markdown(
            f"**{doc['filename']}**  \nID: `{doc['id']}`  \nCollection: "
            f"`{doc.get('collection', 'default')}`  \nUploaded: `{doc['upload_timestamp']}`"
        )

    bulk_delete = st.sidebar.checkbox("Bulk delete mode", value=False, key="bulk_delete_mode")
    if bulk_delete:
        to_delete = st.sidebar.multiselect(
            "Select documents to delete",
            options=[doc["id"] for doc in documents],
            format_func=lambda x: next(doc["filename"] for doc in documents if doc["id"] == x),
            key="bulk_delete_ids",
        )
        if st.sidebar.button("Delete Selected Documents") and to_delete:
            with st.spinner("Deleting documents..."):
                res = delete_documents(to_delete)
                if res and res.get("deleted", 0) > 0:
                    st.sidebar.success(f"Deleted {res['deleted']} document(s).")
                    st.session_state.documents = list_documents(
                        st.session_state.get("active_collection")
                    )
                    st.rerun()
                else:
                    st.sidebar.error("Failed to delete documents.")
    else:
        selected_file_id = st.sidebar.selectbox(
            "Select a document to delete",
            options=[doc["id"] for doc in documents],
            format_func=lambda x: next(doc["filename"] for doc in documents if doc["id"] == x),
        )
        if st.sidebar.button("Delete Selected Document"):
            with st.spinner("Deleting..."):
                delete_response = delete_document(selected_file_id)
                if delete_response:
                    st.sidebar.success(f"Document with ID {selected_file_id} deleted successfully.")
                    st.session_state.documents = list_documents(
                        st.session_state.get("active_collection")
                    )
                else:
                    st.sidebar.error(f"Failed to delete document with ID {selected_file_id}.")


def _render_document_inspector():
    documents = st.session_state.get("documents", [])
    if not documents:
        return
    with st.sidebar.expander("Inspect Document Chunks"):
        inspect_id = st.selectbox(
            "Select document to inspect",
            options=[doc["id"] for doc in documents],
            format_func=lambda x: next(doc["filename"] for doc in documents if doc["id"] == x),
            key="inspect_doc_id",
        )
        if st.button("Load Details", key="load_doc_details"):
            with st.spinner("Loading chunks..."):
                details = get_document_details(inspect_id)
                st.session_state["inspect_doc_details"] = details

        details = st.session_state.get("inspect_doc_details")
        if details and details.get("id") == inspect_id:
            st.markdown(f"**Total chunks:** `{details.get('chunk_count', 0)}`")
            if details.get("chunking_strategy"):
                strategy_label = str(details["chunking_strategy"]).capitalize()
                chunk_size = details.get("chunk_size", 1000)
                chunk_overlap = details.get("chunk_overlap", 200)
                st.markdown(
                    f"**Strategy:** `{strategy_label}`  \n"
                    f"**Chunk size:** `{chunk_size}` | **Overlap:** `{chunk_overlap}`"
                )
            if details.get("sha256"):
                st.caption(f"SHA-256: `{details['sha256'][:16]}...`")

            # Re-chunking controls
            rechunk_strategy_options = ["recursive", "semantic", "markdown"]
            current_strat = details.get("chunking_strategy") or "recursive"
            strat_idx = (
                rechunk_strategy_options.index(current_strat)
                if current_strat in rechunk_strategy_options
                else 0
            )
            new_strat = st.selectbox(
                "Re-chunk Strategy",
                options=rechunk_strategy_options,
                index=strat_idx,
                format_func=lambda s: s.capitalize(),
                key=f"rechunk_strat_{inspect_id}",
            )
            new_size = st.number_input(
                "Re-chunk Size",
                min_value=100,
                max_value=4000,
                value=int(details.get("chunk_size") or 1000),
                step=50,
                key=f"rechunk_size_{inspect_id}",
            )
            max_overlap = max(0, int(new_size) - 1)
            current_overlap = min(int(details.get("chunk_overlap") or 200), max_overlap)
            new_overlap = st.number_input(
                "Re-chunk Overlap",
                min_value=0,
                max_value=max_overlap,
                value=current_overlap,
                step=20,
                key=f"rechunk_overlap_{inspect_id}",
            )
            if st.button("Apply Re-chunk", key=f"rechunk_btn_{inspect_id}"):
                with st.spinner("Re-chunking document..."):
                    updated = rechunk_document(
                        inspect_id,
                        chunking_strategy=new_strat,
                        chunk_size=int(new_size),
                        chunk_overlap=int(new_overlap),
                    )
                    if updated:
                        st.session_state["inspect_doc_details"] = updated
                        st.success("Document re-chunked successfully!")
                        st.rerun()

            for chunk in details.get("chunks", [])[:10]:
                pg = f", p.{chunk['page']}" if chunk.get("page") else ""
                score = chunk.get("score")
                score_badge = f" (score: {score:.3f})" if score is not None else ""
                st.caption(f"Chunk {chunk['chunk_index']}{pg}{score_badge}:")
                st.text(chunk.get("preview", ""))


def _render_retrieval_filters():
    st.sidebar.header("Retrieval Filters")
    documents = st.session_state.get("documents", [])
    if not documents:
        st.session_state.selected_doc_ids = []
        st.sidebar.caption("No documents in the active collection.")
        st.sidebar.checkbox("Hybrid search (BM25 + vector)", value=False, key="use_hybrid")
        st.sidebar.checkbox(
            "Cross-encoder rerank (semantic)", value=False, key="use_cross_encoder_rerank"
        )
        return
    st.sidebar.multiselect(
        "Restrict to document(s)",
        options=[doc["id"] for doc in documents],
        default=[],
        format_func=lambda doc_id: next(
            doc["filename"] for doc in documents if doc["id"] == doc_id
        ),
        key="selected_doc_ids",
    )
    st.sidebar.checkbox("Hybrid search (BM25 + vector)", value=False, key="use_hybrid")
    st.sidebar.checkbox(
        "Cross-encoder rerank (semantic)", value=False, key="use_cross_encoder_rerank"
    )


def _render_feedback_analytics():
    with st.sidebar.expander("Feedback Analytics"):
        try:
            analytics = get_feedback_analytics(recent_comments_limit=3)
            total = analytics.get("total_feedback", 0)
            positive = analytics.get("positive_feedback", 0)
            negative = analytics.get("negative_feedback", 0)
            satisfaction = analytics.get("satisfaction_rate", 0.0)
            comment_rate = analytics.get("comment_rate", 0.0)
            recent = analytics.get("recent_comments", [])

            st.metric("Satisfaction Rate", f"{satisfaction:.1f}%")
            col1, col2 = st.columns(2)
            col1.metric("👍 Positive", positive)
            col2.metric("👎 Negative", negative)

            st.caption(f"Total feedback: {total} · Comment rate: {comment_rate:.1f}%")

            if recent:
                st.caption("Recent comments:")
                for item in recent:
                    icon = "👍" if item.get("rating") == 1 else "👎"
                    sid = item.get("session_id", "")[:8]
                    comment = item.get("comment")
                    if comment:
                        st.markdown(f'{icon} `{sid}`: "{comment[:50]}..."')
        except Exception as e:
            st.caption(f"Error loading analytics: {e}")


def _render_feedback_review():
    with st.sidebar.expander("Feedback Review"):
        rating_filter_label = st.selectbox(
            "Filter by rating",
            options=["All", "Positive (👍)", "Negative (👎)"],
            key="feedback_rating_filter",
        )
        rating_filter = None
        if rating_filter_label == "Positive (👍)":
            rating_filter = 1
        elif rating_filter_label == "Negative (👎)":
            rating_filter = -1

        if st.button("Refresh Feedback", key="refresh_feedback_btn"):
            st.session_state.feedback_data = list_feedback(rating=rating_filter, limit=20)

        if (
            "feedback_data" not in st.session_state
            or st.session_state.get("feedback_filter") != rating_filter
        ):
            st.session_state.feedback_data = list_feedback(rating=rating_filter, limit=20)
            st.session_state.feedback_filter = rating_filter

        data = st.session_state.get("feedback_data")
        if not data or not data.get("items"):
            st.caption("No feedback recorded yet.")
            return

        items = data["items"]
        total = data.get("total", len(items))
        st.caption(f"Showing {len(items)} of {total} feedback entries")

        for item in items:
            icon = "👍" if item.get("rating") == 1 else "👎"
            sid = item.get("session_id", "")
            sid_short = sid[:8]
            created = item.get("created_at", "")
            comment = item.get("comment")
            comment_text = f'"{comment}"' if comment else "*(no comment)*"
            st.markdown(f"**{icon} {sid_short}** ({created})  \n{comment_text}")
            if st.button(f"Open {sid_short}", key=f"open_fb_{item['id']}"):
                with st.spinner("Loading session..."):
                    history = get_session_history(sid)
                    st.session_state.session_id = sid
                    st.session_state.messages = [
                        {"role": m["role"], "content": m["content"]} for m in history
                    ]
                    st.rerun()


def _render_support_triage_analytics():
    with st.sidebar.expander("Support Triage Analytics"):
        try:
            analytics = get_support_triage_analytics()
            if not analytics:
                st.caption("No triage analytics available.")
                return
            total = analytics.get("total_sessions", 0)
            res_rate = analytics.get("resolution_rate", 0.0)
            esc_rate = analytics.get("escalation_rate", 0.0)
            avg_turns = analytics.get("avg_turns_per_session", 0.0)

            col1, col2 = st.columns(2)
            col1.metric("Total Sessions", total)
            col2.metric("Resolution Rate", f"{res_rate:.1f}%")

            col3, col4 = st.columns(2)
            col3.metric("Escalation Rate", f"{esc_rate:.1f}%")
            col4.metric("Avg Turns", f"{avg_turns:.1f}")

            active = analytics.get("active_count", 0)
            resolved = analytics.get("resolved_count", 0)
            escalated = analytics.get("escalated_count", 0)
            closed = analytics.get("closed_count", 0)
            st.caption(
                f"🟢 Active: {active} · ✅ Resolved: {resolved} · "
                f"⚠️ Escalated: {escalated} · 🔒 Closed: {closed}"
            )

            top_tags = analytics.get("top_tags", [])
            if top_tags:
                tag_badges = " ".join([f"`{t['tag']}` ({t['count']})" for t in top_tags[:5]])
                st.markdown(f"**Top Tags:** {tag_badges}")
        except Exception as e:
            st.caption(f"Error loading triage analytics: {e}")


def _render_webhook_subscriptions():
    st.markdown("##### Subscriptions")
    hooks = list_webhooks()
    if not hooks:
        st.caption("No webhooks registered.")
        return

    for wh in hooks:
        wid = wh["id"]
        active_icon = "🟢" if wh.get("is_active") else "⚪"
        events_pill = wh.get("events", "*")
        failures = wh.get("failure_count", 0)
        fail_badge = f" · ⚠️ {failures} fails" if failures > 0 else ""
        st.markdown(f"**#{wid}** {active_icon} `{events_pill}`{fail_badge}  \n`{wh['url']}`")

        col1, col2, col3 = st.columns(3)
        if col1.button("Ping", key=f"ping_wh_{wid}"):
            res = ping_webhook(wid)
            if res and res.get("success"):
                st.success("Ping delivered!")
            else:
                err = res.get("error") if res else "Failed"
                st.error(f"Ping failed: {err}")

        toggle_label = "Disable" if wh.get("is_active") else "Enable"
        if col2.button(toggle_label, key=f"toggle_wh_{wid}"):
            update_webhook(wid, is_active=not wh.get("is_active"))
            st.rerun()

        if col3.button("Delete", key=f"del_wh_{wid}") and delete_webhook(wid):
            st.success("Deleted!")
            st.rerun()


def _render_webhook_register():
    st.markdown("---")
    st.markdown("##### Register Webhook")
    new_url = st.text_input(
        "Webhook URL",
        key="new_webhook_url",
        placeholder="https://example.com/alerts",
    )
    new_events = st.text_input(
        "Events (*, session.escalated, ...)",
        value="*",
        key="new_webhook_events",
    )
    new_secret = st.text_input(
        "Secret (HMAC-SHA256)",
        type="password",
        key="new_webhook_secret",
    )
    new_active = st.checkbox("Active", value=True, key="new_webhook_active")

    if st.button("Register Webhook", key="submit_new_webhook"):
        if not new_url.strip():
            st.error("Webhook URL is required.")
            return
        created = create_webhook(
            url=new_url.strip(),
            events=new_events.strip() or "*",
            secret=new_secret.strip() if new_secret else None,
            is_active=new_active,
        )
        if created:
            st.success(f"Webhook #{created['id']} registered!")
            st.rerun()


def _render_webhook_audit_log():
    st.markdown("---")
    st.markdown("##### Recent Deliveries")
    deliveries_data = list_webhook_deliveries(limit=5)
    items = deliveries_data.get("items", []) if deliveries_data else []
    if not items:
        st.caption("No delivery logs yet.")
        return

    for log in items:
        status_icon = "✅" if log.get("success") else "❌"
        code = log.get("status_code") or "ERR"
        st.markdown(f"{status_icon} **{log.get('event')}** (HTTP {code})  \n`{log.get('url')}`")
        if log.get("error_message"):
            st.caption(f"Error: {log['error_message']}")


def _render_macro_variable_inputs(macro_id: int, template_content: str) -> dict[str, str]:
    vars_found = extract_template_variables(template_content)
    var_values: dict[str, str] = {}
    if not vars_found:
        return var_values

    st.markdown("###### Template Variables")
    current_sid = st.session_state.get("session_id") or ""
    for var in vars_found:
        default_val = current_sid if var == "session_id" else ""
        val = st.text_input(
            f"{{{var}}}",
            value=default_val,
            key=f"macro_var_{macro_id}_{var}",
            placeholder=f"Value for {var}",
        )
        if val.strip():
            var_values[var] = val.strip()
    return var_values


def _render_macro_preview_and_apply(macro: dict, var_values: dict[str, str]):
    col_preview, col_apply = st.columns(2)
    if col_preview.button("Preview", key=f"preview_macro_{macro['id']}"):
        res = render_macro(macro["id"], variables=var_values, fallback_defaults=True)
        if res:
            st.session_state[f"macro_preview_{macro['id']}"] = res.get("rendered_content", "")

    preview_cached = st.session_state.get(f"macro_preview_{macro['id']}")
    if preview_cached:
        st.markdown("**Rendered Preview:**")
        st.info(preview_cached)

    if col_apply.button("Apply to Session", key=f"apply_macro_{macro['id']}"):
        current_sid = st.session_state.get("session_id")
        if not current_sid:
            st.error("No active chat session. Please start or load a session first.")
            return

        with st.spinner("Applying macro to session..."):
            res = apply_macro_to_session(
                session_id=current_sid,
                macro_id=macro["id"],
                variables=var_values,
                update_status=True,
                append_tags=True,
            )
            if res:
                if "messages" not in st.session_state:
                    st.session_state.messages = []
                st.session_state.messages.append(
                    {"role": "user", "content": f"[Applied Macro: {macro['title']}]"}
                )
                st.session_state.messages.append(
                    {"role": "assistant", "content": res.get("rendered_content", "")}
                )
                st.session_state.sessions = list_sessions()
                st.success("Macro applied!")
                st.rerun()


def _render_macro_browser():
    st.markdown("##### Pre-approved Templates")
    categories = list_macro_categories()
    cat_filter_options = ["All Categories", *categories]
    selected_cat = st.selectbox(
        "Filter by category",
        options=cat_filter_options,
        key="macro_category_filter",
    )
    filter_arg = None if selected_cat == "All Categories" else selected_cat
    macros_list = list_macros(category=filter_arg)
    if not macros_list:
        st.caption("No macro templates found.")
        return

    macro_options = {f"{m['title']} ({m['shortcut']})": m for m in macros_list}
    chosen_label = st.selectbox(
        "Select macro",
        options=list(macro_options.keys()),
        key="selected_macro_choice",
    )
    chosen_macro = macro_options[chosen_label]

    status_str = (
        f" · 🎯 Sets status to `{chosen_macro['status_action']}`"
        if chosen_macro.get("status_action")
        else ""
    )
    st.caption(f"Category: **{chosen_macro['category']}**{status_str}")
    if chosen_macro.get("tags"):
        tag_pills = " ".join([f"`{t}`" for t in chosen_macro["tags"]])
        st.caption(f"Tags: {tag_pills}")

    var_values = _render_macro_variable_inputs(chosen_macro["id"], chosen_macro["content"])
    _render_macro_preview_and_apply(chosen_macro, var_values)

    if st.button("Delete Macro", key=f"del_macro_{chosen_macro['id']}") and delete_macro(
        chosen_macro["id"]
    ):
        st.success("Macro deleted.")
        st.rerun()


def _render_macro_creator():
    st.markdown("---")
    st.markdown("##### Create New Template")
    new_title = st.text_input(
        "Title", key="new_macro_title", placeholder="E.g., Move-in Instructions"
    )
    new_shortcut = st.text_input("Shortcut", key="new_macro_shortcut", placeholder="E.g., /move-in")
    new_cat = st.text_input("Category", key="new_macro_category", value="General")
    new_action = st.selectbox(
        "Status Action",
        options=["None", *SESSION_STATUS_OPTIONS],
        key="new_macro_status_action",
    )
    new_tags = st.text_input(
        "Tags (comma separated)",
        key="new_macro_tags",
        placeholder="e.g., leasing, onboarding",
    )
    new_content = st.text_area(
        "Content Template",
        key="new_macro_content",
        placeholder="Hello {customer_name}, welcome to unit {unit_id}!\nContact: {support_contact}",
    )

    if st.button("Save Template", key="save_new_macro"):
        if not new_title.strip() or not new_shortcut.strip() or not new_content.strip():
            st.error("Title, shortcut, and content are required.")
            return
        tags_list = [t.strip() for t in new_tags.split(",") if t.strip()]
        action_val = None if new_action == "None" else new_action
        created = create_macro(
            title=new_title.strip(),
            shortcut=new_shortcut.strip(),
            category=new_cat.strip() or "General",
            content=new_content.strip(),
            tags=tags_list,
            status_action=action_val,
        )
        if created:
            st.success(f"Macro '{created['title']}' created!")
            st.rerun()


def _render_smart_macro_suggestions():
    current_sid = st.session_state.get("session_id")
    if not current_sid:
        return

    res = get_session_macro_suggestions(current_sid, top_k=2, min_score=0.3)
    if not res or not res.get("suggestions"):
        return

    st.markdown("##### 💡 Smart Suggestions")
    detected_intent = res.get("detected_intent", "unknown")
    if detected_intent and detected_intent != "unknown":
        pretty_intent = detected_intent.replace("_", " ").title()
        st.caption(f"🎯 Detected Intent: **{pretty_intent}**")

    for sug in res.get("suggestions", []):
        score_pct = int(sug.get("score", 0.0) * 100)
        st.markdown(f"**{sug['title']}** (`{sug['shortcut']}`) — **{score_pct}% Match**")
        reasons = sug.get("match_reasons", [])
        if reasons:
            st.caption(" · ".join(reasons))

        if st.button("Apply Suggestion", key=f"apply_sug_{sug['macro_id']}"):
            with st.spinner("Applying suggestion..."):
                applied = apply_macro_to_session(
                    session_id=current_sid,
                    macro_id=sug["macro_id"],
                    variables=sug.get("suggested_variables", {}),
                    update_status=True,
                    append_tags=True,
                )
                if applied:
                    if "messages" not in st.session_state:
                        st.session_state["messages"] = []
                    st.session_state["messages"].append(
                        {"role": "user", "content": f"[Applied Suggestion: {sug['title']}]"}
                    )
                    st.session_state["messages"].append(
                        {"role": "assistant", "content": applied.get("rendered_content", "")}
                    )
                    st.session_state["sessions"] = list_sessions()
                    st.success("Smart suggestion applied!")
                    st.rerun()

    st.markdown("---")


def _render_macro_query_tester():
    with st.expander("🔍 Test Query Intent & Matching"):
        test_query = st.text_input(
            "Test customer query",
            key="macro_tester_query",
            placeholder="e.g. pipe leaking in Apt 3B",
        )
        if test_query.strip():
            res = suggest_macros(test_query.strip(), top_k=3, min_score=0.2)
            if res:
                detected_intent = res.get("detected_intent", "unknown")
                intent_conf = res.get("intent_confidence", 0.0)
                conf_pct = int(intent_conf * 100)
                pretty_intent = detected_intent.replace("_", " ").title()
                st.caption(f"Intent: **{pretty_intent}** ({conf_pct}% confidence)")
                ext_vars = res.get("extracted_variables", {})
                if ext_vars:
                    vars_str = ", ".join([f"`{k}: {v}`" for k, v in ext_vars.items()])
                    st.caption(f"Entities: {vars_str}")

                suggestions = res.get("suggestions", [])
                if suggestions:
                    for s in suggestions:
                        match_pct = int(s["score"] * 100)
                        st.markdown(f"- **{s['title']}** (`{s['shortcut']}`) — {match_pct}%")
                else:
                    st.caption("No matching templates above threshold.")


def _render_quick_responses_panel():
    with st.sidebar.expander("Quick Responses & Macros"):
        _render_smart_macro_suggestions()
        _render_macro_browser()
        _render_macro_query_tester()
        _render_macro_creator()


def _render_webhook_manager():
    with st.sidebar.expander("Webhooks & Alerting"):
        _render_webhook_subscriptions()
        _render_webhook_register()
        _render_webhook_audit_log()


def _render_sla_compliance_metrics():
    analytics = get_sla_compliance_analytics()
    if analytics:
        st.markdown("#### SLA Performance")
        col1, col2 = st.columns(2)
        col1.metric("Compliance Rate", f"{analytics.get('compliance_rate', 100.0):.1f}%")
        col2.metric("Breached", analytics.get("breached_sessions", 0))

        m_col1, m_col2 = st.columns(2)
        m_col1.metric("Met", analytics.get("met_sessions", 0))
        m_col2.metric("Approaching", analytics.get("approaching_breach_sessions", 0))
    else:
        st.caption("No compliance analytics available yet.")


def _render_sla_alerts_trigger():
    if st.button("Evaluate Escalation Alerts", key="btn_eval_sla_alerts"):
        with st.spinner("Evaluating SLA escalation alerts..."):
            alert_res = evaluate_sla_alerts(approaching_threshold_minutes=30)
            if alert_res:
                n_alerts = alert_res.get("alerts_triggered", 0)
                if n_alerts > 0:
                    st.warning(f"Triggered {n_alerts} escalation alerts across active sessions!")
                else:
                    st.success("All active sessions within SLA limits. Zero alerts triggered.")
            else:
                st.error("Failed to evaluate escalation alerts.")


def _render_sla_policy_list():
    st.markdown("#### Configured SLA Policies")
    policies = list_sla_policies()
    if not policies:
        st.caption("No SLA policies configured.")
        return

    for p in policies:
        p_id = p.get("id")
        p_name = p.get("name")
        p_prio = p.get("priority", "medium")
        p_cat = p.get("category", "general")
        p_resp = p.get("response_time_minutes", 60)
        p_resol = p.get("resolution_time_minutes", 480)
        st.caption(
            f"**#{p_id} {p_name}** ({p_prio.upper()} / {p_cat})\n"
            f"Response: {p_resp}m | Resolution: {p_resol}m"
        )
        if p_id is not None and st.button("Delete Policy", key=f"del_policy_{p_id}"):
            if delete_sla_policy(int(p_id)):
                st.success(f"Deleted policy #{p_id}")
                st.rerun()
            else:
                st.error(f"Failed to delete policy #{p_id}")


def _render_sla_policy_creator():
    st.markdown("#### Add SLA Policy")
    new_name = st.text_input("Policy Name", key="new_sla_name", placeholder="e.g. VIP Urgent")
    new_prio = st.selectbox(
        "Priority",
        options=SESSION_PRIORITY_OPTIONS,
        index=0,
        format_func=lambda p: PRIORITY_EMOJIS.get(p, p.title()),
        key="new_sla_prio",
    )
    new_cat = st.text_input("Category", value="general", key="new_sla_cat")
    new_resp_min = st.number_input(
        "Response Target (minutes)", min_value=1, value=30, key="new_sla_resp"
    )
    new_resol_min = st.number_input(
        "Resolution Target (minutes)", min_value=1, value=240, key="new_sla_resol"
    )

    if st.button("Create SLA Policy", key="btn_create_sla_policy"):
        if not new_name.strip():
            st.error("Policy name is required.")
        elif new_resol_min < new_resp_min:
            st.error("Resolution target must be >= response target.")
        else:
            created = create_sla_policy(
                name=new_name.strip(),
                priority=new_prio,
                category=new_cat.strip() or "general",
                response_time_minutes=int(new_resp_min),
                resolution_time_minutes=int(new_resol_min),
            )
            if created:
                st.success(f"Created policy '{new_name}'")
                st.rerun()
            else:
                st.error("Failed to create SLA policy.")


def _render_sla_manager():
    with st.sidebar.expander("SLA Policies & Compliance"):
        _render_sla_compliance_metrics()
        _render_sla_alerts_trigger()
        st.markdown("---")
        _render_sla_policy_list()
        st.markdown("---")
        _render_sla_policy_creator()


def _render_support_agents_and_workload():
    with st.sidebar.expander("👥 Support Agents & Workload"):
        st.markdown("#### Team Workload Analytics")
        workload = get_agent_workload_analytics()
        if workload:
            c1, c2, c3 = st.columns(3)
            c1.metric("Active Agents", workload.get("active_agents", 0))
            c2.metric("Assigned Sessions", workload.get("total_assigned_sessions", 0))
            c3.metric("Available Capacity", workload.get("total_available_capacity", 0))

            tier_counts = workload.get("tier_distribution", {})
            st.caption(
                f"**Tier Distribution:** T1: {tier_counts.get('tier_1', 0)} | "
                f"T2: {tier_counts.get('tier_2', 0)} | "
                f"T3: {tier_counts.get('tier_3', 0)}"
            )

        st.markdown("---")
        st.markdown("#### Agent Directory")
        agents = list_support_agents() or []
        if not agents:
            st.caption("No agents configured.")
        else:
            for ag in agents:
                status_dot = "🟢" if ag.get("is_active") else "⚪"
                tier_badge = ag.get("tier", "tier_1").upper()
                max_chats = ag.get("max_concurrent_chats", 5)
                st.markdown(
                    f"**{status_dot} {ag.get('name')}** (`{ag.get('agent_id')}`)\n"
                    f"- {tier_badge} | {ag.get('department')} | Max: {max_chats} chats"
                )
                toggle_btn_label = "Deactivate" if ag.get("is_active") else "Activate"
                agent_id_str = str(ag.get("agent_id") or "")
                if agent_id_str and st.button(
                    f"{toggle_btn_label} {ag.get('name')}",
                    key=f"btn_toggle_agent_{agent_id_str}",
                ):
                    new_active = not ag.get("is_active")
                    update_support_agent(agent_id_str, is_active=new_active)
                    st.rerun()

        st.markdown("---")
        st.markdown("#### Add Support Agent")
        new_ag_id = st.text_input("Agent ID", placeholder="agent_alex", key="new_agent_id")
        new_ag_name = st.text_input("Full Name", placeholder="Alex Smith", key="new_agent_name")
        new_ag_email = st.text_input("Email", placeholder="alex@example.com", key="new_agent_email")
        new_ag_tier = st.selectbox(
            "Agent Tier",
            options=AGENT_TIER_OPTIONS,
            format_func=lambda t: AGENT_TIER_LABELS.get(t, t),
            key="new_agent_tier",
        )
        new_ag_dept = st.text_input("Department", value="Customer Care", key="new_agent_dept")

        if st.button("Add Support Agent", key="btn_create_support_agent"):
            if not new_ag_id.strip() or not new_ag_name.strip() or not new_ag_email.strip():
                st.error("Agent ID, Name, and Email are required.")
            else:
                created = create_support_agent(
                    agent_id=new_ag_id.strip(),
                    name=new_ag_name.strip(),
                    email=new_ag_email.strip(),
                    tier=new_ag_tier,
                    department=new_ag_dept.strip() or "Customer Care",
                )
                if created:
                    st.success(f"Agent '{new_ag_name}' created successfully!")
                    st.rerun()
                else:
                    st.error("Failed to create agent. Check ID or connection.")


REVIEW_STATUS_OPTIONS = ["pending_review", "reviewed", "followup_required", "archived"]


def _render_csat_and_agent_scorecards():
    with st.sidebar.expander("⭐ CSAT Queue & Agent Scorecards"):
        st.markdown("#### Multi-Criteria CSAT Summary")
        csat_sum = get_csat_summary()
        if csat_sum:
            c1, c2, c3 = st.columns(3)
            c1.metric("Avg CSAT", f"{csat_sum.get('avg_csat_score', 0.0):.2f} ★")
            c2.metric("Pending Review", csat_sum.get("pending_review_count", 0))
            c3.metric("Follow-up", csat_sum.get("followup_required_count", 0))

            res_avg = csat_sum.get("avg_resolution_score")
            help_avg = csat_sum.get("avg_helpfulness_score")
            speed_avg = csat_sum.get("avg_speed_score")
            if res_avg is not None or help_avg is not None or speed_avg is not None:
                st.caption(
                    f"**Criteria:** Resolution: {res_avg or '-'} | "
                    f"Helpfulness: {help_avg or '-'} | Speed: {speed_avg or '-'}"
                )

        st.markdown("---")
        st.markdown("#### Agent Performance Scorecards")
        cards_resp = get_agent_scorecards() or {}
        scorecards = cards_resp.get("scorecards", [])
        if not scorecards:
            st.caption("No agent CSAT scorecards recorded yet.")
        else:
            for card in scorecards:
                ag_id = card.get("agent_id", "unassigned")
                tier = card.get("tier", "tier_1").upper()
                avg_score = card.get("avg_csat_score", 0.0)
                sat_rate = card.get("satisfaction_rate", 0.0)
                tot_ratings = card.get("total_ratings", 0)
                st.markdown(
                    f"**`{ag_id}`** ({tier}) — **{avg_score:.2f} ★** "
                    f"({sat_rate:.1f}% sat, {tot_ratings} ratings)"
                )

        st.markdown("---")
        st.markdown("#### Operator Feedback Review Queue")
        status_filter = st.selectbox(
            "Filter Queue Status",
            options=["All", *REVIEW_STATUS_OPTIONS],
            key="csat_queue_status_filter",
        )
        q_status = None if status_filter == "All" else status_filter
        queue_data = list_feedback_review_queue(review_status=q_status, limit=15) or {}
        q_items = queue_data.get("items", [])
        if not q_items:
            st.caption("No feedback items in queue matching filter.")
        else:
            for q_item in q_items:
                fid = q_item["id"]
                sid = q_item.get("session_id", "")[:8]
                score_val = q_item.get("score") or ("5" if q_item.get("rating") == 1 else "1")
                cur_rev_status = q_item.get("review_status", "pending_review")
                assigned = q_item.get("assigned_agent") or "unassigned"
                comment_val = q_item.get("comment") or "*(no comment)*"
                st.markdown(
                    f"**#{fid} · `{sid}` · {score_val}★** [{cur_rev_status}] "
                    f"(Agent: `{assigned}`)\n> {comment_val}"
                )
                new_rev_status = st.selectbox(
                    f"Update Status #{fid}",
                    options=REVIEW_STATUS_OPTIONS,
                    index=(
                        REVIEW_STATUS_OPTIONS.index(cur_rev_status)
                        if cur_rev_status in REVIEW_STATUS_OPTIONS
                        else 0
                    ),
                    key=f"rev_status_sel_{fid}",
                )
                rev_notes = st.text_input(
                    f"Reviewer Notes #{fid}",
                    value=q_item.get("reviewer_notes") or "",
                    key=f"rev_notes_in_{fid}",
                )
                if st.button(f"Save Review #{fid}", key=f"btn_save_rev_{fid}") and (
                    update_feedback_review(
                        fid,
                        review_status=new_rev_status,
                        reviewer_notes=rev_notes,
                    )
                ):
                    st.success(f"Feedback #{fid} review updated!")
                    st.rerun()


def _render_knowledge_studio_kpis(analytics):
    if not analytics:
        return
    col1, col2 = st.columns(2)
    col1.metric("Total Gaps", analytics.get("total_gaps", 0))
    col2.metric("Resolution Rate", f"{analytics.get('gap_resolution_rate', 0.0)}%")
    col3, col4 = st.columns(2)
    col3.metric("Published Articles", analytics.get("published_articles_count", 0))
    col4.metric("Est. Deflections", analytics.get("estimated_deflected_queries", 0))
    st.markdown("---")


def _render_knowledge_gaps_queue():
    st.markdown("#### 🚨 Knowledge Gaps Queue")
    gaps, _ = list_knowledge_gaps(limit=20)
    if not gaps:
        st.caption("No knowledge gaps logged.")
        return
    for gap in gaps:
        gid = gap["id"]
        st.markdown(
            f"**#{gid}: {gap['query']}**  \n"
            f"Category: `{gap.get('category')}` | Priority: `{gap.get('priority')}` | "
            f"Hits: `{gap.get('frequency', 1)}` | Status: `{gap.get('status')}`"
        )
        if gap.get("status") == "open" and st.button(
            f"Dismiss Gap #{gid}", key=f"btn_dismiss_gap_{gid}"
        ):
            update_knowledge_gap(gid, status="dismissed")
            st.rerun()
        st.markdown("---")


def _render_knowledge_articles_publisher():
    st.markdown("#### 📝 Knowledge Articles & Publisher")
    articles, _ = list_knowledge_articles(limit=20)
    if not articles:
        st.caption("No knowledge articles in studio.")
        return
    for art in articles:
        aid = art["id"]
        status_badge = "🟢 Published" if art.get("status") == "published" else "🟡 Draft"
        st.markdown(
            f"**#{aid}: {art['title']}** [{status_badge}]  \n"
            f"Category: `{art.get('category')}` | Author: `{art.get('author')}`"
        )
        if art.get("status") == "draft":
            target_col = st.text_input(
                f"Target Collection #{aid}",
                value="default",
                key=f"pub_col_{aid}",
            )
            if st.button(f"🚀 Publish to RAG #{aid}", key=f"btn_pub_art_{aid}"):
                with st.spinner("Publishing to vector knowledge base..."):
                    pub_res = publish_knowledge_article(aid, collection=target_col)
                    if pub_res:
                        st.success(f"Article #{aid} published to '{target_col}'!")
                        st.rerun()
        st.markdown("---")


def _render_session_incident_widget(selected: str, tenant: dict):  # noqa: PLR0912, PLR0915
    """Render 1-click violation notices and resident appeal actions for active session resident."""
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    try:
        notices_resp = list_tenant_violation_notices_api(tenant_id)
        notices = notices_resp.get("items", []) if notices_resp else []
        active_notices = [
            n for n in notices if n.get("status") in ("issued", "escalated", "appealed")
        ]

        if active_notices:
            st.sidebar.markdown("**🚨 Community Violations:**")
            for n in active_notices[:2]:
                ntype = str(n.get("notice_type", "warning")).replace("_", " ").title()
                vtype = str(n.get("violation_type", "violation")).replace("_", " ").title()
                deadline = str(n.get("cure_deadline", ""))[:10]
                stat = str(n.get("status", "issued")).upper()
                st.sidebar.warning(
                    f"**{ntype}:** {vtype} | Cure by: `{deadline}` | Status: **{stat}**"
                )

        with st.sidebar.expander("🚨 Violation Notice & Appeal Actions"):
            st.markdown("##### 📝 Issue Violation Notice")
            v_type = st.selectbox(
                "Violation Type",
                [
                    "noise_complaint",
                    "smoking_prohibited",
                    "pet_waste_violation",
                    "trash_disposal",
                    "unauthorized_occupant",
                    "common_area_damage",
                    "alteration_unapproved",
                    "parking_improper",
                    "safety_hazard",
                    "other",
                ],
                key=f"sess_vn_type_{selected}",
            )
            n_type = st.selectbox(
                "Notice Type",
                [
                    "courtesy_warning",
                    "first_notice_to_cure",
                    "second_notice_to_cure",
                    "fine_assessment",
                    "final_notice_to_vacate",
                ],
                key=f"sess_vn_noticetype_{selected}",
            )
            v_remedy = st.text_area(
                "Required Remedy Instructions*",
                placeholder="e.g. Keep volume below 55 dB during 10 PM quiet hours",
                key=f"sess_vn_remedy_{selected}",
            )
            v_days = st.number_input(
                "Cure Window (Days)",
                min_value=0,
                max_value=90,
                value=7,
                step=1,
                key=f"sess_vn_days_{selected}",
            )
            v_fine = st.number_input(
                "Fine Amount ($)",
                min_value=0.0,
                value=0.0,
                step=25.0,
                key=f"sess_vn_fine_{selected}",
            )

            if st.button("Issue Violation Notice", key=f"btn_sess_issue_vn_{selected}"):
                if not v_remedy.strip():
                    st.error("Remedy instructions are required.")
                else:
                    payload = {
                        "violation_type": v_type,
                        "notice_type": n_type,
                        "remedy_instructions": v_remedy.strip(),
                        "cure_days": int(v_days),
                        "fine_amount": float(v_fine),
                        "charge_to_ledger": float(v_fine) > 0,
                    }
                    res = session_issue_violation_notice_api(selected, payload)
                    if res and res.get("notice"):
                        num = res["notice"].get("notice_number")
                        st.success(f"Violation notice issued! Number: **{num}**")

            st.markdown("---")
            st.markdown("##### ⚖️ Submit Violation Appeal")
            if active_notices:
                notice_opts = {
                    n["id"]: f"{n.get('notice_number')} ({n.get('violation_type')})"
                    for n in active_notices
                }
                chosen_notice = st.selectbox(
                    "Select Notice to Appeal",
                    list(notice_opts.keys()),
                    format_func=lambda x: notice_opts[x],
                    key=f"sess_appeal_select_{selected}",
                )
                appeal_reason = st.text_area(
                    "Appeal Statement / Reason*",
                    placeholder="Explain why this notice should be reconsidered or waived",
                    key=f"sess_appeal_reason_{selected}",
                )
                if st.button("Submit Appeal", key=f"btn_sess_sub_appeal_{selected}"):
                    if not appeal_reason.strip():
                        st.error("Appeal reason is required.")
                    else:
                        apl_res = session_submit_violation_appeal_api(
                            selected,
                            {
                                "notice_id": chosen_notice,
                                "reason": appeal_reason.strip(),
                            },
                        )
                        if apl_res and apl_res.get("appeal"):
                            anum = apl_res["appeal"].get("appeal_number")
                            st.info(f"Appeal submitted! Tracking: **{anum}**")
            else:
                st.caption("No open violation notices on record.")
    except Exception as e:
        st.sidebar.caption(f"Incident actions temporarily unavailable: {e}")


def _render_incidents_directory_tab():
    """Render community incident reports log and intake form."""
    inc_resp = list_incidents_api()
    items = inc_resp.get("items", []) if inc_resp else []
    total = inc_resp.get("total", len(items)) if inc_resp else 0

    max_desc_len = 50
    st.caption(f"Showing **{len(items)}** of **{total}** community incident reports.")
    for inc in items[:6]:
        num = inc.get("incident_number")
        itype = str(inc.get("incident_type")).replace("_", " ").title()
        sev = str(inc.get("severity")).title()
        stat = str(inc.get("status")).upper()
        raw_desc = str(inc.get("description", ""))
        desc = (raw_desc[:47] + "...") if len(raw_desc) > max_desc_len else raw_desc
        st.markdown(f"- **{num}** ({itype} - {sev}) | Status: **{stat}** | `{desc}`")

    with st.expander("➕ Log Community Incident"):
        i_type = st.selectbox(
            "Incident Type",
            [
                "noise_complaint",
                "smoking_prohibited",
                "pet_waste_violation",
                "trash_disposal",
                "unauthorized_occupant",
                "common_area_damage",
                "alteration_unapproved",
                "parking_improper",
                "safety_hazard",
                "other",
            ],
            key="new_inc_type",
        )
        i_sev = st.selectbox("Severity", ["low", "medium", "high", "critical"], key="new_inc_sev")
        i_unit = st.text_input(
            "Unit ID (Optional)", placeholder="e.g. unit_101", key="new_inc_unit"
        )
        i_tenant = st.text_input(
            "Tenant ID (Optional)", placeholder="e.g. tenant_1", key="new_inc_tenant"
        )
        i_loc = st.text_input("Location", placeholder="e.g. 2nd Floor Courtyard", key="new_inc_loc")
        i_desc = st.text_area(
            "Incident Description*", placeholder="Describe what occurred", key="new_inc_desc"
        )

        if st.button("Submit Incident Report", key="btn_create_incident"):
            if not i_desc.strip():
                st.error("Incident description is required.")
            else:
                payload = {
                    "incident_type": i_type,
                    "severity": i_sev,
                    "unit_id": i_unit.strip() if i_unit.strip() else None,
                    "tenant_id": i_tenant.strip() if i_tenant.strip() else None,
                    "location": i_loc.strip() if i_loc.strip() else None,
                    "description": i_desc.strip(),
                }
                res = create_incident_api(payload)
                if res and res.get("incident"):
                    inc_num = res["incident"].get("incident_number")
                    st.success(f"Incident logged! Reference: **{inc_num}**")


def _render_violation_notices_tab():
    """Render formal violation notices and new notice form."""
    notices_resp = list_violation_notices_api()
    items = notices_resp.get("items", []) if notices_resp else []
    total = notices_resp.get("total", len(items)) if notices_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** violation notices.")
    for vn in items[:6]:
        num = vn.get("notice_number")
        vtype = str(vn.get("violation_type")).replace("_", " ").title()
        stat = str(vn.get("status")).upper()
        deadline = str(vn.get("cure_deadline", ""))[:10]
        fine = f"${vn.get('fine_amount', 0.0):,.2f}"
        st.markdown(
            f"- **{num}** ({vtype}) | Fine: `{fine}` | Deadline: `{deadline}` | Status: **{stat}**"
        )

    with st.expander("➕ Issue Formal Violation Notice"):
        vn_tenant = st.text_input("Tenant ID*", placeholder="e.g. tenant_1", key="man_vn_tenant")
        vn_unit = st.text_input("Unit ID*", placeholder="e.g. unit_101", key="man_vn_unit")
        vn_type = st.selectbox(
            "Violation Type",
            [
                "noise_complaint",
                "smoking_prohibited",
                "pet_waste_violation",
                "trash_disposal",
                "unauthorized_occupant",
                "common_area_damage",
                "alteration_unapproved",
                "parking_improper",
                "safety_hazard",
            ],
            key="man_vn_type",
        )
        vn_notice = st.selectbox(
            "Notice Type",
            [
                "courtesy_warning",
                "first_notice_to_cure",
                "second_notice_to_cure",
                "fine_assessment",
                "final_notice_to_vacate",
            ],
            key="man_vn_noticetype",
        )
        vn_remedy = st.text_area(
            "Remedy Instructions*", placeholder="Actions required to cure", key="man_vn_remedy"
        )
        vn_days = st.number_input(
            "Cure Window (Days)", min_value=0, max_value=90, value=7, step=1, key="man_vn_days"
        )
        vn_fine = st.number_input(
            "Fine Amount ($)", min_value=0.0, value=0.0, step=25.0, key="man_vn_fine"
        )

        if st.button("Issue Notice", key="btn_man_issue_vn"):
            if not vn_tenant.strip() or not vn_unit.strip() or not vn_remedy.strip():
                st.error("Tenant ID, Unit ID, and Remedy Instructions are required.")
            else:
                payload = {
                    "tenant_id": vn_tenant.strip(),
                    "unit_id": vn_unit.strip(),
                    "violation_type": vn_type,
                    "notice_type": vn_notice,
                    "remedy_instructions": vn_remedy.strip(),
                    "cure_days": int(vn_days),
                    "fine_amount": float(vn_fine),
                    "charge_to_ledger": float(vn_fine) > 0,
                }
                res = create_violation_notice_api(payload)
                if res and res.get("notice"):
                    vn_num = res["notice"].get("notice_number")
                    st.success(f"Violation notice issued! Number: **{vn_num}**")


def _render_violation_appeals_tab():
    """Render resident appeals and manager adjudication decisions."""
    appeals_resp = list_violation_appeals_api()
    items = appeals_resp.get("items", []) if appeals_resp else []
    total = appeals_resp.get("total", len(items)) if appeals_resp else 0

    max_reason_len = 60
    st.caption(f"Showing **{len(items)}** of **{total}** resident violation appeals.")
    for a in items[:6]:
        num = a.get("appeal_number")
        stat = str(a.get("status")).upper()
        raw_reason = str(a.get("reason", ""))
        reason = (raw_reason[:57] + "...") if len(raw_reason) > max_reason_len else raw_reason
        nid = a.get("notice_id")
        st.markdown(f"- **{num}** (Notice: `{nid}`) | Status: **{stat}** | `{reason}`")

    with st.expander("⚖️ Adjudicate Violation Appeal"):
        a_id = st.text_input(
            "Appeal ID / Tracking Number*", placeholder="e.g. appeal_1", key="adj_appeal_id"
        )
        a_decision = st.selectbox(
            "Decision Outcome",
            ["under_review", "waived", "upheld", "reduced"],
            key="adj_decision",
        )
        a_reviewer = st.text_input("Reviewer Name", value="Property Manager", key="adj_reviewer")
        a_adj_fine = st.number_input(
            "Adjusted Fine ($)", min_value=0.0, value=0.0, step=25.0, key="adj_fine"
        )
        a_notes = st.text_area(
            "Decision Notes", placeholder="Explanation of appeal ruling", key="adj_notes"
        )

        if st.button("Save Appeal Decision", key="btn_save_appeal_decision"):
            if not a_id.strip():
                st.error("Appeal ID is required.")
            else:
                payload = {
                    "status": a_decision,
                    "reviewed_by": a_reviewer.strip() if a_reviewer.strip() else None,
                    "decision_notes": a_notes.strip() if a_notes.strip() else None,
                    "adjusted_fine_amount": float(a_adj_fine) if a_decision == "reduced" else None,
                }
                res = update_violation_appeal_api(a_id.strip(), payload)
                if res and res.get("appeal"):
                    st.success("Appeal decision recorded successfully!")


def _render_incident_kpis_tab():
    """Render portfolio compliance and community incident KPIs."""
    metrics = get_incident_metrics_api()
    if not metrics:
        st.info("No incident compliance metrics available.")
        return

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Incidents", metrics.get("total_incidents", 0))
        st.metric("Active Incidents", metrics.get("active_incidents", 0))
        st.metric("Total Violations", metrics.get("total_violations", 0))
        st.metric("Open Violations", metrics.get("open_violations", 0))
    with col2:
        st.metric("Cured Violations", metrics.get("cured_violations", 0))
        st.metric("Total Fines", f"${metrics.get('total_fines_assessed', 0.0):,.2f}")
        st.metric("Total Appeals", metrics.get("total_appeals", 0))
        st.metric("Pending Appeals", metrics.get("pending_appeals", 0))


def _render_incidents_violations_board():
    """Render resident incidents, community violations, and appeals expander in sidebar."""
    with st.sidebar.expander("🚨 Incidents and Community Violations"):
        try:
            views = [
                "Incidents Directory",
                "Violation Notices",
                "Resident Appeals",
                "Compliance KPIs",
            ]
            v_tab = st.radio(
                "Compliance View",
                views,
                horizontal=True,
                key="incidents_board_tab_radio",
            )
            if v_tab == "Incidents Directory":
                _render_incidents_directory_tab()
            elif v_tab == "Violation Notices":
                _render_violation_notices_tab()
            elif v_tab == "Resident Appeals":
                _render_violation_appeals_tab()
            else:
                _render_incident_kpis_tab()
        except Exception as e:
            st.caption(f"Incidents panel temporarily unavailable: {e}")


def _render_knowledge_studio():
    with st.sidebar.expander("📚 Knowledge Gaps & Article Studio"):
        analytics = get_knowledge_analytics()
        _render_knowledge_studio_kpis(analytics)

        if st.button("🔍 Scan Sessions for Gaps", key="btn_scan_kb_gaps"):
            with st.spinner("Scanning support sessions..."):
                scan_res = scan_knowledge_gaps()
                if scan_res:
                    st.success(
                        f"Scan complete: {scan_res.get('total_gaps_identified', 0)} "
                        f"gaps found across {scan_res.get('scanned_sessions_count', 0)} sessions."
                    )
                    st.rerun()

        _render_knowledge_gaps_queue()
        _render_knowledge_articles_publisher()


def _render_tenants_tab():
    t_search = st.text_input(
        "Search Tenants", key="t_search_input", placeholder="Name, email, phone"
    )
    t_status = st.selectbox(
        "Status",
        ["All", "active", "past_due", "evicted", "former"],
        key="t_status_select",
    )
    status_filter = None if t_status == "All" else t_status
    tenants_resp = list_tenants(search=t_search, status=status_filter, limit=50)
    tenants = tenants_resp.get("items", []) if tenants_resp else []
    total = tenants_resp.get("total", 0) if tenants_resp else 0
    st.caption(f"Showing {len(tenants)} of {total} tenant(s)")

    for t in tenants[:10]:
        t_id = t["id"]
        full_name = f"{t['first_name']} {t['last_name']}"
        with st.expander(f"👤 {full_name} ({t.get('unit_id', 'No Unit')})"):
            st.caption(f"ID: `{t_id}` | Status: `{t.get('status')}`")
            st.caption(f"📧 {t.get('email')} | 📞 {t.get('phone')}")
            st.caption(f"Lease: {t.get('lease_start')} - {t.get('lease_end')}")
            rent_amount = t.get("monthly_rent", 0)
            bal_amount = t.get("balance_due", 0)
            st.caption(f"Rent: ${rent_amount:,.2f} | Balance: ${bal_amount:,.2f}")
            if st.button("Delete Tenant", key=f"btn_del_tenant_{t_id}") and delete_tenant(t_id):
                st.success(f"Deleted tenant {t_id}")
                st.rerun()

    with st.expander("➕ Register New Tenant"):
        new_id = st.text_input("Tenant ID", key="new_t_id", placeholder="e.g. tenant_401")
        col_n1, col_n2 = st.columns(2)
        new_first = col_n1.text_input("First Name", key="new_t_first")
        new_last = col_n2.text_input("Last Name", key="new_t_last")
        col_c1, col_c2 = st.columns(2)
        new_email = col_c1.text_input("Email", key="new_t_email")
        new_phone = col_c2.text_input("Phone", key="new_t_phone")
        new_unit = st.text_input("Unit ID", key="new_t_unit", placeholder="e.g. unit_101")
        col_l1, col_l2 = st.columns(2)
        new_start = col_l1.text_input("Lease Start", value="2026-01-01", key="new_t_start")
        new_end = col_l2.text_input("Lease End", value="2026-12-31", key="new_t_end")
        col_f1, col_f2 = st.columns(2)
        new_rent = col_f1.number_input(
            "Monthly Rent", min_value=0.0, value=1500.0, step=50.0, key="new_t_rent"
        )
        new_bal = col_f2.number_input("Balance Due", value=0.0, step=50.0, key="new_t_bal")
        if st.button("Save Tenant", key="btn_save_tenant"):
            if new_id and new_first and new_last and new_email and new_phone:
                payload = {
                    "id": new_id,
                    "first_name": new_first,
                    "last_name": new_last,
                    "email": new_email,
                    "phone": new_phone,
                    "unit_id": new_unit.strip() if new_unit.strip() else None,
                    "lease_start": new_start,
                    "lease_end": new_end,
                    "monthly_rent": float(new_rent),
                    "balance_due": float(new_bal),
                    "status": "active",
                }
                res = create_tenant(payload)
                if res:
                    st.success(f"Tenant {new_id} registered!")
                    st.rerun()
            else:
                st.warning("Please fill in all required tenant fields.")


def _render_units_tab():
    u_search = st.text_input(
        "Search Units", key="u_search_input", placeholder="Unit #, building, property"
    )
    units_resp = list_units(search=u_search, limit=50)
    units = units_resp.get("items", []) if units_resp else []
    total = units_resp.get("total", 0) if units_resp else 0
    st.caption(f"Showing {len(units)} of {total} unit(s)")

    for u in units[:10]:
        u_id = u["id"]
        with st.expander(f"🚪 Unit {u.get('unit_number')} ({u.get('property_name')})"):
            bldg_name = u.get("building_name", "N/A")
            floor_val = u.get("floor", 1)
            st.caption(f"ID: `{u_id}` | Bldg: {bldg_name} | Floor: {floor_val}")
            u_addr_full = (
                f"{u.get('address')}, {u.get('city')}, {u.get('state')} {u.get('zip_code')}"
            )
            st.caption(f"Address: {u_addr_full}")
            u_rent_amount = u.get("monthly_rent", 0)
            u_spot = u.get("parking_spot", "N/A")
            st.caption(f"Rent: ${u_rent_amount:,.2f} | Parking: {u_spot}")
            if st.button("Delete Unit", key=f"btn_del_unit_{u_id}") and delete_unit(u_id):
                st.success(f"Deleted unit {u_id}")
                st.rerun()

    with st.expander("➕ Add Property Unit"):
        unit_id = st.text_input("Unit ID", key="new_u_id", placeholder="e.g. unit_501")
        col_p1, col_p2 = st.columns(2)
        prop_name = col_p1.text_input("Property Name", value="Sunset Heights", key="new_u_prop")
        unit_num = col_p2.text_input("Unit Number", placeholder="501", key="new_u_num")
        u_addr = st.text_input("Street Address", value="100 Main St", key="new_u_addr")
        col_c1, col_c2, col_c3 = st.columns(3)
        u_city = col_c1.text_input("City", value="Austin", key="new_u_city")
        u_state = col_c2.text_input("State", value="TX", key="new_u_state")
        u_zip = col_c3.text_input("Zip Code", value="78701", key="new_u_zip")
        col_b1, col_b2 = st.columns(2)
        bldg = col_b1.text_input("Building", key="new_u_bldg")
        floor_num = col_b2.number_input("Floor", min_value=1, value=1, step=1, key="new_u_floor")
        u_rent = st.number_input(
            "Monthly Rent", min_value=0.0, value=1800.0, step=50.0, key="new_u_rent"
        )
        if st.button("Save Unit", key="btn_save_unit"):
            if unit_id and prop_name and unit_num and u_addr and u_city and u_state and u_zip:
                payload = {
                    "id": unit_id,
                    "property_name": prop_name,
                    "unit_number": unit_num,
                    "address": u_addr,
                    "city": u_city,
                    "state": u_state,
                    "zip_code": u_zip,
                    "building_name": bldg,
                    "floor": int(floor_num),
                    "monthly_rent": float(u_rent),
                }
                res = create_unit(payload)
                if res:
                    st.success(f"Unit {unit_id} created!")
                    st.rerun()
            else:
                st.warning("Please fill in required unit fields.")


def _render_tenant_history_tab():
    tenants_resp = list_tenants(limit=100)
    tenants = tenants_resp.get("items", []) if tenants_resp else []
    if not tenants:
        st.caption("No tenants found.")
        return
    tenant_choices = [t["id"] for t in tenants]
    tenant_map = {t["id"]: f"{t['first_name']} {t['last_name']} ({t['id']})" for t in tenants}
    selected_t = st.selectbox(
        "Select Tenant",
        options=tenant_choices,
        format_func=lambda tid: tenant_map.get(tid, tid),
        key="hist_tenant_select",
    )
    if st.button("Fetch Support History", key="btn_fetch_t_history"):
        hist = get_tenant_support_history(selected_t)
        if hist:
            total_sess = hist.get("total_sessions", 0)
            st.markdown(f"**Total Linked Sessions:** `{total_sess}`")
            for s in hist.get("sessions", []):
                sid = s.get("session_id", "")
                st.markdown(f"**Session `{sid[:8]}`** - Status: `{s.get('status')}`")
                if s.get("summary"):
                    st.caption(f"Summary: {s['summary']}")
                if s.get("rating"):
                    st.caption(f"Rating: {'⭐' * s['rating']}")
                st.markdown("---")
        else:
            st.info("No support history found for this tenant.")


def _render_tenant_and_property_directory():
    with st.sidebar.expander("🏢 Tenant & Property Directory"):
        tab = st.radio(
            "Directory Section",
            ["Tenants", "Units", "Support History"],
            horizontal=True,
            key="tenant_dir_tab_radio",
        )
        if tab == "Tenants":
            _render_tenants_tab()
        elif tab == "Units":
            _render_units_tab()
        else:
            _render_tenant_history_tab()


def _render_work_order_dispatch_section(wo: dict, wo_id: str) -> None:
    """Render inline vendor dispatch or completion controls for a work order."""
    dispatches_resp = list_work_order_dispatches(wo_id)
    dispatches = dispatches_resp.get("items", []) if dispatches_resp else []
    active_dispatch = next((d for d in dispatches if d.get("status") == "dispatched"), None)

    if active_dispatch:
        assigned_label = wo.get("assigned_to") or "Vendor"
        agreed_cost_val = active_dispatch.get("agreed_cost") or 0.0
        st.caption(
            f"🚚 **Dispatched to {assigned_label}** "
            f"| Agreed: ${agreed_cost_val:.2f} "
            f"| Dispatch: `{active_dispatch['id']}`"
        )
        with st.expander(f"⭐ Complete Dispatch ({wo_id})"):
            fc1, fc2 = st.columns(2)
            f_cost = fc1.number_input(
                "Final Cost ($)",
                min_value=0.0,
                step=10.0,
                value=float(active_dispatch.get("agreed_cost") or 0.0),
                key=f"dsp_final_cost_{wo_id}",
            )
            f_rating = fc2.selectbox(
                "Rating (1-5)",
                [5, 4, 3, 2, 1],
                key=f"dsp_rating_{wo_id}",
            )
            f_notes = st.text_input("Resolution Notes", key=f"dsp_res_notes_{wo_id}")
            f_feedback = st.text_input("Vendor Feedback", key=f"dsp_feedback_{wo_id}")
            if st.button("Complete & Rate Job", key=f"btn_comp_dsp_{wo_id}"):
                c_payload = {
                    "final_cost": float(f_cost) if f_cost > 0 else None,
                    "rating": int(f_rating),
                    "resolution_notes": f_notes.strip(),
                    "feedback": f_feedback.strip(),
                }
                if complete_vendor_dispatch(active_dispatch["id"], c_payload):
                    st.success(
                        f"Dispatch {active_dispatch['id']} completed with rating {f_rating}⭐!"
                    )
                    st.rerun()
    elif wo["status"] not in ("completed", "cancelled"):
        with st.expander(f"🚚 Dispatch Vendor ({wo_id})"):
            v_resp = list_vendors(status="active", limit=50)
            v_items = v_resp.get("items", []) if v_resp else []
            if v_items:
                v_options = {
                    f"{v['name']} ({v.get('trade', 'general')}) - "
                    f"${v.get('hourly_rate', 0) or 0:.0f}/hr": v["id"]
                    for v in v_items
                }
                sel_label = st.selectbox(
                    "Select Active Vendor",
                    options=list(v_options.keys()),
                    key=f"dsp_sel_vnd_{wo_id}",
                )
                chosen_vid = v_options[sel_label]
                dc1, dc2 = st.columns(2)
                agreed = dc1.number_input(
                    "Agreed Cost ($)",
                    min_value=0.0,
                    step=25.0,
                    value=0.0,
                    key=f"dsp_agreed_{wo_id}",
                )
                s_date = dc2.text_input(
                    "Scheduled Date",
                    placeholder="YYYY-MM-DD",
                    key=f"dsp_date_{wo_id}",
                )
                if st.button("Dispatch Vendor", key=f"btn_dispatch_vnd_{wo_id}"):
                    d_payload = {
                        "vendor_id": chosen_vid,
                        "agreed_cost": float(agreed) if agreed > 0 else None,
                        "scheduled_date": s_date.strip() or None,
                    }
                    if dispatch_vendor_to_work_order(wo_id, d_payload):
                        st.success(f"Work order {wo_id} dispatched to vendor!")
                        st.rerun()
            else:
                st.info("No active vendors available in directory.")


def _render_work_orders_board_tab():
    f_col1, f_col2 = st.columns(2)
    s_filter = f_col1.selectbox(
        "Status",
        ["All", "submitted", "scheduled", "in_progress", "completed", "cancelled"],
        key="wo_filter_status",
    )
    p_filter = f_col2.selectbox(
        "Priority",
        ["All", "low", "medium", "high", "emergency"],
        key="wo_filter_prio",
    )
    search_query = st.text_input("Search issues...", key="wo_search_input")

    wos_resp = list_work_orders(
        status=None if s_filter == "All" else s_filter,
        priority=None if p_filter == "All" else p_filter,
        search=search_query.strip() or None,
        limit=30,
    )
    items = wos_resp.get("items", []) if wos_resp else []
    total_items = wos_resp.get("total", 0) if wos_resp else 0
    st.caption(f"Showing {len(items)} of {total_items} work order(s)")

    if not items:
        st.info("No work orders found matching the filter.")

    for wo in items:
        wo_id = wo["id"]
        prio_badge = (
            "🚨" if wo["priority"] == "emergency" else "⚡" if wo["priority"] == "high" else "🔧"
        )
        st.markdown(f"**{prio_badge} {wo['title']}** (`{wo_id}`)")
        st.caption(
            f"Unit: {wo['unit_id']} | Status: {wo['status']} | "
            f"Cat: {wo['category']} | Prio: {wo['priority']}"
        )
        if wo.get("description"):
            st.text(wo["description"][:120])

        _render_work_order_dispatch_section(wo, wo_id)

        b_col1, b_col2, b_col3 = st.columns(3)
        if wo["status"] not in ("in_progress", "completed") and b_col1.button(
            "▶️ Start", key=f"btn_start_wo_{wo_id}"
        ):
            update_work_order(wo_id, {"status": "in_progress"})
            st.rerun()
        if wo["status"] != "completed" and b_col2.button("✅ Done", key=f"btn_done_wo_{wo_id}"):
            update_work_order(wo_id, {"status": "completed"})
            st.rerun()
        if b_col3.button("🗑️ Del", key=f"btn_del_wo_{wo_id}") and delete_work_order(wo_id):
            st.success(f"Deleted {wo_id}")
            st.rerun()
        st.markdown("---")


def _render_create_work_order_tab():
    st.markdown("##### ➕ Create New Service Request")
    all_units = list_units(limit=100)
    unit_list = all_units.get("items", []) if all_units else []
    unit_opts = [u["id"] for u in unit_list] if unit_list else ["unit_101"]

    new_unit = st.selectbox("Property Unit", options=unit_opts, key="new_wo_unit")
    new_title = st.text_input("Title", key="new_wo_title", placeholder="e.g. AC unit buzzing")
    new_desc = st.text_area("Description", key="new_wo_desc")
    new_cat = st.selectbox(
        "Category",
        [
            "plumbing",
            "electrical",
            "hvac",
            "appliance",
            "pest_control",
            "structural",
            "general",
        ],
        key="new_wo_cat",
    )
    new_prio = st.selectbox(
        "Priority",
        ["low", "medium", "high", "emergency"],
        index=1,
        key="new_wo_prio",
    )
    new_perm = st.selectbox(
        "Permission to Enter",
        ["permission_granted", "call_first", "resident_must_be_present"],
        key="new_wo_perm",
    )
    new_assigned = st.text_input(
        "Assigned Staff", key="new_wo_assigned", placeholder="e.g. Bob HVAC"
    )
    new_est = st.number_input(
        "Estimated Cost ($)",
        min_value=0.0,
        step=25.0,
        value=0.0,
        key="new_wo_est",
    )

    if st.button("Save Work Order", key="btn_save_new_wo"):
        if not new_title.strip() or not new_desc.strip():
            st.warning("Please fill in title and description.")
        else:
            payload = {
                "unit_id": new_unit,
                "title": new_title.strip(),
                "description": new_desc.strip(),
                "category": new_cat,
                "priority": new_prio,
                "entry_permission": new_perm,
                "assigned_to": new_assigned.strip(),
                "estimated_cost": float(new_est) if new_est > 0 else None,
            }
            res = create_work_order(payload)
            if res:
                st.success(f"Work order created with ID: {res.get('work_order', {}).get('id', '')}")
                st.rerun()
            else:
                st.error("Failed to create work order.")


def _render_work_order_metrics_tab(metrics: dict):
    st.markdown("##### 📊 Maintenance Costs & Metrics")
    est_total = metrics.get("total_estimated_cost", 0.0)
    act_total = metrics.get("total_actual_cost", 0.0)
    mc1, mc2 = st.columns(2)
    mc1.metric("Est. Total Cost", f"${est_total:,.2f}")
    mc2.metric("Actual Total Cost", f"${act_total:,.2f}")

    st.markdown("**Status Breakdown:**")
    for st_name, count in (metrics.get("by_status") or {}).items():
        st.caption(f"- **{st_name}**: {count}")

    st.markdown("**Priority Breakdown:**")
    for pr_name, count in (metrics.get("by_priority") or {}).items():
        st.caption(f"- **{pr_name}**: {count}")


def _render_vendors_directory_tab():
    st.markdown("##### 🏢 Maintenance Vendor Directory")
    c1, c2 = st.columns(2)
    trade_filter = c1.selectbox(
        "Trade",
        [
            "All",
            "plumbing",
            "electrical",
            "hvac",
            "appliance",
            "pest_control",
            "structural",
            "general",
            "cleaning",
            "landscaping",
        ],
        key="vnd_filter_trade",
    )
    status_filter = c2.selectbox(
        "Status",
        ["All", "active", "inactive", "blacklisted"],
        key="vnd_filter_status",
    )
    search_query = st.text_input("Search vendors...", key="vnd_search_input")

    resp = list_vendors(
        trade=None if trade_filter == "All" else trade_filter,
        status=None if status_filter == "All" else status_filter,
        search=search_query.strip() or None,
        limit=50,
    )
    vendors_list = resp.get("items", []) if resp else []
    total = resp.get("total", len(vendors_list)) if resp else 0
    st.caption(f"Showing {len(vendors_list)} of {total} vendor(s)")

    if not vendors_list:
        st.info("No vendors found matching criteria.")

    trade_icons = {
        "plumbing": "🔧",
        "electrical": "⚡",
        "hvac": "❄️",
        "appliance": "🔌",
        "pest_control": "🐜",
        "structural": "🧱",
        "general": "🛠️",
        "cleaning": "🧹",
        "landscaping": "🌱",
    }
    status_icons = {"active": "🟢", "inactive": "🟡", "blacklisted": "⛔"}

    for v in vendors_list:
        vid = v["id"]
        vname = v["name"]
        trade = v.get("trade", "general")
        status = v.get("status", "active")
        icon = trade_icons.get(trade, "🛠️")
        s_icon = status_icons.get(status, "⚪")
        rate_str = f"${v['hourly_rate']:.2f}/hr" if v.get("hourly_rate") is not None else "Rate N/A"

        st.markdown(f"**{icon} {vname}** (`{vid}`) {s_icon}")
        st.caption(
            f"Trade: **{trade}** | Status: **{status}** | Rate: **{rate_str}** | "
            f"Contact: {v.get('contact_name') or 'N/A'} ({v.get('phone') or 'N/A'})"
        )
        if v.get("email"):
            st.caption(f"Email: {v['email']}")
        if v.get("notes"):
            st.text(v["notes"][:120])

        b1, b2 = st.columns(2)
        if status == "active":
            if b1.button("⏸️ Deactivate", key=f"btn_deact_vnd_{vid}"):
                update_vendor(vid, {"status": "inactive"})
                st.rerun()
        elif b1.button("▶️ Activate", key=f"btn_act_vnd_{vid}"):
            update_vendor(vid, {"status": "active"})
            st.rerun()

        if b2.button("🗑️ Delete", key=f"btn_del_vnd_{vid}") and delete_vendor(vid):
            st.success(f"Deleted vendor {vname}")
            st.rerun()
        st.markdown("---")


def _render_register_vendor_tab():
    st.markdown("##### ➕ Register New Contractor / Vendor")
    v_name = st.text_input(
        "Company / Contractor Name",
        key="new_vnd_name",
        placeholder="e.g. Acme Plumbing Pros",
    )
    v_trade = st.selectbox(
        "Trade Specialty",
        [
            "plumbing",
            "electrical",
            "hvac",
            "appliance",
            "pest_control",
            "structural",
            "general",
            "cleaning",
            "landscaping",
        ],
        key="new_vnd_trade",
    )
    col1, col2 = st.columns(2)
    v_contact = col1.text_input(
        "Contact Person", key="new_vnd_contact", placeholder="e.g. John Doe"
    )
    v_phone = col2.text_input("Phone Number", key="new_vnd_phone", placeholder="e.g. 555-0199")
    col3, col4 = st.columns(2)
    v_email = col3.text_input("Email", key="new_vnd_email", placeholder="e.g. service@acme.com")
    v_rate = col4.number_input(
        "Hourly Rate ($)", min_value=0.0, step=5.0, value=75.0, key="new_vnd_rate"
    )
    v_notes = st.text_area(
        "Notes / Credentials",
        key="new_vnd_notes",
        placeholder="e.g. Licensed, insured, 24/7 emergency availability",
    )

    if st.button("Register Vendor", key="btn_register_vendor"):
        if not v_name.strip():
            st.warning("Vendor name is required.")
        else:
            payload = {
                "name": v_name.strip(),
                "trade": v_trade,
                "contact_name": v_contact.strip(),
                "phone": v_phone.strip(),
                "email": v_email.strip(),
                "hourly_rate": float(v_rate) if v_rate > 0 else None,
                "notes": v_notes.strip(),
                "status": "active",
            }
            res = create_vendor(payload)
            if res:
                v_res = res.get("vendor", {})
                v_display = v_res.get("name", v_name)
                v_id_display = v_res.get("id", "")
                st.success(f"Vendor registered successfully: {v_display} ({v_id_display})")
                st.rerun()
            else:
                st.error("Failed to register vendor.")


def _render_vendor_performance_tab(metrics: dict | None = None):
    st.markdown("##### 📊 Vendor Performance & Spend")
    v_metrics = metrics if metrics is not None else (get_vendor_metrics() or {})
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Vendors", v_metrics.get("total_vendors", 0))
    c2.metric("Dispatches", v_metrics.get("total_dispatches", 0))
    comp_rate = v_metrics.get("completion_rate", 0.0) * 100
    c3.metric("Completion", f"{comp_rate:.1f}%")
    avg_r = v_metrics.get("average_rating")
    r_str = f"{avg_r:.1f}⭐" if avg_r is not None else "N/A"
    c4.metric("Avg Rating", r_str)

    spend_val = v_metrics.get("total_spend", 0.0)
    st.caption(f"**Total Portfolio Spend:** ${spend_val:,.2f}")

    vendors_perf = v_metrics.get("vendors", [])
    if vendors_perf:
        st.markdown("**Contractor Scorecards:**")
        for vp in vendors_perf:
            v_rate = (
                f"{vp['average_rating']:.1f}⭐" if vp.get("average_rating") is not None else "N/A"
            )
            v_spend = vp.get("total_spend", 0.0)
            st.markdown(
                f"- **{vp['name']}** ({vp.get('trade', 'general')}): "
                f"{vp.get('completed_jobs', 0)} jobs | {v_rate} | "
                f"${v_spend:,.2f} spent"
            )
    else:
        st.info("No vendor performance data recorded yet.")


def _render_maintenance_board():
    with st.sidebar.expander("🛠️ Maintenance & Work Orders"):
        metrics = get_work_order_metrics() or {}
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total", metrics.get("total_work_orders", 0))
        c2.metric("Open", metrics.get("open_work_orders", 0))
        c3.metric("In Progress", metrics.get("in_progress_work_orders", 0))
        c4.metric("Emergency", metrics.get("emergency_work_orders", 0))

        sub_tab = st.radio(
            "Board View",
            [
                "Work Orders",
                "Create Order",
                "Vendors",
                "Register Vendor",
                "Vendor KPIs",
                "Metrics & Costs",
            ],
            horizontal=True,
            key="wo_board_tab_radio",
        )

        if sub_tab == "Work Orders":
            _render_work_orders_board_tab()
        elif sub_tab == "Create Order":
            _render_create_work_order_tab()
        elif sub_tab == "Vendors":
            _render_vendors_directory_tab()
        elif sub_tab == "Register Vendor":
            _render_register_vendor_tab()
        elif sub_tab == "Vendor KPIs":
            _render_vendor_performance_tab()
        else:
            _render_work_order_metrics_tab(metrics)


def _render_billing_board():
    with st.sidebar.expander("💰 Billing & Rent Ledgers"):
        metrics = get_billing_metrics() or {}
        bc1, bc2, bc3, bc4 = st.columns(4)
        bc1.metric("Billed", f"${metrics.get('total_billed', 0.0):,.0f}")
        bc2.metric("Collected", f"${metrics.get('total_collected', 0.0):,.0f}")
        bc3.metric("Outstanding", f"${metrics.get('total_outstanding', 0.0):,.0f}")
        bc4.metric("Rate", f"{metrics.get('collection_rate', 0.0):.1f}%")

        b_tab = st.radio(
            "Billing Section",
            ["Transactions", "Record Payment", "Post Charge", "Financial KPIs"],
            horizontal=True,
            key="billing_board_tab_radio",
        )

        if b_tab == "Transactions":
            _render_billing_transactions_tab()
        elif b_tab == "Record Payment":
            _render_record_payment_tab()
        elif b_tab == "Post Charge":
            _render_post_charge_tab()
        else:
            _render_billing_metrics_tab(metrics)


def _render_billing_transactions_tab():
    c_f1, c_f2 = st.columns(2)
    stat_filter = c_f1.selectbox(
        "Status Filter",
        ["All", "posted", "pending", "paid", "overdue", "waived", "refunded"],
        key="tx_filter_status",
    )
    type_filter = c_f2.selectbox(
        "Type Filter",
        [
            "All",
            "rent",
            "security_deposit",
            "late_fee",
            "utility",
            "parking_fee",
            "pet_rent",
            "maintenance_charge",
            "payment",
            "credit_refund",
        ],
        key="tx_filter_type",
    )
    s_filter_val = None if stat_filter == "All" else stat_filter
    t_filter_val = None if type_filter == "All" else type_filter

    tx_resp = list_billing_transactions(
        status=s_filter_val, transaction_type=t_filter_val, limit=25
    )
    items = tx_resp.get("items", []) if tx_resp else []
    total = tx_resp.get("total", 0) if tx_resp else 0
    st.caption(f"Showing {len(items)} of {total} transaction(s)")

    for tx in items:
        tx_id = tx["id"]
        status_emoji = (
            "🟢"
            if tx.get("status") == "paid"
            else ("🔴" if tx.get("status") == "overdue" else "🟡")
        )
        t_type = tx.get("transaction_type", "charge").upper()
        amt = tx.get("amount", 0.0)
        due = tx.get("due_date") or "N/A"

        with st.expander(f"{status_emoji} #{tx_id}: {t_type} - ${amt:,.2f} ({tx.get('status')})"):
            st.caption(f"**Description:** {tx.get('description')}")
            st.caption(f"**Tenant:** `{tx.get('tenant_id')}` | **Unit:** `{tx.get('unit_id')}`")
            st.caption(f"**Due Date:** {due}")
            if tx.get("paid_at"):
                paid_str = tx["paid_at"][:19].replace("T", " ")
                method_str = tx.get("payment_method", "")
                st.caption(f"**Paid At:** {paid_str} via {method_str}")
            if tx.get("reference_number"):
                st.caption(f"**Ref:** `{tx['reference_number']}`")
            if tx.get("notes"):
                st.caption(f"**Notes:** {tx['notes']}")

            tc1, tc2, tc3 = st.columns(3)
            if tx.get("status") != "paid" and tc1.button("Mark Paid", key=f"btn_pay_tx_{tx_id}"):
                update_billing_transaction(tx_id, {"status": "paid"})
                st.success(f"Transaction {tx_id} marked as paid.")
                st.rerun()
            if tx.get("status") != "waived" and tc2.button("Waive", key=f"btn_waive_tx_{tx_id}"):
                update_billing_transaction(tx_id, {"status": "waived"})
                st.info(f"Transaction {tx_id} waived.")
                st.rerun()
            if tc3.button("Delete", key=f"btn_del_tx_{tx_id}"):
                delete_billing_transaction(tx_id)
                st.warning(f"Transaction {tx_id} deleted.")
                st.rerun()


def _render_record_payment_tab():
    st.markdown("##### 💳 Record Resident Payment")
    tenants_resp = list_tenants(limit=100)
    tenants_list = tenants_resp.get("items", []) if tenants_resp else []
    if not tenants_list:
        st.caption("No tenants registered.")
        return

    tenant_map = {
        t["id"]: f"{t['first_name']} {t['last_name']} (Bal: ${t.get('balance_due', 0):,.2f})"
        for t in tenants_list
    }
    chosen_tid = st.selectbox(
        "Resident Account",
        options=list(tenant_map.keys()),
        format_func=lambda x: tenant_map.get(x, x),
        key="pay_board_tenant_select",
    )
    sel_tenant: dict[str, Any] = next((t for t in tenants_list if t["id"] == chosen_tid), {})
    default_amt = max(
        1.0, float(sel_tenant.get("balance_due") or sel_tenant.get("monthly_rent", 1000.0))
    )

    c_p1, c_p2 = st.columns(2)
    pay_amt = c_p1.number_input(
        "Payment Amount ($)", min_value=1.0, value=default_amt, step=50.0, key="pay_board_amt"
    )
    pay_meth = c_p2.selectbox(
        "Method",
        [
            "online_portal",
            "ach",
            "credit_card",
            "debit_card",
            "check",
            "cashier_check",
            "money_order",
        ],
        key="pay_board_meth",
    )
    pay_ref = st.text_input(
        "Reference Number / Check #", placeholder="e.g. ACH-44122", key="pay_board_ref"
    )
    pay_memo = st.text_input("Payment Memo", value="Monthly Rent Payment", key="pay_board_memo")

    if st.button("Process Payment", key="btn_board_process_payment"):
        with st.spinner("Recording payment..."):
            payload = {
                "amount": float(pay_amt),
                "payment_method": pay_meth,
                "reference_number": pay_ref.strip(),
                "description": pay_memo.strip(),
            }
            res = record_tenant_payment(chosen_tid, payload)
            if res:
                new_bal = res.get("new_balance", 0.0)
                st.success(f"Payment of ${pay_amt:,.2f} recorded! New balance: ${new_bal:,.2f}")
                st.rerun()
            else:
                st.error("Failed to process payment.")


def _render_post_charge_tab():
    st.markdown("##### 📝 Post Charge / Assessment")
    tenants_resp = list_tenants(limit=100)
    tenants_list = tenants_resp.get("items", []) if tenants_resp else []
    if not tenants_list:
        st.caption("No tenants registered.")
        return

    tenant_map = {
        t["id"]: f"{t['first_name']} {t['last_name']} (Unit: {t.get('unit_id', 'None')})"
        for t in tenants_list
    }
    chosen_tid = st.selectbox(
        "Target Resident",
        options=list(tenant_map.keys()),
        format_func=lambda x: tenant_map.get(x, x),
        key="charge_board_tenant_select",
    )
    sel_tenant: dict[str, Any] = next((t for t in tenants_list if t["id"] == chosen_tid), {})
    sel_unit = sel_tenant.get("unit_id") or "unit_101"

    c_c1, c_c2 = st.columns(2)
    chg_type = c_c1.selectbox(
        "Charge Type",
        [
            "rent",
            "security_deposit",
            "late_fee",
            "utility",
            "parking_fee",
            "pet_rent",
            "maintenance_charge",
        ],
        key="charge_board_type",
    )
    chg_amt = c_c2.number_input(
        "Amount ($)", min_value=1.0, value=50.0, step=10.0, key="charge_board_amt"
    )
    chg_desc = st.text_input(
        "Description",
        placeholder="e.g. Utility Assessment - Water & Sewer",
        key="charge_board_desc",
    )
    chg_due = st.text_input("Due Date (YYYY-MM-DD)", value="2026-11-01", key="charge_board_due")

    if st.button("Post Charge to Ledger", key="btn_board_post_charge"):
        if not chg_desc.strip():
            st.error("Charge description is required.")
        else:
            with st.spinner("Posting transaction to ledger..."):
                payload = {
                    "tenant_id": chosen_tid,
                    "unit_id": sel_unit,
                    "description": chg_desc.strip(),
                    "amount": float(chg_amt),
                    "transaction_type": chg_type,
                    "status": "posted",
                    "due_date": chg_due.strip(),
                }
                res = create_billing_transaction(payload)
                if res:
                    st.success(f"Charge of ${chg_amt:,.2f} posted to tenant {chosen_tid}!")
                    st.rerun()
                else:
                    st.error("Failed to post charge.")


def _render_billing_metrics_tab(metrics: dict):
    st.markdown("##### 📈 Portfolio Financial Health")
    c1, c2 = st.columns(2)
    c1.metric("Overdue Invoices", metrics.get("overdue_transactions_count", 0))
    c2.metric("Delinquent Tenants", metrics.get("overdue_tenants_count", 0))

    st.markdown("**Revenue by Transaction Type:**")
    for t_name, count in (metrics.get("by_type") or {}).items():
        st.caption(f"- **{t_name.title()}**: {count} transaction(s)")

    st.markdown("**Transaction Status Breakdown:**")
    for s_name, count in (metrics.get("by_status") or {}).items():
        st.caption(f"- **{s_name.title()}**: {count}")


def _render_lease_renewals_board():  # noqa: PLR0912, PLR0915
    with st.sidebar.expander("📝 Lease Renewals & Documents"):
        lr_tab = st.radio(
            "Renewal Section",
            ["Offers", "New Offer", "Portfolio Metrics"],
            horizontal=True,
            key="lr_board_tab_radio",
        )

        if lr_tab == "Offers":
            col_f1, col_f2 = st.columns(2)
            status_filter = col_f1.selectbox(
                "Filter Status",
                ["All", "draft", "offered", "accepted", "signed", "declined", "expired"],
                key="lr_status_filter",
            )
            term_filter = col_f2.selectbox(
                "Filter Term",
                ["All", "6 mos", "12 mos", "18 mos", "24 mos"],
                key="lr_term_filter",
            )

            status_param = None if status_filter == "All" else status_filter
            renewals_resp = list_lease_renewals(status=status_param, limit=50)
            renewals = renewals_resp.get("items", []) if renewals_resp else []

            if term_filter != "All":
                selected_term = int(term_filter.split()[0])
                renewals = [r for r in renewals if r.get("term_months") == selected_term]

            if not renewals:
                st.info("No lease renewal agreements match the current filter.")
            else:
                st.caption(f"Showing **{len(renewals)}** renewal agreement(s)")
                for r in renewals:
                    status = r.get("status", "draft")
                    status_emoji = {
                        "offered": "📄",
                        "signed": "✅",
                        "accepted": "👍",
                        "draft": "📝",
                        "declined": "❌",
                        "expired": "⌛",
                    }.get(status, "📄")

                    with st.container():
                        st.markdown(
                            f"**{status_emoji} {r.get('id')} — "
                            f"{r.get('tenant_id')} (Unit: {r.get('unit_id')})**"
                        )
                        diff = r.get("proposed_rent", 0.0) - r.get("current_rent", 0.0)
                        diff_str = f"+${diff:,.2f}" if diff >= 0 else f"-${abs(diff):,.2f}"
                        st.caption(
                            f"**Rent:** ${r.get('current_rent', 0):,.2f} ➔ "
                            f"**${r.get('proposed_rent', 0):,.2f}** ({diff_str}) | "
                            f"**Term:** {r.get('term_months')}m | **Status:** `{status}`"
                        )
                        st.caption(
                            f"Dates: {r.get('start_date')} to {r.get('end_date')} | "
                            f"Expires: {r.get('expires_at', '')[:10]}"
                        )

                        action_c1, action_c2, action_c3 = st.columns(3)
                        # Publish to RAG
                        if action_c1.button("📚 Index RAG", key=f"btn_pub_rag_{r.get('id')}"):
                            with st.spinner("Publishing to vector store..."):
                                pub_res = publish_lease_renewal_document(r.get("id"))
                                if pub_res:
                                    st.success("Indexed in RAG store!")
                                else:
                                    st.error("Failed to index.")

                        # E-Sign if offered or accepted
                        if status in ("offered", "accepted") and action_c2.button(
                            "✍️ E-Sign", key=f"btn_sign_table_{r.get('id')}"
                        ):
                            sign_res = sign_lease_renewal(
                                r["id"],
                                {
                                    "signature_name": "Resident E-Sign",
                                    "signature_ip": "127.0.0.1",
                                    "notes": "Signed via Lease Renewals management board",
                                },
                            )
                            if sign_res:
                                st.success(f"Renewal {r.get('id')} digitally executed!")
                                st.rerun()

                        # Delete
                        if action_c3.button(
                            "🗑️", key=f"btn_del_lr_{r.get('id')}"
                        ) and delete_lease_renewal(r["id"]):
                            st.success("Renewal deleted.")
                            st.rerun()

                        st.divider()

        elif lr_tab == "New Offer":
            st.markdown("##### Create Manual Renewal Offer")
            all_tenants = list_tenants(limit=100)
            t_items = all_tenants.get("items", []) if all_tenants else []
            t_map = {t["id"]: f"{t['first_name']} {t['last_name']} ({t['id']})" for t in t_items}

            sel_t = st.selectbox(
                "Select Resident",
                options=list(t_map.keys()),
                format_func=lambda x: t_map.get(x, x),
                key="manual_lr_tenant",
            )
            col_p1, col_p2 = st.columns(2)
            manual_prop_rent = col_p1.number_input(
                "Proposed Rent ($)",
                min_value=1.0,
                value=1500.0,
                step=25.0,
                key="manual_lr_prop_rent",
            )
            manual_term = col_p2.selectbox(
                "Term Months", [6, 12, 18, 24], index=1, key="manual_lr_term"
            )
            col_c1, col_c2 = st.columns(2)
            manual_conc = col_c1.number_input(
                "Concession Credit ($)", min_value=0.0, value=0.0, step=50.0, key="manual_lr_conc"
            )
            manual_dep = col_c2.number_input(
                "Deposit Adjustment ($)", value=0.0, step=50.0, key="manual_lr_dep"
            )
            manual_notes = st.text_area(
                "Notes", placeholder="Optional renewal notes", key="manual_lr_notes"
            )

            if st.button("📄 Dispatch Renewal Offer", key="btn_dispatch_manual_lr") and sel_t:
                with st.spinner("Dispatching offer..."):
                    t_obj = next((t for t in t_items if t["id"] == sel_t), None)
                    unit_val = t_obj.get("unit_id") if t_obj else None
                    curr_val = float(t_obj.get("monthly_rent", 1000.0)) if t_obj else 1000.0
                    create_res = create_lease_renewal(
                        {
                            "tenant_id": sel_t,
                            "unit_id": unit_val,
                            "proposed_rent": float(manual_prop_rent),
                            "current_rent": curr_val,
                            "term_months": int(manual_term),
                            "concession_amount": float(manual_conc),
                            "security_deposit_change": float(manual_dep),
                            "notes": manual_notes.strip(),
                            "status": "offered",
                        }
                    )
                    if create_res:
                        new_id = create_res.get("renewal", {}).get("id", "")
                        st.success(f"Offer created! ID: {new_id}")
                        st.rerun()
                    else:
                        st.error("Failed to create offer.")

        else:
            st.markdown("##### Portfolio Renewal Conversion Analytics")
            m = get_lease_renewal_metrics()
            if m:
                mc1, mc2, mc3 = st.columns(3)
                mc1.metric("Total Offers", m.get("total_renewals", 0))
                mc2.metric("Executed", m.get("signed_renewals", 0))
                mc3.metric("Renewal Rate", f"{m.get('renewal_rate', 0.0):.1f}%")

                st.caption(f"**Average Rent Increase:** {m.get('avg_rent_increase_pct', 0.0):.2f}%")

                st.markdown("**Status Distribution:**")
                for st_name, count in (m.get("by_status") or {}).items():
                    st.caption(f"- **{st_name.title()}**: {count}")

                st.markdown("**Term Preference:**")
                for term_name, count in (m.get("by_term") or {}).items():
                    st.caption(f"- **{term_name}**: {count}")


def _render_punchlist_deficiencies(insp_id: str, items: list):
    deficiencies = [
        it
        for it in items
        if isinstance(it, dict)
        and (
            it.get("has_damage")
            or it.get("condition") in ("poor", "damaged")
            or it.get("requires_repair")
        )
    ]
    if not deficiencies:
        return

    st.markdown(f"**Punchlist Deficiencies ({len(deficiencies)}):**")
    for d_item in deficiencies:
        d_id = d_item.get("id", "item")
        d_name = d_item.get("item_name") or d_item.get("name") or "Deficiency"
        d_room = d_item.get("room") or "General"
        d_cost = d_item.get("estimated_cost", 0.0)
        col_d1, col_d2 = st.columns(2)
        col_d1.caption(f"• **[{d_room}] {d_name}** (${d_cost:,.2f})")
        if col_d2.button("🛠️ WO", key=f"btn_wo_{insp_id}_{d_id}"):
            with st.spinner("Dispatching punchlist work order..."):
                wo_res = convert_inspection_item_to_work_order(insp_id, {"item_id": d_id})
                if wo_res:
                    st.success("Work order dispatched!")
                    st.rerun()
                else:
                    st.error("Failed to convert punchlist item.")


def _render_inspection_actions(insp_id: str, istatus: str):
    act_c1, act_c2, act_c3 = st.columns(3)
    if istatus == "scheduled" and act_c1.button("▶️ Start", key=f"btn_start_insp_{insp_id}"):
        with st.spinner("Starting inspection..."):
            if update_inspection(insp_id, {"status": "in_progress"}):
                st.success("Inspection in progress.")
                st.rerun()
            else:
                st.error("Failed to start inspection.")

    if istatus in ("scheduled", "in_progress") and act_c2.button(
        "✅ Complete", key=f"btn_comp_insp_{insp_id}"
    ):
        with st.spinner("Finalizing inspection & deposit..."):
            comp_res = complete_inspection(
                insp_id,
                {
                    "security_deposit_base": 1500.0,
                    "overall_condition": "good",
                },
            )
            if comp_res:
                st.success("Inspection completed and deposit settled!")
                st.rerun()
            else:
                st.error("Failed to complete inspection.")

    if act_c3.button("📚 Index RAG", key=f"btn_pub_rag_insp_{insp_id}"):
        with st.spinner("Indexing inspection report in RAG..."):
            if publish_inspection_document(insp_id):
                st.success("Indexed in RAG store!")
            else:
                st.error("Failed to index report.")

    if st.button("🗑️ Delete Inspection", key=f"btn_del_insp_{insp_id}"):
        if delete_inspection(insp_id):
            st.success("Inspection deleted.")
            st.rerun()
        else:
            st.error("Failed to delete inspection.")


def _render_inspection_records_tab():
    st.markdown("##### Resident Inspection Records & Punchlists")
    col_f1, col_f2 = st.columns(2)
    status_filter = col_f1.selectbox(
        "Status",
        ["All", "scheduled", "in_progress", "completed", "cancelled"],
        key="filter_insp_status",
    )
    type_filter = col_f2.selectbox(
        "Type",
        [
            "All",
            "move_in",
            "move_out",
            "pre_move_out",
            "annual",
            "turnover_punchlist",
        ],
        key="filter_insp_type",
    )

    status_param = None if status_filter == "All" else status_filter
    type_param = None if type_filter == "All" else type_filter
    params = {}
    if status_param:
        params["status"] = status_param
    if type_param:
        params["inspection_type"] = type_param

    insps_resp = list_inspections(params=params)
    insps = insps_resp.get("items", []) if insps_resp else []

    if not insps:
        st.info("No inspection records match the current filter.")
        return

    st.caption(f"Showing **{len(insps)}** inspection record(s)")
    for insp in insps:
        insp_id = insp.get("id") or insp.get("inspection_id", "")
        itype = insp.get("inspection_type", "move_out").replace("_", " ").title()
        istatus = insp.get("status", "scheduled")
        status_emoji = {
            "scheduled": "📅",
            "in_progress": "🔍",
            "completed": "✅",
            "cancelled": "❌",
        }.get(istatus, "📋")

        with st.container():
            st.markdown(f"**{status_emoji} {insp_id} — {itype}**")
            st.caption(
                f"**Unit:** {insp.get('unit_id', 'N/A')} | "
                f"**Resident:** {insp.get('tenant_id', 'N/A')} | "
                f"**Status:** `{istatus}`"
            )
            key_ret = insp.get("key_return_status") or (
                "Yes" if insp.get("keys_returned") else "No"
            )
            st.caption(
                f"**Date:** {insp.get('scheduled_date') or 'N/A'} | "
                f"**Inspector:** {insp.get('inspector_name') or 'N/A'} | "
                f"**Keys Returned:** {key_ret}"
            )

            est_ded = insp.get(
                "deposit_deduction_total",
                insp.get("total_estimated_deductions", 0.0),
            )
            act_ded = insp.get("total_actual_deductions", 0.0)
            ref_amt = insp.get(
                "deposit_refund_amount",
                insp.get("net_deposit_refund", 0.0),
            )
            st.caption(
                f"**Est. Deductions:** ${est_ded:,.2f} | "
                f"**Actual:** ${act_ded:,.2f} | "
                f"**Refund:** ${ref_amt:,.2f}"
            )

            _render_punchlist_deficiencies(insp_id, insp.get("items") or [])
            _render_inspection_actions(insp_id, istatus)
            st.divider()


def _render_schedule_inspection_tab():
    st.markdown("##### Schedule Move-In/Move-Out Inspection")
    all_tenants = list_tenants(limit=100)
    t_items = all_tenants.get("items", []) if all_tenants else []
    t_map = {t["id"]: f"{t['first_name']} {t['last_name']} ({t['id']})" for t in t_items}

    sel_t = st.selectbox(
        "Select Resident",
        options=list(t_map.keys()),
        format_func=lambda x: t_map.get(x, x),
        key="manual_insp_tenant",
    )
    t_obj = next((t for t in t_items if t["id"] == sel_t), None)
    unit_val = t_obj.get("unit_id") if t_obj else "unit_101"

    col_t1, col_t2 = st.columns(2)
    manual_itype = col_t1.selectbox(
        "Inspection Type",
        ["move_in", "move_out", "pre_move_out", "annual", "turnover_punchlist"],
        format_func=lambda x: x.replace("_", " ").title(),
        key="manual_insp_type",
    )
    manual_date = col_t2.text_input("Date (YYYY-MM-DD)", value="2026-10-25", key="manual_insp_date")

    col_i1, col_i2 = st.columns(2)
    manual_inspector = col_i1.text_input(
        "Inspector", value="Property Operations Specialist", key="manual_insp_agent"
    )
    manual_dep_base = col_i2.number_input(
        "Base Security Deposit ($)",
        min_value=0.0,
        value=1500.0,
        step=50.0,
        key="manual_insp_dep",
    )
    manual_notes = st.text_area(
        "Notes", placeholder="Optional inspection notes", key="manual_insp_notes"
    )

    if st.button("📋 Schedule Inspection", key="btn_dispatch_manual_insp") and sel_t:
        with st.spinner("Scheduling inspection..."):
            create_res = create_inspection(
                {
                    "tenant_id": sel_t,
                    "unit_id": unit_val,
                    "inspection_type": manual_itype,
                    "scheduled_date": manual_date.strip() if manual_date.strip() else None,
                    "inspector_name": (
                        manual_inspector.strip() if manual_inspector.strip() else None
                    ),
                    "security_deposit_base": float(manual_dep_base),
                    "notes": manual_notes.strip(),
                    "status": "scheduled",
                }
            )
            if create_res:
                new_id = create_res.get("inspection", {}).get("id") or create_res.get(
                    "inspection", {}
                ).get("inspection_id", "")
                st.success(f"Inspection scheduled! ID: {new_id}")
                st.rerun()
            else:
                st.error("Failed to schedule inspection.")


def _render_inspection_metrics_tab():
    st.markdown("##### Portfolio Turnover & Inspection Analytics")
    m = get_inspection_metrics()
    if not m:
        st.info("No inspection metrics available.")
        return

    mc1, mc2, mc3 = st.columns(3)
    mc1.metric("Total Inspections", m.get("total_inspections", 0))
    dep_summary = m.get("deposit_accounting_summary") or {}
    mc2.metric("Total Deductions", f"${dep_summary.get('total_estimated_deductions', 0.0):,.2f}")
    mc3.metric("Total Refunds", f"${dep_summary.get('total_refund_amounts', 0.0):,.2f}")

    punch_summary = m.get("turnover_punchlist_summary") or {}
    st.caption(
        f"**Turnover Punchlist Items:** {punch_summary.get('total_punchlist_items', 0)} total | "
        f"**Converted to WOs:** {punch_summary.get('total_converted_to_work_orders', 0)} | "
        f"**Pending:** {punch_summary.get('pending_punchlist_actions', 0)}"
    )

    st.markdown("**Status Breakdown:**")
    for st_name, count in (m.get("status_distribution") or {}).items():
        st.caption(f"- **{st_name.title()}**: {count}")

    st.markdown("**Type Breakdown:**")
    for type_name, count in (m.get("type_distribution") or {}).items():
        st.caption(f"- **{type_name.replace('_', ' ').title()}**: {count}")


def _render_inspections_board():
    with st.sidebar.expander("📋 Move-In/Out & Inspections"):
        try:
            insp_tab = st.radio(
                "Inspections View",
                ["Inspection Records", "Schedule Inspection", "Portfolio Turnover Metrics"],
                horizontal=True,
                key="insp_board_tab_radio",
            )

            if insp_tab == "Inspection Records":
                _render_inspection_records_tab()
            elif insp_tab == "Schedule Inspection":
                _render_schedule_inspection_tab()
            else:
                _render_inspection_metrics_tab()
        except Exception as e:
            st.caption(f"Inspection panel temporarily unavailable: {e}")


def _render_single_delivery_card(pkg: dict[str, Any]):
    """Render a single parcel delivery card with PIN verification action."""
    pid = pkg.get("id", "")
    carrier = pkg.get("carrier", "Carrier")
    tracking = pkg.get("tracking_number", "N/A")
    status = pkg.get("status", "delivered")
    location = pkg.get("location", "Locker Room")
    pin = pkg.get("pickup_pin", "N/A")
    del_at = pkg.get("delivered_at", "N/A")
    tenant_id = pkg.get("tenant_id", "N/A")
    unit_id = pkg.get("unit_id", "N/A")

    status_badge = "🟢 READY FOR PICKUP" if status == "delivered" else f"⚪ {status.upper()}"
    with st.expander(f"{carrier}: {tracking} ({status_badge})"):
        st.markdown(f"**Resident:** `{tenant_id}` | **Unit:** `{unit_id}`")
        st.markdown(f"**Locker Location:** `{location}`")
        st.markdown(f"**Delivered At:** `{del_at}`")
        if pkg.get("notes"):
            st.caption(f"📝 Notes: {pkg['notes']}")

        if status == "delivered":
            st.markdown(f"🔑 **Secure Pickup PIN:** `{pin}`")
            pin_input = st.text_input(
                "Verify PIN to Release Parcel",
                key=f"pin_verify_input_{pid}",
            )
            if st.button("🔓 Verify PIN & Release", key=f"btn_verify_release_{pid}"):
                if not pin_input.strip():
                    st.error("Please enter the pickup PIN.")
                else:
                    res = pickup_package_api(pid, pin_input.strip())
                    if res:
                        st.success("PIN verified! Parcel released.")
                        st.rerun()
                    else:
                        st.error("Invalid PIN or pickup failed.")
        elif status == "picked_up":
            st.caption(f"✅ Picked Up: {pkg.get('picked_up_at', 'N/A')}")


def _render_deliveries_board_tab():
    """Deliveries Board: Search, filter, inspect and release parcels."""
    st.markdown("#### 📦 Delivery Locker Board")
    search_q = st.text_input("Search Tracking / Location / Notes", key="pkg_search_q")
    col1, col2 = st.columns(2)
    with col1:
        st_filter = st.selectbox(
            "Status",
            ["All", "Delivered (Pending)", "Picked Up", "Returned", "Expired"],
            key="pkg_filter_status",
        )
    with col2:
        carrier_filter = st.selectbox(
            "Carrier",
            ["All", "Amazon", "UPS", "FedEx", "USPS", "DHL", "OnTrac", "Other"],
            key="pkg_filter_carrier",
        )

    status_param = None
    if st_filter == "Delivered (Pending)":
        status_param = "delivered"
    elif st_filter == "Picked Up":
        status_param = "picked_up"
    elif st_filter == "Returned":
        status_param = "returned"
    elif st_filter == "Expired":
        status_param = "expired"

    carrier_param = None if carrier_filter == "All" else carrier_filter

    pkgs_resp = list_packages_api(
        status=status_param,
        carrier=carrier_param,
        search=search_q if search_q.strip() else None,
        limit=50,
    )
    items = pkgs_resp.get("items", []) if pkgs_resp else []
    total = pkgs_resp.get("total", 0) if pkgs_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** packages.")

    if not items:
        st.info("No package deliveries match the selected filters.")
        return

    for pkg in items:
        _render_single_delivery_card(pkg)


def _render_package_intake_tab():
    """Package Intake: Log new incoming deliveries."""
    st.markdown("#### 📥 Log Package Intake")
    tenants_resp = list_tenants(limit=100)
    tenants_list = tenants_resp.get("items", []) if tenants_resp else []
    if not tenants_list:
        st.warning("No resident profiles found. Please register a tenant first.")
        return

    t_map = {
        f"{t.get('first_name', '')} {t.get('last_name', '')} (Unit {t.get('unit_id', 'N/A')})": t
        for t in tenants_list
    }
    chosen_label = st.selectbox(
        "Select Resident", options=list(t_map.keys()), key="pkg_intake_tenant"
    )
    chosen_t = t_map[chosen_label]

    carrier = st.selectbox(
        "Carrier",
        ["Amazon", "UPS", "FedEx", "USPS", "DHL", "OnTrac", "Other"],
        key="pkg_intake_carrier_select",
    )
    tracking = st.text_input("Tracking Number", key="pkg_intake_tracking_text")
    location = st.text_input(
        "Locker Location", value="Locker Bay 1 - Slot 01", key="pkg_intake_loc_text"
    )
    pin = st.text_input(
        "Custom Pickup PIN (optional, 4-8 digits)",
        key="pkg_intake_pin_text",
        help="Leave empty to auto-generate a secure 6-digit PIN",
    )
    notes = st.text_area("Delivery Notes", key="pkg_intake_notes_text")

    if st.button("📦 Log Delivery & Notify Resident", key="btn_submit_intake"):
        if not tracking.strip():
            st.error("Tracking number is required.")
        elif not chosen_t.get("unit_id"):
            st.error("Selected resident has no assigned unit.")
        else:
            payload = {
                "tenant_id": chosen_t["id"],
                "unit_id": chosen_t["unit_id"],
                "carrier": carrier,
                "tracking_number": tracking.strip(),
                "location": location.strip(),
                "notes": notes.strip(),
            }
            if pin.strip():
                payload["pickup_pin"] = pin.strip()
            res = create_package_api(payload)
            if res:
                st.success(f"Package logged! Tracking: {tracking}")
                st.rerun()
            else:
                st.error("Failed to log package.")


def _render_locker_metrics_tab():
    """Locker Metrics: Turnaround time, occupancy, and carrier distribution."""
    st.markdown("#### 📊 Parcel Locker Metrics")
    metrics = get_package_metrics_api()
    if not metrics:
        st.info("Metrics temporarily unavailable.")
        return

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Deliveries", metrics.get("total_packages", 0))
    with col2:
        st.metric("Pending Pickup", metrics.get("delivered_packages", 0))
    with col3:
        st.metric("Turnaround", f"{metrics.get('average_pickup_hours', 0.0):.1f} hrs")

    st.markdown("**Carrier Breakdown:**")
    breakdown = metrics.get("carrier_breakdown", {})
    if breakdown:
        for c, count in breakdown.items():
            st.caption(f"- **{c}**: {count} package(s)")
    else:
        st.caption("No carrier delivery data recorded.")


def _render_packages_board():
    with st.sidebar.expander("📦 Packages & Parcel Lockers"):
        try:
            pkg_tab = st.radio(
                "Packages View",
                ["Deliveries Board", "Log Delivery", "Locker Metrics"],
                horizontal=True,
                key="packages_board_tab_radio",
            )
            if pkg_tab == "Deliveries Board":
                _render_deliveries_board_tab()
            elif pkg_tab == "Log Delivery":
                _render_package_intake_tab()
            else:
                _render_locker_metrics_tab()
        except Exception as e:
            st.caption(f"Package panel temporarily unavailable: {e}")


# --- Community Amenity Reservations UI (v0.43.0) ---


def _render_session_amenity_widget(selected: str, tenant: dict):
    """Render 1-click amenity booking widget for the resident linked to current session."""
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    try:
        res_resp = list_tenant_reservations_api(tenant_id)
        reservations = res_resp.get("items", []) if res_resp else []
        active_res = [r for r in reservations if r.get("status") in ("pending", "confirmed")]
        if active_res:
            st.sidebar.markdown("**🏊 Active Amenity Bookings:**")
            for r in active_res[:2]:
                st.sidebar.info(
                    f"**{r.get('amenity_name')}** ({r.get('status').upper()}):\n\n"
                    f"- **Time:** {r.get('start_time')} to {r.get('end_time')}\n"
                    f"- **Fee:** ${r.get('total_fee', 0.0):.2f}"
                )

        with st.sidebar.expander("🏊 Quick Amenity Booking"):
            ams_resp = list_amenities_api(is_active=True)
            active_ams = ams_resp.get("items", []) if ams_resp else []
            if not active_ams:
                st.caption("No amenities available.")
                return

            am_map = {f"{a['name']} (${a['hourly_rate']}/hr)": a["id"] for a in active_ams}
            am_choice = st.selectbox(
                "Select Amenity",
                list(am_map.keys()),
                key=f"sess_am_{selected}",
            )
            selected_am_id = am_map[am_choice]

            st_date = st.text_input(
                "Start Time (ISO)",
                value="2026-11-15T18:00:00Z",
                key=f"sess_am_st_{selected}",
            )
            end_date = st.text_input(
                "End Time (ISO)",
                value="2026-11-15T21:00:00Z",
                key=f"sess_am_end_{selected}",
            )
            attendees = st.number_input(
                "Attendees",
                min_value=1,
                value=2,
                key=f"sess_am_att_{selected}",
            )
            notes_in = st.text_area(
                "Booking Notes",
                placeholder="Event details...",
                key=f"sess_am_notes_{selected}",
            )

            if st.button("📅 Confirm Amenity Booking", key=f"btn_sess_book_am_{selected}"):
                payload = {
                    "amenity_id": selected_am_id,
                    "start_time": st_date.strip(),
                    "end_time": end_date.strip(),
                    "attendees_count": int(attendees),
                    "notes": notes_in.strip(),
                }
                res = session_create_reservation_api(selected, payload)
                if res:
                    st.success("Amenity booked successfully!")
    except Exception as e:
        st.sidebar.caption(f"Amenity booking error: {e}")


def _render_reservations_board_tab():
    """Render filterable reservations list with status transitions."""
    st.markdown("##### 📅 Community Amenity Reservations")
    status_filter = st.selectbox(
        "Filter Status",
        ["All", "pending", "confirmed", "cancelled", "completed"],
        key="res_status_filter",
    )
    status_param = None if status_filter == "All" else status_filter

    res_resp = list_reservations_api(status=status_param, limit=50)
    items = res_resp.get("items", []) if res_resp else []
    total = res_resp.get("total", 0) if res_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** reservations.")
    if not items:
        st.info("No reservations match the selected filter.")
        return

    for r in items:
        with st.container():
            st.markdown(
                f"**[{r.get('id')}] {r.get('amenity_name')}** — *{r.get('status').upper()}*\n\n"
                f"- Resident: `{r.get('tenant_id')}` (Unit `{r.get('unit_id')}`)\n"
                f"- Time: {r.get('start_time')} to {r.get('end_time')}\n"
                f"- Attendees: {r.get('attendees_count')} | Fee: ${r.get('total_fee', 0.0):.2f}\n"
                f"- Notes: {r.get('notes') or 'None'}"
            )
            col1, col2 = st.columns(2)
            with col1:
                cancel_clicked = r.get("status") != "cancelled" and st.button(
                    "❌ Cancel", key=f"btn_cancel_res_{r.get('id')}"
                )
                if cancel_clicked and update_reservation_api(r.get("id"), {"status": "cancelled"}):
                    st.success("Reservation cancelled.")
            with col2:
                if st.button(
                    "🗑️ Delete", key=f"btn_del_res_{r.get('id')}"
                ) and delete_reservation_api(r.get("id")):
                    st.success("Reservation deleted.")
            st.divider()


def _render_book_amenity_tab():
    """Render amenity reservation booking form."""
    st.markdown("##### 📝 Book an Amenity")
    ams_resp = list_amenities_api(is_active=True)
    active_ams = ams_resp.get("items", []) if ams_resp else []
    if not active_ams:
        st.warning("No active community amenities found.")
        return

    am_options = {f"{a['name']} (${a['hourly_rate']}/hr)": a for a in active_ams}
    choice = st.selectbox("Amenity", list(am_options.keys()), key="book_am_select")
    am_data = am_options[choice]

    tenants_resp = list_tenants(limit=100)
    tenants_list = tenants_resp.get("items", []) if tenants_resp else []
    tenant_opts = {
        f"{t['first_name']} {t['last_name']} ({t.get('unit_id', 'No Unit')})": t
        for t in tenants_list
    }
    if not tenant_opts:
        st.warning("No resident profiles found.")
        return

    t_choice = st.selectbox("Resident", list(tenant_opts.keys()), key="book_am_tenant")
    t_data = tenant_opts[t_choice]

    st_in = st.text_input(
        "Start Time (ISO 8601)",
        value="2026-11-20T17:00:00Z",
        key="book_am_start",
    )
    end_in = st.text_input(
        "End Time (ISO 8601)",
        value="2026-11-20T20:00:00Z",
        key="book_am_end",
    )
    attendees = st.number_input(
        "Attendees",
        min_value=1,
        max_value=am_data["capacity"],
        value=4,
        key="book_am_attendees",
    )
    notes_in = st.text_area(
        "Notes",
        placeholder="Special requests, setup instructions...",
        key="book_am_notes",
    )

    if st.button("📅 Submit Reservation", key="btn_submit_am_reservation"):
        unit_id = t_data.get("unit_id")
        if not unit_id:
            st.error("Selected resident has no assigned unit.")
            return

        payload = {
            "amenity_id": am_data["id"],
            "tenant_id": t_data["id"],
            "unit_id": unit_id,
            "start_time": st_in.strip(),
            "end_time": end_in.strip(),
            "attendees_count": int(attendees),
            "notes": notes_in.strip(),
        }
        res = create_reservation_api(payload)
        if res:
            st.success("Amenity reservation confirmed!")


def _render_amenity_catalog_tab():
    """Render list of amenities and add new amenity form."""
    st.markdown("##### 🏛️ Amenities Catalog & Rules")
    ams_resp = list_amenities_api(limit=50)
    items = ams_resp.get("items", []) if ams_resp else []
    for am in items:
        st.markdown(
            f"**{am['name']}** (`{am['category']}`)\n\n"
            f"- Capacity: **{am['capacity']}** | Rate: **${am['hourly_rate']:.2f}/hr**\n"
            f"- Hours: **{am['opening_hour']}:00 - {am['closing_hour']}:00**\n"
            f"- Rules: *{am['rules'] or 'Standard rules apply'}*"
        )
        st.divider()


def _render_amenity_metrics_tab():
    """Render amenity utilization and revenue KPIs."""
    st.markdown("##### 📊 Amenity Utilization & Revenue")
    metrics = get_amenity_metrics_api()
    if not metrics:
        st.info("Metrics currently unavailable.")
        return

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Total Bookings", metrics.get("total_reservations", 0))
    with c2:
        st.metric("Confirmed", metrics.get("confirmed_count", 0))
    with c3:
        st.metric("Total Revenue", f"${metrics.get('total_revenue', 0.0):.2f}")

    st.markdown(f"**Held Security Deposits:** ${metrics.get('total_deposits_held', 0.0):.2f}")
    usage = metrics.get("amenity_usage_breakdown", {})
    if usage:
        st.markdown("**Bookings Breakdown by Amenity:**")
        for aid, count in usage.items():
            st.caption(f"- **{aid}**: {count} reservation(s)")


def _render_amenity_reservations_board():
    """Render community amenity reservations expander in sidebar."""
    with st.sidebar.expander("🏊 Amenity Reservations & Common Areas"):
        try:
            am_tab = st.radio(
                "Amenity View",
                ["Reservations Board", "Book Amenity", "Catalog & Rules", "Utilization KPIs"],
                horizontal=True,
                key="amenity_board_tab_radio",
            )
            if am_tab == "Reservations Board":
                _render_reservations_board_tab()
            elif am_tab == "Book Amenity":
                _render_book_amenity_tab()
            elif am_tab == "Catalog & Rules":
                _render_amenity_catalog_tab()
            else:
                _render_amenity_metrics_tab()
        except Exception as e:
            st.caption(f"Amenity reservations panel temporarily unavailable: {e}")


# --- Parking Management & Vehicle Directory UI (v0.44.0) ---


def _render_session_parking_widget(selected: str, tenant: dict):
    """Render 1-click visitor parking pass widget for the resident linked to current session."""
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    try:
        vehs_resp = list_tenant_vehicles_api(tenant_id)
        vehs = vehs_resp.get("items", []) if vehs_resp else []
        if vehs:
            st.sidebar.markdown("**🚗 Registered Vehicles:**")
            for v in vehs[:2]:
                v_desc = f"{v.get('color')} {v.get('make')} {v.get('model')}".strip()
                st.sidebar.info(
                    f"**{v.get('license_plate')}** ({v_desc}):\n"
                    f"- **Permit Decal:** `{v.get('permit_number') or 'None'}`"
                )

        with st.sidebar.expander("🚗 Quick Visitor Pass"):
            v_name = st.text_input(
                "Visitor Name",
                placeholder="e.g. John Doe",
                key=f"sess_vp_name_{selected}",
            )
            v_plate = st.text_input(
                "Vehicle License Plate",
                placeholder="e.g. 8ABC123",
                key=f"sess_vp_plate_{selected}",
            )
            validity_hours = st.selectbox(
                "Pass Duration",
                [24, 48, 72],
                index=0,
                key=f"sess_vp_dur_{selected}",
            )
            notes_in = st.text_area(
                "Pass Notes",
                placeholder="Guest parking notes...",
                key=f"sess_vp_notes_{selected}",
            )

            if st.button("🎫 Issue Visitor Pass", key=f"btn_sess_issue_vp_{selected}"):
                if not v_name.strip() or not v_plate.strip():
                    st.error("Visitor name and vehicle license plate are required.")
                else:
                    now = datetime.datetime.now(datetime.UTC)
                    end = now + datetime.timedelta(hours=int(validity_hours))
                    payload = {
                        "visitor_name": v_name.strip(),
                        "vehicle_plate": v_plate.strip().upper(),
                        "start_time": now.isoformat(),
                        "end_time": end.isoformat(),
                        "notes": notes_in.strip(),
                    }
                    res = session_issue_visitor_pass_api(selected, payload)
                    if res:
                        pass_code = res.get("visitor_pass", {}).get("pass_code", "ISSUED")
                        st.success(f"Visitor pass issued! Pass code: {pass_code}")
    except Exception as e:
        st.sidebar.caption(f"Parking widget error: {e}")


def _render_parking_spots_tab():
    """Render parking stalls directory and stall creation form."""
    st.markdown("##### 🅿️ Parking Spots & Stalls")
    z_filter = st.selectbox(
        "Filter Zone",
        ["All", "Garage Level 1", "Garage Level 2", "North Lot", "Visitor Lot", "Main Entrance"],
        key="parking_zone_filter",
    )
    zone_param = None if z_filter == "All" else z_filter
    spots_resp = list_parking_spots_api(zone=zone_param, limit=50)
    items = spots_resp.get("items", []) if spots_resp else []
    total = spots_resp.get("total", 0) if spots_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** parking spots.")
    for s in items[:10]:
        st_val = s.get("status")
        badge = "🟢" if st_val == "vacant" else "🔵" if st_val == "assigned" else "🟡"
        st.markdown(
            f"**{badge} {s.get('spot_number')}** — *{s.get('zone')}* ({s.get('spot_type')}) | "
            f"Status: `{st_val}`"
        )

    with st.expander("➕ Add Parking Stall"):
        s_num = st.text_input("Spot Number", placeholder="e.g. P-105", key="new_spot_num")
        s_zone = st.text_input("Zone", value="Garage Level 1", key="new_spot_zone")
        s_type = st.selectbox(
            "Spot Type",
            ["assigned_resident", "unassigned_open", "visitor", "handicap", "ev_charging", "staff"],
            key="new_spot_type",
        )
        if st.button("Save Parking Stall", key="btn_save_parking_stall"):
            if not s_num.strip():
                st.error("Spot number is required.")
            else:
                res = create_parking_spot_api(
                    {
                        "spot_number": s_num.strip().upper(),
                        "zone": s_zone.strip(),
                        "spot_type": s_type,
                    }
                )
                if res:
                    st.success("Parking spot created!")


def _render_registered_vehicles_tab():
    """Render registered household vehicles and vehicle registration form."""
    st.markdown("##### 🚗 Registered Household Vehicles")
    search_q = st.text_input(
        "Search License Plate / Make", placeholder="e.g. 7XYZ", key="veh_search_input"
    )
    search_param = search_q.strip() if search_q.strip() else None
    vehs_resp = list_vehicles_api(search=search_param, limit=50)
    items = vehs_resp.get("items", []) if vehs_resp else []

    for v in items[:10]:
        decal = v.get("permit_number") or "None"
        st.markdown(
            f"**[{v.get('license_plate')}]** {v.get('color')} {v.get('make')} {v.get('model')} | "
            f"Permit: `{decal}`"
        )

    with st.expander("➕ Register Resident Vehicle"):
        v_tid = st.text_input("Tenant ID", value="tenant_1", key="new_veh_tid")
        v_uid = st.text_input("Unit ID", value="unit_101", key="new_veh_uid")
        v_plate = st.text_input("License Plate", placeholder="e.g. 7ABC123", key="new_veh_plate")
        v_make = st.text_input("Make", placeholder="e.g. Toyota", key="new_veh_make")
        v_model = st.text_input("Model", placeholder="e.g. RAV4", key="new_veh_model")
        v_color = st.text_input("Color", placeholder="e.g. Silver", key="new_veh_color")
        v_permit = st.text_input(
            "Permit Decal #", placeholder="e.g. PERM-101B", key="new_veh_permit"
        )

        if st.button("Register Vehicle", key="btn_register_veh"):
            if not v_plate.strip():
                st.error("License plate is required.")
            else:
                res = register_vehicle_api(
                    {
                        "tenant_id": v_tid.strip(),
                        "unit_id": v_uid.strip() if v_uid.strip() else None,
                        "license_plate": v_plate.strip().upper(),
                        "make": v_make.strip(),
                        "model": v_model.strip(),
                        "color": v_color.strip(),
                        "permit_number": v_permit.strip() if v_permit.strip() else None,
                    }
                )
                if res:
                    st.success("Vehicle registered successfully!")


def _render_visitor_passes_tab():
    """Render visitor passes and issuance form."""
    st.markdown("##### 🎫 Visitor Parking Passes")
    passes_resp = list_visitor_passes_api(limit=50)
    items = passes_resp.get("items", []) if passes_resp else []

    for p in items[:10]:
        v_plate = p.get("vehicle_plate")
        st.markdown(
            f"**[{p.get('pass_code')}]** {p.get('visitor_name')} (Plate: `{v_plate}`) | "
            f"Status: `{p.get('status')}`"
        )

    with st.expander("🎫 Issue New Visitor Pass"):
        vp_uid = st.text_input("Unit ID", value="unit_101", key="new_vp_uid")
        vp_tid = st.text_input("Tenant ID", value="tenant_1", key="new_vp_tid")
        vp_name = st.text_input("Visitor Name", placeholder="e.g. Jane Doe", key="new_vp_name")
        vp_plate = st.text_input("Vehicle Plate", placeholder="e.g. GUEST123", key="new_vp_plate")
        vp_start = st.text_input(
            "Start Time (ISO)", value="2026-11-02T12:00:00Z", key="new_vp_start"
        )
        vp_end = st.text_input("End Time (ISO)", value="2026-11-03T12:00:00Z", key="new_vp_end")

        if st.button("Issue Pass", key="btn_issue_new_vp"):
            if not vp_name.strip() or not vp_plate.strip():
                st.error("Visitor name and vehicle plate are required.")
            else:
                res = issue_visitor_pass_api(
                    {
                        "unit_id": vp_uid.strip(),
                        "tenant_id": vp_tid.strip(),
                        "visitor_name": vp_name.strip(),
                        "vehicle_plate": vp_plate.strip().upper(),
                        "start_time": vp_start.strip(),
                        "end_time": vp_end.strip(),
                    }
                )
                if res:
                    st.success("Visitor pass issued!")


def _render_parking_violations_tab():
    """Render logged parking infractions and violation logging form."""
    st.markdown("##### ⚠️ Parking Violations & Towing")
    viols_resp = list_parking_violations_api(limit=50)
    items = viols_resp.get("items", []) if viols_resp else []

    for v in items[:10]:
        st_v = v.get("status")
        badge = "🔴" if st_v == "issued" else "🟢" if st_v == "paid" else "⚪"
        fine = v.get("fine_amount", 0.0)
        st.markdown(
            f"**{badge} [{v.get('license_plate')}]** {v.get('violation_type')} | "
            f"Fine: ${fine:.2f} | Status: `{st_v}`"
        )

    with st.expander("⚠️ Log Parking Infraction"):
        viol_plate = st.text_input(
            "Infringing Plate", placeholder="e.g. BADPARK1", key="new_viol_plate"
        )
        viol_type = st.selectbox(
            "Violation Type",
            [
                "unauthorized_spot",
                "expired_permit",
                "blocking_fire_lane",
                "handicap_unauthorized",
                "no_visitor_pass",
            ],
            key="new_viol_type",
        )
        viol_fine = st.number_input("Fine Amount ($)", value=50.0, step=10.0, key="new_viol_fine")
        viol_notes = st.text_area(
            "Infraction Notes",
            placeholder="e.g. Parked in assigned stall P-101",
            key="new_viol_notes",
        )

        if st.button("Log Violation", key="btn_log_viol"):
            if not viol_plate.strip():
                st.error("License plate is required.")
            else:
                res = record_parking_violation_api(
                    {
                        "license_plate": viol_plate.strip().upper(),
                        "violation_type": viol_type,
                        "fine_amount": float(viol_fine),
                        "notes": viol_notes.strip(),
                    }
                )
                if res:
                    st.success("Violation logged!")


def _render_parking_metrics_tab():
    """Render parking occupancy, permit status, and violation KPIs."""
    st.markdown("##### 📊 Parking KPIs & Stall Occupancy")
    metrics = get_parking_metrics_api()
    if not metrics:
        st.caption("Parking metrics temporarily unavailable.")
        return

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Stalls", metrics.get("total_spots", 0))
        st.metric("Occupancy Rate", f"{metrics.get('occupancy_rate_pct', 0.0):.1f}%")
        st.metric("Visitor Stalls", metrics.get("visitor_spots", 0))
    with col2:
        st.metric("Resident Assigned", metrics.get("assigned_resident_spots", 0))
        st.metric("Active Visitor Passes", metrics.get("active_visitor_passes", 0))
        st.metric("Outstanding Fines", f"${metrics.get('outstanding_fines', 0.0):,.2f}")


def _render_parking_management_board():
    """Render parking management expander in sidebar."""
    with st.sidebar.expander("🚗 Parking Management & Vehicle Passes"):
        try:
            views = [
                "Spots Directory",
                "Registered Vehicles",
                "Visitor Passes",
                "Violations & Towing",
                "Parking KPIs",
            ]
            p_tab = st.radio(
                "Parking View",
                views,
                horizontal=True,
                key="parking_board_tab_radio",
            )
            if p_tab == "Spots Directory":
                _render_parking_spots_tab()
            elif p_tab == "Registered Vehicles":
                _render_registered_vehicles_tab()
            elif p_tab == "Visitor Passes":
                _render_visitor_passes_tab()
            elif p_tab == "Violations & Towing":
                _render_parking_violations_tab()
            else:
                _render_parking_metrics_tab()
        except Exception as e:
            st.caption(f"Parking panel temporarily unavailable: {e}")


# --- Pet Registry & Animal Policies UI (v0.45.0) ---


def _render_session_pet_widget(selected: str, tenant: dict):
    """Render 1-click resident pet registration widget for current session."""
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    try:
        pets_resp = list_tenant_pets_api(tenant_id)
        resident_pets = pets_resp.get("items", []) if pets_resp else []
        if resident_pets:
            st.sidebar.markdown("**🐾 Registered Pets:**")
            for p in resident_pets[:2]:
                sa = (
                    " [Service]"
                    if p.get("is_service_animal")
                    else (" [ESA]" if p.get("is_esa") else "")
                )
                p_type_label = str(p.get("pet_type")).capitalize()
                p_breed_label = p.get("breed") or "Mixed"
                p_desc = f"{p_type_label} - {p_breed_label}, {p.get('weight_lbs')} lbs"
                st.sidebar.info(
                    f"**{p.get('name')}** ({p_desc}){sa}:\n"
                    f"- **Rabies Tag:** `{p.get('rabies_tag') or 'None'}`"
                )

        with st.sidebar.expander("🐾 Quick Pet Registration"):
            p_name = st.text_input(
                "Pet Name*", placeholder="e.g. Charlie", key=f"sess_pet_name_{selected}"
            )
            p_type = st.selectbox(
                "Pet Type",
                ["dog", "cat", "bird", "fish", "small_animal", "reptile", "other"],
                key=f"sess_pet_type_{selected}",
            )
            p_breed = st.text_input(
                "Breed",
                placeholder="e.g. Golden Retriever",
                key=f"sess_pet_breed_{selected}",
            )
            p_weight = st.number_input(
                "Weight (lbs)",
                min_value=0.0,
                max_value=250.0,
                value=25.0,
                step=0.5,
                key=f"sess_pet_wt_{selected}",
            )
            col_sa, col_esa = st.columns(2)
            with col_sa:
                p_service = st.checkbox("Service Animal", key=f"sess_pet_sa_{selected}")
            with col_esa:
                p_esa = st.checkbox("ESA", key=f"sess_pet_esa_{selected}")
            p_tag = st.text_input(
                "Rabies Tag #", placeholder="e.g. RAB-2026-101", key=f"sess_pet_tag_{selected}"
            )
            p_exp = st.text_input(
                "Vaccination Expires (YYYY-MM-DD)",
                placeholder="2027-01-01",
                key=f"sess_pet_exp_{selected}",
            )

            if st.button("🐾 Register Pet to Unit", key=f"btn_sess_reg_pet_{selected}"):
                if not p_name.strip():
                    st.error("Pet name is required.")
                else:
                    payload = {
                        "name": p_name.strip(),
                        "pet_type": p_type,
                        "breed": p_breed.strip() if p_breed.strip() else None,
                        "weight_lbs": float(p_weight),
                        "is_service_animal": p_service,
                        "is_esa": p_esa,
                        "rabies_tag": p_tag.strip() if p_tag.strip() else None,
                        "vaccination_expires": p_exp.strip() if p_exp.strip() else None,
                    }
                    res = session_register_pet_api(selected, payload)
                    if res and res.get("pet"):
                        st.success(f"Registered {p_name} to Unit {tenant.get('unit_id')}!")
                        st.rerun()
    except Exception as e:
        st.sidebar.caption(f"Pet widget error: {e}")


def _render_pets_directory_tab():
    """Render community resident pets directory and registration form."""
    st.markdown("##### 🐾 Resident Pets Directory")
    type_filter = st.selectbox(
        "Filter Pet Type",
        ["all", "dog", "cat", "bird", "fish", "small_animal", "reptile", "other"],
        key="pet_type_filter",
    )
    type_param = None if type_filter == "all" else type_filter
    pets_resp = list_pets_api(pet_type=type_param, limit=50)
    items = pets_resp.get("items", []) if pets_resp else []
    total = pets_resp.get("total", len(items)) if pets_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** resident pets.")

    for p in items[:10]:
        sa_badge = (
            " 🦮 [Service]"
            if p.get("is_service_animal")
            else (" 🐱 [ESA]" if p.get("is_esa") else "")
        )
        status = p.get("status", "active")
        badge = "🟢" if status == "active" else "🟡" if status == "pending_approval" else "⚪"
        exp = p.get("vaccination_expires") or "N/A"
        st.markdown(
            f"**{badge} {p.get('name')}** "
            f"({str(p.get('pet_type')).capitalize()} - {p.get('breed') or 'Mixed'}, "
            f"{p.get('weight_lbs')} lbs){sa_badge} | Unit: `{p.get('unit_id')}` | Vacc: `{exp}`"
        )

    with st.expander("➕ Register New Pet"):
        pet_name = st.text_input("Pet Name*", placeholder="e.g. Buster", key="new_pet_name")
        col_t, col_u = st.columns(2)
        with col_t:
            pet_tenant = st.text_input(
                "Tenant ID*", placeholder="e.g. tenant_1", key="new_pet_tenant"
            )
        with col_u:
            pet_unit = st.text_input("Unit ID*", placeholder="e.g. unit_101", key="new_pet_unit")
        pet_type = st.selectbox(
            "Species/Type",
            ["dog", "cat", "bird", "fish", "small_animal", "reptile", "other"],
            key="new_pet_type",
        )
        pet_breed = st.text_input("Breed", placeholder="e.g. Labrador", key="new_pet_breed")
        pet_weight = st.number_input("Weight (lbs)", value=30.0, step=0.5, key="new_pet_weight")
        c1, c2 = st.columns(2)
        with c1:
            pet_service = st.checkbox("Service Animal", key="new_pet_is_service")
        with c2:
            pet_esa = st.checkbox("Emotional Support Animal (ESA)", key="new_pet_is_esa")
        pet_tag = st.text_input("Rabies Tag #", placeholder="e.g. RAB-2026-8800", key="new_pet_tag")
        pet_exp = st.text_input(
            "Vaccination Expiry (YYYY-MM-DD)", placeholder="2027-01-01", key="new_pet_exp"
        )
        pet_notes = st.text_area(
            "Notes", placeholder="Friendly, up to date on shots", key="new_pet_notes"
        )

        if st.button("Save Pet Registration", key="btn_save_pet"):
            if not pet_name.strip() or not pet_tenant.strip() or not pet_unit.strip():
                st.error("Pet name, Tenant ID, and Unit ID are required.")
            else:
                res = create_pet_api(
                    {
                        "name": pet_name.strip(),
                        "tenant_id": pet_tenant.strip(),
                        "unit_id": pet_unit.strip(),
                        "pet_type": pet_type,
                        "breed": pet_breed.strip() if pet_breed.strip() else None,
                        "weight_lbs": float(pet_weight),
                        "is_service_animal": pet_service,
                        "is_esa": pet_esa,
                        "rabies_tag": pet_tag.strip() if pet_tag.strip() else None,
                        "vaccination_expires": pet_exp.strip() if pet_exp.strip() else None,
                        "notes": pet_notes.strip() if pet_notes.strip() else None,
                    }
                )
                if res:
                    st.success("Resident pet registered!")
                    st.rerun()


def _render_pet_policies_tab():
    """Render community animal rules, deposit requirements, and breed guidelines."""
    st.markdown("##### 📜 Community Animal Policies")
    pol_resp = list_pet_policies_api()
    policies = pol_resp.get("items", []) if pol_resp else []

    for pol in policies:
        bldg = f" (Building: {pol.get('building')})" if pol.get("building") else ""
        rent_amt = pol.get("monthly_pet_rent", 0.0)
        dep_amt = pol.get("one_time_deposit", 0.0)
        restricted = ", ".join(pol.get("restricted_breeds", [])) or "None"
        st.markdown(
            f"**📋 {pol.get('property_name')}{bldg}**\n"
            f"- Max Weight: **{pol.get('max_weight_lbs')} lbs** | "
            f"Max Pets: **{pol.get('max_pets_per_unit')}**\n"
            f"- Monthly Rent: **${rent_amt:.2f}** | Deposit: **${dep_amt:.2f}**\n"
            f"- Restricted Breeds: `{restricted}`"
        )
        if pol.get("rules_and_restrictions"):
            st.caption(f"Rules: {pol.get('rules_and_restrictions')}")

    with st.expander("➕ Create / Update Animal Policy"):
        pol_prop = st.text_input(
            "Property / Building Name", value="Grand Community Apartments", key="pol_prop_name"
        )
        pol_bldg = st.text_input(
            "Building (Optional)", placeholder="e.g. Tower B", key="pol_bldg_name"
        )
        col_w, col_p = st.columns(2)
        with col_w:
            pol_max_w = st.number_input(
                "Max Weight (lbs)", value=65.0, step=5.0, key="pol_max_weight"
            )
        with col_p:
            pol_max_n = st.number_input(
                "Max Pets Per Unit", value=2, min_value=1, max_value=5, key="pol_max_pets"
            )
        col_r, col_d = st.columns(2)
        with col_r:
            pol_rent = st.number_input(
                "Monthly Pet Rent ($)", value=35.0, step=5.0, key="pol_rent_input"
            )
        with col_d:
            pol_dep = st.number_input(
                "One-time Deposit ($)", value=300.0, step=25.0, key="pol_dep_input"
            )
        pol_rules = st.text_area(
            "Rules & Restrictions",
            value="All dogs must be on leash in common areas. Rabies vaccination required.",
            key="pol_rules_input",
        )

        if st.button("Save Policy", key="btn_save_pet_policy"):
            payload = {
                "property_name": pol_prop.strip(),
                "building": pol_bldg.strip() if pol_bldg.strip() else None,
                "max_weight_lbs": float(pol_max_w),
                "max_pets_per_unit": int(pol_max_n),
                "monthly_pet_rent": float(pol_rent),
                "one_time_deposit": float(pol_dep),
                "rules_and_restrictions": pol_rules.strip(),
            }
            res = create_pet_policy_api(payload)
            if res:
                st.success("Pet policy saved!")
                st.rerun()


def _render_pet_incidents_tab():
    """Render pet incidents, barking/leash complaints, and fine logs."""
    st.markdown("##### ⚠️ Animal Incidents & Complaints")
    inc_resp = list_pet_incidents_api(limit=50)
    incidents = inc_resp.get("items", []) if inc_resp else []

    for inc in incidents[:10]:
        st_i = inc.get("status")
        badge = (
            "🔴"
            if st_i in ("reported", "fine_assessed")
            else "🟡"
            if st_i == "warning_issued"
            else "🟢"
        )
        fine = inc.get("fine_amount", 0.0)
        st.markdown(
            f"**{badge} {inc.get('incident_type')}** ({inc.get('incident_date')}) | "
            f"Fine: ${fine:.2f} | Status: `{st_i}`"
        )
        if inc.get("notes"):
            st.caption(f"Notes: {inc.get('notes')}")

    with st.expander("⚠️ Log Animal Incident"):
        inc_type = st.selectbox(
            "Incident Type",
            [
                "off_leash",
                "noise_barking",
                "waste_uncleaned",
                "aggressive_behavior",
                "unauthorized_pet",
                "property_damage",
                "other",
            ],
            key="new_inc_type",
        )
        inc_date = st.text_input(
            "Incident Date (YYYY-MM-DD)", placeholder="2026-11-04", key="new_inc_date"
        )
        c_p, c_t = st.columns(2)
        with c_p:
            inc_pet_id = st.text_input(
                "Pet ID (Optional)", placeholder="e.g. pet_elena_01", key="new_inc_pet"
            )
        with c_t:
            inc_tenant_id = st.text_input(
                "Tenant ID (Optional)", placeholder="e.g. tenant_3", key="new_inc_tenant"
            )
        inc_fine = st.number_input("Fine Amount ($)", value=50.0, step=10.0, key="new_inc_fine")
        inc_status = st.selectbox(
            "Status",
            ["reported", "warning_issued", "fine_assessed", "resolved"],
            key="new_inc_status",
        )
        inc_notes = st.text_area(
            "Incident Details",
            placeholder="Resident reported dog unleashed near courtyard.",
            key="new_inc_notes",
        )

        if st.button("Log Animal Incident", key="btn_log_pet_inc"):
            payload = {
                "incident_type": inc_type,
                "incident_date": inc_date.strip() if inc_date.strip() else None,
                "pet_id": inc_pet_id.strip() if inc_pet_id.strip() else None,
                "tenant_id": inc_tenant_id.strip() if inc_tenant_id.strip() else None,
                "fine_amount": float(inc_fine),
                "status": inc_status,
                "notes": inc_notes.strip() if inc_notes.strip() else None,
            }
            res = record_pet_incident_api(payload)
            if res:
                st.success("Animal incident recorded!")
                st.rerun()


def _render_pet_metrics_tab():
    """Render pet demographics, species distribution, vaccination, and rent KPIs."""
    st.markdown("##### 📊 Pet Demographics & Compliance KPIs")
    metrics = get_pet_metrics_api()
    if not metrics:
        st.caption("Pet metrics temporarily unavailable.")
        return

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Active Pets", metrics.get("total_active_pets", 0))
        st.metric(
            "Dogs / Cats",
            f"{metrics.get('total_dogs', 0)} / {metrics.get('total_cats', 0)}",
        )
        st.metric("Expiring Vaccinations", metrics.get("expiring_vaccinations", 0))
    with col2:
        st.metric("Service / ESA Animals", metrics.get("total_service_animals", 0))
        st.metric("Active Incidents", metrics.get("active_incidents", 0))
        st.metric("Monthly Pet Rent", f"${metrics.get('monthly_pet_revenue', 0.0):,.2f}")


def _render_session_access_widget(selected: str, tenant: dict):  # noqa: PLR0912, PLR0915
    """Render 1-click visitor guest pass and lost fob widgets for active session resident."""
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    try:
        creds_resp = list_tenant_credentials_api(tenant_id)
        creds = creds_resp.get("items", []) if creds_resp else []
        active_fobs = [c for c in creds if c.get("status") == "active"]

        passes_resp = list_tenant_guest_passes_api(tenant_id)
        passes = passes_resp.get("items", []) if passes_resp else []
        active_passes = [p for p in passes if p.get("status") == "active"]

        if active_fobs or active_passes:
            st.sidebar.markdown("**🔑 Access and Credentials:**")
            for c in active_fobs[:2]:
                ctype = str(c.get("credential_type", "key_fob")).replace("_", " ").title()
                level = str(c.get("access_level")).title()
                cnum = c.get("credential_number")
                st.sidebar.info(f"**{ctype}** `{cnum}` ({level}) | Status: Active")
            for p in active_passes[:1]:
                g_exp = p.get("valid_until", "")[:10]
                p_code = p.get("access_code")
                p_name = p.get("guest_name")
                st.sidebar.success(
                    f"**Guest Pass:** {p_name} | Code: `{p_code}` (Expires: {g_exp})"
                )

        with st.sidebar.expander("🔑 Quick Guest Pass and Fob Actions"):
            st.markdown("##### 🎟️ Generate Visitor PIN Pass")
            g_name = st.text_input(
                "Guest / Courier Name*",
                placeholder="e.g. Amazon Delivery",
                key=f"sess_gp_name_{selected}",
            )
            g_type = st.selectbox(
                "Pass Type",
                ["visitor", "delivery", "contractor", "dog_walker"],
                key=f"sess_gp_type_{selected}",
            )
            g_hours = st.number_input(
                "Valid Hours",
                min_value=1,
                max_value=168,
                value=24,
                step=1,
                key=f"sess_gp_hrs_{selected}",
            )
            g_notes = st.text_input(
                "Access Notes",
                placeholder="e.g. Leave package by unit door",
                key=f"sess_gp_notes_{selected}",
            )

            if st.button("Generate 6-Digit Guest PIN", key=f"btn_sess_gen_pass_{selected}"):
                if not g_name.strip():
                    st.error("Please enter a guest name.")
                else:
                    payload = {
                        "guest_name": g_name.strip(),
                        "pass_type": g_type,
                        "valid_hours": int(g_hours),
                        "notes": g_notes.strip() if g_notes.strip() else None,
                    }
                    res = session_generate_guest_pass_api(selected, payload)
                    if res and res.get("guest_pass"):
                        gp = res["guest_pass"]
                        code = gp.get("access_code")
                        st.success(f"Guest pass generated! Code: **{code}** (Valid for {g_hours}h)")

            st.markdown("---")
            st.markdown("##### 🚨 Report Lost / Stolen Key Fob")
            if active_fobs:
                fob_opts = {
                    c["id"]: f"{c.get('credential_number')} ({c.get('credential_type')})"
                    for c in active_fobs
                }
                selected_fob = st.selectbox(
                    "Select Lost Credential",
                    list(fob_opts.keys()),
                    format_func=lambda x: fob_opts[x],
                    key=f"sess_lost_fob_select_{selected}",
                )
                fob_reason = st.text_input(
                    "Deactivation Reason",
                    value="Resident reported lost key fob",
                    key=f"sess_lost_reason_{selected}",
                )
                fob_fee_check = st.checkbox(
                    "Assess $50.00 Replacement Fee",
                    value=True,
                    key=f"sess_lost_fee_cb_{selected}",
                )
                if st.button("Deactivate and Report Lost", key=f"btn_sess_report_lost_{selected}"):
                    lost_res = session_report_lost_fob_api(
                        selected,
                        {
                            "credential_id": selected_fob,
                            "deactivation_reason": fob_reason.strip(),
                            "charge_replacement_fee": fob_fee_check,
                        },
                    )
                    if lost_res and lost_res.get("credential"):
                        st.warning("Credential deactivated! Replacement billing item assessed.")
            else:
                st.caption("No active fobs currently registered.")
    except Exception as e:
        st.sidebar.caption(f"Access actions temporarily unavailable: {e}")


def _render_access_credentials_tab():
    """Render list of credentials with search and new credential issuance form."""
    creds_resp = list_access_credentials_api()
    items = creds_resp.get("items", []) if creds_resp else []
    total = creds_resp.get("total", len(items)) if creds_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** active credentials.")
    for c in items[:6]:
        cnum = c.get("credential_number")
        ctype = str(c.get("credential_type")).replace("_", " ").title()
        stat = str(c.get("status")).upper()
        cname = c.get("assigned_to_name", "Resident")
        st.markdown(f"- **{cnum}** ({ctype}) | Assigned: `{cname}` | Status: **{stat}**")

    with st.expander("➕ Issue New Key Fob / Credential"):
        c_tenant = st.text_input("Tenant ID*", placeholder="e.g. tenant_1", key="new_cred_tenant")
        c_unit = st.text_input("Unit ID*", placeholder="e.g. unit_101", key="new_cred_unit")
        c_type = st.selectbox(
            "Credential Type",
            ["key_fob", "access_card", "mobile_key", "pin_code"],
            key="new_cred_type",
        )
        c_num = st.text_input(
            "Credential Number (Optional)",
            placeholder="Auto-generated if blank",
            key="new_cred_num",
        )
        c_level = st.selectbox(
            "Access Level",
            ["standard", "all_access", "parking_only", "resident_staff"],
            key="new_cred_level",
        )
        c_name = st.text_input(
            "Assigned To Name",
            placeholder="e.g. Sarah Chen",
            key="new_cred_name",
        )
        c_fee = st.number_input("Replacement Fee ($)", value=50.0, step=5.0, key="new_cred_fee")

        if st.button("Issue Credential", key="btn_create_cred"):
            if not c_tenant.strip() or not c_unit.strip():
                st.error("Tenant ID and Unit ID are required.")
            else:
                payload = {
                    "tenant_id": c_tenant.strip(),
                    "unit_id": c_unit.strip(),
                    "credential_type": c_type,
                    "credential_number": c_num.strip() if c_num.strip() else None,
                    "access_level": c_level,
                    "assigned_to_name": c_name.strip() if c_name.strip() else None,
                    "replacement_fee": float(c_fee),
                }
                res = create_access_credential_api(payload)
                if res and res.get("credential"):
                    num = res["credential"].get("credential_number")
                    st.success(f"Credential issued successfully! ID: **{num}**")


def _render_guest_passes_tab():
    """Render list of guest passes with issuance form."""
    passes_resp = list_guest_passes_api()
    items = passes_resp.get("items", []) if passes_resp else []
    total = passes_resp.get("total", len(items)) if passes_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** guest passes.")
    for p in items[:6]:
        gname = p.get("guest_name")
        code = p.get("access_code")
        stat = str(p.get("status")).upper()
        ptype = str(p.get("pass_type")).title()
        uses = f"{p.get('uses_count', 0)}/{p.get('max_uses', 1)}"
        p_summary = f"- **{gname}** ({ptype}) | PIN: `{code}` | Uses: `{uses}` | Status: **{stat}**"
        st.markdown(p_summary)

    with st.expander("➕ Generate Guest Pass"):
        gp_tenant = st.text_input("Tenant ID*", placeholder="e.g. tenant_1", key="man_gp_tenant")
        gp_unit = st.text_input("Unit ID*", placeholder="e.g. unit_101", key="man_gp_unit")
        gp_guest = st.text_input(
            "Guest Name*",
            placeholder="e.g. John Courier",
            key="man_gp_guest",
        )
        gp_type = st.selectbox(
            "Pass Type",
            ["visitor", "delivery", "contractor", "dog_walker"],
            key="man_gp_type",
        )
        gp_uses = st.number_input(
            "Max Uses",
            min_value=1,
            max_value=50,
            value=1,
            step=1,
            key="man_gp_uses",
        )

        if st.button("Create Visitor Pass", key="btn_man_create_gp"):
            if not gp_tenant.strip() or not gp_unit.strip() or not gp_guest.strip():
                st.error("Tenant ID, Unit ID, and Guest Name are required.")
            else:
                payload = {
                    "tenant_id": gp_tenant.strip(),
                    "unit_id": gp_unit.strip(),
                    "guest_name": gp_guest.strip(),
                    "pass_type": gp_type,
                    "max_uses": int(gp_uses),
                }
                res = create_guest_pass_api(payload)
                if res and res.get("guest_pass"):
                    code = res["guest_pass"].get("access_code")
                    st.success(f"Guest pass generated! Access Code: **{code}**")


def _render_intercom_directory_tab():
    """Render building intercom callbox directory and entry form."""
    dir_resp = list_intercom_entries_api()
    items = dir_resp.get("items", []) if dir_resp else []

    st.caption(f"Showing **{len(items)}** callbox directory listings.")
    for d in items[:6]:
        dcode = d.get("directory_code")
        dname = d.get("display_name")
        phone = d.get("forwarding_phone")
        buzzer = "Active" if d.get("buzzer_enabled") else "Disabled"
        st.markdown(f"- **#{dcode}**: {dname} | Phone: `{phone}` | Buzzer: **{buzzer}**")

    with st.expander("➕ Add Intercom Listing"):
        dir_tenant = st.text_input("Tenant ID*", placeholder="e.g. tenant_1", key="new_dir_tenant")
        dir_unit = st.text_input("Unit ID*", placeholder="e.g. unit_101", key="new_dir_unit")
        dir_name = st.text_input("Display Name*", placeholder="e.g. Chen, S.", key="new_dir_name")
        dir_code = st.text_input("Directory Code*", placeholder="e.g. 101", key="new_dir_code")
        dir_phone = st.text_input(
            "Forwarding Phone*",
            placeholder="e.g. +1-555-0101",
            key="new_dir_phone",
        )
        dir_buzzer = st.checkbox("Buzzer Enabled", value=True, key="new_dir_buzzer")

        if st.button("Save Callbox Listing", key="btn_save_dir_entry"):
            fields = [
                dir_tenant.strip(),
                dir_unit.strip(),
                dir_name.strip(),
                dir_code.strip(),
                dir_phone.strip(),
            ]
            if not all(fields):
                st.error("All required fields must be filled.")
            else:
                payload = {
                    "tenant_id": dir_tenant.strip(),
                    "unit_id": dir_unit.strip(),
                    "display_name": dir_name.strip(),
                    "directory_code": dir_code.strip(),
                    "forwarding_phone": dir_phone.strip(),
                    "buzzer_enabled": dir_buzzer,
                }
                res = create_intercom_entry_api(payload)
                if res and res.get("entry"):
                    st.success("Callbox listing saved successfully!")


def _render_access_metrics_tab():
    """Render portfolio access control KPIs."""
    metrics = get_access_control_metrics_api()
    if not metrics:
        st.info("No access control metrics available.")
        return

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Credentials", metrics.get("total_credentials", 0))
        st.metric("Active Credentials", metrics.get("active_credentials", 0))
        st.metric("Lost Fobs Reported", metrics.get("lost_credentials", 0))
        st.metric(
            "Replacement Fees",
            f"${metrics.get('replacement_fees_assessed', 0.0):,.2f}",
        )
    with col2:
        st.metric("Active Guest Passes", metrics.get("active_guest_passes", 0))
        st.metric("Total Guest Entries", metrics.get("total_guest_entries", 0))
        st.metric("Callbox Listings", metrics.get("intercom_directory_count", 0))
        st.metric("Mobile Keys", metrics.get("mobile_keys_count", 0))


def _render_access_control_board():
    """Render resident access control, key fobs, and visitor passes expander in sidebar."""
    with st.sidebar.expander("🔑 Access Control and Key Fobs"):
        try:
            views = [
                "Credentials & Fobs",
                "Guest Passes",
                "Intercom Directory",
                "Access KPIs",
            ]
            a_tab = st.radio(
                "Access Management View",
                views,
                horizontal=True,
                key="access_board_tab_radio",
            )
            if a_tab == "Credentials & Fobs":
                _render_access_credentials_tab()
            elif a_tab == "Guest Passes":
                _render_guest_passes_tab()
            elif a_tab == "Intercom Directory":
                _render_intercom_directory_tab()
            else:
                _render_access_metrics_tab()
        except Exception as e:
            st.caption(f"Access control panel temporarily unavailable: {e}")


def _render_pet_registry_board():
    """Render resident pet registry and animal policies expander in sidebar."""
    with st.sidebar.expander("🐾 Pet Registry & Animal Policies"):
        try:
            views = [
                "Pets Directory",
                "Community Policies",
                "Incidents & Complaints",
                "Pet KPIs",
            ]
            p_tab = st.radio(
                "Pet Registry View",
                views,
                horizontal=True,
                key="pet_board_tab_radio",
            )
            if p_tab == "Pets Directory":
                _render_pets_directory_tab()
            elif p_tab == "Community Policies":
                _render_pet_policies_tab()
            elif p_tab == "Incidents & Complaints":
                _render_pet_incidents_tab()
            else:
                _render_pet_metrics_tab()
        except Exception as e:
            st.caption(f"Pet panel temporarily unavailable: {e}")


def _render_session_announcement_widget(selected: str, tenant: dict):  # noqa: PLR0912, PLR0915
    """Render active notices, alert acknowledgments, and resident concierge requests."""
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    try:
        ann_resp = list_tenant_announcements_api(tenant_id)
        items = ann_resp.get("items", []) if ann_resp else []
        active_items = [
            a for a in items if a.get("status") in ("published", "active", "broadcasting")
        ]

        if active_items:
            st.sidebar.markdown("**📢 Active Notices & Alerts:**")
            for a in active_items[:2]:
                prio = str(a.get("priority", "standard")).upper()
                title = a.get("title", "Advisory")
                req_ack = a.get("require_acknowledgment", False)
                stat_badge = "🚨" if prio in ("EMERGENCY", "URGENT") else "ℹ️"
                st.sidebar.warning(f"**{stat_badge} [{prio}]** {title}")
                if req_ack:
                    ack_btn_key = f"ack_alert_{selected}_{a.get('id')}"
                    if st.sidebar.button(f"✅ Acknowledge ({a.get('id')})", key=ack_btn_key):
                        with st.spinner("Submitting safety acknowledgment..."):
                            ack_res = session_acknowledge_alert_api(
                                selected,
                                {
                                    "announcement_id": a.get("id"),
                                    "notes": "Acknowledged via resident session",
                                },
                            )
                            if ack_res:
                                st.sidebar.success("Advisory acknowledged!")
                                st.rerun()
                            else:
                                st.sidebar.error("Failed to record acknowledgment.")

        with st.sidebar.expander("🛎️ Resident Concierge Desk"):
            st.markdown("##### 🛎️ Request Resident Concierge Service")
            c_type = st.selectbox(
                "Service Category",
                [
                    "dry_cleaning",
                    "package_hold",
                    "key_holding",
                    "guest_greeting",
                    "transportation",
                    "housekeeping",
                    "pet_sitting",
                    "plant_watering",
                    "custom",
                ],
                key=f"c_type_sel_{selected}",
            )
            c_prio = st.selectbox(
                "Priority",
                ["standard", "urgent", "low", "high"],
                index=0,
                key=f"c_prio_sel_{selected}",
            )
            c_desc = st.text_input("Service Details / Task Description", key=f"c_desc_{selected}")
            c_instr = st.text_area("Special Instructions", key=f"c_instr_{selected}")
            c_sched = st.text_input(
                "Preferred Date/Time (YYYY-MM-DD)",
                value=datetime.date.today().strftime("%Y-%m-%d"),
                key=f"c_sched_{selected}",
            )

            if st.button("Submit Concierge Request", key=f"btn_sub_concierge_{selected}"):
                if not c_desc.strip():
                    st.error("Please enter a description for the concierge request.")
                else:
                    with st.spinner("Submitting concierge request..."):
                        c_payload = {
                            "request_type": c_type,
                            "priority": c_prio,
                            "description": c_desc.strip(),
                            "instructions": c_instr.strip() or None,
                            "scheduled_time": c_sched.strip() or None,
                        }
                        c_res = session_request_concierge_api(selected, c_payload)
                        if c_res:
                            st.success("Concierge service ticket created!")
                            st.rerun()
                        else:
                            st.error("Failed to submit concierge request.")
    except Exception as e:
        st.sidebar.caption(f"Announcements/concierge session widget unavailable: {e}")


def _render_announcements_active_notices_tab():
    """Render active announcements and emergency alerts list."""
    st.markdown("#### 📢 Active Building Advisories & Broadcast Alerts")
    filter_cat = st.selectbox(
        "Filter Category",
        [
            "all",
            "emergency_alert",
            "maintenance_advisory",
            "policy_update",
            "community_event",
            "general_notice",
        ],
        key="ann_filter_cat_select",
    )
    cat_param = None if filter_cat == "all" else filter_cat
    data = list_announcements_api(category=cat_param)
    items = data.get("items", []) if data else []

    if not items:
        st.info("No active announcements matching the criteria.")
        return

    for item in items:
        ann_id = item.get("id")
        title = item.get("title", "Notice")
        prio = str(item.get("priority", "standard")).upper()
        scope = item.get("target_scope", "portfolio_wide")
        cat = str(item.get("category", "general_notice")).replace("_", " ").title()
        status = item.get("status", "published")
        badge = "🚨" if prio in ("EMERGENCY", "URGENT") else "ℹ️"

        with st.expander(f"{badge} [{prio}] {title} ({ann_id})"):
            st.markdown(f"**Category:** {cat} | **Scope:** `{scope}` | **Status:** `{status}`")
            if item.get("target_unit_id"):
                st.caption(f"Target Unit: `{item.get('target_unit_id')}`")
            if item.get("target_floor"):
                st.caption(f"Target Floor: `{item.get('target_floor')}`")
            st.markdown(f"> {item.get('content')}")
            if item.get("action_instructions"):
                st.info(f"**Instructions:** {item.get('action_instructions')}")

            c1, c2 = st.columns(2)
            with c1:
                if status != "archived" and st.button(
                    "Archive Notice", key=f"btn_arch_ann_{ann_id}"
                ):
                    update_announcement_api(ann_id, {"status": "archived"})
                    st.success("Notice archived.")
                    st.rerun()
            with c2:
                if st.button("Delete Notice", key=f"btn_del_ann_{ann_id}"):
                    delete_announcement_api(ann_id)
                    st.success("Notice deleted.")
                    st.rerun()


def _render_announcements_publish_tab():
    """Render publish announcement form."""
    st.markdown("#### 📝 Compose & Broadcast Announcement")
    title = st.text_input("Announcement Title / Headline", key="ann_pub_title")
    cat = st.selectbox(
        "Category",
        [
            "maintenance_advisory",
            "emergency_alert",
            "policy_update",
            "community_event",
            "general_notice",
        ],
        key="ann_pub_cat",
    )
    prio = st.selectbox(
        "Priority",
        ["standard", "emergency", "urgent", "low"],
        index=0,
        key="ann_pub_prio",
    )
    scope = st.selectbox(
        "Target Audience Scope",
        ["portfolio_wide", "building", "floor", "unit_specific"],
        key="ann_pub_scope",
    )
    b_name = st.text_input("Building / Property Name (Optional)", key="ann_pub_building")
    t_floor = st.text_input("Target Floor (Optional)", key="ann_pub_floor")
    t_unit = st.text_input("Target Unit ID (Optional)", key="ann_pub_unit")
    req_ack = st.checkbox("Require Resident Safety Acknowledgment", key="ann_pub_req_ack")
    content_text = st.text_area("Announcement Notice Content", key="ann_pub_content")
    instructions = st.text_area("Resident Action Instructions (Optional)", key="ann_pub_instr")

    if st.button("Broadcast Notice", key="btn_broadcast_announcement"):
        if not title.strip() or not content_text.strip():
            st.error("Title and notice content are required.")
        else:
            payload = {
                "title": title.strip(),
                "content": content_text.strip(),
                "category": cat,
                "priority": prio,
                "target_scope": scope,
                "target_building": b_name.strip() or None,
                "target_floor": int(t_floor.strip()) if t_floor.strip().isdigit() else None,
                "target_unit_id": t_unit.strip() or None,
                "require_acknowledgment": req_ack,
                "action_instructions": instructions.strip() or None,
                "author_id": "mgmt_desk_01",
            }
            res = create_announcement_api(payload)
            if res:
                st.success("Notice broadcast successfully!")
                st.rerun()
            else:
                st.error("Failed to broadcast announcement.")


def _render_announcements_concierge_tab():
    """Render concierge requests desk."""
    st.markdown("#### 🛎️ Resident Concierge Task Management")
    c_status = st.selectbox(
        "Status Filter",
        ["all", "pending", "in_progress", "completed", "cancelled"],
        key="concierge_desk_status_filter",
    )
    stat_param = None if c_status == "all" else c_status
    data = list_concierge_requests_api(status=stat_param)
    items = data.get("items", []) if data else []

    if not items:
        st.info("No concierge tickets found.")
        return

    for c in items:
        cid = c.get("id")
        ctype = str(c.get("request_type", "custom")).replace("_", " ").title()
        prio = str(c.get("priority", "standard")).upper()
        cstat = c.get("status", "pending")
        desc = c.get("description", "")
        tid = c.get("tenant_id") or "Resident"

        with st.expander(f"🛎️ [{prio}] {ctype} - {desc[:30]}... ({cid})"):
            st.markdown(f"**Resident:** `{tid}` | **Status:** `{cstat}`")
            if c.get("instructions"):
                st.caption(f"Instructions: {c.get('instructions')}")
            if c.get("scheduled_time"):
                st.caption(f"Scheduled: {c.get('scheduled_time')}")

            col1, col2 = st.columns(2)
            with col1:
                if cstat != "completed" and st.button(
                    "Mark Fulfilled", key=f"btn_done_concierge_{cid}"
                ):
                    update_concierge_request_api(cid, {"status": "completed"})
                    st.success("Concierge request completed.")
                    st.rerun()
            with col2:
                if st.button("Cancel Request", key=f"btn_cancel_concierge_{cid}"):
                    delete_concierge_request_api(cid)
                    st.success("Concierge request cancelled.")
                    st.rerun()


def _render_announcements_kpis_tab():
    """Render announcements and emergency broadcast analytics metrics."""
    st.markdown("#### 📊 Community Broadcast & Safety Metrics")
    data = get_announcements_metrics_api()
    metrics = data.get("metrics", {}) if data else {}

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Announcements", metrics.get("total_announcements", 0))
        st.metric("Active Notices", metrics.get("active_announcements", 0))
        st.metric("Active Emergency Alerts", metrics.get("active_emergency_alerts", 0))
    with col2:
        st.metric("Total Acknowledgments", metrics.get("total_acknowledgments", 0))
        st.metric("Total Concierge Tasks", metrics.get("total_concierge_requests", 0))
        st.metric("Pending Concierge Tasks", metrics.get("pending_concierge_requests", 0))


def _render_announcements_board():
    """Render announcements, emergency alerts, and concierge operations board in sidebar."""
    with st.sidebar.expander("📢 Announcements, Alerts & Concierge"):
        try:
            views = [
                "Active Notices",
                "Publish Announcement",
                "Concierge Desk",
                "Broadcast KPIs",
            ]
            v_tab = st.radio(
                "Announcements View",
                views,
                horizontal=True,
                key="announcements_board_tab_radio",
            )
            if v_tab == "Active Notices":
                _render_announcements_active_notices_tab()
            elif v_tab == "Publish Announcement":
                _render_announcements_publish_tab()
            elif v_tab == "Concierge Desk":
                _render_announcements_concierge_tab()
            else:
                _render_announcements_kpis_tab()
        except Exception as e:
            st.caption(f"Announcements board temporarily unavailable: {e}")





def _render_session_move_logistics_widget(selected: str, tenant: dict):  # noqa: PLR0912, PLR0915
    """Render active move-in/out logistics, freight elevator bookings, and 1-click actions."""
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    try:
        moves_resp = list_move_events_api(tenant_id=tenant_id)
        moves = moves_resp.get("items", []) if moves_resp else []
        active_moves = [m for m in moves if m.get("status") in ("scheduled", "in_progress")]

        if active_moves:
            st.sidebar.markdown("**📦 Scheduled Move Logistics:**")
            for m in active_moves[:2]:
                mtype = str(m.get("move_type", "move_in")).replace("_", " ").title()
                mdate = m.get("scheduled_date", "TBD")
                mnum = m.get("move_number", "MOV")
                pct = m.get("checklist_progress_pct", 0.0)
                st.sidebar.info(f"**{mtype}** on {mdate} (#{mnum}) - {pct}% Ready")

        with st.sidebar.expander("📦 Move & Elevator Actions"):
            st.markdown("**Schedule Move Event**")
            m_type = st.selectbox(
                "Move Type",
                ["move_in", "move_out", "internal_transfer"],
                key=f"sb_mtype_{selected}",
            )
            m_date = st.text_input(
                "Move Date (YYYY-MM-DD)",
                value=dt.now(UTC).strftime("%Y-%m-%d"),
                key=f"txt_mdate_{selected}",
            )
            m_mover = st.text_input("Moving Company", key=f"txt_mmover_{selected}")
            if st.button("Schedule Move", key=f"btn_sched_move_{selected}"):
                with st.spinner("Scheduling move event..."):
                    res = session_schedule_move_api(
                        selected,
                        {
                            "move_type": m_type,
                            "scheduled_date": m_date,
                            "moving_company": m_mover,
                        },
                    )
                    if res:
                        st.success("Move event scheduled successfully!")
                        st.rerun()
                    else:
                        st.error("Failed to schedule move.")

            st.markdown("---")
            st.markdown("**Reserve Freight Elevator**")
            e_date = st.text_input(
                "Booking Date (YYYY-MM-DD)",
                value=dt.now(UTC).strftime("%Y-%m-%d"),
                key=f"txt_edate_{selected}",
            )
            e_slot = st.selectbox(
                "Time Slot",
                ["08:00-12:00", "12:00-16:00", "16:00-20:00"],
                key=f"sb_eslot_{selected}",
            )
            if st.button("Reserve Freight Elevator", key=f"btn_res_elev_{selected}"):
                with st.spinner("Reserving elevator slot..."):
                    res = session_reserve_elevator_api(
                        selected,
                        {
                            "booking_date": e_date,
                            "time_slot": e_slot,
                        },
                    )
                    if res:
                        st.success("Freight elevator reserved!")
                        st.rerun()
                    else:
                        st.error("Failed to reserve elevator.")
    except Exception as e:
        st.sidebar.caption(f"Move logistics session widget unavailable: {e}")


def _render_move_logistics_moves_tab():
    """Render list of scheduled moves and interactive checklists."""
    st.markdown("#### 🚚 Scheduled Move Events")
    data = list_move_events_api()
    moves = data.get("items", []) if data else []
    if not moves:
        st.info("No move logistics events scheduled.")
        return

    for m in moves:
        mid = m.get("id")
        mnum = m.get("move_number")
        tname = m.get("tenant_name") or m.get("tenant_id")
        mtype = str(m.get("move_type", "move_in")).replace("_", " ").title()
        status = str(m.get("status", "scheduled")).upper()
        date = m.get("scheduled_date")
        pct = m.get("checklist_progress_pct", 0.0)

        with st.expander(f"{mtype}: {tname} on {date} (#{mnum}) - [{status}] ({pct}%)"):
            st.write(f"**Moving Company:** {m.get('moving_company') or 'Self-managed'}")
            st.write(f"**COI Status:** {str(m.get('coi_status')).upper()}")
            st.write(f"**Loading Dock:** {m.get('loading_dock_assigned') or 'Dock Bay #1'}")
            st.write(f"**Key Handover:** {m.get('key_handover_status')}")

            # Checklist
            items = m.get("checklist_items", [])
            for item in items:
                iid = item.get("id")
                lbl = item.get("label")
                done = item.get("completed", False)
                chk = st.checkbox(lbl, value=done, key=f"chk_step_{mid}_{iid}")
                if chk != done:
                    toggle_move_checklist_api(mid, {"item_id": iid, "completed": chk})
                    st.rerun()

            col1, col2 = st.columns(2)
            with col1:
                if status != "COMPLETED" and st.button(
                    "Mark Move Completed", key=f"btn_done_move_{mid}"
                ):
                    update_move_event_api(mid, {"status": "completed"})
                    st.rerun()
            with col2:
                if m.get("coi_status") != "verified" and st.button(
                    "Approve COI", key=f"btn_appr_coi_{mid}"
                ):
                    update_move_event_api(mid, {"coi_status": "verified"})
                    st.rerun()


def _render_move_logistics_elevators_tab():
    """Render freight elevator bookings and reservation form."""
    st.markdown("#### 🛗 Freight Elevator Reservations")
    data = list_freight_elevator_bookings_api()
    bookings = data.get("items", []) if data else []
    if bookings:
        for b in bookings:
            bid = b.get("id")
            bnum = b.get("booking_number")
            tname = b.get("tenant_name") or b.get("tenant_id")
            date = b.get("booking_date")
            slot = b.get("time_slot")
            stat = str(b.get("status", "confirmed")).upper()
            dep = "Collected" if b.get("deposit_collected") else "Pending"
            st.write(
                f"**#{bnum}** | {tname} | {date} ({slot}) | Status: **{stat}** | Deposit: {dep}"
            )
            if stat == "CONFIRMED" and st.button("Cancel Booking", key=f"btn_canc_elv_{bid}"):
                cancel_freight_elevator_booking_api(bid)
                st.rerun()
    else:
        st.info("No freight elevator reservations found.")

    st.markdown("---")
    st.markdown("##### Book Freight Elevator Slot")
    b_tid = st.text_input("Tenant ID", value="tenant_3", key="txt_book_elv_tid")
    b_uid = st.text_input("Unit ID", value="unit_PH1", key="txt_book_elv_uid")
    b_date = st.text_input(
        "Date (YYYY-MM-DD)", value=dt.now(UTC).strftime("%Y-%m-%d"), key="txt_book_elv_date"
    )
    b_slot = st.selectbox(
        "Slot", ["08:00-12:00", "12:00-16:00", "16:00-20:00"], key="sb_book_elv_slot"
    )
    b_dep = st.checkbox(
        "Security Deposit Collected ($250)", value=True, key="chk_book_elv_deposit"
    )
    if st.button("Reserve Elevator", key="btn_book_elv_submit"):
        res = book_freight_elevator_api(
            {
                "tenant_id": b_tid,
                "unit_id": b_uid,
                "booking_date": b_date,
                "time_slot": b_slot,
                "deposit_collected": b_dep,
            }
        )
        if res:
            st.success("Elevator booked successfully!")
            st.rerun()
        else:
            st.error("Booking failed or slot already reserved.")


def _render_move_logistics_kpis_tab():
    """Render move logistics summary operational metrics."""
    st.markdown("#### 📊 Logistics & Move KPIs")
    metrics = get_move_logistics_metrics_api()
    if metrics:
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Moves", metrics.get("total_moves", 0))
            st.metric("Scheduled Moves", metrics.get("scheduled_moves", 0))
            st.metric("Pending COIs", metrics.get("pending_cois", 0))
        with col2:
            st.metric("Active Elevator Slots", metrics.get("active_elevator_bookings", 0))
            st.metric("Verified COIs", metrics.get("verified_cois", 0))
            pct_val = metrics.get("avg_checklist_progress_pct", 0.0)
            st.metric("Avg Checklist Progress", f"{pct_val}%")
    else:
        st.info("Logistics metrics unavailable.")


def _render_move_logistics_board():
    """Render move logistics and elevator operations board in sidebar."""
    with st.sidebar.expander("📦 Move Logistics & Elevators"):
        try:
            v_tab = st.radio(
                "Move View",
                ["Scheduled Moves", "Freight Elevators", "Logistics KPIs"],
                key="move_logistics_board_tab_radio",
            )
            if v_tab == "Scheduled Moves":
                _render_move_logistics_moves_tab()
            elif v_tab == "Freight Elevators":
                _render_move_logistics_elevators_tab()
            else:
                _render_move_logistics_kpis_tab()
        except Exception as e:
            st.caption(f"Move logistics board temporarily unavailable: {e}")


# ---------------------------------------------------------------------------
# Utility Submetering, Readings & Statements UI
# ---------------------------------------------------------------------------


def _render_session_utilities_widget(selected: str, tenant: dict[str, Any]) -> None:
    """Render 1-click utility telemetry, leak reporting, and readings in resident context."""
    tenant_id = tenant.get("id")
    unit_id = tenant.get("unit_id")
    if not tenant_id and not unit_id:
        return

    with st.sidebar.expander("⚡ Resident Utility Submetering"):
        summary = None
        if tenant_id:
            summary = get_tenant_utilities_summary_api(tenant_id)
        elif unit_id:
            summary = get_unit_utilities_summary_api(unit_id)

        if summary:
            meters = summary.get("meters", [])
            st.caption(f"Active Submeters: **{len(meters)}**")
            elec = summary.get("latest_electricity_kwh", 0.0)
            water = summary.get("latest_water_gallons", 0.0)
            st.caption(f"Latest Usage: 💡 {elec:.1f} kWh | 💧 {water:.1f} gal")

            if summary.get("has_anomaly"):
                st.warning("⚠️ High Consumption Anomaly Detected for this Unit!")
                for an in summary.get("anomalies", []):
                    st.caption(
                        f"Spike: {an.get('consumption')} {an.get('unit_of_measure')} "
                        f"on {an.get('reading_date')}"
                    )

            inv = summary.get("latest_invoice")
            if inv:
                st.caption(
                    f"Current Bill: #{inv.get('invoice_number')} "
                    f"[{str(inv.get('status')).upper()}] - ${inv.get('total_amount', 0.0):,.2f}"
                )

        st.markdown("---")
        st.markdown("##### 📝 Submit Meter Reading")
        r_val = st.number_input(
            "Meter Reading Value",
            min_value=0.0,
            step=1.0,
            value=100.0,
            key=f"sess_util_r_val_{selected}",
        )
        r_type = st.selectbox(
            "Meter Type",
            ["electricity", "water", "gas"],
            key=f"sess_util_r_type_{selected}",
        )
        if st.button("Record Reading", key=f"btn_sess_util_rec_{selected}"):
            res = session_record_meter_reading_api(
                selected,
                {"reading_value": float(r_val), "meter_type": r_type},
            )
            if res and res.get("reading"):
                num = res["reading"].get("id")
                st.success(f"Reading saved: `{num}`")
                st.rerun()

        st.markdown("---")
        st.markdown("##### 🚨 Report Utility Leak")
        leak_type = st.selectbox(
            "Leak / Failure Type",
            ["water", "gas", "electricity"],
            key=f"sess_leak_type_{selected}",
        )
        leak_desc = st.text_input(
            "Description",
            value="Uncontrolled leak detected in resident fixture",
            key=f"sess_leak_desc_{selected}",
        )
        if st.button("Dispatch Leak Work Order", key=f"btn_sess_leak_dispatch_{selected}"):
            l_res = session_report_utility_leak_api(
                selected,
                {"meter_type": leak_type, "description": leak_desc},
            )
            if l_res and l_res.get("work_order"):
                wo_id = l_res["work_order"].get("id")
                st.error(f"EMERGENCY DISPATCH CREATED: `{wo_id}`")
                st.rerun()


def _render_session_insurance_widget(  # noqa: PLR0915
    selected: str, tenant: dict[str, Any]
) -> None:
    """Render 1-click renters insurance submission and claims in resident session context."""
    tenant_id = tenant.get("id")
    unit_id = tenant.get("unit_id")
    if not tenant_id and not unit_id:
        return

    with st.sidebar.expander("🛡️ Resident Renters Insurance"):
        summary = None
        if tenant_id:
            summary = get_tenant_insurance_summary_api(tenant_id)
        elif unit_id:
            summary = get_unit_insurance_summary_api(unit_id)

        if summary:
            is_comp = summary.get("is_compliant", False)
            badge = "🟢 COMPLIANT" if is_comp else "⚠️ NON-COMPLIANT"
            st.markdown(f"**Status:** {badge}")
            pol = summary.get("primary_policy")
            if pol:
                carrier = pol.get("carrier_name", "Unknown")
                p_num = pol.get("policy_number", "Unknown")
                cov = pol.get("liability_coverage_amount", 0.0)
                exp = pol.get("expiration_date", "N/A")
                p_stat = str(pol.get("status", "pending")).replace("_", " ").upper()
                st.caption(f"Policy: **{carrier}** `#{p_num}` [{p_stat}]")
                st.caption(f"Coverage: ${cov:,.2f} | Expires: {exp}")
            else:
                st.caption("No active policy on file. Force-placed fee: $25.00/mo")

            claims_cnt = summary.get("claims_count", 0)
            if claims_cnt > 0:
                st.caption(f"Filed Claims: **{claims_cnt}**")

        st.markdown("---")
        st.markdown("##### 📄 Submit Insurance Proof")
        i_carrier = st.text_input(
            "Insurance Carrier*", value="Lemonade", key=f"sess_ins_carrier_{selected}"
        )
        i_pol_num = st.text_input(
            "Policy Number*", value="POL-998877", key=f"sess_ins_pol_num_{selected}"
        )
        i_cov = st.number_input(
            "Liability Coverage ($)*",
            min_value=0.0,
            step=10000.0,
            value=100000.0,
            key=f"sess_ins_cov_{selected}",
        )
        i_exp = st.text_input(
            "Expiration Date (YYYY-MM-DD)*",
            value="2027-12-31",
            key=f"sess_ins_exp_{selected}",
        )
        if st.button("Submit Insurance Policy", key=f"btn_sess_ins_sub_{selected}") and i_carrier:
            s_res = session_submit_insurance_api(
                selected,
                {
                    "carrier_name": i_carrier,
                    "policy_number": i_pol_num,
                    "liability_coverage_amount": float(i_cov),
                    "expiration_date": i_exp,
                },
            )
            if s_res and s_res.get("policy"):
                p_id = s_res["policy"].get("id")
                st.success(f"Policy submitted: `{p_id}`")
                st.rerun()

        st.markdown("---")
        st.markdown("##### 🚨 File Resident Insurance Claim")
        c_type = st.selectbox(
            "Claim Type",
            ["water_damage", "theft", "fire", "liability", "vandalism", "other"],
            key=f"sess_ins_claim_type_{selected}",
        )
        c_loss = st.number_input(
            "Estimated Loss ($)",
            min_value=0.0,
            step=50.0,
            value=500.0,
            key=f"sess_ins_claim_loss_{selected}",
        )
        c_desc = st.text_input(
            "Claim Description",
            value="Personal property damage due to bathroom leak",
            key=f"sess_ins_claim_desc_{selected}",
        )
        if st.button("File Insurance Claim", key=f"btn_sess_ins_claim_file_{selected}"):
            c_res = session_file_insurance_claim_api(
                selected,
                {
                    "claim_type": c_type,
                    "estimated_loss": float(c_loss),
                    "description": c_desc,
                },
            )
            if c_res and c_res.get("claim"):
                c_num = c_res["claim"].get("claim_number")
                st.success(f"Claim filed: `#{c_num}`")
                st.rerun()


def _render_utilities_readings_tab() -> None:
    """Render telemetry reading logs and manual meter reading submission."""
    readings_resp = list_meter_readings_api(limit=10)
    items = readings_resp.get("items", []) if readings_resp else []
    total = readings_resp.get("total", len(items)) if readings_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** recorded meter readings.")
    for r in items[:5]:
        m_type = str(r.get("meter_type", "utility")).title()
        val = r.get("reading_value", 0.0)
        uom = r.get("unit_of_measure", "units")
        date = r.get("reading_date", "")
        stat = "⚠️ SPIKE" if r.get("is_anomaly") else "✅ Normal"
        unit = r.get("unit_number") or r.get("unit_id")
        st.markdown(f"- **Unit {unit}** - {m_type}: `{val} {uom}` on {date} ({stat})")

    with st.expander("➕ Log Meter Reading"):
        m_id = st.text_input("Meter ID*", value="mtr_101_elec", key="man_util_m_id")
        m_val = st.number_input(
            "Reading Value*", min_value=0.0, step=1.0, value=350.0, key="man_util_m_val"
        )
        m_notes = st.text_input("Notes", placeholder="Routine monthly audit", key="man_util_m_note")
        if st.button("Submit Reading", key="btn_man_util_sub") and m_id:
            res = record_meter_reading_api(
                {"meter_id": m_id, "reading_value": float(m_val), "notes": m_notes}
            )
            if res and res.get("reading"):
                st.success("Reading recorded!")
                st.rerun()


def _render_utilities_invoices_tab() -> None:
    """Render billing statements and RUBS generation."""
    inv_resp = list_utility_invoices_api(limit=10)
    items = inv_resp.get("items", []) if inv_resp else []
    total = inv_resp.get("total", len(items)) if inv_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** utility statements.")
    for inv in items[:5]:
        inv_id = inv.get("id")
        num = inv.get("invoice_number")
        total_amt = inv.get("total_amount", 0.0)
        stat = str(inv.get("status", "draft")).upper()
        unit = inv.get("unit_number") or inv.get("unit_id")
        st.markdown(f"- **#{num}** (Unit {unit}): `${total_amt:,.2f}` [{stat}]")
        if stat == "DRAFT" and st.button("Post to Ledger", key=f"btn_post_ledger_{inv_id}"):
            res = post_utility_invoice_to_ledger_api(inv_id)
            if res:
                st.success(f"Invoice {num} posted to ledger!")
                st.rerun()

    with st.expander("➕ Generate Utility Invoice"):
        i_uid = st.text_input("Unit ID*", value="unit_101", key="gen_inv_uid")
        i_tid = st.text_input("Tenant ID*", value="tenant_1", key="gen_inv_tid")
        i_total = st.number_input(
            "Total Amount ($)*", min_value=1.0, step=5.0, value=75.50, key="gen_inv_amt"
        )
        i_elec = st.number_input(
            "Electricity Portion ($)", min_value=0.0, step=5.0, value=45.0, key="gen_inv_elec"
        )
        i_water = st.number_input(
            "Water Portion ($)", min_value=0.0, step=5.0, value=30.50, key="gen_inv_water"
        )
        if st.button("Create Invoice", key="btn_gen_inv_sub") and i_uid and i_tid:
            inv_res = create_utility_invoice_api(
                {
                    "unit_id": i_uid,
                    "tenant_id": i_tid,
                    "total_amount": float(i_total),
                    "electric_amount": float(i_elec),
                    "water_amount": float(i_water),
                    "gas_amount": 0.0,
                    "trash_amount": 0.0,
                }
            )
            if inv_res and inv_res.get("invoice"):
                st.success("Utility invoice created!")
                st.rerun()


def _render_utilities_anomalies_tab() -> None:
    """Render consumption anomaly monitor."""
    st.markdown("#### 🚨 Consumption Spikes & Leaks")
    anom_resp = list_meter_readings_api(anomalies_only=True, limit=10)
    items = anom_resp.get("items", []) if anom_resp else []

    if not items:
        st.info("✅ No consumption anomalies detected across property meters.")
        return

    st.warning(f"⚠️ {len(items)} Active Consumption Anomaly / Spike(s) Flagged!")
    for a in items:
        m_type = str(a.get("meter_type", "utility")).title()
        cons = a.get("consumption", 0.0)
        uom = a.get("unit_of_measure", "")
        date = a.get("reading_date", "")
        notes = a.get("anomaly_notes") or "Spike >50% above baseline"
        unit = a.get("unit_number") or a.get("unit_id")
        st.markdown(f"- **Unit {unit}** ({m_type}): `{cons} {uom}` on {date} — *{notes}*")


def _render_utilities_kpis_tab() -> None:
    """Render utility submetering and conservation KPIs."""
    st.markdown("#### 📊 Utility Submetering KPIs")
    metrics = get_utility_metrics_api()
    if metrics:
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Submeters", metrics.get("total_meters", 0))
            st.metric("Total Invoiced", f"${metrics.get('total_invoiced_amount', 0.0):,.2f}")
            st.metric("Consumption Spikes", metrics.get("active_anomalies", 0))
        with col2:
            st.metric("Total Consumption", f"{metrics.get('total_consumption', 0.0):,.1f}")
            st.metric("Paid Invoices", metrics.get("paid_invoices_count", 0))
            st.metric("Collection Rate", f"{metrics.get('collection_rate_pct', 0.0)}%")
    else:
        st.info("Utility metrics unavailable.")


def _render_utilities_board() -> None:
    """Render utility submetering and RUBS operations board in sidebar."""
    with st.sidebar.expander("⚡ Utility Submetering & RUBS"):
        try:
            u_tab = st.radio(
                "Utility View",
                [
                    "Readings & Telemetry",
                    "Invoices & Billing",
                    "Anomaly Monitor",
                    "Submetering KPIs",
                ],
                key="utility_board_tab_radio",
            )
            if u_tab == "Readings & Telemetry":
                _render_utilities_readings_tab()
            elif u_tab == "Invoices & Billing":
                _render_utilities_invoices_tab()
            elif u_tab == "Anomaly Monitor":
                _render_utilities_anomalies_tab()
            else:
                _render_utilities_kpis_tab()
        except Exception as e:
            st.caption(f"Utilities board temporarily unavailable: {e}")

def _render_insurance_policies_tab() -> None:
    """Render registered renters insurance policies and submission form."""
    pol_resp = list_insurance_policies_api(limit=10)
    items = pol_resp.get("items", []) if pol_resp else []
    total = pol_resp.get("total", len(items)) if pol_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** insurance policies.")
    for p in items[:5]:
        p_id = p.get("id")
        carrier = p.get("carrier_name", "Unknown")
        p_num = p.get("policy_number", "Unknown")
        stat = str(p.get("status", "pending")).replace("_", " ").upper()
        cov = p.get("liability_coverage_amount", 0.0)
        exp = p.get("expiration_date", "N/A")
        unit = p.get("unit_number") or p.get("unit_id")
        st.markdown(f"- **Unit {unit}** - {carrier} `#{p_num}` [{stat}] | ${cov:,.2f} | Exp: {exp}")
        if p.get("status") in ("expired", "lapsed", "rejected") and st.button(
            "Assess $25 Fee", key=f"btn_assess_pol_fee_{p_id}"
        ):
            res = assess_insurance_fee_api(p_id)
            if res:
                st.warning(f"Force-placed fee assessed: {res.get('transaction_id')}")
                st.rerun()

    with st.expander("➕ Register Insurance Policy"):
        p_uid = st.text_input("Unit ID*", value="unit_101", key="reg_ins_uid")
        p_tid = st.text_input("Tenant ID*", value="tenant_1", key="reg_ins_tid")
        p_carrier = st.text_input("Insurance Carrier*", value="State Farm", key="reg_ins_carrier")
        p_num_in = st.text_input("Policy Number*", value="SF-889900", key="reg_ins_pnum")
        p_cov_in = st.number_input(
            "Liability Coverage ($)*",
            min_value=0.0,
            step=10000.0,
            value=100000.0,
            key="reg_ins_cov",
        )
        p_exp_in = st.text_input("Expiration Date*", value="2027-12-31", key="reg_ins_exp")
        if st.button("Register Policy", key="btn_reg_ins_sub") and p_carrier and p_num_in:
            c_res = create_insurance_policy_api(
                {
                    "unit_id": p_uid,
                    "tenant_id": p_tid,
                    "carrier_name": p_carrier,
                    "policy_number": p_num_in,
                    "liability_coverage_amount": float(p_cov_in),
                    "expiration_date": p_exp_in,
                }
            )
            if c_res and c_res.get("policy"):
                st.success("Insurance policy registered!")
                st.rerun()


def _render_insurance_verification_tab() -> None:
    """Render COI verification queue for property management."""
    st.markdown("#### 📋 Policy Verification Queue")
    queue_resp = list_insurance_policies_api(status="pending_verification", limit=10)
    items = queue_resp.get("items", []) if queue_resp else []

    if not items:
        st.info("✅ Verification queue clear: No pending insurance policies.")
        return

    st.warning(f"⚠️ {len(items)} Policy/Policies Pending Review & Verification")
    for p in items:
        p_id = p.get("id")
        carrier = p.get("carrier_name")
        p_num = p.get("policy_number")
        cov = p.get("liability_coverage_amount", 0.0)
        unit = p.get("unit_number") or p.get("unit_id")
        t_name = p.get("tenant_name") or p.get("tenant_id")
        st.markdown(
            f"**Resident:** {t_name} (Unit {unit}) — **{carrier}** `#{p_num}` (${cov:,.2f})"
        )

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("✅ Approve", key=f"btn_appr_pol_{p_id}"):
                res = verify_insurance_policy_api(
                    p_id, {"is_approved": True, "verification_notes": "COI verified compliant"}
                )
                if res:
                    st.success("Policy approved!")
                    st.rerun()
        with col2:
            if st.button("❌ Reject", key=f"btn_rej_pol_{p_id}"):
                res = verify_insurance_policy_api(
                    p_id,
                    {
                        "is_approved": False,
                        "verification_notes": "Policy rejected - insufficient liability",
                    },
                )
                if res:
                    st.error("Policy rejected.")
                    st.rerun()
        with col3:
            if st.button("⚡ Assess Fee", key=f"btn_fee_pol_{p_id}"):
                res = assess_insurance_fee_api(p_id)
                if res:
                    st.warning("Fee posted to ledger.")
                    st.rerun()


def _render_insurance_claims_tab() -> None:
    """Render resident claims intake, review, and adjuster settlement."""
    claims_resp = list_insurance_claims_api(limit=10)
    items = claims_resp.get("items", []) if claims_resp else []
    total = claims_resp.get("total", len(items)) if claims_resp else 0

    st.caption(f"Showing **{len(items)}** of **{total}** resident claims.")
    for c in items[:5]:
        c_id = c.get("id")
        num = c.get("claim_number")
        c_type = str(c.get("claim_type", "loss")).replace("_", " ").title()
        stat = str(c.get("status", "submitted")).upper()
        loss = c.get("estimated_loss", 0.0)
        settled = c.get("settled_amount", 0.0)
        unit = c.get("unit_number") or c.get("unit_id")
        st.markdown(
            f"- **Claim #{num}** ({c_type}) [Unit {unit}]: `{stat}` | "
            f"Est: ${loss:,.2f} | Settled: ${settled:,.2f}"
        )
        if stat in ("SUBMITTED", "UNDER_REVIEW") and st.button(
            "Settle Claim ($)", key=f"btn_settle_claim_{c_id}"
        ):
            res = update_insurance_claim_api(
                c_id,
                {
                    "status": "approved",
                    "settled_amount": float(loss),
                    "resolution_notes": "Approved in full",
                },
            )
            if res:
                st.success(f"Claim #{num} approved and settled!")
                st.rerun()

    with st.expander("➕ File Resident Claim"):
        c_uid = st.text_input("Unit ID*", value="unit_101", key="file_clm_uid")
        c_tid = st.text_input("Tenant ID*", value="tenant_1", key="file_clm_tid")
        c_type_in = st.selectbox(
            "Claim Type*",
            ["water_damage", "theft", "fire", "liability", "vandalism", "other"],
            key="file_clm_type",
        )
        c_loss_in = st.number_input(
            "Estimated Loss ($)*", min_value=1.0, step=50.0, value=750.0, key="file_clm_loss"
        )
        c_desc_in = st.text_input(
            "Description*", value="Water pipe leak damage to rug", key="file_clm_desc"
        )
        if st.button("Submit Claim", key="btn_file_clm_sub") and c_uid and c_tid:
            res = create_insurance_claim_api(
                {
                    "unit_id": c_uid,
                    "tenant_id": c_tid,
                    "claim_type": c_type_in,
                    "estimated_loss": float(c_loss_in),
                    "description": c_desc_in,
                }
            )
            if res and res.get("claim"):
                st.success("Claim filed successfully!")
                st.rerun()


def _render_insurance_kpis_tab() -> None:
    """Render renters insurance compliance, coverage, and claim KPIs."""
    st.markdown("#### 📊 Renters Insurance & Claims KPIs")
    metrics = get_insurance_metrics_api()
    if metrics:
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Policies", metrics.get("total_policies", 0))
            st.metric("Active & Compliant", metrics.get("active_policies", 0))
            st.metric("Non-Compliant Policies", metrics.get("non_compliant_policies", 0))
            st.metric("Compliance Rate", f"{metrics.get('compliance_rate_pct', 0.0)}%")
        with col2:
            st.metric("Total Claims", metrics.get("total_claims", 0))
            st.metric("Pending Claims", metrics.get("pending_claims", 0))
            st.metric("Total Claimed Loss", f"${metrics.get('total_claimed_loss', 0.0):,.2f}")
            st.metric("Approved Settlements", f"${metrics.get('total_approved_amount', 0.0):,.2f}")
    else:
        st.info("Insurance metrics unavailable.")


def _render_insurance_compliance_board() -> None:
    """Render renters insurance compliance, verification queue & claims board in sidebar."""
    with st.sidebar.expander("🛡️ Renters Insurance & Claims"):
        try:
            ins_tab = st.radio(
                "Insurance View",
                [
                    "Active Policies & COIs",
                    "Verification Queue",
                    "Resident Claims",
                    "Compliance KPIs",
                ],
                key="insurance_board_tab_radio",
            )
            if ins_tab == "Active Policies & COIs":
                _render_insurance_policies_tab()
            elif ins_tab == "Verification Queue":
                _render_insurance_verification_tab()
            elif ins_tab == "Resident Claims":
                _render_insurance_claims_tab()
            else:
                _render_insurance_kpis_tab()
        except Exception as e:
            st.caption(f"Insurance board temporarily unavailable: {e}")


def _render_session_sublets_widget(  # noqa: PLR0915
    session_id: str, tenant: dict[str, Any]
) -> None:
    """Render 1-click sublet submission and rental report in resident session context."""
    tenant_id = tenant.get("id")
    if not tenant_id:
        return

    st.markdown("**🤝 Subletting & Occupancy**")
    try:
        summary = get_tenant_sublet_summary_api(tenant_id)
        active_sub = summary.get("active_sublet") if summary else None
        if active_sub:
            sub_id = active_sub.get("id", "")
            sub_name = active_sub.get("subtenant_name", "")
            stat = str(active_sub.get("status", "")).upper()
            dates = f"{active_sub.get('start_date', '')} to {active_sub.get('end_date', '')}"
            st.caption(f"Active Sublet `{sub_id}`: **{sub_name}** [{stat}] ({dates})")
        else:
            st.caption("No active sublets on record for resident.")
    except Exception:
        st.caption("Sublet status unavailable.")

    with st.expander("🤝 Request Sublet / Roommate"):
        sub_name = st.text_input(
            "Subtenant / Roommate Full Name", key=f"sess_sub_name_{session_id}"
        )
        sub_email = st.text_input("Subtenant Email", key=f"sess_sub_email_{session_id}")
        sub_phone = st.text_input("Subtenant Phone", key=f"sess_sub_phone_{session_id}")
        col_st1, col_st2 = st.columns(2)
        with col_st1:
            start_date = st.text_input(
                "Start Date (YYYY-MM-DD)",
                value=dt.now(UTC).date().isoformat(),
                key=f"sess_sub_start_{session_id}",
            )
        with col_st2:
            end_date = st.text_input(
                "End Date (YYYY-MM-DD)",
                value=(dt.now(UTC).date() + datetime.timedelta(days=90)).isoformat(),
                key=f"sess_sub_end_{session_id}",
            )
        sub_type = st.selectbox(
            "Sublet Type",
            ["full_unit", "partial_room", "roommate_replacement", "lease_assignment"],
            key=f"sess_sub_type_{session_id}",
        )
        proposed_rent = st.number_input(
            "Proposed Monthly Rent ($)",
            min_value=0.0,
            value=float(tenant.get("monthly_rent") or 1500.0),
            key=f"sess_sub_rent_{session_id}",
        )
        reason = st.text_area(
            "Reason / Special Notes",
            key=f"sess_sub_reason_{session_id}",
        )
        if st.button("Submit Sublet Request", key=f"btn_sess_sub_submit_{session_id}"):
            if not sub_name or not sub_email:
                st.error("Subtenant name and email are required.")
            else:
                payload = {
                    "subtenant_name": sub_name,
                    "subtenant_email": sub_email,
                    "subtenant_phone": sub_phone,
                    "start_date": start_date,
                    "end_date": end_date,
                    "sublet_type": sub_type,
                    "monthly_rent": proposed_rent,
                    "reason": reason,
                }
                res = session_submit_sublet_api(session_id, payload)
                if res:
                    st.success(res.get("message", "Sublet request submitted!"))
                    st.rerun()

    with st.expander("🚨 Report Unauthorized Short-Term Rental"):
        platform = st.selectbox(
            "Platform / Type",
            ["airbnb", "vrbo", "craigslist", "booking_com", "neighbor_report", "other"],
            key=f"sess_ura_platform_{session_id}",
        )
        listing_url = st.text_input(
            "Listing URL (optional)",
            key=f"sess_ura_url_{session_id}",
        )
        evidence = st.text_area(
            "Evidence / Description",
            placeholder="Observed lockbox on door and weekend guests arriving with luggage...",
            key=f"sess_ura_evidence_{session_id}",
        )
        if st.button("Log Unauthorized Rental Report", key=f"btn_sess_ura_submit_{session_id}"):
            if not evidence:
                st.error("Evidence description is required.")
            else:
                payload = {
                    "platform": platform,
                    "listing_url": listing_url,
                    "evidence_summary": evidence,
                }
                res = session_report_unauthorized_rental_api(session_id, payload)
                if res:
                    st.success(res.get("message", "Report logged for management investigation!"))
                    st.rerun()


def _render_sublet_requests_tab() -> None:
    """Render sublet requests list and review actions in sidebar."""
    status_filter = st.selectbox(
        "Filter Sublet Status",
        ["all", "pending", "approved", "active", "completed", "rejected"],
        key="sublet_filter_status",
    )
    stat_val = None if status_filter == "all" else status_filter
    requests_list = list_sublet_requests_api(status=stat_val)

    st.caption(f"Showing **{len(requests_list)}** sublet requests.")
    for s in requests_list[:5]:
        s_id = str(s.get("id") or "")
        if not s_id:
            continue
        name = s.get("subtenant_name", "Unknown")
        sub_type = s.get("sublet_type", "full_unit")
        stat = str(s.get("status", "pending")).upper()
        rent = s.get("monthly_rent", 0.0)
        fee_paid = "✅ Fee Paid" if s.get("fee_paid") else "⚠️ Fee Unpaid"
        dates = f"{s.get('start_date', '')} to {s.get('end_date', '')}"
        unit = s.get("unit_number") or s.get("unit_id")
        st.markdown(f"- **Unit {unit}** - {name} ({sub_type}) [{stat}] | ${rent:,.2f} | {fee_paid}")
        st.caption(f"Dates: {dates}")

        if s.get("status") in ("pending", "background_check"):
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Approve & Post Fee", key=f"btn_appr_sub_{s_id}"):
                    res = approve_sublet_request_api(
                        s_id, reviewed_by="Property Management", assess_fee=True
                    )
                    if res:
                        st.success("Sublet approved!")
                        st.rerun()
            with c2:
                if st.button("Reject Request", key=f"btn_rej_sub_{s_id}"):
                    res = reject_sublet_request_api(
                        s_id, reason="Policy limit reached", reviewed_by="Property Management"
                    )
                    if res:
                        st.info("Sublet request rejected.")
                        st.rerun()


def _render_sublet_occupants_tab() -> None:
    """Render registered occupants, guests, and check-in/out records."""
    type_filter = st.selectbox(
        "Occupant Type Filter",
        ["all", "subtenant", "temporary_guest", "replacement_roommate", "permanent_occupant"],
        key="occupant_type_filter",
    )
    type_val = None if type_filter == "all" else type_filter
    occupants = list_occupants_api(status="active")
    if type_val:
        occupants = [o for o in occupants if o.get("occupant_type") == type_val]

    st.caption(f"Showing **{len(occupants)}** active registered occupants.")
    for o in occupants[:5]:
        o_id = str(o.get("id") or "")
        if not o_id:
            continue
        name = o.get("full_name", "Unknown")
        occ_type = o.get("occupant_type", "subtenant")
        unit = o.get("unit_number") or o.get("unit_id")
        dates = f"Check-in: {o.get('check_in_date', '')}"
        id_badge = "🪪 ID Verified" if o.get("id_verified") else "⚠️ Unverified ID"
        st.markdown(f"- **Unit {unit}**: {name} ({occ_type}) | {id_badge} | {dates}")
        if st.button("Mark Departed", key=f"btn_dep_occ_{o_id}"):
            res = update_occupant_api(o_id, {"status": "departed"})
            if res:
                st.success(f"{name} marked as departed.")
                st.rerun()


def _render_sublet_alerts_tab() -> None:
    """Render unauthorized short-term rental listings and fine assessments."""
    alerts = list_unauthorized_rental_alerts_api()
    st.caption(f"Showing **{len(alerts)}** short-term rental incident alerts.")
    for a in alerts[:5]:
        a_id = str(a.get("id") or "")
        if not a_id:
            continue
        platform = str(a.get("platform", "rental")).upper()
        unit = a.get("unit_number") or a.get("unit_id")
        stat = str(a.get("status", "suspected")).upper()
        evid = a.get("evidence_summary", "")
        fine = a.get("penalty_fee", 0.0)
        st.markdown(f"- **Unit {unit}** - [{platform}] [{stat}] | Fine: ${fine:,.2f}")
        st.caption(f"Evidence: {evid[:90]}...")

        if a.get("status") in ("suspected", "investigating"):
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Mark Investigated", key=f"btn_inv_ura_{a_id}"):
                    res = update_unauthorized_rental_alert_api(
                        a_id, {"status": "investigating", "investigated_by": "Compliance Lead"}
                    )
                    if res:
                        st.info("Status updated to investigating.")
                        st.rerun()
            with c2:
                if st.button("Confirm & Fine ($250)", key=f"btn_fine_ura_{a_id}"):
                    res = assess_unauthorized_rental_fine_api(a_id, fine_amount=250.0)
                    if res:
                        st.warning("Violation fine assessed to tenant ledger!")
                        st.rerun()


def _render_sublet_kpis_tab() -> None:
    """Render portfolio subletting, occupancy limits, and rental alert KPIs."""
    metrics = get_sublet_metrics_api()
    if metrics:
        c1, c2 = st.columns(2)
        with c1:
            st.metric("Total Sublet Requests", metrics.get("total_sublet_requests", 0))
            st.metric("Active Sublets", metrics.get("active_sublets", 0))
            st.metric("Registered Occupants", metrics.get("total_registered_occupants", 0))
        with c2:
            st.metric("Pending Requests", metrics.get("pending_requests", 0))
            st.metric("Rental Alerts", metrics.get("total_rental_alerts", 0))
            st.metric(
                "Admin Fees Collected",
                f"${metrics.get('total_administrative_fees_collected', 0.0):,.2f}",
            )
    else:
        st.info("Subletting metrics unavailable.")


def _render_subletting_board() -> None:
    """Render resident subletting, roommate replacement & occupancy operations board."""
    with st.sidebar.expander("🤝 Subletting & Occupancy"):
        try:
            sub_tab = st.radio(
                "Subletting View",
                [
                    "Sublet Requests",
                    "Guest Registry",
                    "Unauthorized Rental Alerts",
                    "Occupancy KPIs",
                ],
                key="sublet_board_tab_radio",
            )
            if sub_tab == "Sublet Requests":
                _render_sublet_requests_tab()
            elif sub_tab == "Guest Registry":
                _render_sublet_occupants_tab()
            elif sub_tab == "Unauthorized Rental Alerts":
                _render_sublet_alerts_tab()
            else:
                _render_sublet_kpis_tab()
        except Exception as e:
            st.caption(f"Subletting board temporarily unavailable: {e}")


def display_sidebar():
    _init_config()
    st.sidebar.caption(f"API: {API_BASE_URL}")
    _render_health_status()
    _render_reset_chat()
    _render_session_history()
    _render_model_selector()
    active_collection = _render_collection_picker()
    _render_collection_insights(active_collection)
    _render_batch_rechunk(active_collection)
    _render_upload_document(active_collection)
    _render_refresh_documents(active_collection)
    _render_document_inspector()
    _render_retrieval_filters()
    _render_document_list()
    _render_feedback_analytics()
    _render_feedback_review()
    _render_csat_and_agent_scorecards()
    _render_support_triage_analytics()
    _render_quick_responses_panel()
    _render_webhook_manager()
    _render_sla_manager()
    _render_support_agents_and_workload()
    _render_tenant_and_property_directory()
    _render_maintenance_board()
    _render_billing_board()
    _render_lease_renewals_board()
    _render_inspections_board()
    _render_packages_board()
    _render_amenity_reservations_board()
    _render_parking_management_board()
    _render_pet_registry_board()
    _render_access_control_board()
    _render_incidents_violations_board()
    _render_announcements_board()
    _render_move_logistics_board()
    _render_utilities_board()
    _render_insurance_compliance_board()
    _render_subletting_board()
    _render_pm_board()
    _render_security_deposits_board()
    _render_leasing_crm_board()
    _render_owner_portal_board()
    _render_evictions_board()
    _render_accommodations_board()
    _render_transfers_board()
    _render_compliance_and_facility_boards()
    _render_knowledge_studio()
    _render_ops_metrics()


def _render_compliance_and_facility_boards() -> None:
    """Render turnover, asset, pest control, and key/lockbox operations boards."""
    _render_turnovers_board()
    _render_assets_board()
    _render_pest_board()
    _render_keys_board()
    _render_waste_board()


def _render_session_pm_widget(
    session_id: str, tenant: dict[str, Any]
) -> None:
    """Render 1-click preventative maintenance & Notice of Entry widget for a resident session."""
    tenant_id = str(tenant.get("id") or "")
    if not tenant_id:
        return

    with st.expander("🔧 Preventative Maintenance & Entry Notice"):
        summary = get_tenant_pm_summary_api(tenant_id)
        if summary:
            status = str(summary.get("compliance_status", "compliant")).upper()
            overdue = summary.get("overdue_count", 0)
            st.markdown(f"**Compliance:** `{status}` | **Overdue:** `{overdue}`")
            next_task = summary.get("next_scheduled_task")
            if next_task:
                t_id = str(next_task.get("id") or "")
                cat = str(next_task.get("category", "pm")).replace("_", " ").title()
                s_date = next_task.get("scheduled_date", "N/A")
                sent = "✅ Sent" if next_task.get("entry_notice_sent") else "⏳ Pending"
                st.caption(f"Next: {cat} on {s_date} (Notice: {sent})")
                if (
                    t_id
                    and not next_task.get("entry_notice_sent")
                    and st.button("Send 24h Entry Notice", key=f"btn_sess_pm_notice_{session_id}")
                ):
                    res = session_send_pm_entry_notice_api(
                        session_id,
                        {
                            "task_id": t_id,
                            "notice_notes": "Dispatched from resident support session.",
                            "consent_status": "granted",
                        },
                    )
                    if res:
                        st.success("24h Notice of Entry dispatched!")
                        st.rerun()

        st.divider()
        st.caption("Quick Schedule PM Inspection")
        schedules = list_pm_schedules_api(is_active=True)
        sched_options = {s["id"]: s["title"] for s in schedules if s.get("id")}
        if sched_options:
            sel_sched = st.selectbox(
                "PM Program",
                list(sched_options.keys()),
                format_func=lambda x: sched_options.get(x, x),
                key=f"sess_pm_sched_{session_id}",
            )
            default_date = (
                datetime.datetime.now(UTC).date() + datetime.timedelta(days=7)
            ).isoformat()
            sched_date = st.text_input(
                "Scheduled Date", value=default_date, key=f"sess_pm_date_{session_id}"
            )
            if st.button("Schedule PM Task", key=f"btn_sess_pm_sched_{session_id}"):
                res = session_schedule_pm_task_api(
                    session_id,
                    {"schedule_id": sel_sched, "scheduled_date": sched_date},
                )
                if res:
                    st.success("PM inspection task scheduled!")
                    st.rerun()
        else:
            st.caption("No active PM programs available.")


def _render_pm_schedules_tab() -> None:
    """Render preventative maintenance programs and quick program creator."""
    schedules = list_pm_schedules_api()
    st.caption(f"Showing **{len(schedules)}** preventative maintenance programs.")
    for s in schedules[:5]:
        s_id = str(s.get("id") or "")
        if not s_id:
            continue
        title = s.get("title", "PM Program")
        cat = str(s.get("category", "hvac_filter")).replace("_", " ").title()
        freq = str(s.get("frequency", "quarterly")).upper()
        active_badge = "🟢 Active" if s.get("is_active") else "⏸️ Paused"
        st.markdown(f"- **{title}** ({cat}) [{freq}] | {active_badge}")
        st.caption(
            f"Next Run: {s.get('next_run_date', 'N/A')} | "
            f"Vendor: {s.get('assigned_vendor', 'Internal')}"
        )
        if s.get("is_active") and st.button("Pause Program", key=f"btn_pause_pm_{s_id}"):
            res = update_pm_schedule_api(s_id, {"is_active": False})
            if res:
                st.info("PM schedule paused.")
                st.rerun()

    st.divider()
    st.caption("Create New PM Program")
    new_title = st.text_input("Program Title", key="pm_new_sched_title")
    new_cat = st.selectbox(
        "Category",
        [
            "hvac_filter",
            "smoke_co_detector",
            "fire_safety",
            "plumbing_flush",
            "winterization",
            "pest_prevention",
            "appliance_check",
        ],
        key="pm_new_sched_cat",
    )
    new_freq = st.selectbox(
        "Frequency", ["monthly", "quarterly", "semi_annual", "annual"], key="pm_new_sched_freq"
    )
    default_run = (datetime.datetime.now(UTC).date() + datetime.timedelta(days=14)).isoformat()
    new_date = st.text_input("Next Run Date", value=default_run, key="pm_new_sched_date")
    if st.button("Create PM Program", key="btn_create_pm_sched") and new_title.strip():
        created = create_pm_schedule_api(
            {
                "title": new_title.strip(),
                "category": new_cat,
                "frequency": new_freq,
                "next_run_date": new_date,
            }
        )
        if created:
            st.success("PM program created!")
            st.rerun()


def _render_pm_tasks_tab() -> None:
    """Render unit-level preventative maintenance tasks with notice and pass/fail actions."""
    status_filter = st.selectbox(
        "Filter Task Status",
        ["all", "scheduled", "notice_sent", "in_progress", "passed", "failed"],
        key="pm_task_status_filter",
    )
    stat_val = None if status_filter == "all" else status_filter
    tasks = list_pm_tasks_api(status=stat_val)
    st.caption(f"Showing **{len(tasks)}** unit preventative maintenance tasks.")

    for t in tasks[:5]:
        t_id = str(t.get("id") or "")
        if not t_id:
            continue
        unit = t.get("unit_number") or t.get("unit_id")
        cat = str(t.get("category", "pm")).replace("_", " ").title()
        stat = str(t.get("status", "scheduled")).upper()
        notice_badge = "📩 Notice Sent" if t.get("entry_notice_sent") else "⏳ Notice Pending"
        st.markdown(f"- **Unit {unit}** - {cat} [{stat}] | {notice_badge}")
        st.caption(
            f"Scheduled: {t.get('scheduled_date', 'N/A')} | "
            f"Tech: {t.get('assigned_technician', 'Unassigned')}"
        )

        if t.get("status") in ("scheduled", "notice_sent", "in_progress"):
            c1, c2, c3 = st.columns(3)
            with c1:
                if not t.get("entry_notice_sent") and st.button(
                    "Send Notice", key=f"btn_pm_notice_{t_id}"
                ):
                    res = send_pm_entry_notice_api(t_id, notice_notes="Issued from PM board")
                    if res:
                        st.success("Notice sent!")
                        st.rerun()
            with c2:
                if st.button("Pass", key=f"btn_pm_pass_{t_id}"):
                    res = complete_pm_task_api(
                        t_id, passed=True, inspection_notes="Passed PM check"
                    )
                    if res:
                        st.success("Marked Passed!")
                        st.rerun()
            with c3:
                if st.button("Fail -> WO", key=f"btn_pm_fail_{t_id}"):
                    res = complete_pm_task_api(
                        t_id,
                        passed=False,
                        inspection_notes="Failed PM check; escalated to work order.",
                        auto_create_work_order=True,
                    )
                    if res:
                        st.warning("Marked Failed & Work Order Created!")
                        st.rerun()


def _render_pm_kpis_tab() -> None:
    """Render portfolio preventative maintenance & safety compliance KPIs."""
    metrics = get_pm_metrics_api()
    if metrics:
        c1, c2 = st.columns(2)
        c1.metric("Active Programs", metrics.get("active_schedules", 0))
        c2.metric("Total Unit Tasks", metrics.get("total_tasks", 0))
        c3, c4 = st.columns(2)
        c3.metric("Overdue Tasks", metrics.get("overdue_tasks", 0))
        c4.metric("Pass Rate", f"{metrics.get('pass_rate_pct', 100.0)}%")
        st.caption(
            f"Scheduled: {metrics.get('scheduled_tasks', 0)} | "
            f"Notice Sent: {metrics.get('notice_sent_tasks', 0)} | "
            f"Passed: {metrics.get('passed_tasks', 0)} | "
            f"Failed: {metrics.get('failed_tasks', 0)}"
        )


def _render_pm_board() -> None:
    """Render sidebar expander for Preventative Maintenance & Safety Compliance."""
    with st.expander("🔧 Preventative Maintenance & Safety"):
        tab1, tab2, tab3 = st.tabs(["Programs", "Unit Tasks", "Safety KPIs"])
        with tab1:
            _render_pm_schedules_tab()
        with tab2:
            _render_pm_tasks_tab()
        with tab3:
            _render_pm_kpis_tab()


def _render_session_deposit_widget(
    session_id: str, tenant: dict[str, Any]
) -> None:
    """Render 1-click security deposit deduction and dispute widget for a resident session."""
    tenant_id = str(tenant.get("id") or "")
    if not tenant_id:
        return

    with st.expander("🏦 Security Deposit Quick Actions"):
        summary = get_tenant_deposit_summary_api(tenant_id)
        primary = summary.get("primary_deposit") if summary else None
        if summary and primary:
            dep_id = str(primary.get("id") or "")
            principal = summary.get("total_principal", 0.0)
            net_ref = summary.get("total_net_refundable", 0.0)
            status = str(primary.get("status", "held")).upper()
            st.markdown(
                f"**Deposit:** `{dep_id}` (`{status}`) | "
                f"**Escrow:** `${principal:,.2f}` | **Net Refund:** `${net_ref:,.2f}`"
            )
            action = st.selectbox(
                "Action",
                ["Log Itemized Deduction", "Open Resident Dispute"],
                key=f"sess_dep_action_{session_id}",
            )
            if action == "Log Itemized Deduction":
                cat = st.selectbox(
                    "Category",
                    [
                        "cleaning",
                        "damage_repair",
                        "unpaid_rent",
                        "key_replacement",
                        "utility_balance",
                        "lease_break_fee",
                        "other",
                    ],
                    key=f"sess_dep_cat_{session_id}",
                )
                amt = st.number_input(
                    "Amount ($)",
                    min_value=1.0,
                    value=75.0,
                    step=5.0,
                    key=f"sess_dep_amt_{session_id}",
                )
                desc = st.text_input(
                    "Description",
                    value="Move-out cleaning / repair item",
                    key=f"sess_dep_desc_{session_id}",
                )
                if st.button("Add Deduction", key=f"btn_sess_dep_ded_{session_id}"):
                    res = session_add_deposit_deduction_api(
                        session_id,
                        {
                            "deposit_id": dep_id,
                            "category": cat,
                            "description": desc,
                            "amount": float(amt),
                        },
                    )
                    if res:
                        st.success("Itemized deposit deduction logged!")
                        st.rerun()
            else:
                dsp_amt = st.number_input(
                    "Disputed Amount ($)",
                    min_value=1.0,
                    value=100.0,
                    step=10.0,
                    key=f"sess_dep_dsp_amt_{session_id}",
                )
                dsp_reason = st.text_input(
                    "Dispute Reason",
                    value="Resident disputes move-out deduction assessment.",
                    key=f"sess_dep_dsp_reason_{session_id}",
                )
                if st.button("Open Deposit Dispute", key=f"btn_sess_dep_dsp_{session_id}"):
                    res = session_open_deposit_dispute_api(
                        session_id,
                        {
                            "deposit_id": dep_id,
                            "disputed_amount": float(dsp_amt),
                            "reason": dsp_reason,
                        },
                    )
                    if res:
                        st.success("Deposit dispute opened!")
                        st.rerun()
        else:
            st.caption("No security deposit records linked to this resident.")


def _render_deposits_ledger_tab() -> None:
    """Render portfolio deposit KPIs, escrow ledger, statement/refund actions, and creator."""
    metrics = get_deposit_metrics_api()
    if metrics:
        c1, c2 = st.columns(2)
        c1.metric("Escrow Principal", f"${metrics.get('total_escrow_principal', 0.0):,.2f}")
        c2.metric("Compliance Rate", f"{metrics.get('statutory_compliance_rate', 100.0)}%")
        c3, c4 = st.columns(2)
        c3.metric("Open Disputes", metrics.get("open_disputes_count", 0))
        c4.metric("Overdue Deadlines", metrics.get("overdue_deadlines_count", 0))

    status_filter = st.selectbox(
        "Filter Deposit Status",
        ["all", "held", "itemized_pending", "refunded", "partial_refund", "disputed", "forfeited"],
        key="dep_status_filter",
    )
    deposits = list_deposits_api(status=None if status_filter == "all" else status_filter)
    st.caption(f"Showing **{len(deposits)}** security deposit records.")
    for dep in deposits[:15]:
        dep_id = str(dep.get("id") or "")
        st.markdown(
            f"**{dep_id}** (Unit `{dep.get('unit_id')}`) — `{dep.get('status')}` | "
            f"Principal `${dep.get('principal_amount', 0.0):,.2f}` | "
            f"Deductions `${dep.get('total_deductions', 0.0):,.2f}` | "
            f"Net `${dep.get('net_refundable', 0.0):,.2f}`"
        )
        b1, b2 = st.columns(2)
        if b1.button("Issue Statement", key=f"btn_dep_stmt_{dep_id}"):
            stmt = issue_deposit_statement_api(dep_id)
            if stmt:
                st.success(f"Disposition statement issued for {dep_id}.")
                st.rerun()
        if b2.button("Issue ACH Refund", key=f"btn_dep_ref_{dep_id}"):
            ref = issue_deposit_refund_api(dep_id, {"refund_method": "ach"})
            if ref:
                st.success(f"Refund recorded for {dep_id}!")
                st.rerun()

    st.divider()
    st.caption("Record New Security Deposit")
    new_unit = st.text_input("Unit ID", value="unit_101", key="dep_new_unit")
    new_principal = st.number_input(
        "Principal ($)", min_value=50.0, value=2000.0, step=100.0, key="dep_new_principal"
    )
    new_ref = st.text_input("Escrow Ref", value="ESC-2026-NEW", key="dep_new_ref")
    if st.button("Create Deposit Record", key="btn_dep_create"):
        created = create_deposit_api(
            {
                "unit_id": new_unit,
                "principal_amount": float(new_principal),
                "escrow_account_ref": new_ref,
            }
        )
        if created:
            st.success(f"Created security deposit {created.get('id')}.")
            st.rerun()


def _render_deposits_deductions_tab() -> None:
    """Render itemized move-out deductions manager for security deposits."""
    deposits = list_deposits_api()
    if not deposits:
        st.caption("No security deposits available.")
        return
    dep_ids = [str(d["id"]) for d in deposits if d.get("id")]
    sel_dep = st.selectbox("Select Deposit", dep_ids, key="dep_ded_select")
    selected_obj = next((d for d in deposits if str(d.get("id")) == sel_dep), None)
    if selected_obj:
        for ded in selected_obj.get("deductions", []):
            d_id = str(ded.get("id") or "")
            st.markdown(
                f"- `{ded.get('category')}`: {ded.get('description')} "
                f"(**${ded.get('amount', 0.0):,.2f}**)"
            )
            if (
                d_id
                and st.button("Remove", key=f"btn_del_ded_{d_id}")
                and delete_deposit_deduction_api(d_id)
            ):
                st.success(f"Removed deduction {d_id}.")
                st.rerun()

    st.divider()
    cat = st.selectbox(
        "Deduction Category",
        ["cleaning", "damage_repair", "unpaid_rent", "key_replacement", "utility_balance", "other"],
        key="dep_ded_cat",
    )
    desc = st.text_input("Item Description", value="Move-out repair item", key="dep_ded_desc")
    amt = st.number_input("Deduction Amount ($)", min_value=1.0, value=120.0, key="dep_ded_amt")
    ev_ref = st.text_input("Evidence Ref (Inspection/WO)", value="", key="dep_ded_ev")
    if st.button("Log Deduction", key="btn_dep_add_ded"):
        added = add_deposit_deduction_api(
            sel_dep,
            {
                "category": cat,
                "description": desc,
                "amount": float(amt),
                "evidence_ref": ev_ref,
            },
        )
        if added:
            st.success("Deduction added to deposit.")
            st.rerun()


def _render_deposits_disputes_tab() -> None:
    """Render deposit disputes queue, opener, and resolution actions."""
    disputes = list_deposit_disputes_api()
    st.caption(f"Showing **{len(disputes)}** security deposit disputes.")
    for dsp in disputes[:15]:
        dsp_id = str(dsp.get("id") or "")
        st.markdown(
            f"**{dsp_id}** (`{dsp.get('deposit_id')}`) — `{dsp.get('status')}` | "
            f"Disputed `${dsp.get('disputed_amount', 0.0):,.2f}`: {dsp.get('reason')}"
        )
        if dsp.get("status") in ("open", "under_review"):
            c1, c2 = st.columns(2)
            if c1.button("Resolve (Upheld)", key=f"btn_dsp_uphold_{dsp_id}"):
                res = resolve_deposit_dispute_api(
                    dsp_id,
                    {"status": "resolved_upheld", "resolution_notes": "Deductions upheld."},
                )
                if res:
                    st.success(f"Dispute {dsp_id} upheld.")
                    st.rerun()
            if c2.button("Resolve (Adjusted)", key=f"btn_dsp_adj_{dsp_id}"):
                res = resolve_deposit_dispute_api(
                    dsp_id,
                    {"status": "resolved_adjusted", "resolution_notes": "Refund adjusted."},
                )
                if res:
                    st.success(f"Dispute {dsp_id} resolved with adjustment.")
                    st.rerun()

    st.divider()
    deposits = list_deposits_api()
    if deposits:
        dep_ids = [str(d["id"]) for d in deposits if d.get("id")]
        sel_dep = st.selectbox("Deposit for Dispute", dep_ids, key="dep_dsp_select")
        dsp_amt = st.number_input("Disputed ($)", min_value=1.0, value=100.0, key="dep_dsp_amt")
        dsp_reason = st.text_input(
            "Reason", value="Disputing cleaning charge", key="dep_dsp_reason"
        )
        if st.button("Open Dispute", key="btn_dep_open_dsp"):
            opened = open_deposit_dispute_api(
                sel_dep, {"disputed_amount": float(dsp_amt), "reason": dsp_reason}
            )
            if opened:
                st.success(f"Opened dispute {opened.get('id')}.")
                st.rerun()


def _render_security_deposits_board() -> None:
    """Render sidebar expander for Security Deposit Escrow, Deductions & Disputes."""
    with st.expander("🏦 Security Deposits & Refunds"):
        tab1, tab2, tab3 = st.tabs(["Escrow Ledger", "Deductions", "Disputes"])
        with tab1:
            _render_deposits_ledger_tab()
        with tab2:
            _render_deposits_deductions_tab()
        with tab3:
            _render_deposits_disputes_tab()


def _render_session_leasing_widget(
    session_id: str, tenant: dict[str, Any]
) -> None:
    """Render 1-click unit tour scheduling and application intake widget for a session."""
    unit_id = str(tenant.get("unit_id") or "")
    if not unit_id:
        return

    with st.expander("🏢 Leasing Pipeline Quick Actions"):
        summary = get_unit_leasing_summary_api(unit_id)
        if summary:
            demand = str(summary.get("demand_status", "available")).upper()
            p_cnt = summary.get("prospect_count", 0)
            a_cnt = summary.get("active_applications_count", 0)
            st.markdown(
                f"**Unit Demand:** `{demand}` | **Prospects:** `{p_cnt}` | "
                f"**Active Apps:** `{a_cnt}`"
            )
        prospects = list_leasing_prospects_api()
        p_options = {
            str(p["id"]): str(p.get("full_name", p["id"])) for p in prospects if p.get("id")
        }
        if p_options:
            sel_prospect = st.selectbox(
                "Prospect",
                list(p_options.keys()),
                format_func=lambda x: p_options.get(x, x),
                key=f"sess_lease_prospect_{session_id}",
            )
            action = st.selectbox(
                "Leasing Action",
                ["Schedule Unit Tour", "Submit Rental Application"],
                key=f"sess_lease_action_{session_id}",
            )
            if action == "Schedule Unit Tour":
                t_date = st.text_input(
                    "Tour Date",
                    value=(
                        datetime.datetime.now(UTC).date() + datetime.timedelta(days=3)
                    ).isoformat(),
                    key=f"sess_lease_tdate_{session_id}",
                )
                t_type = st.selectbox(
                    "Tour Format",
                    ["in_person", "virtual", "self_guided"],
                    key=f"sess_lease_ttype_{session_id}",
                )
                if st.button("Schedule Tour", key=f"btn_sess_lease_tour_{session_id}"):
                    res = session_schedule_tour_api(
                        session_id,
                        {
                            "prospect_id": sel_prospect,
                            "scheduled_date": t_date,
                            "tour_type": t_type,
                        },
                    )
                    if res:
                        st.success("Property tour scheduled!")
                        st.rerun()
            else:
                inc = st.number_input(
                    "Monthly Income ($)",
                    min_value=500.0,
                    value=7500.0,
                    step=250.0,
                    key=f"sess_lease_inc_{session_id}",
                )
                if st.button("Submit Application", key=f"btn_sess_lease_app_{session_id}"):
                    res = session_submit_application_api(
                        session_id,
                        {"prospect_id": sel_prospect, "monthly_income": float(inc)},
                    )
                    if res:
                        st.success("Rental application submitted!")
                        st.rerun()
        else:
            st.caption("No prospective leads available yet.")


def _render_leasing_prospects_tab() -> None:
    """Render portfolio leasing funnel KPIs, prospect directory, and lead creator."""
    metrics = get_leasing_metrics_api()
    if metrics:
        c1, c2 = st.columns(2)
        c1.metric("Prospects", metrics.get("total_prospects", 0))
        c2.metric("Approval Rate", f"{metrics.get('approval_rate_pct', 100.0)}%")
        c3, c4 = st.columns(2)
        c3.metric("Scheduled Tours", metrics.get("scheduled_tours", 0))
        c4.metric("Pending Screening", metrics.get("pending_screening", 0))

    stage_filter = st.selectbox(
        "Filter Funnel Stage",
        [
            "all",
            "new",
            "contacted",
            "tour_scheduled",
            "toured",
            "applied",
            "approved",
            "leased",
            "lost",
        ],
        key="leasing_stage_filter",
    )
    prospects = list_leasing_prospects_api(
        stage=None if stage_filter == "all" else stage_filter
    )
    st.caption(f"Showing **{len(prospects)}** prospective leads.")
    for p in prospects[:15]:
        st.markdown(
            f"**{p.get('full_name')}** (`{p.get('id')}`) — `{p.get('stage')}` | "
            f"Source: `{p.get('lead_source')}` | Budget `${p.get('max_budget', 0.0):,.0f}`"
        )

    st.divider()
    st.caption("Add Prospective Renter Lead")
    p_name = st.text_input("Full Name", value="", key="leasing_new_name")
    p_email = st.text_input("Email", value="", key="leasing_new_email")
    p_source = st.selectbox(
        "Lead Source",
        ["website", "zillow", "apartments_com", "walk_in", "referral", "broker"],
        key="leasing_new_source",
    )
    p_budget = st.number_input(
        "Max Budget ($)", min_value=500.0, value=2500.0, step=100.0, key="leasing_new_budget"
    )
    if st.button("Add Prospect", key="btn_leasing_add_prospect") and p_name and p_email:
        created = create_leasing_prospect_api(
            {
                "full_name": p_name,
                "email": p_email,
                "lead_source": p_source,
                "max_budget": float(p_budget),
            }
        )
        if created:
            st.success(f"Added prospect {created.get('id')}.")
            st.rerun()


def _render_leasing_tours_tab() -> None:
    """Render scheduled unit tours with complete/cancel actions and quick scheduler."""
    tours = list_leasing_tours_api()
    st.caption(f"Showing **{len(tours)}** property tours.")
    for t in tours[:15]:
        tid = str(t.get("id") or "")
        st.markdown(
            f"**{tid}** (Unit `{t.get('unit_id')}`) — `{t.get('status')}` | "
            f"{t.get('scheduled_date')} {t.get('scheduled_time')} ({t.get('tour_type')})"
        )
        if t.get("status") == "scheduled":
            b1, b2 = st.columns(2)
            if b1.button("Complete Tour", key=f"btn_tour_done_{tid}") and complete_leasing_tour_api(
                tid, {"feedback_rating": 5}
            ):
                st.success(f"Tour {tid} completed.")
                st.rerun()
            if b2.button("Cancel Tour", key=f"btn_tour_cancel_{tid}") and cancel_leasing_tour_api(
                tid
            ):
                st.success(f"Tour {tid} cancelled.")
                st.rerun()

    st.divider()
    prospects = list_leasing_prospects_api()
    if prospects:
        p_ids = [str(p["id"]) for p in prospects if p.get("id")]
        sel_p = st.selectbox("Prospect", p_ids, key="leasing_tour_prospect")
        u_id = st.text_input("Unit ID", value="unit_101", key="leasing_tour_unit")
        t_date = st.text_input(
            "Date",
            value=(datetime.datetime.now(UTC).date() + datetime.timedelta(days=2)).isoformat(),
            key="leasing_tour_date",
        )
        if st.button("Schedule Unit Tour", key="btn_leasing_sched_tour"):
            created = schedule_leasing_tour_api(
                {"prospect_id": sel_p, "unit_id": u_id, "scheduled_date": t_date}
            )
            if created:
                st.success(f"Scheduled tour {created.get('id')}.")
                st.rerun()


def _render_leasing_applications_tab() -> None:
    """Render rental applications queue with 1-click screening, approval, and intake."""
    apps = list_rental_applications_api()
    st.caption(f"Showing **{len(apps)}** rental applications.")
    for a in apps[:15]:
        aid = str(a.get("id") or "")
        st.markdown(
            f"**{aid}** (Unit `{a.get('unit_id')}`) — `{a.get('status')}` | "
            f"Ratio `{a.get('income_to_rent_ratio')}x` | "
            f"Credit `{a.get('credit_score') or 'N/A'}` | Rec `{a.get('recommended_decision')}`"
        )
        if a.get("status") in ("submitted", "screening"):
            b1, b2, b3 = st.columns(3)
            if b1.button(
                "Run Screen", key=f"btn_app_screen_{aid}"
            ) and screen_rental_application_api(
                aid, {"credit_score": 720, "background_status": "passed"}
            ):
                st.success(f"Screened {aid}.")
                st.rerun()
            if b2.button(
                "Approve", key=f"btn_app_approve_{aid}"
            ) and decide_rental_application_api(
                aid, {"decision": "approved", "decision_notes": "Approved via board."}
            ):
                st.success(f"Approved {aid}!")
                st.rerun()
            if b3.button(
                "Deny", key=f"btn_app_deny_{aid}"
            ) and decide_rental_application_api(
                aid, {"decision": "denied", "decision_notes": "Did not meet criteria."}
            ):
                st.success(f"Denied {aid}.")
                st.rerun()

    st.divider()
    prospects = list_leasing_prospects_api()
    if prospects:
        p_ids = [str(p["id"]) for p in prospects if p.get("id")]
        sel_p = st.selectbox("Applicant Prospect", p_ids, key="leasing_app_prospect")
        u_id = st.text_input("Target Unit ID", value="unit_101", key="leasing_app_unit")
        inc = st.number_input(
            "Monthly Income ($)", min_value=500.0, value=7200.0, step=200.0, key="leasing_app_inc"
        )
        if st.button("Submit Application", key="btn_leasing_submit_app"):
            created = submit_rental_application_api(
                {"prospect_id": sel_p, "unit_id": u_id, "monthly_income": float(inc)}
            )
            if created:
                st.success(f"Submitted application {created.get('id')}.")
                st.rerun()


def _render_leasing_crm_board() -> None:
    """Render sidebar expander for Prospective Leasing CRM, Tours & Applications."""
    with st.expander("🏢 Leasing CRM & Applications"):
        tab1, tab2, tab3 = st.tabs(["Prospects & Funnel", "Unit Tours", "Applications"])
        with tab1:
            _render_leasing_prospects_tab()
        with tab2:
            _render_leasing_tours_tab()
        with tab3:
            _render_leasing_applications_tab()


def _render_session_owner_approval_widget(
    session_id: str, tenant: dict[str, Any]
) -> None:
    """Render 1-click CapEx / major repair owner approval escalation widget for a session."""
    unit_id = str(tenant.get("unit_id") or "")
    if not unit_id:
        return

    with st.expander("🏛️ Owner CapEx Approval Quick Action"):
        summary = get_unit_owner_approvals_summary_api(unit_id)
        if summary:
            status = str(summary.get("capex_status", "none")).upper()
            pending = summary.get("pending_count", 0)
            st.markdown(f"**CapEx Status:** `{status}` | **Pending Approvals:** `{pending}`")
        owners = list_property_owners_api()
        owner_opts = {
            str(o["id"]): str(o.get("full_name", o["id"])) for o in owners if o.get("id")
        }
        if owner_opts:
            sel_owner = st.selectbox(
                "Property Owner",
                list(owner_opts.keys()),
                format_func=lambda x: owner_opts.get(x, x),
                key=f"sess_own_id_{session_id}",
            )
            title = st.text_input(
                "Repair / CapEx Title",
                value="Major Appliance Replacement",
                key=f"sess_own_title_{session_id}",
            )
            cost = st.number_input(
                "Estimated Cost ($)",
                min_value=50.0,
                value=1500.0,
                step=100.0,
                key=f"sess_own_cost_{session_id}",
            )
            if st.button(
                "Escalate to Owner", key=f"btn_sess_own_esc_{session_id}"
            ) and session_request_owner_approval_api(
                session_id,
                {
                    "owner_id": sel_owner,
                    "title": title,
                    "estimated_cost": float(cost),
                    "category": "major_repair",
                },
            ):
                st.success("Owner CapEx approval request submitted!")
                st.rerun()
        else:
            st.caption("No property owners registered.")


def _render_owners_directory_tab() -> None:
    """Render owner portal financial KPIs, owner directory with reserves, and creator."""
    metrics = get_owner_portal_metrics_api()
    if metrics:
        c1, c2 = st.columns(2)
        c1.metric("Total Reserves", f"${metrics.get('total_reserve_balance', 0.0):,.2f}")
        c2.metric("Net Disbursed", f"${metrics.get('total_net_disbursed', 0.0):,.2f}")
        c3, c4 = st.columns(2)
        c3.metric("Pending CapEx", f"${metrics.get('pending_capex_exposure', 0.0):,.2f}")
        c4.metric("Approval Rate", f"{metrics.get('approval_rate_pct', 100.0)}%")

    owners = list_property_owners_api()
    st.caption(f"Showing **{len(owners)}** property owners.")
    for o in owners[:15]:
        st.markdown(
            f"**{o.get('full_name')}** (`{o.get('id')}`) — Fee `{o.get('management_fee_pct')}%` | "
            f"Reserve `${o.get('reserve_balance', 0.0):,.2f}` / "
            f"`${o.get('reserve_target', 0.0):,.2f}` ({o.get('reserve_funded_pct', 0.0)}%)"
        )

    st.divider()
    st.caption("Register New Property Owner")
    o_name = st.text_input("Owner Full Name", value="", key="own_new_name")
    o_email = st.text_input("Owner Email", value="", key="own_new_email")
    o_entity = st.text_input("Holding Entity", value="", key="own_new_entity")
    o_fee = st.number_input("Mgmt Fee (%)", min_value=0.0, max_value=50.0, value=8.0, key="own_fee")
    if (
        st.button("Create Owner", key="btn_own_create")
        and o_name
        and o_email
        and create_property_owner_api(
            {
                "full_name": o_name,
                "email": o_email,
                "entity_name": o_entity,
                "management_fee_pct": float(o_fee),
            }
        )
    ):
        st.success("Property owner registered.")
        st.rerun()


def _render_owner_statements_tab() -> None:
    """Render monthly disbursement statements with 1-click disburse and statement generator."""
    statements = list_owner_statements_api()
    st.caption(f"Showing **{len(statements)}** monthly owner statements.")
    for s in statements[:15]:
        sid = str(s.get("id") or "")
        st.markdown(
            f"**{sid}** ({s.get('period_month')}) — `{s.get('status')}` | "
            f"Gross `${s.get('gross_rent_collected', 0.0):,.2f}` | "
            f"Net `${s.get('net_disbursement', 0.0):,.2f}`"
        )
        if (
            s.get("status") != "disbursed"
            and st.button("Disburse Payout", key=f"btn_stm_disb_{sid}")
            and disburse_owner_statement_api(sid, {"notes": "Disbursed via Owner Portal board."})
        ):
            st.success(f"Statement {sid} disbursed!")
            st.rerun()

    st.divider()
    owners = list_property_owners_api()
    if owners:
        o_ids = [str(o["id"]) for o in owners if o.get("id")]
        sel_o = st.selectbox("Owner", o_ids, key="stm_owner_sel")
        period = st.text_input(
            "Period (YYYY-MM)",
            value=datetime.datetime.now(UTC).strftime("%Y-%m"),
            key="stm_period",
        )
        gross = st.number_input("Gross Rent ($)", min_value=0.0, value=12000.0, key="stm_gross")
        exp = st.number_input("Expenses ($)", min_value=0.0, value=1200.0, key="stm_exp")
        res_c = st.number_input("Reserve Contrib ($)", min_value=0.0, value=400.0, key="stm_res")
        if st.button("Generate Statement", key="btn_stm_gen") and generate_owner_statement_api(
            sel_o,
            {
                "period_month": period,
                "gross_rent_collected": float(gross),
                "operating_expenses": float(exp),
                "reserve_contribution": float(res_c),
            },
        ):
            st.success("Monthly owner statement generated.")
            st.rerun()


def _render_owner_approvals_tab() -> None:
    """Render CapEx & major repair owner approval queue with approve/reject actions."""
    approvals = list_owner_approvals_api()
    st.caption(f"Showing **{len(approvals)}** owner CapEx approval requests.")
    for a in approvals[:15]:
        aid = str(a.get("id") or "")
        st.markdown(
            f"**{a.get('title')}** (`{aid}`) — `{a.get('status')}` | "
            f"`${a.get('estimated_cost', 0.0):,.2f}` ({a.get('category')})"
        )
        if a.get("status") == "pending":
            b1, b2 = st.columns(2)
            if b1.button("Approve", key=f"btn_apr_ok_{aid}") and decide_owner_approval_api(
                aid, {"decision": "approved", "owner_decision_notes": "Approved via portal."}
            ):
                st.success(f"Approved {aid}!")
                st.rerun()
            if b2.button("Reject", key=f"btn_apr_no_{aid}") and decide_owner_approval_api(
                aid, {"decision": "rejected", "owner_decision_notes": "Deferred by owner."}
            ):
                st.success(f"Rejected {aid}.")
                st.rerun()

    st.divider()
    owners = list_property_owners_api()
    if owners:
        o_ids = [str(o["id"]) for o in owners if o.get("id")]
        sel_o = st.selectbox("Owner for Approval", o_ids, key="apr_owner_sel")
        a_title = st.text_input("Project Title", value="HVAC Unit Upgrade", key="apr_title")
        a_cost = st.number_input("Estimated Cost ($)", min_value=50.0, value=3500.0, key="apr_cost")
        if st.button("Request Approval", key="btn_apr_create") and create_owner_approval_api(
            sel_o, {"title": a_title, "estimated_cost": float(a_cost)}
        ):
            st.success("Owner approval request created.")
            st.rerun()


def _render_owner_portal_board() -> None:
    """Render sidebar expander for Property Owner Portals, Disbursements & CapEx Approvals."""
    with st.expander("🏛️ Owner Portal & Disbursements"):
        tab1, tab2, tab3 = st.tabs(["Owners & Reserves", "Statements", "CapEx Approvals"])
        with tab1:
            _render_owners_directory_tab()
        with tab2:
            _render_owner_statements_tab()
        with tab3:
            _render_owner_approvals_tab()


def _render_session_eviction_widget(
    session_id: str, tenant: dict[str, Any]
) -> None:
    """Render 1-click delinquency notice and payment plan workout widget for a session."""
    tenant_id = str(tenant.get("id") or "")
    if not tenant_id:
        return

    with st.expander("⚖️ Delinquency & Payment Plan Quick Action"):
        summary = get_tenant_eviction_summary_api(tenant_id)
        if summary:
            active_c = summary.get("active_cases_count", 0)
            active_p = summary.get("active_payment_plans_count", 0)
            arrears = summary.get("total_active_arrears", 0.0)
            st.markdown(
                f"**Active Cases:** `{active_c}` | **Payment Plans:** `{active_p}` | "
                f"**Arrears:** `${arrears:,.2f}`"
            )
        action = st.selectbox(
            "Compliance Action",
            ["Create Payment Plan Workout", "Serve Statutory Notice"],
            key=f"sess_evc_action_{session_id}",
        )
        if action == "Create Payment Plan Workout":
            arrears_amt = st.number_input(
                "Total Arrears ($)",
                min_value=50.0,
                value=1200.0,
                step=100.0,
                key=f"sess_ppl_amt_{session_id}",
            )
            inst_cnt = st.number_input(
                "Installments",
                min_value=1,
                max_value=24,
                value=3,
                key=f"sess_ppl_cnt_{session_id}",
            )
            due_date = st.text_input(
                "First Due Date",
                value=(datetime.datetime.now(UTC).date() + datetime.timedelta(days=10)).isoformat(),
                key=f"sess_ppl_due_{session_id}",
            )
            if st.button(
                "Create Payment Plan", key=f"btn_sess_ppl_{session_id}"
            ) and session_create_payment_plan_api(
                session_id,
                {
                    "total_arrears": float(arrears_amt),
                    "installment_count": int(inst_cnt),
                    "next_due_date": due_date,
                },
            ):
                st.success("Payment plan workout created!")
                st.rerun()
        else:
            n_type = st.selectbox(
                "Notice Type",
                ["pay_or_quit", "cure_or_quit", "unconditional_quit", "non_renewal"],
                key=f"sess_evc_ntype_{session_id}",
            )
            n_reason = st.text_input(
                "Notice Reason",
                value="Past-due rent balance beyond grace period.",
                key=f"sess_evc_reason_{session_id}",
            )
            n_arrears = st.number_input(
                "Arrears ($)",
                min_value=0.0,
                value=1500.0,
                step=100.0,
                key=f"sess_evc_arrears_{session_id}",
            )
            if st.button(
                "Serve Statutory Notice", key=f"btn_sess_evc_serve_{session_id}"
            ) and session_serve_notice_api(
                session_id,
                {
                    "notice_type": n_type,
                    "reason": n_reason,
                    "arrears_amount": float(n_arrears),
                },
            ):
                st.success("Statutory legal notice served!")
                st.rerun()


def _render_eviction_cases_tab() -> None:
    """Render eviction compliance cases with court filing, cure/close, and notice creator."""
    cases = list_eviction_cases_api()
    st.caption(f"Showing **{len(cases)}** eviction compliance cases.")
    for c in cases[:15]:
        cid = str(c.get("id") or "")
        st.markdown(
            f"**{cid}** (Unit `{c.get('unit_id')}`) — `{c.get('status')}` | "
            f"`{c.get('notice_type')}` | Arrears `${c.get('arrears_amount', 0.0):,.2f}` | "
            f"Cure `{c.get('cure_deadline_date')}`"
        )
        if c.get("status") not in ("cured_dismissed", "evicted_closed"):
            b1, b2 = st.columns(2)
            if b1.button("File in Court", key=f"btn_evc_court_{cid}") and record_court_filing_api(
                cid,
                {
                    "court_case_number": f"CV-{cid[-4:].upper()}",
                    "court_name": "County Civil Court",
                },
            ):
                st.success(f"Recorded court filing for {cid}.")
                st.rerun()
            if b2.button("Mark Cured", key=f"btn_evc_cure_{cid}") and close_eviction_case_api(
                cid,
                {"status": "cured_dismissed", "resolution_notes": "Cured via board."},
            ):
                st.success(f"Case {cid} marked cured/dismissed!")
                st.rerun()

    st.divider()
    st.caption("Serve New Statutory Notice")
    u_id = st.text_input("Unit ID", value="unit_101", key="evc_new_unit")
    t_id = st.text_input("Tenant ID", value="tenant_1", key="evc_new_tenant")
    n_reason = st.text_input("Reason", value="Delinquent rent balance", key="evc_new_reason")
    n_amt = st.number_input("Arrears ($)", min_value=0.0, value=1600.0, key="evc_new_amt")
    if st.button("Open Compliance Case", key="btn_evc_create") and create_eviction_case_api(
        {
            "unit_id": u_id,
            "tenant_id": t_id,
            "reason": n_reason,
            "arrears_amount": float(n_amt),
        }
    ):
        st.success("Statutory notice served and case opened.")
        st.rerun()


def _render_payment_plans_tab() -> None:
    """Render resident payment plan workouts with installment and default actions."""
    plans = list_payment_plans_api()
    st.caption(f"Showing **{len(plans)}** resident payment plans.")
    for p in plans[:15]:
        pid = str(p.get("id") or "")
        st.markdown(
            f"**{pid}** (Tenant `{p.get('tenant_id')}`) — `{p.get('status')}` | "
            f"Paid `${p.get('amount_paid', 0.0):,.2f}` / `${p.get('total_arrears', 0.0):,.2f}` "
            f"({p.get('installments_paid', 0)}/{p.get('installment_count', 1)}) | "
            f"Next Due `{p.get('next_due_date')}`"
        )
        if p.get("status") == "active":
            b1, b2 = st.columns(2)
            inst_amt = float(p.get("installment_amount") or 500.0)
            if b1.button(
                "Log Installment", key=f"btn_ppl_pay_{pid}"
            ) and record_payment_plan_installment_api(pid, {"amount": inst_amt}):
                st.success(f"Recorded installment for {pid}!")
                st.rerun()
            if b2.button("Mark Defaulted", key=f"btn_ppl_def_{pid}") and default_payment_plan_api(
                pid, {"notes": "Marked defaulted from board."}
            ):
                st.warning(f"Payment plan {pid} marked defaulted.")
                st.rerun()

    st.divider()
    st.caption("Create Payment Plan Workout")
    p_tenant = st.text_input("Tenant ID", value="tenant_1", key="ppl_new_tenant")
    p_unit = st.text_input("Unit ID", value="unit_101", key="ppl_new_unit")
    p_total = st.number_input("Total Arrears ($)", min_value=50.0, value=1500.0, key="ppl_new_tot")
    p_cnt = st.number_input("Installments", min_value=1, max_value=24, value=3, key="ppl_new_cnt")
    p_due = st.text_input(
        "Next Due Date",
        value=(datetime.datetime.now(UTC).date() + datetime.timedelta(days=10)).isoformat(),
        key="ppl_new_due",
    )
    if st.button("Create Plan", key="btn_ppl_create") and create_payment_plan_api(
        {
            "tenant_id": p_tenant,
            "unit_id": p_unit,
            "total_arrears": float(p_total),
            "installment_count": int(p_cnt),
            "next_due_date": p_due,
        }
    ):
        st.success("Payment plan created.")
        st.rerun()


def _render_eviction_kpis_tab() -> None:
    """Render portfolio eviction compliance and workout recovery KPIs."""
    metrics = get_eviction_metrics_api()
    if metrics:
        c1, c2 = st.columns(2)
        c1.metric("Active Cases", metrics.get("active_cases", 0))
        c2.metric("Cure Rate", f"{metrics.get('cure_rate_pct', 100.0)}%")
        c3, c4 = st.columns(2)
        c3.metric("Arrears at Risk", f"${metrics.get('total_arrears_at_risk', 0.0):,.2f}")
        c4.metric("Recovered via Plans", f"${metrics.get('total_recovered_via_plans', 0.0):,.2f}")
        st.caption(
            f"Court Filed: {metrics.get('court_filed_cases', 0)} | "
            f"Expired Cures: {metrics.get('expired_cure_windows', 0)} | "
            f"Active Plans: {metrics.get('active_payment_plans', 0)}"
        )


def _render_evictions_board() -> None:
    """Render sidebar expander for Eviction Compliance & Payment Plan Workouts."""
    with st.expander("⚖️ Evictions & Payment Plans"):
        tab1, tab2, tab3 = st.tabs(["Legal Cases", "Payment Plans", "Compliance KPIs"])
        with tab1:
            _render_eviction_cases_tab()
        with tab2:
            _render_payment_plans_tab()
        with tab3:
            _render_eviction_kpis_tab()


def _render_session_accommodation_widget(
    session_id: str, tenant: dict[str, Any]
) -> None:
    """Render 1-click Fair Housing & ADA accommodation submission widget for a session."""
    tenant_id = str(tenant.get("id") or "")
    if not tenant_id:
        return

    with st.expander("♿ Fair Housing & ADA Quick Request"):
        summary = get_tenant_accommodations_summary_api(tenant_id)
        if summary:
            st.markdown(
                f"**Active Requests:** `{summary.get('active_requests', 0)}` | "
                f"**Overdue SLAs:** `{summary.get('overdue_requests', 0)}` | "
                f"**Total:** `{summary.get('total_requests', 0)}`"
            )
        req_kind = st.selectbox(
            "Request Kind",
            ["reasonable_accommodation", "reasonable_modification"],
            key=f"sess_acc_kind_{session_id}",
        )
        req_cat = st.selectbox(
            "Category",
            [
                "assistance_animal",
                "accessible_parking",
                "physical_unit_modification",
                "lease_policy_exception",
                "communication_aid",
                "transfer_accessible_unit",
                "other",
            ],
            key=f"sess_acc_cat_{session_id}",
        )
        req_title = st.text_input(
            "Request Title",
            value="Reserved Accessible Parking Space",
            key=f"sess_acc_title_{session_id}",
        )
        req_desc = st.text_input(
            "Description",
            value="Resident requests reasonable accommodation under Fair Housing Act.",
            key=f"sess_acc_desc_{session_id}",
        )
        if st.button(
            "Submit Fair Housing Request", key=f"btn_sess_acc_submit_{session_id}"
        ) and session_submit_accommodation_api(
            session_id,
            {
                "title": req_title,
                "request_kind": req_kind,
                "category": req_cat,
                "description": req_desc,
            },
        ):
            st.success("Fair Housing / ADA request submitted!")
            st.rerun()


def _render_accommodations_active_tab() -> None:
    """Render active Fair Housing & ADA accommodation requests with quick actions."""
    requests_list = list_accommodation_requests_api()
    st.caption(f"Showing **{len(requests_list)}** Fair Housing & ADA requests.")
    for item in requests_list[:15]:
        rid = str(item.get("id") or "")
        overdue_tag = " ⚠️ OVERDUE" if item.get("is_response_overdue") else ""
        st.markdown(
            f"**{rid}** — {item.get('title')} (Unit `{item.get('unit_id')}`) | "
            f"`{item.get('status')}` | Verif: `{item.get('verification_status')}` | "
            f"Due `{item.get('response_due_date')}`{overdue_tag}"
        )
        status = str(item.get("status") or "")
        if status in ("submitted", "interactive_process", "verification_requested"):
            b1, b2, b3 = st.columns(3)
            if b1.button(
                "Request Verif", key=f"btn_acc_reqv_{rid}"
            ) and request_accommodation_verification_api(
                rid, {"verification_provider_type": "licensed_healthcare_provider"}
            ):
                st.success(f"Requested verification for {rid}.")
                st.rerun()
            if b2.button(
                "Mark Verified", key=f"btn_acc_ver_{rid}"
            ) and record_accommodation_verification_api(
                rid, {"verification_status": "verified"}
            ):
                st.success(f"Recorded verification for {rid}.")
                st.rerun()
            if b3.button(
                "Approve", key=f"btn_acc_app_{rid}"
            ) and decide_accommodation_request_api(
                rid, {"decision": "approved", "decision_notes": "Approved via board."}
            ):
                st.success(f"Approved request {rid}!")
                st.rerun()
        elif status in ("approved", "approved_alternative") and st.button(
            "Mark Completed", key=f"btn_acc_comp_{rid}"
        ) and complete_accommodation_request_api(
            rid, {"completion_notes": "Completed via operations board."}
        ):
            st.success(f"Completed request {rid}!")
            st.rerun()


def _render_accommodations_submit_tab() -> None:
    """Render new Fair Housing / ADA request submission form."""
    st.caption("Log New Fair Housing / ADA Request")
    u_id = st.text_input("Unit ID", value="unit_101", key="acc_new_unit")
    t_id = st.text_input("Tenant ID", value="tenant_1", key="acc_new_tenant")
    title = st.text_input("Request Title", value="Install Bathroom Grab Bars", key="acc_new_title")
    kind = st.selectbox(
        "Request Kind",
        ["reasonable_accommodation", "reasonable_modification"],
        key="acc_new_kind",
    )
    cat = st.selectbox(
        "Category",
        [
            "assistance_animal",
            "accessible_parking",
            "physical_unit_modification",
            "lease_policy_exception",
            "communication_aid",
            "transfer_accessible_unit",
            "other",
        ],
        key="acc_new_cat",
    )
    est_cost = st.number_input("Estimated Cost ($)", min_value=0.0, value=0.0, key="acc_new_cost")
    if st.button("Create Request", key="btn_acc_create") and create_accommodation_request_api(
        {
            "unit_id": u_id,
            "tenant_id": t_id,
            "title": title,
            "request_kind": kind,
            "category": cat,
            "estimated_cost": float(est_cost),
        }
    ):
        st.success("Fair Housing / ADA request logged.")
        st.rerun()


def _render_accommodations_kpis_tab() -> None:
    """Render portfolio Fair Housing & ADA compliance KPIs."""
    metrics = get_accommodation_metrics_api()
    if metrics:
        c1, c2 = st.columns(2)
        c1.metric("Open Requests", metrics.get("open_requests", 0))
        c2.metric("SLA Compliance", f"{metrics.get('sla_compliance_rate_pct', 100.0)}%")
        c3, c4 = st.columns(2)
        c3.metric("Overdue SLAs", metrics.get("overdue_slas", 0))
        c4.metric("Approval Rate", f"{metrics.get('approval_rate_pct', 0.0)}%")
        st.caption(
            f"Total: {metrics.get('total_requests', 0)} | "
            f"Pending Verif: {metrics.get('pending_verifications', 0)} | "
            f"Completed: {metrics.get('completed_requests', 0)}"
        )


def _render_accommodations_board() -> None:
    """Render sidebar expander for Fair Housing & ADA Accommodation Requests."""
    with st.expander("♿ Fair Housing & ADA"):
        tab1, tab2, tab3 = st.tabs(["Active Requests", "Submit Request", "Compliance KPIs"])
        with tab1:
            _render_accommodations_active_tab()
        with tab2:
            _render_accommodations_submit_tab()
        with tab3:
            _render_accommodations_kpis_tab()


def _render_session_transfer_widget(session_id: str, tenant: dict[str, Any]) -> None:
    """Render 1-click resident unit transfer / waitlist submission widget for a session."""
    tenant_id = str(tenant.get("id") or "")
    if not tenant_id:
        return

    with st.expander("🔄 Unit Transfer & Waitlist Quick Request"):
        summary = get_tenant_transfers_summary_api(tenant_id)
        if summary:
            st.markdown(
                f"**Active Transfers:** `{summary.get('active_requests', 0)}` | "
                f"**Waitlisted:** `{summary.get('waitlisted_requests', 0)}` | "
                f"**Completed:** `{summary.get('completed_requests', 0)}`"
            )
        reason = st.selectbox(
            "Transfer Reason",
            [
                "upgrade",
                "downsize",
                "accessibility",
                "relocation",
                "noise_or_neighbor",
                "lease_renewal_switch",
                "other",
            ],
            key=f"sess_xfr_reason_{session_id}",
        )
        priority = st.selectbox(
            "Waitlist Priority",
            ["standard", "renewal_loyalty", "medical_ada", "urgent_habitability"],
            key=f"sess_xfr_prio_{session_id}",
        )
        bedrooms = st.number_input(
            "Desired Bedrooms",
            min_value=0,
            max_value=6,
            value=2,
            key=f"sess_xfr_beds_{session_id}",
        )
        notes = st.text_input(
            "Transfer Notes",
            value="Resident requests internal unit upgrade.",
            key=f"sess_xfr_notes_{session_id}",
        )
        if st.button(
            "Submit Transfer Request", key=f"btn_sess_xfr_submit_{session_id}"
        ) and session_submit_transfer_api(
            session_id,
            {
                "desired_bedrooms": int(bedrooms),
                "transfer_reason": reason,
                "waitlist_priority": priority,
                "notes": notes,
            },
        ):
            st.success("Unit transfer / waitlist request submitted!")
            st.rerun()


def _render_transfers_active_tab() -> None:
    """Render active resident unit transfers and waitlist with quick lifecycle buttons."""
    items = list_transfer_requests_api()
    st.caption(f"Showing **{len(items)}** unit transfer & waitlist requests.")
    for item in items[:15]:
        rid = str(item.get("id") or "")
        wl = item.get("waitlist_position")
        wl_tag = f" | WL `#{wl}`" if wl is not None else ""
        target = item.get("target_unit_id") or "TBD"
        st.markdown(
            f"**{rid}** (`{item.get('current_unit_id')}` → `{target}`) | "
            f"`{item.get('status')}` | `{item.get('transfer_reason')}`{wl_tag} | "
            f"Insp: `{item.get('pre_transfer_inspection_status')}`"
        )
        status = str(item.get("status") or "")
        if status in ("requested", "waitlisted"):
            if st.button("Offer Unit 102", key=f"btn_xfr_offer_{rid}") and offer_transfer_unit_api(
                rid, {"target_unit_id": "unit_102", "notes": "Offered via operations board."}
            ):
                st.success(f"Offered unit for {rid}.")
                st.rerun()
        elif status == "unit_offered":
            b1, b2 = st.columns(2)
            if b1.button("Accept Offer", key=f"btn_xfr_acc_{rid}") and respond_transfer_offer_api(
                rid, {"accepted": True, "notes": "Accepted via board."}
            ):
                st.success(f"Offer accepted for {rid}.")
                st.rerun()
            if b2.button("Decline", key=f"btn_xfr_dec_{rid}") and respond_transfer_offer_api(
                rid, {"accepted": False, "notes": "Declined via board."}
            ):
                st.warning(f"Offer declined for {rid}.")
                st.rerun()
        elif status in ("offer_accepted", "inspection_pending"):
            if st.button(
                "Pass Inspection", key=f"btn_xfr_insp_{rid}"
            ) and record_transfer_inspection_api(
                rid, {"inspection_status": "passed", "notes": "Passed pre-transfer walkthrough."}
            ):
                st.success(f"Inspection passed & transfer {rid} approved!")
                st.rerun()
        elif status == "approved" and st.button(
            "Complete Transfer", key=f"btn_xfr_comp_{rid}"
        ) and complete_transfer_request_api(rid, {"notes": "Completed via board."}):
            st.success(f"Transfer {rid} completed!")
            st.rerun()


def _render_transfers_new_tab() -> None:
    """Render new resident unit transfer / waitlist intake form."""
    st.caption("Log New Unit Transfer / Waitlist Request")
    t_id = st.text_input("Tenant ID", value="tenant_1", key="xfr_new_tenant")
    u_id = st.text_input("Current Unit ID", value="unit_101", key="xfr_new_unit")
    beds = st.number_input("Desired Bedrooms", min_value=0, max_value=6, value=2, key="xfr_new_b")
    reason = st.selectbox(
        "Transfer Reason",
        [
            "upgrade",
            "downsize",
            "accessibility",
            "relocation",
            "noise_or_neighbor",
            "lease_renewal_switch",
            "other",
        ],
        key="xfr_new_reason",
    )
    priority = st.selectbox(
        "Waitlist Priority",
        ["standard", "renewal_loyalty", "medical_ada", "urgent_habitability"],
        key="xfr_new_prio",
    )
    if st.button("Create Transfer Request", key="btn_xfr_create") and create_transfer_request_api(
        {
            "tenant_id": t_id,
            "current_unit_id": u_id,
            "desired_bedrooms": int(beds),
            "transfer_reason": reason,
            "waitlist_priority": priority,
        }
    ):
        st.success("Unit transfer request created.")
        st.rerun()


def _render_transfers_kpis_tab() -> None:
    """Render portfolio resident transfer and retention KPIs."""
    metrics = get_transfer_metrics_api()
    if metrics:
        c1, c2 = st.columns(2)
        c1.metric("Active Transfers", metrics.get("active_requests", 0))
        c2.metric("Conversion Rate", f"{metrics.get('conversion_rate_pct', 0.0)}%")
        c3, c4 = st.columns(2)
        c3.metric("Avg Rent Delta", f"${metrics.get('avg_rent_delta', 0.0):,.2f}")
        c4.metric(
            "Fees Collected", f"${metrics.get('total_transfer_fees_collected', 0.0):,.2f}"
        )
        st.caption(
            f"Waitlisted: {metrics.get('waitlisted_requests', 0)} | "
            f"Offered: {metrics.get('offered_requests', 0)} | "
            f"Completed: {metrics.get('completed_requests', 0)}"
        )


def _render_transfers_board() -> None:
    """Render sidebar expander for Resident Unit Transfers & Waitlist Management."""
    with st.expander("🔄 Unit Transfers & Waitlist"):
        tab1, tab2, tab3 = st.tabs(["Active Transfers", "New Transfer", "Retention KPIs"])
        with tab1:
            _render_transfers_active_tab()
        with tab2:
            _render_transfers_new_tab()
        with tab3:
            _render_transfers_kpis_tab()


def _render_session_turnover_widget(session_id: str, tenant: dict[str, Any]) -> None:
    """Render 1-click unit turnover initiation widget for an active support session."""
    unit_id = str(tenant.get("unit_id") or "")
    if not unit_id:
        return
    summary = get_unit_turnovers_summary_api(unit_id)
    if summary and summary.get("total_turnovers", 0) > 0:
        st.caption(
            f"🛠️ Unit {unit_id} Turnovers: **{summary.get('active_turnovers', 0)} active** | "
            f"Status: `{summary.get('latest_status', 'none')}` | "
            f"Tasks: {summary.get('latest_tasks_completed', '0/0')} | "
            f"QC: `{summary.get('latest_qc_status', 'none')}`"
        )
    with st.expander("🛠️ Quick Unit Turnover"):
        reason = st.selectbox(
            "Turnover Reason",
            ["lease_end", "unit_transfer", "eviction", "early_termination", "renovation"],
            key=f"sel_sess_trn_reason_{session_id}",
        )
        notes = st.text_input(
            "Make-Ready Notes",
            placeholder="Move-out inspection / paint & clean",
            key=f"txt_sess_trn_notes_{session_id}",
        )
        if st.button(
            "Start Unit Turnover", key=f"btn_sess_trn_submit_{session_id}"
        ) and session_submit_turnover_api(
            session_id,
            {"turnover_reason": reason, "notes": notes, "auto_populate_tasks": True},
        ):
            st.success(f"Unit turnover started for {unit_id}!")
            st.rerun()


def _render_turnovers_active_tab() -> None:
    """Render active unit turnovers with quick QC and mark-occupied actions."""
    data = list_turnovers_api()
    items = (data or {}).get("turnovers", [])
    st.caption(f"Showing **{len(items)}** unit turnovers.")
    for item in items[:15]:
        tid = str(item.get("id") or "")
        status = str(item.get("status") or "scheduled")
        overdue_tag = " 🚨 OVERDUE" if item.get("is_overdue") else ""
        st.markdown(
            f"**{tid}** · Unit `{item.get('unit_id')}` · `{status.upper()}`{overdue_tag}  \n"
            f"Ready by: `{item.get('target_ready_date')}` | "
            f"Tasks: `{item.get('tasks_completed', 0)}/{item.get('tasks_total', 0)}` | "
            f"Est: `${item.get('estimated_cost', 0.0):,.2f}` / "
            f"Act: `${item.get('actual_cost', 0.0):,.2f}`"
        )
        if status in ("scheduled", "vacated", "in_make_ready", "qc_inspection"):
            if st.button("Pass QC (Rent-Ready)", key=f"btn_trn_qc_pass_{tid}") and (
                record_turnover_qc_api(
                    tid,
                    {
                        "qc_status": "passed",
                        "qc_inspector": "Property Supervisor",
                        "qc_notes": "Passed via sidebar board.",
                    },
                )
            ):
                st.success(f"Turnover {tid} passed QC and is now Rent-Ready!")
                st.rerun()
        elif status == "rent_ready" and st.button(
            "Mark Occupied", key=f"btn_trn_occ_{tid}"
        ) and mark_turnover_occupied_api(tid, {"notes": "Occupied via board."}):
            st.success(f"Turnover {tid} marked occupied!")
            st.rerun()


def _render_turnovers_new_tab() -> None:
    """Render form to initiate a new unit turnover with default make-ready checklist."""
    unit_id = st.text_input("Unit ID", value="unit_101", key="txt_trn_new_unit")
    reason = st.selectbox(
        "Turnover Reason",
        ["lease_end", "unit_transfer", "eviction", "early_termination", "renovation"],
        key="sel_trn_new_reason",
    )
    auto_tasks = st.checkbox(
        "Auto-populate standard 5-task make-ready checklist",
        value=True,
        key="chk_trn_new_auto_tasks",
    )
    notes = st.text_area("Notes", key="txt_trn_new_notes")
    if st.button("Create Turnover", key="btn_trn_create"):
        res = create_turnover_api(
            {
                "unit_id": unit_id.strip(),
                "turnover_reason": reason,
                "notes": notes,
                "auto_populate_tasks": auto_tasks,
            }
        )
        if res:
            st.success(f"Created unit turnover {res.get('id')}!")
            st.rerun()


def _render_turnovers_kpis_tab() -> None:
    """Render portfolio unit turnover turnaround and cost KPIs."""
    metrics = get_turnover_metrics_api()
    if metrics:
        c1, c2 = st.columns(2)
        c1.metric("Active Turnovers", metrics.get("active_turnovers", 0))
        c2.metric("On-Time Rate", f"{metrics.get('on_time_readiness_rate_pct', 100.0)}%")
        c3, c4 = st.columns(2)
        c3.metric("Avg Turnaround", f"{metrics.get('avg_turnaround_days', 0.0)}d")
        c4.metric("Overdue", metrics.get("overdue_count", 0))
        st.caption(
            f"Rent-Ready: {metrics.get('rent_ready_count', 0)} | "
            f"Occupied: {metrics.get('occupied_count', 0)} | "
            f"Est Cost: ${metrics.get('total_estimated_cost', 0.0):,.2f} | "
            f"Actual Cost: ${metrics.get('total_actual_cost', 0.0):,.2f}"
        )


def _render_turnovers_board() -> None:
    """Render sidebar expander for Unit Turnovers & Make-Ready Management."""
    with st.expander("🛠️ Unit Turnovers & Make-Ready"):
        tab1, tab2, tab3 = st.tabs(["Active Turnovers", "New Turnover", "Turnaround KPIs"])
        with tab1:
            _render_turnovers_active_tab()
        with tab2:
            _render_turnovers_new_tab()
        with tab3:
            _render_turnovers_kpis_tab()


def _render_session_asset_widget(session_id: str, tenant: dict[str, Any]) -> None:
    """Render 1-click appliance/asset warranty widget for an active support session."""
    unit_id = str(tenant.get("unit_id") or "")
    if not unit_id:
        return
    with st.expander("🔧 Quick Asset / Warranty Log"):
        summary = get_unit_assets_summary_api(unit_id)
        if summary:
            st.caption(
                f"Active: {summary.get('active_assets', 0)} | "
                f"Expiring Soon: {summary.get('warranty_expiring_count', 0)} | "
                f"Replace Flagged: {summary.get('replacement_candidates', 0)}"
            )
        name = st.text_input("Appliance Name", value="", key=f"txt_ast_name_{session_id}")
        category = st.selectbox(
            "Category",
            [
                "hvac",
                "refrigerator",
                "washer_dryer",
                "dishwasher",
                "water_heater",
                "oven_range",
                "microwave",
                "garbage_disposal",
                "smart_thermostat",
                "other",
            ],
            key=f"sel_ast_cat_{session_id}",
        )
        notes = st.text_input("Issue / Notes", value="", key=f"txt_ast_notes_{session_id}")
        if st.button("Register Asset Issue", key=f"btn_ast_sess_{session_id}") and name.strip():
            created = session_submit_asset_api(
                session_id,
                {
                    "unit_id": unit_id,
                    "name": name.strip(),
                    "category": category,
                    "condition": "needs_repair",
                    "notes": notes.strip(),
                },
            )
            if created:
                st.success(f"Registered asset {created.get('id', '')} for {unit_id}.")


def _render_assets_registry_tab() -> None:
    """Render registered appliances & assets with quick service-log and decommission actions."""
    data = list_assets_api()
    if not data:
        st.caption("No asset records available.")
        return
    items = data.get("assets") or []
    if not items:
        st.caption("No unit assets registered yet.")
        return
    for item in items:
        aid = str(item.get("id", ""))
        badge = "⚠️ Replace" if item.get("recommend_replace") else item.get("warranty_status", "")
        st.markdown(
            f"**{item.get('name')}** ({item.get('unit_id')}) — "
            f"`{item.get('condition')}` | `{badge}`"
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Log $100 Check", key=f"btn_ast_srv_{aid}"):
                log_asset_service_api(
                    aid,
                    {
                        "service_type": "inspection",
                        "cost": 100.0,
                        "description": "Quick sidebar inspection log",
                    },
                )
        with c2:
            if item.get("condition") != "decommissioned" and st.button(
                "Decommission", key=f"btn_ast_dec_{aid}"
            ):
                decommission_asset_api(aid, {"reason": "Decommissioned via sidebar"})


def _render_assets_new_tab() -> None:
    """Render form to register a new unit appliance or capital asset."""
    unit_id = st.text_input("Unit ID", value="unit_4b", key="txt_ast_new_unit")
    name = st.text_input("Asset Name", value="", key="txt_ast_new_name")
    category = st.selectbox(
        "Category",
        [
            "hvac",
            "refrigerator",
            "washer_dryer",
            "dishwasher",
            "water_heater",
            "oven_range",
            "microwave",
            "garbage_disposal",
            "smart_thermostat",
            "other",
        ],
        key="sel_ast_new_cat",
    )
    purchase_price = st.number_input(
        "Purchase Price ($)", min_value=0.0, value=0.0, key="num_ast_new_price"
    )
    warranty_exp = st.text_input(
        "Warranty Expiry (YYYY-MM-DD)", value="", key="txt_ast_new_exp"
    )
    if st.button("Add Asset", key="btn_ast_new_add") and unit_id.strip() and name.strip():
        created = create_asset_api(
            {
                "unit_id": unit_id.strip(),
                "name": name.strip(),
                "category": category,
                "purchase_price": float(purchase_price),
                "warranty_expires_at": warranty_exp.strip() or None,
            }
        )
        if created:
            st.success(f"Created asset {created.get('id', '')}.")


def _render_assets_kpis_tab() -> None:
    """Render portfolio-wide appliance & warranty KPIs."""
    metrics = get_asset_metrics_api()
    if not metrics:
        st.caption("Metrics unavailable.")
        return
    st.metric("Active Assets", metrics.get("active_assets", 0))
    st.metric("Warranties Expiring Soon", metrics.get("warranty_expiring_count", 0))
    st.metric("Replacement Candidates", metrics.get("replacement_candidates", 0))
    st.metric("Total Repair Spend ($)", f"{float(metrics.get('total_repair_cost', 0.0)):.2f}")


def _render_assets_board() -> None:
    """Render sidebar expander for Appliance & Asset Warranty Registry."""
    with st.expander("🔧 Assets & Warranties"):
        tab1, tab2, tab3 = st.tabs(["Asset Registry", "Add Asset", "Warranty KPIs"])
        with tab1:
            _render_assets_registry_tab()
        with tab2:
            _render_assets_new_tab()
        with tab3:
            _render_assets_kpis_tab()


def _render_session_pest_widget(session_id: str, tenant: dict[str, Any]) -> None:
    """Render 1-click pest control report widget for an active support session."""
    unit_id = str(tenant.get("unit_id") or "")
    if not unit_id:
        return
    with st.expander("🐛 Quick Pest Report"):
        pest_type = st.selectbox(
            "Pest Type",
            [
                "ants",
                "roaches",
                "rodents",
                "bed_bugs",
                "termites",
                "wasps",
                "spiders",
                "fleas",
                "other",
            ],
            key=f"sel_pest_type_{session_id}",
        )
        severity = st.selectbox(
            "Severity",
            ["low", "medium", "high", "critical"],
            index=1,
            key=f"sel_pest_sev_{session_id}",
        )
        description = st.text_input(
            "Description", value="", key=f"txt_pest_desc_{session_id}"
        )
        if st.button("Submit Pest Report", key=f"btn_pest_sess_{session_id}"):
            created = session_submit_pest_report_api(
                session_id,
                {
                    "unit_id": unit_id,
                    "pest_type": pest_type,
                    "severity": severity,
                    "description": description.strip(),
                    "reported_by": str(tenant.get("name") or "Resident"),
                },
            )
            if created:
                st.success(f"Logged pest report {created.get('id', '')}.")


def _render_pest_reports_tab() -> None:
    """Render active pest control reports with treatment and resolve actions."""
    data = list_pest_reports_api()
    reports = (data or {}).get("reports", [])
    if not reports:
        st.caption("No pest control reports found.")
        return
    for r in reports:
        rid = str(r.get("id", ""))
        badge = " ⚠️ OVERDUE" if r.get("is_follow_up_overdue") else ""
        st.markdown(
            f"**{r.get('unit_id', '')}** — {r.get('pest_type', '')} "
            f"({r.get('severity', '')}, `{r.get('status', '')}`){badge}"
        )
        if r.get("status") not in {"resolved", "cancelled"}:
            if st.button("Log $125 Spray", key=f"btn_pest_trt_{rid}"):
                log_pest_treatment_api(
                    rid,
                    {"method": "spray", "cost": 125.0, "applied_by": "Pest Vendor"},
                )
            if st.button("Resolve", key=f"btn_pest_res_{rid}"):
                resolve_pest_report_api(rid, {"resolution_notes": "Resolved via sidebar."})


def _render_pest_new_tab() -> None:
    """Render form to create a new pest control report."""
    unit_id = st.text_input("Unit ID", value="", key="txt_pest_new_unit")
    pest_type = st.selectbox(
        "Pest Type",
        [
            "ants",
            "roaches",
            "rodents",
            "bed_bugs",
            "termites",
            "wasps",
            "spiders",
            "fleas",
            "other",
        ],
        key="sel_pest_new_type",
    )
    severity = st.selectbox(
        "Severity", ["low", "medium", "high", "critical"], index=1, key="sel_pest_new_sev"
    )
    desc = st.text_input("Description", value="", key="txt_pest_new_desc")
    if st.button("Create Report", key="btn_pest_new_add") and unit_id.strip():
        created = create_pest_report_api(
            {
                "unit_id": unit_id.strip(),
                "pest_type": pest_type,
                "severity": severity,
                "description": desc.strip(),
            }
        )
        if created:
            st.success(f"Created pest report {created.get('id', '')}.")


def _render_pest_kpis_tab() -> None:
    """Render portfolio-wide pest control compliance KPIs."""
    metrics = get_pest_metrics_api()
    if not metrics:
        st.caption("Metrics unavailable.")
        return
    st.metric("Open Reports", metrics.get("open_reports", 0))
    st.metric("Critical / High Open", metrics.get("critical_open_count", 0))
    st.metric("Overdue Follow-ups", metrics.get("overdue_follow_ups", 0))
    st.metric("Pending Entry Notices", metrics.get("pending_entry_notices", 0))
    st.metric(
        "Total Treatment Spend ($)", f"{float(metrics.get('total_treatment_cost', 0.0)):.2f}"
    )


def _render_pest_board() -> None:
    """Render sidebar expander for Pest Control & Extermination Compliance."""
    with st.expander("🐛 Pest Control"):
        tab1, tab2, tab3 = st.tabs(["Active Reports", "New Report", "Compliance KPIs"])
        with tab1:
            _render_pest_reports_tab()
        with tab2:
            _render_pest_new_tab()
        with tab3:
            _render_pest_kpis_tab()


def _render_session_key_widget(session_id: str, tenant: dict[str, Any]) -> None:
    """Render 1-click lost key report widget for an active support session."""
    unit_id = str(tenant.get("unit_id") or "")
    if not unit_id:
        return
    with st.expander("🔑 Quick Lost Key Report"):
        key_tag = st.text_input("Key Tag", value="", key=f"txt_key_tag_{session_id}")
        key_type = st.selectbox(
            "Key Type",
            ["unit", "mailbox", "storage", "master", "gate", "lockbox", "other"],
            key=f"sel_key_type_{session_id}",
        )
        notes = st.text_input("Notes", value="", key=f"txt_key_notes_{session_id}")
        if st.button("Report Lost Key", key=f"btn_key_sess_{session_id}") and key_tag.strip():
            created = session_report_lost_key_api(
                session_id,
                {
                    "unit_id": unit_id,
                    "key_tag": key_tag.strip(),
                    "key_type": key_type,
                    "notes": notes.strip(),
                },
            )
            if created:
                st.success(f"Reported lost key {created.get('key_tag', '')}.")


def _render_keys_inventory_tab() -> None:
    """Render key & lockbox inventory with return and rekey actions."""
    data = list_keys_api()
    items = (data or {}).get("keys", [])
    if not items:
        st.caption("No keys found.")
        return
    for k in items:
        kid = str(k.get("id", ""))
        badge = " ⚠️ OVERDUE" if k.get("has_overdue_checkout") else ""
        st.markdown(
            f"**{k.get('unit_id', '')}** — `{k.get('key_tag', '')}` "
            f"({k.get('key_type', '')}, `{k.get('status', '')}`){badge}"
        )
        if k.get("status") == "checked_out" and st.button(
            "Mark Returned", key=f"btn_key_ret_{kid}"
        ):
            return_key_api(kid, {"notes": "Returned via sidebar."})
        if k.get("status") == "rekey_pending" and st.button(
            "Complete Rekey ($125)", key=f"btn_key_rek_{kid}"
        ):
            complete_rekey_api(kid, {"rekey_cost": 125.0, "notes": "Rekeyed via sidebar."})


def _render_keys_new_tab() -> None:
    """Render form to register a new physical key or lockbox."""
    unit_id = st.text_input("Unit ID", value="", key="txt_key_new_unit")
    key_tag = st.text_input("Key Tag", value="", key="txt_key_new_tag")
    key_type = st.selectbox(
        "Key Type",
        ["unit", "mailbox", "storage", "master", "gate", "lockbox", "other"],
        key="sel_key_new_type",
    )
    location = st.text_input("Lockbox / Board Location", value="", key="txt_key_new_loc")
    if (
        st.button("Add Key", key="btn_key_new_add")
        and unit_id.strip()
        and key_tag.strip()
    ):
        created = create_key_api(
            {
                "unit_id": unit_id.strip(),
                "key_tag": key_tag.strip(),
                "key_type": key_type,
                "lockbox_location": location.strip(),
            }
        )
        if created:
            st.success(f"Registered key {created.get('key_tag', '')}.")


def _render_keys_kpis_tab() -> None:
    """Render portfolio-wide key & lockbox KPIs."""
    metrics = get_key_metrics_api()
    if not metrics:
        st.caption("Metrics unavailable.")
        return
    st.metric("Total Active Keys", metrics.get("total_keys", 0))
    st.metric("Master Keys", metrics.get("master_keys_count", 0))
    st.metric("Checked Out", metrics.get("checked_out_count", 0))
    st.metric("Overdue Returns", metrics.get("overdue_checkouts", 0))
    st.metric("Rekey Pending", metrics.get("rekey_pending_count", 0))
    st.metric("Total Rekey Cost ($)", f"{float(metrics.get('total_rekey_cost', 0.0)):.2f}")


def _render_keys_board() -> None:
    """Render sidebar expander for Key & Lockbox Inventory."""
    with st.expander("🔑 Keys & Lockboxes"):
        tab1, tab2, tab3 = st.tabs(["Key Inventory", "Add Key", "Audit KPIs"])
        with tab1:
            _render_keys_inventory_tab()
        with tab2:
            _render_keys_new_tab()
        with tab3:
            _render_keys_kpis_tab()


def _render_session_waste_widget(session_id: str, tenant: dict[str, Any]) -> None:
    """Render 1-click waste/recycling quick-request widget for an active session."""
    unit_id = str(tenant.get("unit_id") or "")
    if not unit_id:
        return
    with st.expander("♻️ Quick Waste / Bulk Pickup"):
        category = st.selectbox(
            "Category",
            [
                "bulk_pickup",
                "missed_pickup",
                "valet_violation",
                "contamination",
                "illegal_dumping",
                "bin_replacement",
                "recycling_inquiry",
                "other",
            ],
            key=f"sel_waste_cat_{session_id}",
        )
        severity = st.selectbox(
            "Severity",
            ["low", "medium", "high", "critical"],
            index=1,
            key=f"sel_waste_sev_{session_id}",
        )
        desc = st.text_input("Description", value="", key=f"txt_waste_desc_{session_id}")
        if st.button("Submit Waste Request", key=f"btn_waste_sess_{session_id}"):
            created = session_submit_waste_api(
                session_id,
                {
                    "unit_id": unit_id,
                    "category": category,
                    "severity": severity,
                    "description": desc.strip(),
                    "reported_by": str(tenant.get("name") or "Resident"),
                },
            )
            if created:
                st.success(f"Logged waste request {created.get('id', '')}.")


def _render_waste_requests_tab() -> None:
    """Render active waste/recycling requests and completion actions."""
    data = list_waste_requests_api()
    items = (data or {}).get("requests", [])
    if not items:
        st.caption("No waste or recycling requests found.")
        return
    for r in items:
        wid = str(r.get("id", ""))
        badge = " ⚠️ OVERDUE" if r.get("is_pickup_overdue") else ""
        st.markdown(
            f"**{r.get('unit_id', '')}** — {r.get('category', '')} "
            f"(`{r.get('status', '')}`){badge}"
        )
        if r.get("status") not in {"completed", "cancelled"} and st.button(
            "Complete", key=f"btn_waste_done_{wid}"
        ):
            complete_waste_request_api(wid, {"resolution_notes": "Completed via sidebar."})


def _render_waste_new_tab() -> None:
    """Render form to create a new waste/recycling request or violation."""
    unit_id = st.text_input("Unit ID", value="", key="txt_waste_new_unit")
    category = st.selectbox(
        "Category",
        [
            "bulk_pickup",
            "missed_pickup",
            "valet_violation",
            "contamination",
            "illegal_dumping",
            "bin_replacement",
            "recycling_inquiry",
            "other",
        ],
        key="sel_waste_new_cat",
    )
    severity = st.selectbox(
        "Severity", ["low", "medium", "high", "critical"], index=1, key="sel_waste_new_sev"
    )
    desc = st.text_input("Description", value="", key="txt_waste_new_desc")
    if st.button("Create Request", key="btn_waste_new_add") and unit_id.strip():
        created = create_waste_request_api(
            {
                "unit_id": unit_id.strip(),
                "category": category,
                "severity": severity,
                "description": desc.strip(),
            }
        )
        if created:
            st.success(f"Created waste request {created.get('id', '')}.")


def _render_waste_kpis_tab() -> None:
    """Render portfolio-wide waste & recycling compliance KPIs."""
    metrics = get_waste_metrics_api()
    if not metrics:
        st.caption("Metrics unavailable.")
        return
    st.metric("Open Requests", metrics.get("open_requests", 0))
    st.metric("Active Violations", metrics.get("active_violations", 0))
    st.metric("Overdue Pickups", metrics.get("overdue_pickups", 0))
    st.metric("Total Disposal Fees ($)", f"{float(metrics.get('total_disposal_fees', 0.0)):.2f}")
    st.metric("Total Fines ($)", f"{float(metrics.get('total_fines', 0.0)):.2f}")


def _render_waste_board() -> None:
    """Render sidebar expander for Trash, Recycling & Bulk Pickup Compliance."""
    with st.expander("♻️ Waste & Recycling"):
        tab1, tab2, tab3 = st.tabs(["Active Requests", "New Request", "Compliance KPIs"])
        with tab1:
            _render_waste_requests_tab()
        with tab2:
            _render_waste_new_tab()
        with tab3:
            _render_waste_kpis_tab()
