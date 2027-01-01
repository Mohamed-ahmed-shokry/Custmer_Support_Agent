# Customer Support RAG Agent (v0.61.0)

A local-first customer support assistant for real estate and property management workflows. The app combines a FastAPI backend, a Streamlit chat UI, SQLite chat/document metadata, and a local Chroma vector store backed by OpenAI embeddings.

## Features

- Appliance & Asset Warranty Registry, Lifecycle Tracking & Replacement Planning Engine (`POST /assets`, `GET /assets`, `GET /assets/{id}`, `PATCH /assets/{id}`, `DELETE /assets/{id}`, `POST /assets/{id}/service-logs`, `POST /assets/{id}/decommission`, `GET /assets/metrics`, `GET /units/{id}/assets/summary`, `POST /sessions/{id}/assets/submit`): tracks unit appliances and capital assets (`hvac`, `refrigerator`, `washer_dryer`, `dishwasher`, `water_heater`, `oven_range`, `microwave`, `garbage_disposal`, `smart_thermostat`, `other`), warranty status (`active`, `expiring_soon` within 30 days, `expired`, `none`), service history logs with cumulative repair spend rollups, automatic repair-vs-replace flagging (`>= 50%` of purchase price or `end_of_life`), decommission tracking, 6 real-time webhooks (`asset.created`, `asset.updated`, `asset.service_logged`, `asset.warranty_expiring`, `asset.flagged_replacement`, `asset.decommissioned`), conversational RAG grounding (`[UNIT APPLIANCES & WARRANTIES]`), and 5 auto-resolving template macros (`{asset_count}`, `{asset_warranty_active_count}`, `{asset_warranty_expiring_count}`, `{asset_needs_attention_count}`, `{asset_latest_warranty_expiry}`).
- Streamlit Assets & Warranties Board & 1-Click Session Widget: interactive "🔧 Assets & Warranties" sidebar expander with Asset Registry (quick $100 inspection log and decommission actions), Add Asset, and Warranty KPIs tabs, plus a 1-click session widget for registering appliance issues directly from resident support sessions.

- Unit Turnovers, Make-Ready Checklists & Vacancy Readiness Engine (`POST /turnovers`, `GET /turnovers`, `GET /turnovers/{id}`, `PATCH /turnovers/{id}`, `DELETE /turnovers/{id}`, `POST /turnovers/{id}/tasks`, `PATCH /turnovers/{id}/tasks/{task_id}`, `POST /turnovers/{id}/qc`, `POST /turnovers/{id}/mark-occupied`, `GET /turnovers/metrics`, `GET /units/{id}/turnovers/summary`, `POST /sessions/{id}/turnovers/submit`): end-to-end vacant unit turn pipeline tracking make-ready checklists across trades (`cleaning`, `painting`, `flooring`, `appliances`, `plumbing_hvac`, `locks_rekey`, `safety_detectors`, `final_walkthrough`), automatic default 5-task seeding, estimated/actual cost rollups, QC readiness gate (auto-promotes passed turns to `rent_ready`), overdue SLA tracking, 6 real-time webhooks (`turnover.created`, `turnover.task_completed`, `turnover.qc_passed`, `turnover.qc_failed`, `turnover.rent_ready`, `turnover.overdue`), conversational RAG grounding (`[UNIT TURNOVER & MAKE-READY STATUS]`), and 5 auto-resolving template macros (`{turnover_active_count}`, `{turnover_latest_status}`, `{turnover_target_ready_date}`, `{turnover_tasks_completed}`, `{turnover_qc_status}`).
- Streamlit Unit Turnovers & Make-Ready Board & 1-Click Session Widget: interactive "🛠️ Unit Turnovers & Make-Ready" sidebar expander with Active Turnovers (1-click Pass QC / Mark Occupied), New Turnover, and Turnaround KPIs tabs, plus a 1-click session widget for initiating unit turnovers directly from resident support sessions.

- Resident Unit Transfers, Internal Upgrades & Waitlist Management Engine (`POST /transfers`, `GET /transfers`, `GET /transfers/{id}`, `PATCH /transfers/{id}`, `POST /transfers/{id}/offer-unit`, `POST /transfers/{id}/respond-offer`, `POST /transfers/{id}/inspection`, `POST /transfers/{id}/complete`, `GET /transfers/metrics`, `GET /tenants/{id}/transfers/summary`, `GET /units/{id}/transfers/summary`, `POST /sessions/{id}/transfers/submit`): end-to-end resident retention and internal upgrade pipeline tracking unit transfers (`upgrade`, `downsize`, `accessibility`, `relocation`, `noise_or_neighbor`, `lease_renewal_switch`), automatic priority waitlist queue positioning (`standard`, `renewal_loyalty`, `medical_ada`, `urgent_habitability`), unit offer/acceptance workflows, pre-transfer inspection approval gating, transfer fee & waiver accounting, 6 real-time webhooks (`transfer.requested`, `transfer.unit_offered`, `transfer.offer_accepted`, `transfer.approved`, `transfer.completed`, `transfer.declined`), conversational RAG grounding (`[RESIDENT UNIT TRANSFERS & INTERNAL WAITLIST]`), and 5 auto-resolving template macros (`{transfer_active_count}`, `{transfer_latest_status}`, `{transfer_waitlist_position}`, `{transfer_target_unit}`, `{transfer_inspection_status}`).
- Streamlit Unit Transfers & Waitlist Board & 1-Click Session Widget: interactive "🔄 Unit Transfers & Waitlist" sidebar expander with Active Transfers (1-click Offer Unit / Accept / Decline / Pass Inspection / Complete Transfer), New Transfer, and Retention KPIs tabs, plus a 1-click session widget for submitting internal transfer requests directly from resident support sessions.

- Fair Housing & ADA Reasonable Accommodation / Modification Requests Engine (`POST /accommodations`, `GET /accommodations`, `GET /accommodations/{id}`, `PATCH /accommodations/{id}`, `POST /accommodations/{id}/request-verification`, `POST /accommodations/{id}/verify`, `POST /accommodations/{id}/decision`, `POST /accommodations/{id}/complete`, `GET /accommodations/metrics`, `GET /tenants/{id}/accommodations/summary`, `GET /units/{id}/accommodations/summary`, `POST /sessions/{id}/accommodations/submit`): end-to-end Fair Housing Act (FHA) & ADA compliance engine tracking reasonable accommodations and physical unit modifications (`assistance_animal`, `accessible_parking`, `physical_unit_modification`, `lease_policy_exception`, `communication_aid`, `transfer_accessible_unit`), privacy-first third-party verification (tracks provider type only; never stores medical diagnoses), interactive-process 10-day SLA tracking with overdue alerts, compromise/alternative approvals (`approved_alternative`), completion tracking, 6 real-time webhooks (`accommodation.submitted`, `accommodation.verification_requested`, `accommodation.approved`, `accommodation.denied`, `accommodation.completed`, `accommodation.sla_overdue`), conversational RAG grounding (`[FAIR HOUSING & ADA ACCOMMODATION REQUESTS]`), and 5 auto-resolving template macros (`{accommodation_active_count}`, `{accommodation_latest_title}`, `{accommodation_latest_status}`, `{accommodation_verification_status}`, `{accommodation_response_due}`).
- Streamlit Fair Housing & ADA Board & 1-Click Session Widget: interactive "♿ Fair Housing & ADA" sidebar expander with Active Requests (1-click Request Verif / Mark Verified / Approve / Mark Completed), Submit Request, and Compliance KPIs tabs, plus a 1-click session widget for submitting accommodation requests directly from resident support sessions.

- Eviction Compliance, Legal Notices, Court Filings & Payment Plan Workouts Engine (`POST /evictions/cases`, `GET /evictions/cases`, `GET /evictions/cases/{id}`, `PATCH /evictions/cases/{id}`, `POST /evictions/cases/{id}/file-court`, `POST /evictions/cases/{id}/close`, `POST /evictions/payment-plans`, `GET /evictions/payment-plans`, `POST /evictions/payment-plans/{id}/installment`, `POST /evictions/payment-plans/{id}/default`, `GET /evictions/metrics`, `GET /tenants/{id}/evictions/summary`, `GET /units/{id}/evictions/summary`, `POST /sessions/{id}/evictions/serve-notice`, `POST /sessions/{id}/evictions/create-payment-plan`): end-to-end delinquency and legal compliance engine managing statutory notices (`pay_or_quit`, `cure_or_quit`, `unconditional_quit`, `non_renewal`) with cure deadline tracking, court filing & hearing milestones, structured resident payment plan workouts with automatic case cure upon payoff, 6 real-time webhooks (`eviction.notice_served`, `eviction.court_filed`, `eviction.case_closed`, `eviction.payment_plan_created`, `eviction.plan_installment_paid`, `eviction.plan_defaulted`), conversational RAG grounding (`[EVICTION COMPLIANCE, LEGAL NOTICES & PAYMENT PLANS]`), and 5 auto-resolving template macros (`{eviction_case_status}`, `{eviction_cure_deadline}`, `{eviction_arrears_amount}`, `{payment_plan_status}`, `{payment_plan_next_due}`).
- Streamlit Evictions & Payment Plans Board & 1-Click Session Widget: interactive "⚖️ Evictions & Payment Plans" sidebar expander with Legal Cases (1-click File in Court / Mark Cured + notice creator), Payment Plans (1-click Log Installment / Mark Defaulted + workout creator), and Compliance KPIs tabs, plus a 1-click session widget for serving statutory notices or starting resident payment plans.

- Property Owner Portals, Monthly Disbursement Statements, CapEx Reserve Tracking & Owner Approvals Engine (`POST /owners`, `GET /owners`, `GET /owners/{id}`, `PATCH /owners/{id}`, `GET /owners/{id}/summary`, `POST /owners/{id}/statements`, `GET /owners/statements`, `GET /owners/statements/{id}`, `POST /owners/statements/{id}/disburse`, `POST /owners/{id}/approvals`, `GET /owners/approvals`, `POST /owners/approvals/{id}/decision`, `GET /owners/metrics`, `GET /units/{id}/owner-approvals/summary`, `POST /sessions/{id}/owners/request-approval`): end-to-end owner accounting and asset management managing property owners and holding entities, CapEx reserve targets and funding percentages, automated monthly financial disbursement statements with management fee calculations and Markdown export, atomic reserve credits on disbursement, CapEx & major repair owner approval workflows (`pending`, `approved`, `rejected`, `more_info_requested`), 6 real-time webhooks (`owner.created`, `owner.statement_generated`, `owner.disbursement_sent`, `owner.approval_requested`, `owner.approval_approved`, `owner.approval_rejected`), conversational RAG grounding (`[OWNER CAPEX & MAJOR REPAIR APPROVALS]`), and 5 auto-resolving template macros (`{owner_pending_approvals_count}`, `{owner_latest_approval_title}`, `{owner_latest_approval_status}`, `{owner_latest_approval_cost}`, `{owner_capex_status}`).
- Streamlit Owner Portal & Disbursements Board & 1-Click Session Escalation Widget: interactive "🏛️ Owner Portal & Disbursements" sidebar expander with Owners & Reserves (KPIs + owner registration), Statements (1-click Disburse + statement generator), and CapEx Approvals (1-click Approve/Reject + request form), plus a 1-click session widget for escalating major unit repairs to owners.

- Prospective Leasing CRM, Property Tours, Rental Applications & Applicant Screening Engine (`POST /leasing/prospects`, `GET /leasing/prospects`, `GET /leasing/prospects/{id}`, `PATCH /leasing/prospects/{id}`, `POST /leasing/tours`, `GET /leasing/tours`, `POST /leasing/tours/{id}/complete`, `POST /leasing/tours/{id}/cancel`, `POST /leasing/applications`, `GET /leasing/applications`, `GET /leasing/applications/{id}`, `POST /leasing/applications/{id}/screen`, `POST /leasing/applications/{id}/decision`, `GET /leasing/metrics`, `GET /units/{id}/leasing/summary`, `POST /sessions/{id}/leasing/schedule-tour`, `POST /sessions/{id}/leasing/submit-application`): end-to-end pre-move-in leasing pipeline tracking prospective leads (`zillow`, `apartments_com`, `website`, `walk_in`, `referral`, `broker`), automated funnel progression (`new` -> `tour_scheduled` -> `toured` -> `applied` -> `approved`), unit tour scheduling (`in_person`, `virtual`, `self_guided`), rental application intake with automated 3.0x income-to-rent and credit/background screening recommendations, real-time webhooks (`leasing.prospect_created`, `leasing.tour_scheduled`, `leasing.tour_completed`, `leasing.application_submitted`, `leasing.application_approved`, `leasing.application_denied`), conversational RAG grounding (`[PROSPECTIVE LEASING, TOURS & APPLICATIONS]`), and auto-resolving template macros (`{leasing_prospect_count}`, `{leasing_active_applications}`, `{leasing_next_tour_date}`, `{leasing_unit_demand_status}`, `{leasing_income_requirement}`).
- Streamlit Leasing CRM & Applications Board & 1-Click Session Widget: interactive "🏢 Leasing CRM & Applications" sidebar expander with Prospects & Funnel (KPIs + lead creator), Unit Tours (Complete/Cancel + scheduler), and Applications (1-click Screen/Approve/Deny + intake), plus a 1-click session widget for instant tour booking and application submission.

- Security Deposit Escrow, Itemized Deductions, Statutory Disposition & Dispute Resolution Engine (`POST /deposits`, `GET /deposits`, `GET /deposits/{id}`, `PATCH /deposits/{id}`, `POST /deposits/{id}/deductions`, `GET /deposits/{id}/deductions`, `DELETE /deposits/deductions/{deduction_id}`, `POST /deposits/{id}/statement`, `POST /deposits/{id}/refund`, `POST /deposits/{id}/disputes`, `GET /deposits/disputes`, `POST /deposits/disputes/{dispute_id}/resolve`, `GET /deposits/metrics`, `GET /units/{id}/deposits/summary`, `GET /tenants/{id}/deposits/summary`, `POST /sessions/{id}/deposits/add-deduction`, `POST /sessions/{id}/deposits/open-dispute`): end-to-end security deposit escrow ledger (`standard_security`, `pet_deposit`, `key_deposit`, `last_month_rent`), accrued statutory interest, move-out statutory return deadline compliance, itemized move-out deductions with inspection/work-order evidence references, formatted Markdown statutory disposition statements, refund disbursement (`check`, `ach`, `direct_deposit`, `applied_to_balance`), resident dispute resolution (`open`, `under_review`, `resolved_adjusted`, `resolved_upheld`), real-time webhooks (`deposit.created`, `deposit.deduction_added`, `deposit.statement_issued`, `deposit.refund_issued`, `deposit.dispute_opened`, `deposit.dispute_resolved`), conversational RAG grounding (`[SECURITY DEPOSIT & REFUND DISPOSITION]`), and auto-resolving template macros (`{deposit_amount}`, `{deposit_status}`, `{deposit_deductions_total}`, `{deposit_net_refund}`, `{deposit_deadline_date}`).
- Streamlit Security Deposits & Refunds Board & 1-Click Session Widget: interactive "🏦 Security Deposits & Refunds" sidebar expander with Escrow Ledger (KPIs, 1-click Issue Statement / ACH Refund, deposit creator), Deductions manager, and Disputes queue, plus a 1-click resident session widget for logging deductions or opening deposit disputes.

- Preventative Maintenance, Seasonal HVAC/Fire Safety & Unit Compliance Engine (`POST /pm/schedules`, `GET /pm/schedules`, `GET /pm/schedules/{id}`, `PATCH /pm/schedules/{id}`, `POST /pm/tasks`, `GET /pm/tasks`, `GET /pm/tasks/{id}`, `PATCH /pm/tasks/{id}`, `POST /pm/tasks/{id}/entry-notice`, `POST /pm/tasks/{id}/complete`, `GET /pm/metrics`, `GET /units/{id}/pm/summary`, `GET /tenants/{id}/pm/summary`, `POST /sessions/{id}/send-pm-entry-notice`, `POST /sessions/{id}/schedule-pm-task`): end-to-end preventative maintenance program scheduling (`hvac_filter`, `smoke_co_detector`, `fire_safety`, `plumbing_flush`, `winterization`, `pest_prevention`, `appliance_check`), formal 24h/48h legal Notice of Entry tracking with resident consent statuses, automatic escalation of failed inspections into linked `work_orders`, real-time webhooks (`pm.schedule_created`, `pm.task_scheduled`, `pm.entry_notice_sent`, `pm.task_completed`, `pm.task_failed`, `pm.compliance_overdue`), conversational RAG prompt grounding (`[PREVENTATIVE MAINTENANCE & SAFETY COMPLIANCE]`), and auto-resolving template macros (`{pm_next_inspection_date}`, `{pm_schedule_type}`, `{pm_compliance_status}`, `{pm_entry_notice_status}`, `{pm_overdue_count}`).
- Streamlit Preventative Maintenance & Safety Board & 1-Click Session Widget: interactive "🔧 Preventative Maintenance & Safety" sidebar expander with Programs, Unit Tasks (with 1-click Notice of Entry, Pass, and Fail -> Work Order buttons), and Safety KPIs tabs, plus a 1-click resident session widget for instant entry notice dispatch and task scheduling.

- Resident Subletting, Lease Assignment & Guest Room Occupancy Verification Engine (`POST /sublets`, `GET /sublets`, `GET /sublets/{id}`, `PATCH /sublets/{id}`, `POST /sublets/{id}/approve`, `POST /sublets/{id}/reject`, `POST /sublets/{id}/assess-fee`, `POST /sublets/occupants`, `GET /sublets/occupants`, `GET /sublets/occupants/{id}`, `PATCH /sublets/occupants/{id}`, `GET /units/{id}/occupancy`, `POST /sublets/unauthorized-alerts`, `GET /sublets/unauthorized-alerts`, `GET /sublets/unauthorized-alerts/{id}`, `PATCH /sublets/unauthorized-alerts/{id}`, `POST /sublets/unauthorized-alerts/{id}/assess-fine`, `GET /sublets/metrics`, `GET /units/{id}/sublet/summary`, `GET /tenants/{id}/sublet/summary`, `POST /sessions/{id}/submit-sublet-request`, `POST /sessions/{id}/report-unauthorized-rental`): comprehensive subletting governance engine managing resident sublet requests (`full_unit`, `partial_room`, `roommate_replacement`, `lease_takeover`), administrative sublet review fees ($150.00 default) posted directly to rent ledger, guest/subtenant occupant registry tracking identity verification and background check compliance, automatic unit occupancy limits calculation (`(bedrooms * 2) + 1`), and unauthorized short-term rental alert tracking (Airbnb, VRBO, etc.) with automated fine assessments ($250.00 default). Dispatches real-time webhooks (`sublet.requested`, `sublet.approved`, `sublet.rejected`, `sublet.cancelled`, `sublet.violation_detected`, `sublet.fee_assessed`), injects active sublet status and occupancy compliance into conversational RAG prompt grounding (`[RESIDENT SUBLETTING, LEASE ASSIGNMENT & GUEST OCCUPANCY]`), and auto-resolves macro template variables (`{sublet_status}`, `{sublet_start_date}`, `{sublet_end_date}`, `{subtenant_name}`, `{sublet_type}`, `{sublet_monthly_rent}`, `{sublet_fee}`, `{max_occupancy_limit}`, `{current_occupancy_count}`, `{registered_occupants_count}`, `{unauthorized_rental_alerts_count}`).
- Streamlit Subletting & Occupancy Operations Board & 1-Click Resident Widget: interactive "🤝 Subletting & Occupancy" sidebar expander with Sublet Requests, Guest Registry, Unauthorized Rental Alerts, and Occupancy KPIs tabs. Features 1-click sublet request submission and unauthorized rental reporting directly from the active chat session's resident profile card.

- Resident Renters Insurance Compliance, Policy Verification & Claims Engine (`POST /insurance/policies`, `GET /insurance/policies`, `GET /insurance/policies/{id}`, `POST /insurance/policies/{id}/verify`, `POST /insurance/policies/{id}/assess-fee`, `POST /insurance/claims`, `GET /insurance/claims`, `GET /insurance/claims/{id}`, `PATCH /insurance/claims/{id}`, `GET /insurance/metrics`, `GET /units/{id}/insurance/summary`, `GET /tenants/{id}/insurance/summary`, `POST /sessions/{id}/submit-insurance`, `POST /sessions/{id}/file-insurance-claim`): comprehensive renters insurance compliance engine managing resident policy registration, Certificate of Insurance (COI) verification against property minimum liability standards ($100,000 threshold with property interested party requirement), automated force-placed non-compliance fee ledger assessments ($25.00/mo), and property damage/loss claims intake with adjuster settlement tracking. Dispatches real-time webhooks (`insurance.policy_submitted`, `insurance.policy_verified`, `insurance.policy_rejected`, `insurance.fee_assessed`, `insurance.claim_filed`, `insurance.claim_settled`), injects active coverage into conversational RAG prompt grounding (`[RESIDENT RENTERS INSURANCE & COVERAGE COMPLIANCE]`), and auto-resolves macro template variables (`{insurance_policy_status}`, `{insurance_carrier}`, `{insurance_policy_number}`, `{insurance_liability_coverage}`, `{insurance_expiration_date}`, `{insurance_is_compliant}`, `{insurance_compliance_fee}`, `{insurance_claims_count}`, `{insurance_latest_claim_number}`, `{insurance_latest_claim_status}`).
- Streamlit Renters Insurance & Claims Board & 1-Click Resident Widget: interactive "🛡️ Renters Insurance & Claims" sidebar expander with Active Policies & COIs, Verification Queue, Resident Claims, and Compliance KPIs tabs. Features 1-click proof-of-insurance submission and resident property damage claim filing directly from the active chat session's resident profile card.

- Resident Utility Submetering, Energy & Water Consumption, Billing Splits & Anomaly Engine (`POST /utilities/meters`, `GET /utilities/meters`, `GET /utilities/meters/{id}`, `PATCH /utilities/meters/{id}`, `POST /utilities/readings`, `GET /utilities/readings`, `GET /utilities/readings/{id}`, `POST /utilities/invoices`, `GET /utilities/invoices`, `GET /utilities/invoices/{id}`, `POST /utilities/invoices/{id}/post-to-ledger`, `GET /utilities/metrics`, `GET /units/{id}/utilities/summary`, `GET /tenants/{id}/utilities/summary`, `POST /sessions/{id}/record-meter-reading`, `POST /sessions/{id}/report-utility-leak`): comprehensive submeter telemetry tracking, continuous consumption monitoring, automatic consumption anomaly/leak detection (>50% spike over baseline), ratio utility billing (RUBS) calculations, and ledger transaction integration for electric (`kWh`), water (`gallons`), gas (`therms`), sewer, and trash services. Dispatches real-time webhooks (`utility.meter_created`, `utility.reading_recorded`, `utility.anomaly_detected`, `utility.invoice_created`, `utility.invoice_posted`), injects verified consumption telemetry into conversational RAG prompt grounding (`[RESIDENT UTILITY METERS, USAGE & SUBMETERING]`), and auto-resolves macro template variables (`{primary_meter_status}`, `{latest_electric_kwh}`, `{latest_water_gallons}`, `{latest_utility_total}`, `{utility_anomaly_alert}`, `{utility_invoice_status}`).
- Streamlit Utility Submetering & RUBS Board & 1-Click Resident Widget: interactive "⚡ Utility Submetering & RUBS" sidebar expander with Readings & Telemetry, Invoices & Billing, Anomaly Monitor, and Submetering KPIs tabs. Features 1-click meter reading submission and emergency leak reporting directly from the active chat session's resident card.

- Resident Move-In / Move-Out Logistics, Freight Elevator Bookings & Key Handover Engine (`POST /move-logistics`, `GET /move-logistics`, `GET /move-logistics/{id}`, `PATCH /move-logistics/{id}`, `POST /move-logistics/{id}/checklist`, `GET /move-logistics/metrics`, `POST /elevator-bookings`, `GET /elevator-bookings`, `GET /elevator-bookings/{id}`, `POST /elevator-bookings/{id}/cancel`, `POST /sessions/{id}/schedule-move`, `POST /sessions/{id}/reserve-elevator`): comprehensive residential turnover and relocation orchestration engine connecting incoming, departing, and transferring residents (`tenants`) and units (`units`) to dedicated freight elevator booking collision detection, moving company Certificate of Insurance (COI) verification (`pending`, `verified`, `waived`, `rejected`), loading dock access management, and customizable onboarding/offboarding checklists with progress percentage tracking. Dispatches real-time webhooks (`move_logistics.scheduled`, `move_logistics.elevator_booked`, `move_logistics.elevator_cancelled`, `move_logistics.completed`, `move_logistics.cancelled`), injects active move and elevator state into conversational RAG prompt grounding (`[MOVE-IN / MOVE-OUT LOGISTICS & ELEVATOR RESERVATIONS]`), and auto-resolves macro variables (`{move_logistics_type}`, `{move_date}`, `{elevator_slot}`, `{loading_dock_status}`, `{move_checklist_progress}`, `{move_status}`).
- Streamlit Move Logistics & Elevators Board & 1-Click Resident Widget: interactive "📦 Move Logistics & Elevators" sidebar expander with Scheduled Moves, Freight Elevators, and Logistics KPIs tabs. Features 1-click move event scheduling and freight elevator reservation directly from the active chat session's tenant card.

- Community Announcements, Emergency Broadcast Alerts & Resident Concierge Requests Engine (`POST /announcements`, `GET /announcements`, `GET /announcements/{id}`, `PATCH /announcements/{id}`, `DELETE /announcements/{id}`, `GET /tenants/{id}/announcements`, `POST /announcements/{id}/acknowledge`, `GET /announcements/{id}/acknowledgments`, `POST /concierge`, `GET /concierge`, `GET /concierge/{id}`, `PATCH /concierge/{id}`, `DELETE /concierge/{id}`, `GET /tenants/{id}/concierge`, `POST /sessions/{id}/acknowledge-alert`, `POST /sessions/{id}/request-concierge`, `GET /announcements/metrics`): comprehensive building broadcast and resident hospitality engine connecting management advisories and emergency notifications across scopes (`portfolio_wide`, `building`, `floor`, `unit_specific`) and categories (`emergency_alert`, `maintenance_advisory`, `policy_update`, `community_event`, `general_notice`). Features mandatory safety acknowledgments for urgent freeze/drill/fire warnings, residential concierge request ticketing (`dry_cleaning`, `package_hold`, `key_holding`, `guest_greeting`, `transportation`, `housekeeping`, `pet_sitting`, `plant_watering`, `custom`), real-time webhooks (`announcement.published`, `emergency_alert.broadcast`, `announcement.acknowledged`, `concierge.requested`, `concierge.fulfilled`), conversational RAG prompt grounding (`[COMMUNITY ANNOUNCEMENTS & ACTIVE BUILDING ALERTS]`), and auto-resolving template macros (`{active_announcements_count}`, `{active_emergency_alerts_count}`, `{latest_alert_headline}`, `{latest_alert_priority}`, `{alert_acknowledgment_status}`, `{concierge_requests_count}`).
- Streamlit Announcements, Alerts & Concierge Operations Board: interactive "📢 Announcements, Alerts & Concierge" sidebar expander with Active Notices, Publish Announcement, Concierge Desk, and Broadcast KPIs tabs. Features 1-click safety acknowledgment and concierge request submission directly from the active chat session's tenant card.

- Resident Incident Reports, Community Violations, Security Patrols & Notice-to-Cure Engine (`POST /incidents`, `GET /incidents`, `GET /incidents/{id}`, `PATCH /incidents/{id}`, `DELETE /incidents/{id}`, `GET /tenants/{id}/incidents`, `POST /violations`, `GET /violations`, `GET /violations/{id}`, `PATCH /violations/{id}`, `DELETE /violations/{id}`, `GET /tenants/{id}/violations`, `POST /appeals`, `GET /appeals`, `GET /appeals/{id}`, `PATCH /appeals/{id}`, `DELETE /appeals/{id}`, `GET /tenants/{id}/appeals`, `POST /sessions/{id}/issue-violation-notice`, `POST /sessions/{id}/submit-violation-appeal`, `GET /incidents/metrics`): comprehensive residential compliance and incident resolution engine connecting residents (`tenants`) and units (`units`) to security patrol reports, noise complaints, smoking infractions, pet waste violations, and unauthorized alterations. Features tiered notice-to-cure issuance (`courtesy_warning`, `first_notice_to_cure`, `second_notice_to_cure`, `fine_assessment`, `final_notice_to_vacate`) with automated cure window deadlines, direct ledger integration for fine charges (`reason="violation_fine"`), resident appeal submission and manager adjudication (`under_review`, `waived`, `upheld`, `reduced`), real-time webhooks (`incident.reported`, `violation.notice_issued`, `violation.fine_assessed`, `violation.appeal_resolved`), conversational RAG prompt grounding (`[RESIDENTIAL INCIDENTS & COMMUNITY VIOLATIONS]`), and auto-resolving template macros (`{active_violations_count}`, `{primary_violation_type}`, `{notice_type}`, `{cure_deadline}`, `{fine_amount}`, `{violation_fine_amount}`, `{violation_remedy}`, `{appeal_status}`, `{active_incidents_count}`).
- Streamlit Incident Reports, Violation Notices & Resident Appeals Board: interactive "🚨 Incidents and Community Violations" sidebar expander with Incidents Directory, Violation Notices, Resident Appeals, and Compliance KPIs tabs. Features 1-click violation notice issuance and appeal submission directly from the active chat session's tenant card.

- Smart Access Control, Key Fobs, Digital Mobile Keys, Intercom & Guest Passes Engine (`POST /access/credentials`, `GET /access/credentials`, `GET /access/credentials/{id}`, `PATCH /access/credentials/{id}`, `DELETE /access/credentials/{id}`, `GET /tenants/{id}/credentials`, `POST /access/guest-passes`, `GET /access/guest-passes`, `GET /access/guest-passes/{id}`, `PATCH /access/guest-passes/{id}`, `DELETE /access/guest-passes/{id}`, `GET /tenants/{id}/guest-passes`, `POST /sessions/{id}/generate-guest-pass`, `POST /access/intercom`, `GET /access/intercom`, `GET /access/intercom/{id}`, `PATCH /access/intercom/{id}`, `DELETE /access/intercom/{id}`, `POST /sessions/{id}/report-lost-fob`, `GET /access/metrics`): comprehensive residential physical security and access management connecting residents (`tenants`) and units (`units`) to key fobs, NFC access cards, mobile digital keys, time-limited visitor PIN passes, and building callbox intercom listings. Features automated 6-digit PIN pass generation with usage limit tracking, instant lost fob deactivation with automatic replacement fee assessment, real-time webhooks (`access.credential_issued`, `access.credential_deactivated`, `access.guest_pass_generated`, `access.fob_reported_lost`), conversational RAG prompt grounding (`[RESIDENTIAL ACCESS CREDENTIALS & GUEST PASSES]`), and auto-resolving template macros (`{active_fob_count}`, `{primary_fob_number}`, `{guest_pass_code}`, `{guest_pass_expires}`, `{access_zones}`, `{intercom_code}`, `{fob_replacement_fee}`).
- Streamlit Access Control & Key Fobs Board & 1-Click Resident Access Widget: interactive "🔑 Access Control and Key Fobs" sidebar expander with Credentials & Fobs, Guest Passes, Intercom Directory, and Access KPIs tabs. Features 1-click visitor PIN pass generation and instant lost fob reporting directly from the active chat session's tenant card.


- Resident Pet Registry, Animal Policies, Vaccination Records & Service Animal Verification Engine (`POST /pets`, `GET /pets`, `GET /pets/{id}`, `PATCH /pets/{id}`, `DELETE /pets/{id}`, `GET /tenants/{id}/pets`, `POST /sessions/{id}/register-pet`, `POST /pet-policies`, `GET /pet-policies`, `GET /pet-policies/{id}`, `PATCH /pet-policies/{id}`, `POST /pet-incidents`, `GET /pet-incidents`, `GET /pet-incidents/{id}`, `PATCH /pet-incidents/{id}`, `GET /pets/metrics`): comprehensive pet directory and animal policy framework connecting household pets to tenants and property units. Supports species classification (`dog`, `cat`, `bird`, `fish`, `small_animal`, `reptile`, `other`), breed logging, weight compliance, Fair Housing Act / ADA service animal and emotional support animal (ESA) legal exemptions from monthly pet rent, rabies tag registration, vaccination expiry tracking, building policy rules and restricted breeds, animal incident and noise/off-leash complaint logs with fine assessment, real-time webhooks (`pet.registered`, `pet_vaccination.expiring`, `pet_incident.logged`, `pet_policy.updated`), conversational RAG prompt grounding (`[RESIDENT PETS & ANIMAL POLICIES]`), and auto-resolving macros (`{registered_pets_count}`, `{pet_names}`, `{pet_name}`, `{pet_breed}`, `{primary_pet_breed}`, `{pet_vaccination_status}`, `{pet_rent_monthly}`, `{pet_deposit_amount}`, `{service_animal_verified}`).
- Streamlit Pet Registry & Animal Policies Board & 1-Click Resident Registration Widget: interactive "🐾 Pet Registry & Animal Policies" sidebar expander with Pets Directory, Community Policies, Incidents & Complaints, and Pet KPIs tabs. Features 1-click resident pet registration grounded directly in the active chat session's tenant profile.

- Parking Management, Permit Passes & Vehicle Directory Engine (`POST /parking/spots`, `GET /parking/spots`, `GET /parking/spots/{id}`, `PATCH /parking/spots/{id}`, `POST /parking/vehicles`, `GET /parking/vehicles`, `GET /parking/vehicles/{id}`, `PATCH /parking/vehicles/{id}`, `DELETE /parking/vehicles/{id}`, `GET /tenants/{id}/vehicles`, `POST /parking/visitor-passes`, `GET /parking/visitor-passes`, `GET /parking/visitor-passes/{id}`, `PATCH /parking/visitor-passes/{id}`, `POST /sessions/{id}/issue-visitor-pass`, `POST /parking/violations`, `GET /parking/violations`, `GET /parking/violations/{id}`, `PATCH /parking/violations/{id}`, `GET /parking/metrics`): comprehensive parking stall directory, vehicle decal registration, temporary visitor pass issuing, infraction logging, and portfolio stall occupancy KPIs. Supports spot classification (`assigned_resident`, `unassigned_open`, `visitor`, `handicap`, `ev_charging`, `staff`, `loading`), violation statuses (`issued`, `paid`, `warning`, `towed`, `dismissed`), real-time webhooks (`parking_pass.issued`, `parking_violation.logged`, `parking_permit.revoked`), conversational RAG prompt grounding (`[RESIDENT VEHICLES & PARKING PASSES]`), and auto-resolving macros (`{assigned_parking_spot}`, `{parking_zone}`, `{vehicle_plate}`, `{vehicle_make_model}`, `{permit_number}`, `{visitor_pass_code}`).
- Streamlit Parking Management Board & 1-Click Visitor Pass Widget: interactive "🚗 Parking Management & Vehicle Passes" sidebar expander with Spots Directory, Registered Vehicles, Visitor Passes, Violations & Towing, and Parking KPIs tabs. Features 1-click resident visitor pass issuing directly from the active chat resident card.
- Community Amenity Reservations & Common Area Bookings Engine (`POST /amenities`, `GET /amenities`, `GET /amenities/{id}`, `PATCH /amenities/{id}`, `GET /amenity-reservations/metrics`, `POST /amenity-reservations`, `GET /amenity-reservations`, `GET /amenity-reservations/{id}`, `PATCH /amenity-reservations/{id}`, `DELETE /amenity-reservations/{id}`, `GET /tenants/{id}/amenity-reservations`, `POST /sessions/{id}/create-reservation`): full community amenity catalog and conflict-free booking lifecycle connecting residents (`tenants`) and units (`units`) to shared spaces (Clubhouse, Rooftop Terrace, BBQ Pavilion, Guest Suite, Fitness Studio). Features automated conflict checking preventing double bookings, duration-based fee and deposit calculations, status transitions (`pending`, `confirmed`, `cancelled`, `completed`), real-time webhooks (`amenity_reservation.created`, `amenity_reservation.confirmed`, `amenity_reservation.cancelled`), conversational RAG prompt grounding (`[COMMUNITY AMENITY RESERVATIONS]`), and auto-resolving macros (`{amenity_name}`, `{reservation_start}`, `{reservation_end}`, `{reservation_status}`, `{reservation_fee}`, `{reservation_deposit}`, `{active_reservations_count}`).
- Streamlit Amenity Reservations Board & 1-Click Resident Booking Widget: interactive "🏊 Amenity Reservations & Common Areas" sidebar panel featuring a filterable reservations ledger with 1-click status cancellations and deletions; amenity booking form with auto-fee calculations; catalog and rules explorer; and utilization & revenue KPIs. Includes a 1-click "🏊 Quick Amenity Booking" widget directly on the active session resident card.

- Resident Package & Parcel Delivery Locker Management Engine (`POST /packages`, `GET /packages`, `GET /packages/metrics`, `GET /packages/{id}`, `PATCH /packages/{id}`, `DELETE /packages/{id}`, `POST /packages/{id}/pickup`, `GET /tenants/{id}/packages`, `POST /sessions/{id}/intake-package`): end-to-end parcel intake and secure locker retrieval lifecycle linking incoming carrier deliveries (`packages` table in SQLite; Amazon, UPS, FedEx, USPS, DHL, OnTrac, Other) to residents and property units. Features cryptographically secure 4-8 digit pickup verification PINs, carrier tracking numbers, locker/bay location assignments, automated real-time webhooks (`package.delivered`, `package.picked_up`), and parcel turnaround metrics (average pickup hours, pending count, oldest delivery age). Active conversational turns automatically ground delivery status and locker access (`[RESIDENT PACKAGES & PARCEL DELIVERIES]`), and macro variables auto-resolve (`{package_carrier}`, `{package_tracking_number}`, `{package_status}`, `{package_pickup_pin}`, `{package_location}`, `{pending_packages_count}`).
- Streamlit Parcel Deliveries Board & 1-Click Resident Intake Widget: dedicated interactive "📦 Packages & Parcel Lockers" sidebar expander featuring a searchable, filterable locker board with status badges, PIN reveal, and inline 1-click PIN verification parcel release; an intake form for logging incoming carrier shipments; and a live turnaround & locker occupancy KPI dashboard. Includes a 1-click "📦 Quick Package Intake" widget directly on the active session resident card.
- Resident Move-In/Move-Out Inspections, Turnover Punchlists & Security Deposit Accounting Engine (`POST /inspections`, `GET /inspections`, `GET /inspections/metrics`, `GET /inspections/{id}`, `PATCH /inspections/{id}`, `DELETE /inspections/{id}`, `POST /inspections/{id}/complete`, `POST /inspections/{id}/convert-to-work-order`, `POST /inspections/{id}/publish-document`, `POST /sessions/{id}/create-inspection`, `GET /tenants/{id}/inspections`, `GET /units/{id}/inspections`): end-to-end turnover management tracking condition checklists by room and item (`inspections` table in SQLite), damage condition ratings, estimated vs. actual repair deductions, security deposit accounting with net refund calculations, key tracking, and direct conversion of punchlist deficiencies into maintenance work orders (`work_orders`). Synthesizes structured Markdown inspection condition statements and indexes them into Chroma vector storage (`publish_inspection_document`), triggers real-time webhooks (`inspection.scheduled`, `inspection.completed`, `inspection.deposit_deductions_assessed`, `inspection.keys_returned`), injects verified condition context into conversational prompt grounding (`[RESIDENT INSPECTIONS, MOVE-IN/OUT & DEPOSIT SETTLEMENT]`), and auto-resolves macro variables (`{inspection_type}`, `{inspection_status}`, `{inspection_date}`, `{total_estimated_deductions}`, `{net_deposit_refund}`, `{keys_returned}`).
- Maintenance Vendor Directory, Work Order Dispatch & Vendor Performance Metrics (`POST /vendors`, `GET /vendors`, `GET /vendors/metrics`, `GET /vendors/{id}`, `PATCH /vendors/{id}`, `DELETE /vendors/{id}`, `GET /vendors/{id}/dispatches`, `GET /work-orders/{id}/dispatches`, `POST /work-orders/{id}/dispatch-vendor`, `POST /vendor-dispatches/{id}/complete`): self-contained `vendors` and `vendor_dispatches` SQLite tables with seeded sample vendors, trade/status filters, dispatch validation (unknown/inactive vendors, closed work orders and duplicate active dispatches are rejected), automatic `assigned_to` and `scheduled` work-order transitions, completion with final cost and 1-5 rating, vendor performance metrics (completion rate, average rating, total spend), webhooks `vendor.dispatched` and `vendor.job_completed`, RAG prompt context grounding for dispatched contractors, and auto-resolving vendor macro variables (`{vendor_name}`, `{vendor_trade}`, `{vendor_phone}`, `{vendor_hourly_rate}`, `{vendor_dispatch_status}`, `{vendor_agreed_cost}`). Typed client helpers live in `app/api_utils.py`.
- Streamlit Vendor Operations Board & Inline Work Order Dispatch: dedicated interactive tabs inside the "🛠️ Maintenance & Work Orders" sidebar expander for browsing contractors by trade/status with hourly rates and ratings, registering new vendors with form validation, inline 1-click vendor dispatching on open work orders with agreed cost and scheduled date, inline dispatch completion with 1-5 star ratings and resolution notes, and portfolio contractor performance & spend KPIs.
- Streamlit Move-In/Out Inspections Board & 1-Click Session Inspection Scheduling Widget: live "📋 Move-In/Out Inspections" card directly inside the active session resident card for 1-click move-in/out and punchlist inspection scheduling with auto-resolved tenant/unit details, plus a dedicated "📋 Move-In/Out & Inspections" sidebar panel with tabbed navigation: filterable inspection records with 1-click status lifecycle actions (`▶️ Start`, `✅ Complete & Settle Deposit`, `🗑️ Delete`), inline punchlist deficiency viewer with 1-click `🛠️ WO` maintenance dispatch, 1-click Markdown report RAG indexing, manual inspection scheduling form, and portfolio turnover KPI dashboard.
- Lease Renewal Offers, Addenda, Digital Agreements & E-Sign Engine (`POST /lease-renewals`, `GET /lease-renewals`, `GET /lease-renewals/metrics`, `GET /lease-renewals/{id}`, `PATCH /lease-renewals/{id}`, `DELETE /lease-renewals/{id}`, `POST /lease-renewals/{id}/sign`, `POST /lease-renewals/{id}/publish`, `POST /sessions/{id}/create-lease-renewal`, `GET /tenants/{id}/lease-renewals`): full leasing lifecycle tracking renewal offers and digital agreements (`lease_renewals` table in SQLite) with proposed rent, term months (6, 12, 18, 24), start/end dates, concession incentives, security deposit adjustments, offer expiration deadlines, and status workflow (`draft`, `offered`, `accepted`, `signed`, `declined`, `expired`). Supports atomic digital e-signing (`sign_lease_renewal`) that automatically advances tenant lease dates and updates active rent in `tenants`, automated legal Markdown agreement synthesis and RAG vector store publishing (`publish_lease_renewal_document`), portfolio renewal conversion analytics, and real-time webhook events (`lease_renewal.offered`, `lease_renewal.accepted`, `lease_renewal.signed`, `lease_renewal.declined`). Active support sessions automatically ground pending/offered renewal proposals into prompt context (`[LEASE RENEWAL OFFERS & AGREEMENTS]`), and macro variables auto-resolve (`{renewal_id}`, `{renewal_proposed_rent}`, `{renewal_current_rent}`, `{renewal_term_months}`, `{renewal_status}`, `{renewal_start_date}`, `{renewal_end_date}`, `{renewal_expires_at}`, `{renewal_concession}`).
- Streamlit Lease Renewals Board & 1-Click Session Offer Widget: live "📝 Lease Renewal & Agreements" card inside active session metadata featuring 1-click renewal proposal generation with automatic 5% default rent calculation, terms, and concession inputs, plus inline digital e-signing; and a dedicated "📝 Lease Renewals & Documents" sidebar panel with interactive tabbed navigation for browsing renewal offers with status and term filters, manual renewal creation, 1-click agreement indexing into RAG, 1-click digital signing, and portfolio renewal conversion analytics.
- Resident Billing, Rent Ledgers, Invoices & Payment Operations Engine (`POST /billing/transactions`, `GET /billing/transactions`, `GET /billing/metrics`, `GET /billing/transactions/{id}`, `PATCH /billing/transactions/{id}`, `DELETE /billing/transactions/{id}`, `POST /tenants/{id}/payments`, `GET /tenants/{id}/ledger`, `POST /sessions/{id}/record-payment`): complete financial ledger and accounting lifecycle linking resident profiles (`tenants`) and units (`units`) with transaction tracking across charges (`rent`, `security_deposit`, `late_fee`, `utility`, `parking_fee`, `pet_rent`, `maintenance_charge`) and payments (`ach`, `credit_card`, `debit_card`, `check`, `money_order`, `cashier_check`, `online_portal`). Supports atomic payment recording, tenant balance reconciliation, automatic overdue charge resolution, portfolio financial metrics, and real-time webhook alerting (`billing.payment_received`, `billing.charge_posted`, `billing.late_fee_assessed`, `billing.overdue_escalated`). Active sessions automatically ground financial statements into conversational RAG context (`[RESIDENT FINANCIAL LEDGER & RENT BALANCE]`), and macro variables auto-resolve (`{overdue_balance}`, `{last_payment_amount}`, `{last_payment_date}`, `{last_payment_method}`).
- Streamlit Billing Board & 1-Click Resident Payment Widget: live "💳 Record Resident Payment" widget directly inside the active session resident card for 1-click invoice settlements and balance payoffs, plus a dedicated "💰 Billing & Rent Ledgers" sidebar panel with live financial KPIs (Billed, Collected, Outstanding, Collection Rate %), searchable filterable transaction ledger with status transitions (`Mark Paid`, `Waive`, `Delete`), resident payment processing form, and charge posting assessment form.
- Conversational customer support over uploaded PDF, DOCX, HTML, MD, TXT, and CSV documents.
- Maintenance Work Orders, Service Requests & Resident Dispatch Engine (`POST /work-orders`, `GET /work-orders`, `GET /work-orders/metrics`, `GET /work-orders/{id}`, `PATCH /work-orders/{id}`, `DELETE /work-orders/{id}`, `POST /sessions/{id}/create-work-order`, `GET /units/{id}/work-orders`, `GET /tenants/{id}/work-orders`): persistent maintenance repair tracking (`work_orders` table in SQLite) connected to property units and residents, tracking category (`plumbing`, `electrical`, `hvac`, `appliance`, `pest_control`, `structural`, `general`), priority (`low`, `medium`, `high`, `emergency`), status (`submitted`, `scheduled`, `in_progress`, `completed`, `cancelled`), entry permissions (`permission_granted`, `call_first`, `resident_must_be_present`), contractor/staff assignment, scheduled dates, and estimated vs. actual repair costs. Chat turns automatically ground open work orders into prompt context (`[ACTIVE MAINTENANCE WORK ORDERS]`), macro variables auto-resolve (`{open_work_orders_count}`, `{latest_work_order_id}`), and real-time webhook events (`work_order.created`, `work_order.emergency_escalated`, `work_order.status_changed`) alert operations and dispatch teams immediately.
- Streamlit Maintenance Board & 1-Click Resident Dispatch Widget: live "🛠️ Dispatch Work Order" expander directly on the active session resident card with 1-click conversion of conversational support sessions into persistent work orders with auto-resolved unit/tenant IDs, open work order unit warnings, plus a dedicated "🛠️ Maintenance & Work Orders" sidebar panel with live KPI cards (Total, Open, In Progress, Emergency), searchable filterable board with 1-click status transitions (`Start`, `Done`, `Delete`), new service request creation form, and cost tracking dashboard.
- Tenant Profiles, Property Unit Directory & Context Grounding Engine (`POST /units`, `GET /units`, `GET /units/{id}`, `PATCH /units/{id}`, `DELETE /units/{id}`, `POST /tenants`, `GET /tenants`, `GET /tenants/{id}`, `PATCH /tenants/{id}`, `DELETE /tenants/{id}`, `POST /sessions/{id}/link-tenant`, `GET /sessions/{id}/tenant-context`, `GET /tenants/{id}/support-history`): persistent property unit directory (`units`) tracking building, floor, parking spot, gate access code, and monthly rent, resident profiles (`tenants`) with lease start/end dates, current balance due, and emergency contacts, and support session-to-tenant linking (`session_labels`). Chat turns (`/chat` and `/chat/stream`) are automatically grounded with verified lease context, and canned macro variables (`{customer_name}`, `{unit_id}`, `{monthly_rent}`, `{balance_due}`) auto-resolve seamlessly.
- Streamlit Resident Context Card & Property Directory: live resident profile card in session metadata displaying lease dates, status, rent, balance due, and 1-click resident unlinking or linking, plus a dedicated "🏢 Tenant & Property Directory" sidebar panel with interactive tabs for managing tenants, property units, and resident support ticket histories.
- Knowledge Base Gap Detection, FAQ Article Drafting & Self-Service Deflection Engine (`POST /knowledge/gaps`, `GET /knowledge/gaps`, `PATCH /knowledge/gaps/{id}`, `POST /knowledge/gaps/scan`, `POST /knowledge/articles`, `POST /sessions/{id}/draft-article`, `GET /knowledge/articles`, `POST /knowledge/articles/{id}/publish`, `GET /knowledge/analytics`): closes the knowledge loop between customer support operations and the RAG corpus. Automatically scans escalated and low-CSAT conversations for unanswered questions, deduplicates recurring queries with frequency tracking (`knowledge_gaps`), synthesizes structured Markdown FAQ/KB drafts from resolved sessions (`knowledge_articles`), and publishes articles into the searchable vector library with 1 click while automatically resolving linked gaps and dispatching webhook notifications (`knowledge.gap_detected`, `knowledge.article_published`).
- Streamlit Knowledge Base Gaps & Article Studio: sidebar expander with live self-service coverage KPIs (total gaps, resolution rate %, published articles count, estimated ticket deflections), on-demand session gap scanner, interactive knowledge gap triage queue with dismissal, and article draft studio with 1-click RAG publishing, plus a 1-click "📝 Draft Article" button directly in the active session resolution card.
- Multi-Criteria CSAT Feedback, Review Queues & Agent Performance Scorecards Engine (`POST /feedback/csat`, `GET /feedback/queue`, `PATCH /feedback/{id}/review`, `GET /feedback/csat-summary`, `GET /feedback/agent-scorecards`): 1–5 star multi-criteria CSAT surveys (overall satisfaction, resolution satisfaction, agent helpfulness, response speed), automated low-CSAT (`<= 2` stars) follow-up triage and `feedback.low_csat` webhook alerting, operator review workflow (`pending_review`, `followup_required`, `reviewed`, `resolved`) with reviewer notes, and per-agent / per-tier CSAT performance scorecards.
- Streamlit 5-Star CSAT Survey Widget & Operator Scorecards Dashboard: expandable 1–5 star multi-criteria CSAT survey widget in the chat interface, plus a dedicated sidebar panel for multi-criteria CSAT KPIs, per-agent performance scorecards, and interactive operator feedback review queue management.
- Customer Support Agent Assignment & Tiered Escalation Routing (`GET /agents`, `POST /agents`, `GET /agents/{id}`, `PATCH /agents/{id}`, `DELETE /agents/{id}`, `GET /agents/workload`, `POST /sessions/{id}/assign`, `POST /sessions/{id}/auto-assign`, `GET /sessions/{id}/assignment-history`): support agent profiles with tiered skill routing (`tier_1` Frontline & Concierge, `tier_2` Maintenance & Operations, `tier_3` Property Leadership), manual assignment and least-loaded automated routing, audit history logs, and live team workload distribution metrics.
- Operating Business Hours & Calendar Schedule Engine (`GET /business-hours/status`): deterministic weekly operating calendar calculation (default Mon-Fri 09:00–18:00 UTC) with automatic deadline advancement across nights and weekends for business-hours SLA policies (`use_business_hours`).
- Streamlit Support Agent Directory & Workload Dashboard: interactive sidebar panel showcasing active agent capacity, tier distribution, new agent registration, session queue filtering (Unassigned, Escalated Tier 2/3), manual assignment / auto-routing buttons, and audit trail viewers.
- SLA Policies, Priority Triage & Automated Escalation Engine (`GET /sla/policies`, `POST /sla/policies`, `PATCH /sla/policies/{id}`, `DELETE /sla/policies/{id}`, `GET /sessions/{id}/sla`, `POST /sla/evaluate-alerts`, `GET /sla/analytics`): configurable tier-based SLA targets by priority (`urgent`, `high`, `medium`, `low`) and category, tracking first response and resolution deadlines with configurable warning thresholds. Automated background alert evaluation dispatches `sla.approaching_breach` and `sla.breached` webhooks and automatically escalates breached sessions.
- Streamlit Priority Triage & Real-Time SLA Management: priority badge filters and indicators (`urgent`, `high`, `medium`, `low`) in session history and resolution tools, real-time active session SLA countdown tracker with color-coded health indicators (`healthy`, `approaching_breach`, `breached`, `met`), on-demand alert trigger, and dedicated SLA policy creation and compliance metrics dashboard.
- Automated AI macro suggestions & query intent classification engine (`POST /macros/suggest`, `GET /sessions/{id}/macro-suggestions`): real-time intent taxonomy classification (`maintenance_emergency`, `maintenance_routine`, `rent_payment`, `lease_renewal`, `move_out`, `general_inquiry`), automated extraction of domain entities (`unit_id`, `customer_name`), and multi-factor ranking matching tenant inquiries to canned responses with confidence scores, match rationales, and variable auto-population.
- Streamlit Smart Suggestions & Query Match Tester: real-time proactive macro recommendation cards surfaced in active support sessions with 1-click application, plus an interactive query testing widget for evaluating customer inquiry matching on the fly.
- Support canned responses & action macros engine (`POST /macros`, `GET /macros`, `GET /macros/categories`, `GET /macros/{id}`, `PATCH /macros/{id}`, `DELETE /macros/{id}`, `POST /macros/{id}/render`, `POST /sessions/{id}/apply-macro`): pre-approved response templates with category organization, shortcut triggers (`/rent-pay`, `/emerg-maint`, `/lease-renew`, `/move-out`), dynamic variable substitution (`{customer_name}`, `{session_id}`, `{unit_id}`, `{agent_name}`, `{date}`, `{support_contact}`), and automated session actions (status transitions to `resolved` or `escalated` with webhook triggers, tag assignment, conversation injection).
- Streamlit Quick Responses & Macros panel: browse pre-seeded property management templates with category filtering, fill dynamic template variables with auto-filled defaults, preview rendered output, apply responses into active chat sessions with 1 click, and create custom macro templates directly from the UI.
- Webhook dispatch & escalation alerting engine (`POST /webhooks`, `GET /webhooks`, `PATCH /webhooks/{id}`, `DELETE /webhooks/{id}`, `POST /webhooks/{id}/ping`, `GET /webhooks/deliveries`): automated real-time dispatching with HMAC-SHA256 signature verification (`X-Webhook-Signature`, `X-Webhook-Timestamp`, `X-Webhook-Event`) and delivery audit logging on session escalations (`session.escalated`), resolutions (`session.resolved`), and negative CSAT feedback (`feedback.negative`).
- Streamlit Webhooks & Alerts management panel: register endpoints with custom event filtering and HMAC secrets, test connectivity with one-click test pings, toggle active state, and monitor recent delivery status codes.
- Support conversation summarization & sentiment engine (`POST /sessions/{id}/summarize`): automated dialogue summarization with key points, detected sentiment (positive/neutral/negative), suggested tags, and offline fallback; actionable via the Streamlit session resolution panel.
- Support triage analytics & operations dashboard (`GET /sessions/triage-analytics`): aggregated operational KPIs (resolution rate %, escalation rate %, average turns per session, status distributions, and top issue tags) surfaced in the Streamlit sidebar.
- Session resolution notes & lifecycle metadata (`PATCH /sessions/{id}`): record resolution summaries and agent notes in persistent SQLite metadata alongside session status and tags.
- Enriched multi-format conversation export (`GET /sessions/{id}/export?format=markdown|json|csv`): Markdown, JSON, and CSV exports embed session status, tags, summary, and resolution notes alongside conversation transcripts.
- Exact-duplicate uploads rejected (`409`) via content hashing.
- Retrieval augmented generation with bounded chat history awareness
  (`MAX_HISTORY_TURNS`).
- Streaming answers over Server-Sent Events (`POST /chat/stream`) with a
  non-streaming fallback (`POST /chat`).
- Retrieval filters per request: `file_ids`, `source_filename`, `use_hybrid`
  (BM25 + vector hybrid with graceful vector-only fallback), and
  `collections` to scope answers to document collections.
- Opt-in query expansion (`expand_query`): LLM reformulations fused with
  reciprocal-rank fusion; enable via the sidebar toggle or
  `USE_QUERY_EXPANSION`.
- Opt-in lexical rerank (`rerank`): term-overlap reordering that composes
  with filters, hybrid, and expansion; sidebar toggle or `USE_RERANK`.
- Opt-in cross-encoder rerank (`use_cross_encoder_rerank`): semantic reordering
  using a cross-encoder model (e.g., `cross-encoder/ms-marco-MiniLM-L-6-v2`);
  takes precedence over lexical rerank; enable via sidebar toggle or
  `USE_CROSS_ENCODER_RERANK` and configure model via `CROSS_ENCODER_MODEL`.
- Document chunk inspection & re-chunking (`GET /docs/{id}`, `POST /docs/{id}/rechunk`):
  view chunk counts, previews, and persistent chunking options (strategy, size, overlap);
  re-chunk documents in place without re-uploading via the API or Streamlit inspector widget.
- Batch collection re-chunking & chunk analytics (`POST /collections/{name}/rechunk`, `GET /collections/{name}/analytics`):
  batch re-chunk entire collections with uniform chunking strategies and windowing parameters; inspect chunk length distributions, histograms, and strategy breakdowns via the API or Streamlit Collection Insights widget.
- Bulk document deletion (`POST /delete-docs`) with batch selection mode in the UI.
- Bulk session deletion (`POST /delete-sessions`) with cascading removal of chat history and feedback, plus batch deletion mode in the UI sidebar.
- Multi-format conversation export (`GET /sessions/{id}/export?format=markdown|json|csv`) with instant UI downloads as Markdown (`.md`), JSON (`.json`), or CSV (`.csv`).
- Feedback review panel & commenting: `POST /feedback` records optional user comments; `GET /feedback` and `GET /sessions/{id}/feedback` power an administrative sidebar panel with rating filters and session deep-linking.
- Dynamic runtime configuration discovery (`GET /config`) allowing frontends to automatically discover supported models, export formats, and upload limits.
- Session discovery & keyword search (`GET /sessions/search`) filtering past
  conversations across questions and responses in the UI.
- Multi-strategy retrieval evaluation harness (`scripts/eval_retrieval.py`)
  supporting hybrid, rerank, collection filters, and structured JSON exports.
- Document collections group uploads, retrieval, and the UI picker, with
  automatic migration for pre-v0.6.0 databases; whole collections can be
  removed (`DELETE /collections/{name}`, `default` protected).
- Retrieval inspection without chat cost (`POST /search` returns ranked
  chunks with metadata).
- Configurable chunking (recursive, sentence-aware semantic, markdown-aware) plus
  chunk-size/overlap validation, persistent source preservation, and a configurable
  upload size cap.
- Source-aware answers with document metadata returned by the API.
- Streamlit document upload, listing, deletion, chat controls, and a past-sessions switcher with previews, rename, session deletion, and quota display.
- Answer feedback (thumbs up/down under each answer, stored for future eval).
- Dark-mode UI theme (`.streamlit/config.toml`, shipped in the image).
- Logs (to stderr, optionally `LOG_PATH`) redact emails, phone numbers, and
  SSN-like patterns.
- Local SQLite logging for sessions and document records.
- Observability: `X-Request-ID` tracing, `/health/live`, `/health/ready`,
  `/metrics` (Prometheus text) and `/metrics.json` with per-route latency
  averages, approximate token-usage counters, and feedback totals,
  `LOG_FORMAT`/`LOG_LEVEL`. The Streamlit sidebar shows a backend metrics panel.
- Releases: pushing a `v*` tag runs the full verification suite and creates
  a GitHub release.
- Opt-in security: `API_KEY` (`X-API-Key` header), per-IP rate limiting
  (`RATE_LIMIT_PER_MIN`), and daily token quotas (`TOKEN_DAILY_BUDGET_EST`);
  health/metrics/docs paths stay public.
- Safe Git defaults that keep secrets, logs, databases, and vector stores out of commits.

## Architecture

```text
Streamlit UI -> FastAPI API -> LangChain RAG chain -> Chroma vector store
                            -> SQLite metadata/log store
                            -> OpenAI chat and embedding models
```

Important paths:

- `api/`: FastAPI app, schemas, database helpers, Chroma indexing, and RAG chain.
- `app/`: Streamlit UI and API client helpers.
- `docs/`: sample document corpus for local testing.
- `.env.example`: safe runtime configuration template.

## Setup

Use Python 3.11 or 3.12 for the smoothest dependency support.

1. Create and activate a virtual environment.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

2. Install dependencies.

```powershell
python -m pip install -r requirements.txt
```

3. Create a local `.env` from the example and add your own keys.

```powershell
Copy-Item .env.example .env
```

Required:

- `OPENAI_API_KEY`

Optional:

- `LANGCHAIN_TRACING_V2`
- `LANGCHAIN_API_KEY`
- `LANGCHAIN_PROJECT`
- `APP_API_BASE_URL`
- `CHROMA_PERSIST_DIR`
- `SQLITE_DB_PATH`
- `DEFAULT_MODEL`
- `RETRIEVER_K`
- `MAX_HISTORY_TURNS` (default `10`)
- `USE_HYBRID_RETRIEVER` (default `false`)
- `HYBRID_BM25_WEIGHT` / `HYBRID_VECTOR_WEIGHT` (default `0.5` each)
- `USE_QUERY_EXPANSION` (default `false`)
- `USE_RERANK` (default `false`)
- `EXPANSION_COUNT` (default `3`)
- `MAX_UPLOAD_MB` (default `25`)
- `MAX_BULK_FILES` (default `10`)
- `LOG_FORMAT` (`text` or `json`, default `text`)
- `LOG_LEVEL` (default `INFO`)
- `API_KEY` (empty = auth disabled; when set, send `X-API-Key`)
- `RATE_LIMIT_PER_MIN` (default `0` = off)
- `TOKEN_DAILY_BUDGET_EST` (default `0` = off)

## Run Locally

Start the API:

```powershell
uvicorn api.main:app --reload
```

Start the Streamlit app in another terminal:

```powershell
streamlit run app/streamlit_app.py
```

## Run with Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
```

The API serves on `http://localhost:8000` and the UI on
`http://localhost:8501`. Data persists in the `rag-data` volume. See
`docs/RUNBOOK.md` for operations. For production-like defaults (2 workers,
JSON logs, resource limits, restarts), overlay the prod file:

```powershell
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d
```

For a staging setup (single worker, debug logs, generous rate limit), swap
in the staging overlay instead:

```powershell
docker compose -f docker-compose.yml -f docker-compose.staging.yml up --build -d
```

## API quick reference

- `GET /health` — basic liveness with app name/version.
- `GET /health/live` — process liveness probe.
- `GET /health/ready` — readiness probe (SQLite + Chroma dir checks).
- `GET /metrics` / `GET /metrics.json` — in-memory request counters,
  latency averages, and estimated token usage.
- `POST /chat` — JSON answer with `sources`.
- `POST /chat/stream` — SSE stream (`data:` answer chunks,
  `event: sources` metadata, `event: error` on failure).
- `POST /upload-doc` — multipart upload with optional `chunking_strategy`,
  `chunk_size` (100–4000), `chunk_overlap` (< chunk size).
- `POST /upload-docs` — bulk upload with per-file results.
- `GET /list-docs`, `GET /docs/{id}`, `POST /docs/{id}/rechunk`, `POST /delete-doc`, `POST /delete-docs` — document metadata, chunk inspection, in-place re-chunking, and deletion.
- `GET /collections`, `PATCH`/`DELETE /collections/{name}` — collection lifecycle.
- `GET /config` — dynamic runtime configuration discovery (models, export formats, upload limits).
- `GET /stats` — library totals (documents, collections, sessions, messages).
- `POST /search` — ranked retrieval hits without chat cost.
- `GET /sessions`, `GET /sessions/{id}/history`, `DELETE /sessions/{id}` — past conversations.
- `POST /delete-sessions` — bulk session deletion with cascading history & feedback cleanup.
- `GET /sessions/{id}/export` — export conversation history (Markdown, JSON, or CSV).
- `GET /sessions/search` — search past conversations by keyword.
- `POST /feedback` — submit answer ratings (thumbs up/down) with optional text comments.
- `GET /feedback`, `GET /sessions/{id}/feedback` — list and filter feedback records.
- `POST /feedback/csat`, `GET /feedback/queue`, `PATCH /feedback/{id}/review`, `GET /feedback/csat-summary`, `GET /feedback/agent-scorecards` — 1–5 star multi-criteria CSAT surveys, operator review workflow queue, CSAT KPI summary, and per-agent performance scorecards.
- `POST /units`, `GET /units`, `POST /tenants`, `GET /tenants`, `POST /sessions/{id}/link-tenant` — property unit directory, resident profiles, and context grounding.
- `POST /work-orders`, `GET /work-orders`, `GET /work-orders/metrics`, `POST /sessions/{id}/create-work-order` — maintenance service requests and resident dispatch.
- `POST /billing/transactions`, `GET /billing/transactions`, `GET /billing/metrics`, `POST /tenants/{id}/payments`, `GET /tenants/{id}/ledger` — resident billing ledgers, charges, and payments.
- `POST /lease-renewals`, `GET /lease-renewals`, `GET /lease-renewals/metrics`, `POST /lease-renewals/{id}/sign`, `POST /lease-renewals/{id}/publish` — lease renewal proposals, digital e-signatures, and agreement synthesis.
- `DELETE /sessions?before=<ISO datetime>` — prune inactive sessions.
- `GET /quota` — daily token budget usage for the caller.

Full details: `docs/API.md`. Architecture notes: `docs/ARCHITECTURE.md`.
Contributor workflow: `docs/CONTRIBUTING.md`. Roadmap: `ROADMAP.md`.
Operations: `docs/RUNBOOK.md`. Deployment: `docs/DEPLOYMENT.md`.
Kubernetes: `k8s/deployment.yaml`.

## Manual retrieval eval

Upload the `docs/` corpus, then run:

```powershell
python scripts/eval_retrieval.py
```

It checks each `docs/eval/golden.json` question against the live vector
store (needs `OPENAI_API_KEY`; not run in CI). Compare expansion against
the baseline with:

```powershell
python scripts/eval_retrieval.py --compare
```

## Testing

```powershell
python -m pytest
python -m ruff check api/ app/ tests/ scripts/
python -m mypy api/ app/ scripts/
```

`pytest` also enforces an 80% coverage floor across `api/` and the
Streamlit client (`app/`), which is unit-tested via a fake Streamlit helper
in `tests/`.

### Browser end-to-end tests (Playwright, opt-in)

`tests/e2e/` holds a Playwright suite (`-m e2e`) that drives the real UI with
a headless Chromium against the live API + Streamlit app:

```powershell
# terminal 1 — API on :8000
$env:SQLITE_DB_PATH = "$pwd\rag_app.db"; $env:CHROMA_PERSIST_DIR = "$pwd\chroma_db"
python -m uvicorn api.main:app --port 8000
# terminal 2 — UI on :8501
python -m streamlit run app/streamlit_app.py --server.port 8501 --server.headless true
# terminal 3 — the suite
python -m pytest -m e2e --no-cov tests/e2e
```

The e2e tests are excluded from the default `pytest` run. LLM round-trip and
document-upload tests self-skip when the configured model/embeddings are
unreachable (e.g. an OpenAI key without credits), so the suite stays green on
a credit-less machine and keyless CI; set `OPENAI_API_KEY` to actually run the
model-backed paths. `make test-e2e` runs the same command.


## What's New in v0.62.0 — Pest Control, Treatment Schedules & Extermination Compliance

- **Core Engine (`api/pest_control.py`)**: Track unit pest reports (`pest_reports`) and itemized treatments (`pest_treatments`) with lifecycle states (`reported` → `inspecting` → `scheduled` → `treated` → `follow_up_needed` → `resolved` / `cancelled`), automatic treatment cost rollups, overdue follow-up detection, and entry-notice compliance KPIs.
- **Webhooks & Schemas**: 6 `pest.*` webhook events (`pest.reported`, `pest.updated`, `pest.scheduled`, `pest.treated`, `pest.follow_up_overdue`, `pest.resolved`) and 12 Pydantic request/response models.
- **FastAPI Endpoints**: Full CRUD + treatment/resolve/cancel workflows under `/pest-control/*`, `/units/{unit_id}/pest-control/summary`, and 1-click session submission at `/sessions/{session_id}/pest-control/submit`.
- **RAG Grounding & Macros**: `[UNIT PEST CONTROL & TREATMENTS]` context block plus 5 macro variables (`{pest_open_count}`, `{pest_critical_count}`, `{pest_follow_up_count}`, `{pest_next_treatment_date}`, `{pest_last_resolved_date}`).
- **Streamlit UI**: 3-tab `🐛 Pest Control` sidebar board (`Active Reports`, `New Report`, `Compliance KPIs`) and 1-click `🐛 Quick Pest Report` session widget.


## What's New in v0.63.0 — Key & Lockbox Inventory, Master-Key Audit & Rekeying Engine

- **Core Engine (`api/keys.py`)**: Track physical unit, mailbox, storage, master, gate, and lockbox keys (`key_inventory`) plus chain-of-custody checkout audit logs (`key_checkouts`) with overdue return detection, lost-key reporting, automatic rekey flagging, and rekey cost tracking.
- **Webhooks & Schemas**: 6 `key.*` webhook events (`key.created`, `key.updated`, `key.checked_out`, `key.returned`, `key.lost`, `key.rekeyed`) and 13 Pydantic request/response models.
- **FastAPI Endpoints**: Full CRUD + checkout/return/report-lost/rekey workflows under `/keys/*`, `/units/{unit_id}/keys/summary`, and 1-click session reporting at `/sessions/{session_id}/keys/report-lost`.
- **RAG Grounding & Macros**: `[UNIT KEYS & LOCKBOXES]` context block plus 5 macro variables (`{key_total_count}`, `{key_checked_out_count}`, `{key_overdue_count}`, `{key_lost_count}`, `{key_rekey_pending_count}`).
- **Streamlit UI**: 3-tab `🔑 Keys & Lockboxes` sidebar board (`Key Inventory`, `Add Key`, `Audit KPIs`) and 1-click `🔑 Quick Lost Key Report` session widget.


## What's New in v0.64.0 — Trash, Recycling & Bulk Pickup Compliance

- **Core Engine (`api/waste_compliance.py`)**: Track unit waste/recycling requests and violations (`waste_requests`) plus itemized hauler/disposal fee logs (`waste_logs`) with overdue pickup detection, automatic disposal fee rollups, compliance fine assessment, and portfolio KPIs.
- **Webhooks & Schemas**: 6 `waste.*` webhook events (`waste.created`, `waste.updated`, `waste.scheduled`, `waste.log_added`, `waste.fined`, `waste.completed`) and 13 Pydantic request/response models (7 request, 6 response).
- **FastAPI Endpoints**: Full CRUD + log/fine/complete/cancel workflows under `/waste/*`, `/units/{unit_id}/waste/summary`, and 1-click session submission at `/sessions/{session_id}/waste/submit`.
- **RAG Grounding & Macros**: `[UNIT WASTE & RECYCLING COMPLIANCE]` context block plus 5 macro variables (`{waste_open_count}`, `{waste_violation_count}`, `{waste_overdue_count}`, `{waste_next_pickup_date}`, `{waste_total_fines}`).
- **Streamlit UI**: 3-tab `♻️ Waste & Recycling` sidebar board (`Active Requests`, `New Request`, `Compliance KPIs`) and 1-click `♻️ Quick Waste / Bulk Pickup` session widget.
