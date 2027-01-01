# Customer Support RAG Agent - Roadmap

## Current State (v0.41.0, 2026-10-29)
- Maintenance Vendor Operations Board, Work Order Dispatch UI & Grounded Vendor Macro Variables (`GET /work-orders/{id}/dispatches`, `POST /work-orders/{id}/dispatch-vendor`, `POST /vendor-dispatches/{id}/complete`, `GET /vendors`, `POST /vendors`, `GET /vendors/metrics`): comprehensive contractor operations management directly within Streamlit maintenance hub and conversational context grounding (`[ACTIVE MAINTENANCE WORK ORDERS]` with assigned vendor name, trade, phone, and dispatch status), plus auto-resolving `{vendor_name}`, `{vendor_trade}`, `{vendor_phone}`, `{vendor_hourly_rate}`, `{vendor_dispatch_status}`, and `{vendor_agreed_cost}` macros.
- Lease Renewal Offers, Addenda, Digital Agreements & E-Sign Engine (`POST /lease-renewals`, `GET /lease-renewals`, `GET /lease-renewals/metrics`, `GET /lease-renewals/{id}`, `PATCH /lease-renewals/{id}`, `DELETE /lease-renewals/{id}`, `POST /lease-renewals/{id}/sign`, `POST /sessions/{id}/create-lease-renewal`, `GET /tenants/{id}/lease-renewals`): full digital lease agreement lifecycle connecting residents (`tenants`) and units (`units`) with customizable terms (6-month, 12-month, 18-month, 24-month, month-to-month), proposed rent, concessions, security deposit updates, renewal status state machine (`draft`, `offered`, `negotiating`, `accepted`, `signed`, `declined`, `expired`), simulated digital e-signatures (`signature_name`, `signature_ip`, `signed_at`), and Markdown lease agreement document generation with auto-publishing to RAG knowledge base. Webhook notifications (`lease_renewal.offered`, `lease_renewal.accepted`, `lease_renewal.signed`, `lease_renewal.declined`) trigger automated leasing team alerts. Active support conversations ground renewal terms into prompt context (`[LEASE RENEWAL OFFERS & AGREEMENTS]`), and macro variables auto-resolve (`{renewal_proposed_rent}`, `{renewal_term_months}`, `{renewal_status}`, `{renewal_expires_at}`).
- Streamlit Lease Renewals Board & 1-Click Resident Offer Widget: live "📄 Generate Renewal Offer" widget directly inside the active session resident card for 1-click renewal contract creation, plus a dedicated "📝 Lease Renewals & Documents" sidebar panel with portfolio renewal KPIs (Total, Offered, Signed, Renewal Rate %), searchable agreement board with status filters and 1-click actions (`Offer`, `Sign / Execute`, `Decline`), digital signing form, and renewal document generator.
- Resident Billing, Rent Ledgers, Invoices & Payment Operations Engine (`POST /billing/transactions`, `GET /billing/transactions`, `GET /billing/metrics`, `GET /billing/transactions/{id}`, `PATCH /billing/transactions/{id}`, `DELETE /billing/transactions/{id}`, `POST /tenants/{id}/payments`, `GET /tenants/{id}/ledger`, `POST /sessions/{id}/record-payment`): complete financial ledger and accounting lifecycle linking resident profiles (`tenants`) and units (`units`) with transaction tracking across charges (`rent`, `security_deposit`, `late_fee`, `utility`, `parking_fee`, `pet_rent`, `maintenance_charge`) and payments (`ach`, `credit_card`, `debit_card`, `check`, `money_order`, `cashier_check`, `online_portal`). Supports atomic payment recording, tenant balance reconciliation, automatic overdue charge resolution, portfolio financial metrics, and real-time webhook alerting (`billing.payment_received`, `billing.charge_posted`, `billing.late_fee_assessed`, `billing.overdue_escalated`). Active sessions automatically ground financial statements into conversational RAG context (`[RESIDENT FINANCIAL LEDGER & RENT BALANCE]`), and macro variables auto-resolve (`{overdue_balance}`, `{last_payment_amount}`, `{last_payment_date}`, `{last_payment_method}`).
- Streamlit Billing Board & 1-Click Resident Payment Widget: live "💳 Record Resident Payment" widget directly inside the active session resident card for 1-click invoice settlements and balance payoffs, plus a dedicated "💰 Billing & Rent Ledgers" sidebar panel with live financial KPIs (Billed, Collected, Outstanding, Collection Rate %), searchable filterable transaction ledger with status transitions (`Mark Paid`, `Waive`, `Delete`), resident payment processing form, and charge posting assessment form.
- Maintenance Work Orders, Service Requests & Resident Dispatch Engine (`POST /work-orders`, `GET /work-orders`, `GET /work-orders/metrics`, `GET /work-orders/{id}`, `PATCH /work-orders/{id}`, `DELETE /work-orders/{id}`, `POST /sessions/{id}/create-work-order`, `GET /units/{id}/work-orders`, `GET /tenants/{id}/work-orders`): persistent maintenance repair tracking (`work_orders` table in SQLite) connected to property units and residents, tracking category (`plumbing`, `electrical`, `hvac`, `appliance`, `pest_control`, `structural`, `general`), priority (`low`, `medium`, `high`, `emergency`), status (`submitted`, `scheduled`, `in_progress`, `completed`, `cancelled`), entry permissions, contractor/staff assignment, scheduled dates, and estimated vs. actual repair costs. Prompt grounding augments chat context with active maintenance work orders (`[ACTIVE MAINTENANCE WORK ORDERS]`), macro variables auto-resolve (`{open_work_orders_count}`, `{latest_work_order_id}`), and real-time webhook events (`work_order.created`, `work_order.emergency_escalated`, `work_order.status_changed`) alert operations teams immediately.
- Streamlit Maintenance Board & 1-Click Resident Dispatch Widget: live "🛠️ Dispatch Work Order" expander directly on the active session resident card with 1-click conversion of conversational support sessions into persistent work orders with auto-resolved unit/tenant IDs, open work order unit warnings, plus a dedicated "🛠️ Maintenance & Work Orders" sidebar panel with live KPI cards (Total, Open, In Progress, Emergency), searchable filterable board with 1-click status transitions (`Start`, `Done`, `Delete`), new service request creation form, and cost tracking dashboard.
- Tenant Profiles, Property Unit Directory & Context Grounding Engine (`POST /units`, `GET /units`, `GET /units/{id}`, `PATCH /units/{id}`, `DELETE /units/{id}`, `POST /tenants`, `GET /tenants`, `GET /tenants/{id}`, `PATCH /tenants/{id}`, `DELETE /tenants/{id}`, `POST /sessions/{id}/link-tenant`, `GET /sessions/{id}/tenant-context`, `GET /tenants/{id}/support-history`): persistent property unit directory (`units`) tracking building, floor, parking spot, gate access code, and monthly rent, resident profiles (`tenants`) with lease start/end dates, current balance due, and emergency contacts, and support session-to-tenant linking (`session_labels`). Chat turns (`/chat` and `/chat/stream`) are automatically grounded with verified lease context, and canned macro variables (`{customer_name}`, `{unit_id}`, `{monthly_rent}`, `{balance_due}`) auto-resolve seamlessly.
- FastAPI backend: chat, streaming chat (SSE), upload/list/delete, sessions
  + history, metrics with per-route latency averages and approximate token
  usage, live/ready probes; retrieval filters (file_ids, source_filename,
  use_hybrid)
- Knowledge Base Gap Detection, FAQ Article Drafting & Self-Service Deflection Engine (`/knowledge/gaps*`, `/knowledge/articles*`, `/sessions/{id}/draft-article`, `/knowledge/analytics`) with recurring query deduplication and frequency tracking, automated session/CSAT gap scanner, structured Markdown article synthesis, 1-click publishing to RAG vector knowledge base with gap resolution, and `knowledge.gap_detected` & `knowledge.article_published` webhook notifications
- Streamlit Knowledge Gaps & Article Studio sidebar expander (coverage KPIs, gap scanner, gap triage queue with dismissal, article drafting & RAG publisher) and 1-click session FAQ article drafting button
- Multi-Criteria CSAT Feedback, Review Queues & Agent Performance Scorecards Engine (`POST /feedback/csat`, `GET /feedback/queue`, `PATCH /feedback/{id}/review`, `GET /feedback/csat-summary`, `GET /feedback/agent-scorecards`) with 1-5 star multi-criteria ratings, low-CSAT (`<= 2`) auto-triage and `feedback.low_csat` webhook alerting, operator review workflow, and per-agent / per-tier scorecards
- Streamlit 5-Star CSAT Survey Widget in chat interface & CSAT Queue / Agent Scorecards dashboard in sidebar
- Customer support agent assignment, tiered escalation routing (`tier_1`, `tier_2`, `tier_3`), assignment audit history, and team workload analytics (`/agents`, `/agents/workload`, `/sessions/{id}/assign`, `/sessions/{id}/auto-assign`, `/sessions/{id}/assignment-history`)
- Operating business hours calendar calculation engine (`/business-hours/status`) with business-minute SLA deadline advancement
- Streamlit Support Agents & Workload management panel, queue filtering (Unassigned, Escalated), and manual / auto-routing controls
- Customer support SLA policies & priority triage engine (`/sla/policies`, `/sessions/{id}/sla`, `/sla/evaluate-alerts`, `/sla/analytics`) with automated breach detection, approaching deadlines, and real-time escalation webhook alerting
- Priority triage badges, active session SLA countdown card, and SLA policy manager & compliance analytics panel in Streamlit sidebar
- Automated AI macro suggestions & query intent classification engine (`POST /macros/suggest`, `GET /sessions/{id}/macro-suggestions`) with domain entity extraction and multi-factor ranking
- Streamlit Smart Suggestions card & Query Match Tester widget in sidebar
- Support canned responses & action macros engine (`POST /macros`, `GET /macros`, `GET /macros/categories`, `GET /macros/{id}`, `PATCH /macros/{id}`, `DELETE /macros/{id}`, `POST /macros/{id}/render`, `POST /sessions/{id}/apply-macro`)
- Streamlit Quick Responses & Macros panel in sidebar with pre-seeded property management templates, variable auto-fill, and 1-click execution
- Webhook dispatch & escalation alerting engine with HMAC signatures and audit logging
- Support conversation summarization & sentiment classification engine
- Support triage analytics & operations dashboard
- Streamlit frontend with streaming toggle, chat interface, document
  management, past-sessions switcher, and backend metrics panel
- SQLite for session history, document metadata, feedback, and webhooks
- Chroma vector store with OpenAI embeddings; configurable chunking
  (recursive/markdown/semantic) and file types: pdf, docx, html, md, txt, csv;
  indexing retries with exponential backoff; resilient loader fallbacks
- Resilience: X-Request-ID middleware, chunk-param validation, upload cap
- Security (opt-in): API_KEY auth across backend and Streamlit client, per-IP sliding-window rate limiting
- Data protection: PII redaction in file logs
- Observability: LOG_LEVEL / LOG_FORMAT=json, in-memory metrics, probes
- Containerization: multi-stage Dockerfile, compose stack (local/staging/prod), k8s manifests
- Releases: tag-triggered workflow (verify + GitHub release)
- Docs: API reference, architecture, contributing, ADR-001, ADR-002, runbook, eval set
- Sessions support previews, deletion, and quota visibility in API + UI
- Opt-in query expansion with RRF fusion across API, chain, and UI
- Eval `--compare` mode plus unit-tested harness; session labels with
  rename/delete across API and UI; dark-mode theme
- Session markdown export across API and UI; lexical rerank composing with
  all retrievers; production compose overlay
- Retrieval inspection (`POST /search`), collection deletion (API + UI),
  deployment guide
- Upload dedup via content hash, bounded history window, shared preview helper
- Library stats endpoint, collection rename (API + UI), staging overlay
- Bulk upload endpoint with per-file results, presenters module, Retry-After
- Human feedback loop: ratings store, endpoint, metrics, UI widget
- Session retention pruning, hardened security helpers, ADR-002
- Client reliability: SSE parsing fixed on the wire format, error/source
  events surfaced correctly in the UI
- Full client security: X-API-Key forwarding across all Streamlit client endpoints
- Document inspection: `GET /docs/{file_id}` and Chroma chunk inspector in UI
- Bulk document deletion: `POST /delete-docs` and batch deletion mode in UI
- Session discovery: `GET /sessions/search` endpoint and keyword search filter in UI
- Multi-strategy retrieval eval harness: hybrid, rerank, collection filters, and JSON export
- Dynamic runtime config discovery: `GET /config` endpoint and UI model/upload limit discovery
- Bulk session deletion: `POST /delete-sessions` with cascade deletion and UI batch delete mode
- Multi-format session export: Markdown, JSON, CSV export presenters, API endpoint, and UI download selector
- Feedback quality review: feedback comments schema & migration, `GET /feedback` with filters/pagination, `GET /sessions/{session_id}/feedback`, and UI feedback review panel with session deep-linking
- **v0.22.0 additions**:
  - Session lifecycle management: status (active/resolved/escalated/closed) and tags with API + UI
  - Quality Analytics card: satisfaction rate (%), positive/negative counts, comment rate
  - Collection Insights widget: document count, chunk count, file formats, upload timestamps
  - Retrieval confidence scoring: score badges in chunk inspector and search results
- **v0.23.0 additions**:
  - Cross-encoder semantic reranking: sentence-transformers integration with `cross-encoder/ms-marco-MiniLM-L-6-v2` model
  - Cross-encoder rerank takes precedence over lexical rerank in `/chat`, `/chat/stream`, `/search`
  - Configurable via `USE_CROSS_ENCODER_RERANK` and `CROSS_ENCODER_MODEL` settings
  - Streamlit UI toggle for cross-encoder rerank in Retrieval Filters
  - Unit tests for CrossEncoderReranker with mock model
- **v0.24.0 additions**:
  - Playwright e2e suite (`tests/e2e`, opt-in `-m e2e`): chat flow (incl. LLM round-trip), document upload/management, session panel, UI smoke; page objects in `pages.py`
  - Dedicated CI `e2e` job booting the API + Streamlit against a throwaway DB and running the suite headless; `make test-e2e`
  - e2e self-skip guards: LLM round-trip tests skip when the model is unreachable, upload tests skip when embeddings are; session tests skip on an empty store
  - Pydantic >= 2.12 compatibility: RAG chain rebuilt in pure LCEL (`api/langchain_utils.py`) so fresh installs no longer crash in `langchain.chains`
  - Fixed a real upload bug the e2e suite surfaced: the Streamlit client forced `Content-Type: application/json` on multipart uploads, so every upload 422'd (`_upload_headers`)
- **v0.25.0 additions**:
  - Offline sentence-aware semantic chunking strategy: paragraph-honoring, sentence-boundary-preserving text splitter respecting chunk size and overlap without requiring LLM or embedding credits
  - Persistent source text and chunking options: `document_sources` table and SQLite migration, saving extracted document text and options at upload, and cleaning up on document or collection deletion
  - Re-chunk endpoint: `POST /docs/{file_id}/rechunk` accepting chunking options, validating chunk bounds, re-splitting preserved source text, deterministically replacing Chroma chunks, and returning refreshed document details
  - Document inspector chunking visualization and Re-chunk form: displays persistent chunking options (strategy, size, overlap) and allows in-place re-chunking directly from the Streamlit sidebar
  - Document detail response: `GET /docs/{file_id}` enriched with persistent chunking metadata
- **v0.26.0 additions**:
  - Batch collection re-chunking: `POST /collections/{collection}/rechunk` iterating through collection documents with stored sources, re-splitting, replacing chunks, and reporting summary metrics
  - Collection chunk distribution analytics: `GET /collections/{collection}/analytics` computing chunk counts, length distributions (mean, min, max, median), histograms, and strategy breakdowns
  - Client & Streamlit UI integration: `rechunk_collection` and `get_collection_analytics` helpers, interactive batch re-chunk expander form, and chunk analytics card in the sidebar
- **v0.27.0 additions**:
  - Conversation summarization engine & sentiment classification: automated dialogue summarization (`POST /sessions/{id}/summarize`) with key bullet points, sentiment classification, and suggested domain tags running offline with LLM fallback
  - Support triage analytics & operations dashboard: `GET /sessions/triage-analytics` and Streamlit card computing status counts, resolution rate (%), escalation rate (%), average turns, and top tags
  - Session resolution lifecycle management: `summary` and `resolution_notes` SQLite columns and migration, API route updating, and Streamlit session resolution panel
  - Enriched multi-format export: Markdown, JSON, and CSV exports embed session status, tags, summary, and resolution notes alongside conversation transcripts
- **v0.28.0 additions**:
  - Webhook dispatch & escalation alerting engine: HMAC-SHA256 signature verification (`X-Webhook-Signature`, `X-Webhook-Timestamp`, `X-Webhook-Event`), structured event envelopes, delivery audit logs, and test pinging
  - Database schema & CRUD: `webhooks` and `webhook_delivery_logs` tables with full registration, querying, and delivery logging
  - Real-time event triggers: automatic webhook dispatch on session escalation (`session.escalated`), resolution (`session.resolved`), and negative feedback (`feedback.negative`)
  - Streamlit Webhooks & Alerts management panel: register endpoints, custom event filtering, secret config, connectivity test pings, and delivery audit log viewer
- **v0.29.0 additions**:
  - Support canned responses & action macro templates engine (`api/macros.py`, `api/db_utils.py`, `api/pydantic_models.py`, `api/main.py`): pre-approved templates with category organization, shortcut triggers (`/rent-pay`, `/emerg-maint`, `/lease-renew`, `/move-out`), dynamic variable substitution (`{customer_name}`, `{session_id}`, `{unit_id}`, `{agent_name}`, `{date}`, `{support_contact}`), and automated session actions (status transitions to `resolved` or `escalated` with webhook triggers, tag assignment, conversation injection)
  - Dedicated FastAPI endpoints: `POST /macros`, `GET /macros`, `GET /macros/categories`, `GET /macros/{id}`, `PATCH /macros/{id}`, `DELETE /macros/{id}`, `POST /macros/{id}/render`, `POST /sessions/{id}/apply-macro`
  - Client integration & Streamlit UI: `app/api_utils.py` helpers and Quick Responses & Macros expander panel in `app/sidebar.py` with category filter, template selector, dynamic variable inputs, preview, 1-click application to active session, and custom template creation form
- **v0.30.0 additions**:
  - Automated AI macro suggestions & query intent classification engine (`api/macro_suggestions.py`): domain intent taxonomy detection (`maintenance_emergency`, `maintenance_routine`, `rent_payment`, `lease_renewal`, `move_out`, `general_inquiry`), entity extraction (`unit_id`, `customer_name`), and multi-factor ranking matching queries to canned responses
  - Dedicated FastAPI endpoints: `POST /macros/suggest` and `GET /sessions/{session_id}/macro-suggestions`
  - Client & Streamlit UI integration: `app/api_utils.py` helpers, proactive Smart Suggestions card with confidence scores, match reasons, and 1-click apply, plus interactive Query Match Tester widget
- Full test suite passing; total coverage floor >= 80% enforced in CI; ruff + mypy clean

## v0.7.0 plan — Conversation management ✅ COMPLETED

Finish the sessions story and make quotas visible (no new deps).

- [x] Session previews (first question) in `GET /sessions`
- [x] `DELETE /sessions/{id}` endpoint + UI delete button
- [x] `GET /quota` visibility endpoint (budget/used/remaining for caller IP)
- [x] UI: preview labels in picker, delete + quota display

## v0.8.0 plan — Retrieval quality via query expansion ✅ COMPLETED

Opt-in multi-query fan-out with reciprocal-rank fusion, no new deps
(`langchain_core` + `langchain_openai` only — 3.14-safe).

- [x] `api/expansion.py`: LLM reformulations + RRF merge + expanded retriever
- [x] `expand_query` flag on chat (per-request) and `USE_QUERY_EXPANSION` default
- [x] Streamlit "expand query" toggle
- [x] Eval guidance for measuring expansion against the golden set

## v0.9.0 plan — Eval comparison + session labels ✅ COMPLETED

Make expansion measurable and conversations nameable (no new deps).

- [x] Eval `--compare` mode: baseline vs expansion recall per golden case
- [x] Session labels: `session_labels` table, `PATCH /sessions/{id}`, UI rename
- [x] Dark-mode Streamlit theme

## v0.10.0 plan — Export, rerank & prod parity ✅ COMPLETED

Portability plus dependency-free relevance tuning (no new deps).

- [x] Session export: `GET /sessions/{id}/export` (markdown) + UI download
- [x] Lexical rerank retriever (term-overlap signal, wraps any retriever)
- [x] `docker-compose.prod.yml` override + deployment docs

## v0.11.0 plan — Inspection & lifecycle ✅ COMPLETED

See and manage what's inside retrieval (no new deps).

- [x] `POST /search`: inspect ranked chunks without spending chat tokens
- [x] `DELETE /collections/{name}`: remove a whole collection (API + UI)
- [x] Deployment guide (`docs/DEPLOYMENT.md`)

## v0.12.0 plan — Efficiency & robustness ✅ COMPLETED

Cut waste and bound growth (no new deps).

- [x] Upload dedup via SHA-256 (`409` on exact duplicates)
- [x] History window cap (`MAX_HISTORY_TURNS`, bounds prompt growth)
- [x] Shared preview helper (remove duplicated truncation)
- [x] Deployment environments matrix (local / staging / production)

## v0.13.0 plan — Operations & consistency ✅ COMPLETED

Run the library with confidence (no new deps).

- [x] Library stats endpoint (`GET /stats`) + sidebar totals
- [x] Collection rename (`PATCH /collections/{name}`, API + UI)
- [x] Staging compose overlay + environment docs
- [x] Quality: upload staging helper, shared quota pre-check

## v0.14.0 plan — Bulk ops & code health ✅ COMPLETED

Onboard corpora faster with cleaner internals (no new deps).

- [x] Bulk upload endpoint (`POST /upload-docs`) + multi-file UI
- [x] Extract `api/presenters.py` (preview/sources/hits/markdown) with unit tests
- [x] `Retry-After` header on rate-limit responses

## v0.15.0 plan — Human feedback loop ✅ COMPLETED

Collect answer ratings to ground future eval (no new deps).

- [x] Feedback store (`POST /feedback`, thumbs up/down + metrics)
- [x] Streamlit feedback widget under assistant answers
- [x] Quality: consistent route naming (`*_route` suffix)

## v0.16.0 plan — Retention & maintenance ✅ COMPLETED

Keep a growing library healthy (no new deps).

- [x] Feedback totals in `GET /stats`
- [x] Session retention prune (`DELETE /sessions?before=...`)
- [x] Quality: shared collection/session param normalization
- [x] Security hardening: constant-time keys, bounded limiter state,
  feedback orphans removed, lightweight readiness probe
- [x] ADR-002 (per-process limits) + packaging version sync

## v0.17.0 plan — Client reliability & test coverage ✅ COMPLETED

The API is ~90% covered but the entire Streamlit client (`app/`) has no
unit tests and contains a true SSE wiring bug (no new deps).

- [x] Fix SSE events on the client: parse `event: sources` / `event: error`
      frames correctly instead of concatenating JSON into the answer
- [x] Unit-test `app/api_utils.py` (~100%: every endpoint helper: success,
      error, network-exception, non-JSON payload paths)
- [x] Smoke/wiring tests for `app/chat_interface.py`, `app/sidebar.py`,
      and the `streamlit_app` entry against a fake Streamlit
- [x] Quality: coverage artifacts gitignored; pytest config consolidated
      in pyproject with an 80% coverage floor (was split across `pytest.ini`)
- [x] `app/` coverage from 0% → 86%; total suite coverage 88.6%

## v0.18.0 plan — Production Hardening & Operational Readiness ✅ COMPLETED

- [x] Compose environment overlays: local development, staging, and production configurations
- [x] Session retention pruning and lightweight readiness probes
- [x] Security helper consolidation and packaging version synchronization

## v0.19.0 plan — End-to-End Client Security & Core Pipeline Test Hardening ✅ COMPLETED

- [x] Client Security: Propagate `X-API-Key` header across all 17 Streamlit client calls in `app/api_utils.py`
- [x] Python 3.14 Compatibility: Lazy chain import resolution in `api/langchain_utils.py` per ADR-001
- [x] Resilient Chroma Loaders: HTML and Markdown document loader fallbacks (`BSHTMLLoader`, `TextLoader`) in `api/chroma_utils.py`
- [x] Test Coverage Hardening:
  - Unit tests for `api/langchain_utils.py` (prompts, RAG chain creation, lazy imports: 100%)
  - Unit tests for `api/chroma_utils.py` (chunking options, loader fallbacks, delete exception handling, retriever options: 88.63%)
  - Unit tests for `app/sidebar.py` (sessions, collection management, bulk uploads, ops metrics: 99.49%)
  - Unit tests for `app/streamlit_app.py` (entry point execution and session state initialization: 100%)
- [x] Quality Gates: 287 tests passing, 95.59% total coverage, ruff & mypy clean

## v0.20.0 plan — Document Inspection, Batch Operations, Session Discovery & Multi-Strategy Eval ✅ COMPLETED

Deliver operational visibility, batch maintenance, conversational history search, and extended retrieval evaluation.

- [x] Document Inspection: `GET /docs/{file_id}` endpoint + Chroma chunk retrieval (`get_doc_chunks_from_chroma`) exposing chunk count, chunk text, previews, and metadata
- [x] Bulk Document Deletion: `POST /delete-docs` endpoint accepting `file_ids` with per-file status reports (`deleted`, `not_found`, `error`)
- [x] Session Discovery: `GET /sessions/search?q=...` endpoint + SQLite search across queries and responses (`search_sessions`)
- [x] Client Integration: `app/api_utils.py` methods for document inspection, bulk delete, and session search with `X-API-Key` forwarding
- [x] Streamlit UI: Document inspector widget, batch document delete mode, and session keyword filter in `app/sidebar.py`
- [x] Multi-Strategy Retrieval Eval: Extend `scripts/eval_retrieval.py` with `--hybrid`, `--rerank`, `--collection`, and `--json-output` flags
- [x] Test Coverage & Quality Gates: Unit tests for all new endpoints, utilities, and UI widgets; 0 ruff errors, 0 mypy errors, 309 tests passing, 95.87% test coverage

## v0.21.0 plan — Feedback Quality Review, Bulk Session Management, Multi-Format Conversation Export & Dynamic Config Discovery ✅ COMPLETED

Deliver a closed-loop feedback review system, bulk session operations, flexible conversation exports (Markdown/JSON/CSV), and dynamic runtime configuration discovery.

### Scope & Objectives
- **Dynamic Config Discovery**: Enable clients to inspect non-sensitive runtime parameters dynamically (`GET /config`) without hardcoded assumptions.
- **Bulk Session Deletion**: Enable batch session deletion (`POST /delete-sessions`) with SQLite cascade deletion across logs, labels, and feedback, returning per-session status reports.
- **Multi-Format Conversation Export**: Extend `GET /sessions/{session_id}/export?format=markdown|json|csv` with structured JSON and CSV presenters alongside Markdown.
- **Feedback Comments & Quality Review**: Upgrade feedback table with `comment` column, support comments on submission, add `GET /feedback` with filters/pagination, and `GET /sessions/{session_id}/feedback`.
- **Streamlit UI Integration**:
  - Dynamic runtime configuration loading for upload limits and model defaults.
  - Bulk session deletion mode in sidebar.
  - Multi-format session export selector (Markdown / JSON / CSV).
  - Feedback review panel with rating filtering, comments display, and session deep-linking.
- **Quality Gates**: Zero ruff/mypy errors, >=95% test coverage, comprehensive unit tests.

### Explicit Exclusions (Deferred to v0.22.0+)
- Cross-encoder reranker models requiring new heavy dependencies.
- Browser-based automated UI testing via Playwright.
- User authentication and role-based multi-tenant access control.

### Granular Task Breakdown
- [x] Task 1: Dynamic Config Discovery endpoint `GET /config`, client `get_config()`, and unit tests
- [x] Task 2: Bulk Session Deletion SQLite function `delete_sessions` with cascade deletion, unit tests
- [x] Task 3: Bulk Session Deletion endpoint `POST /delete-sessions`, models, client helper, and unit tests
- [x] Task 4: Multi-format session export presenters (`render_session_json`, `render_session_csv`) and unit tests
- [x] Task 5: Multi-format export endpoint `GET /sessions/{session_id}/export?format=...`, client helper, and unit tests
- [x] Task 6: Feedback schema migration (`comment` column), `insert_feedback` update, `list_feedback`, and `get_session_feedback` queries with unit tests
- [x] Task 7: Feedback API routes (`POST /feedback` with comment, `GET /feedback`, `GET /sessions/{session_id}/feedback`), models, client methods, and unit tests
- [x] Task 8: Streamlit UI dynamic config discovery & model/upload limit integration
- [x] Task 9: Streamlit UI bulk session deletion mode in sidebar
- [x] Task 10: Streamlit UI multi-format session export selector
- [x] Task 11: Streamlit UI feedback review panel with session deep-linking
- [x] Task 12: Streamlit UI test suite updates and widget coverage
- [x] Task 13: Documentation updates (`docs/API.md`, `README.md`) and version bump to 0.21.0

## v0.22.0 plan — Session Lifecycle Management, Quality Analytics, Collection Insights, Retrieval Confidence Scoring & Cross-Encoder Reranking ✅ COMPLETED

Deliver ticket/session lifecycle states, quantitative quality/CSAT analytics, collection-level operational insights, retrieval confidence score visibility with thresholding, and semantic cross-encoder reranking.

### Scope & Objectives
- **Session Lifecycle & Categorization**: Support conversation lifecycle states (`active`, `resolved`, `escalated`, `closed`) and custom tags in SQLite (`session_labels` table migration), API routes (`PATCH /sessions/{session_id}` accepting status and tags, `GET /sessions` with `status` and `tag` query filters), and Streamlit UI controls.
- **Operational Quality & CSAT Analytics**: Aggregate feedback metrics into structured analytics (`GET /feedback/analytics`), returning satisfaction rate (`%`), positive/negative distribution, comment count, and ratings over time, surfaced in an interactive analytics card in the Streamlit UI.
- **Collection Metadata & Insights**: Provide detailed statistics per collection (`GET /collections/details`), including document count, chunk count, file format distribution, total size, and last updated timestamps, surfaced in the Streamlit collection picker widget.
- **Retrieval Confidence Scoring & Thresholding**: Enhance `POST /search` and presenters to expose relevance confidence scores (0.0 to 1.0) and accept an optional `score_threshold` filter to weed out low-confidence context; display similarity scores in the chunk inspector and search results.
- **Cross-Encoder Semantic Reranking**: Integrate sentence-transformers cross-encoder models (e.g., `cross-encoder/ms-marco-MiniLM-L-6-v2`) for semantic reranking of retrieved chunks; configurable via `USE_CROSS_ENCODER_RERANK` and `CROSS_ENCODER_MODEL` settings; takes precedence over lexical rerank; available in `/chat`, `/chat/stream`, and `/search` endpoints with Streamlit UI toggle.
- **Streamlit UI Integration**:
  - Session status picker (Active / Resolved / Escalated / Closed) and tags manager in sidebar.
  - Session status filter in past conversations list.
  - Quality Analytics card in sidebar with satisfaction rate (%) and rating counts.
  - Collection stats summary under active collection picker.
  - Relevance score badges in document chunk inspector and search results.
  - Cross-encoder rerank toggle in Retrieval Filters section.
- **Quality Gates**: Zero ruff/mypy errors, >=95% test coverage, comprehensive unit tests.

### Explicit Exclusions (Deferred to v0.24.0+)
- Multi-tenant user authentication and RBAC permissions.

### Granular Task Breakdown
- [x] Task 1: Session metadata schema migration (`status`, `tags` columns in `session_labels`) and DB functions (`update_session_metadata`, `get_all_sessions` filters) with unit tests
- [x] Task 2: Session metadata API routes & Pydantic models (`PATCH /sessions/{session_id}` status/tags, `GET /sessions?status=&tag=`, `SessionInfo`), client helpers, and unit tests
- [x] Task 3: Feedback quality & CSAT analytics DB queries (`get_feedback_analytics`) and unit tests
- [x] Task 4: Feedback analytics API endpoint `GET /feedback/analytics`, models, client helper `get_feedback_analytics()`, and unit tests
- [x] Task 5: Collection details & storage statistics DB query (`get_collections_details`) and unit tests
- [x] Task 6: Collection details API endpoint `GET /collections/details`, models, client helper `get_collections_details()`, and unit tests
- [x] Task 7: Retrieval confidence scoring and `score_threshold` in `POST /search`, presenter score support, Pydantic models, and unit tests
- [x] Task 8: Streamlit UI session lifecycle integration (status dropdown, tagging, status filtering in past sessions) and unit tests
- [x] Task 9: Streamlit UI collection insights summary widget and unit tests
- [x] Task 10: Streamlit UI feedback analytics cards (satisfaction rate, rating distribution) and unit tests
- [x] Task 11: Streamlit UI retrieval confidence score badges in chunk inspector with unit tests
- [x] Task 12: Documentation updates (`docs/API.md`, `README.md`), version bump to 0.22.0, and `ROADMAP.md` updates

## v0.24.0 plan — End-to-end UI testing (Playwright) & pydantic 2.12 fix ✅ COMPLETED

Deliver a runnable end-to-end browser suite covering the main user journeys,
belt it with a CI job, and fix the fresh-install breakage that running chat
for the first time exposed (pydantic >= 2.12 vs langchain <1).

### Scope & Objectives
- **Playwright e2e suite** (`tests/e2e`, opt-in via `-m e2e`; excluded from the
  default `pytest` run through `addopts`): page objects (`pages.py`), async
  fixtures (`conftest.py`), and 21 tests across:
  - Chat flow: UI controls (streaming, query expansion, rerank, retrieval
    filters) plus an LLM round-trip that preflights the live model and skips
    when it is unreachable (e.g. an OpenAI key without credits).
  - Document upload & management: single/multi/bulk upload, upload into a new
    collection (switching the active collection before asserting), listing,
    retrieval filtering, active-collection read.
  - Sessions panel: list/rename/delete, skipping when the store is empty.
  - UI smoke: frontend renders, backend health marker shown in the sidebar.
- **Environment resilience**: two known blockers made raw execution impossible
  on a credit-less machine and would be required for meaningful CI; both are
  handled with preflight skips rather than flaky failures.
- **pydantic >= 2.12 / langchain <1 fix**: the classic `langchain.chains`
  builders crash while evaluating pydantic annotations on fresh installs
  (`TypeError: 'function' object is not subscriptable`); the RAG chain is
  rebuilt from `langchain_core` runnables only (LCEL), keeping the streaming
  answer pipeline and matching `langchain.chains` absence in tests.
- **Upload bug found & fixed**: the Streamlit client pinned
  `Content-Type: application/json` on multipart upload requests, so the API
  could not parse the body and returned 422; uploads now use
  `_upload_headers()` (auth only) and let `requests` set the boundary.
- **CI**: a dedicated `e2e` job installs a headless Chromium, boots the API +
  Streamlit in the background against a throwaway DB, waits on the health
  endpoints, and runs the suite; `make test-e2e` mirrors it locally.
- **Quality Gates**: unit suite + e2e green; ruff + mypy clean; docs updated.

### Explicit Exclusions (Deferred to a later phase)
- Full authenticated multi-tenant UI coverage (no identity model yet).
- Screenshot/visual-regression testing and headed-mode test runs.
- Cross-browser matrix (Chromium only for now).

### Granular Task Breakdown
- [x] Task 1: e2e scaffolding — pytest-asyncio + `e2e` marker, opt-in addopts, Playwright page objects and fixtures
- [x] Task 2: Session panel page object completion (load/rename/delete/options)
- [x] Task 3: e2e tests: chat flow, sessions, UI smoke (plus upload/management files)
- [x] Task 4: Run e2e against a live API + UI and fix the blockers it surfaced:
      Streamlit websocket means `networkidle` never fires; async Playwright
      fixtures must share the session event loop; health text / selectors
      aligned with the real DOM
- [x] Task 5: Chat round-trip fix — RAG chain rebuilt in pure LCEL; `/chat` and
      `/chat/stream` accept str or dict answers; unit tests rewritten for LCEL
- [x] Task 6: Embargo preflights — chat skips when the model is unreachable,
      uploads skip when embeddings are, sessions skip on an empty store
- [x] Task 7: Upload bug fix — `_upload_headers()` without forced JSON
      content-type; e2e `helpers.py` with probe/skip, file utilities, wait-for-doc
- [x] Task 8: CI `e2e` job + `make test-e2e`; docs (`README`, `CONTRIBUTING`,
      `ROADMAP`) updated; version already billed as v0.24.0

## Next Candidates (v0.24.0+)

- Staging/production environment targets (dependent on real credentials)
- Multi-tenant user authentication and RBAC permissions

## v0.25.0 plan — Semantic chunking & re-chunking with visualization ✅ COMPLETED

Deliver the remaining chunking story: a dependency-free sentence-aware
"semantic" chunking strategy, persistent source text + chunking options so a
document can be re-chunked without re-uploading, a `POST /docs/{file_id}/rechunk`
endpoint, and a Re-chunk control plus chunking-settings display in the
document inspector. Validates the Phase 2.2 "semantic" chunking checkbox for
real (the shipped system only had recursive/markdown despite the completed
mark).

### Scope & Objectives
- **Semantic chunking strategy (offline)**: `ChunkingStrategy.SEMANTIC` backed
  by a `SentenceAwareTextSplitter` — paragraph-honoring, sentence-boundary
  preserving windows that respect `chunk_size`/`chunk_overlap`. No LLM or
  embedding calls at split time, so it works with zero credits.
- **Persistent source text + options**: new `document_sources` table
  (`file_id` PK→`document_store`, `source_text`, `strategy`, `chunk_size`,
  `chunk_overlap`, `updated_at`) filled at upload; chunk metadata also records
  the options that produced each chunk.
- **Re-chunk endpoint**: `POST /docs/{file_id}/rechunk` accepting
  `chunking_strategy`/`chunk_size`/`chunk_overlap` (same validation as upload),
  re-splitting the stored source text, replacing the Chroma chunks, and
  returning the refreshed `DocumentDetailResponse`.
- **UI visibility**: the document inspector shows how every document was chunked
  and offers a Re-chunk form (strategy/size/overlap) that calls the endpoint
  and refreshes chunk previews via the existing details call.
- **Deletion hygiene**: removing a document or collection also removes its
  `document_sources` row.
- **Quality Gates**: offline unit coverage for splitter, persistence/migration,
  endpoint, and UI wiring; default suite + ruff + mypy green; docs
  (`README.md`, `docs/API.md`) updated.

### Explicit Exclusions (Deferred)
- Embedding/LLM-driven semantic chunking (needs funded API credits).
- Browser-based rechunk e2e (uploads already skip without embeddings here; the
  rechunk flow inherits the same skip guard if wired later).
- Storing original file bytes (we persist extracted text, not the source file).
- Batch/background re-chunking across a collection.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.25.0 plan + next-candidates prune
- [x] Task 2: `SEMANTIC` strategy + `SentenceAwareTextSplitter` (paragraph/sentence-aware, size+overlap respected, order-preserving) and unit tests
- [x] Task 3: `document_sources` table (create + migration), save/load/delete helpers and unit tests
- [x] Task 4: ingest wiring — store extracted source text + chunking options at upload; chunk metadata carries options; delete endpoints remove sources; tests
- [x] Task 5: `POST /docs/{file_id}/rechunk` (validation, split, replace chunks, update `document_sources`, return details) + model + tests + `docs/API.md`
- [x] Task 6: client `rechunk_document` helper + inspector settings display + Re-chunk form in sidebar + unit tests
- [x] Task 7: docs (`README.md`, `docs/API.md`, `ROADMAP.md` current state) + final validation (default suite, ruff, mypy) + push

## v0.26.0 plan — Batch Collection Re-Chunking & Chunk Quality Analytics ✅ COMPLETED

Deliver collection-wide chunk maintenance and operational chunk quality visibility:
batch re-chunk all documents in a collection with uniform strategy and windowing
parameters, compute granular chunk distribution analytics (character lengths,
histograms, strategy breakdowns), and integrate batch controls into the Streamlit UI.

### Scope & Objectives
- **Batch Collection Re-chunking**: `POST /collections/{collection}/rechunk` endpoint
  accepting `chunking_strategy`, `chunk_size`, and `chunk_overlap`. Iterates through all
  documents in the collection with stored source text, re-splits, updates Chroma chunks,
  and updates `document_sources`. Documents lacking source text are reported as skipped.
  Returns summary counts (`total_documents`, `rechunked_documents`, `skipped_documents`,
  `failed_documents`, `total_chunks_created`) and per-document statuses.
- **Collection Chunk Analytics**: `GET /collections/{collection}/analytics` endpoint
  computing chunk statistics across Chroma chunks in that collection:
  total chunks, document count, length metrics (avg, min, max, median), strategy distribution,
  and length histograms (`<200`, `200-500`, `500-1000`, `1000-2000`, `>2000`).
- **Client Integration**: `app/api_utils.py` helpers `rechunk_collection()` and
  `get_collection_analytics()` with header forwarding and error handling.
- **Streamlit UI Integration**:
  - Enhanced Collection Insights widget showing chunk distribution metrics and strategy pills.
  - Interactive "Batch Re-chunk Collection" expander form with strategy and size controls.
- **Quality Gates**: Maintain test coverage >= 80%, zero ruff/mypy errors.

### Explicit Exclusions (Deferred to v0.27.0+)
- Asynchronous Celery/Redis background task queues (batch operations remain synchronous for now).
- Embedding-based chunk clustering and semantic topic labeling.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.26.0 plan specification
- [x] Task 2: Database helper `get_document_sources_by_collection` in `api/db_utils.py` with unit tests
- [x] Task 3: Pydantic models for batch re-chunking and collection chunk analytics in `api/pydantic_models.py` with unit tests
- [x] Task 4: Chroma operations `get_collection_chunk_analytics` and `rechunk_collection_in_chroma` in `api/chroma_utils.py` with unit tests
- [x] Task 5: API routes `POST /collections/{collection}/rechunk` and `GET /collections/{collection}/analytics` in `api/main.py` with unit tests
- [x] Task 6: Client helpers `rechunk_collection` and `get_collection_analytics` in `app/api_utils.py` with unit tests
- [x] Task 7: Streamlit UI batch re-chunk controls and chunk distribution analytics in `app/sidebar.py` with unit tests
- [x] Task 8: Documentation updates (`docs/API.md`, `README.md`, `pyproject.toml`) and final verification gate

## v0.27.0 plan — Support Conversation Summarization, Resolution Management & Triage Analytics ✅ COMPLETED

Deliver conversation intelligence, ticket resolution documentation, and operational triage KPIs for support workflows:
automated conversation summarization with key points, detected sentiment, and suggested tags; agent resolution notes
and summary persistence in session metadata; multi-format session export with resolution details; and an aggregated
support triage analytics API and Streamlit operations dashboard.

### Scope & Objectives
- **Conversation Summarization Engine**: `api/summarization.py` providing extractive dialogue summarization
  (inquiry extraction, resolution/response synthesis, key bullet points, sentiment classification into
  positive/neutral/negative, and domain-aware tag suggestions) running 100% offline without external API costs,
  with transparent fallback when LLM credits are not available.
- **Session Metadata & Persistence Enhancement**:
  - SQLite schema migration: add `summary` and `resolution_notes` columns to `session_labels`.
  - Database queries: update session metadata with notes/summary, fetch full session details, and compute
    aggregated support triage analytics (`get_support_triage_analytics`) including status breakdowns, resolution
    rate (%), escalation rate (%), average message turns, and top issue tags.
- **Pydantic Schemas**:
  - `SessionSummaryRequest` and `SessionSummaryResponse` with summary, key points, sentiment, and suggested tags.
  - Enhanced `SessionInfo` and `UpdateSessionRequest` including `resolution_notes` and `summary`.
  - `SupportTriageAnalyticsResponse` with status counts, rates, average turns, and tag distributions.
- **FastAPI Endpoints**:
  - `POST /sessions/{session_id}/summarize`: generate summary, sentiment, and tags, with optional database save.
  - `GET /sessions/triage-analytics`: return aggregated support triage analytics.
  - Extended `PATCH /sessions/{session_id}`: accept and update `resolution_notes` and `summary`.
  - Extended `GET /sessions/{session_id}/export`: include summary and resolution notes in Markdown, JSON, and CSV exports.
- **Client & Streamlit UI Integration**:
  - Client methods in `app/api_utils.py`: `summarize_session()`, `get_support_triage_analytics()`, and extended `update_session()`.
  - Support Triage Analytics Card in `app/sidebar.py`: display operational KPIs (Total Sessions, Resolution Rate %, Escalation Rate %, Avg Turns, status pills, top issue tags).
  - Active Session Resolution & Triage Panel in `app/sidebar.py`: button to trigger auto-summarization, sentiment badge, and resolution notes editor with save action.
- **Quality Gates**: Maintain test coverage >= 80%, zero ruff errors, zero mypy errors.

### Explicit Exclusions (Deferred to v0.28.0+)
- Real-time third-party ticketing webhooks (Zendesk, Jira, PagerDuty).
- Continuous audio/speech-to-text live stream ingestion.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.27.0 plan specification
- [x] Task 2: Database schema migration and triage analytics queries in `api/db_utils.py` with unit tests
- [x] Task 3: Conversation summarization & sentiment engine in `api/summarization.py` with unit tests
- [x] Task 4: Pydantic schemas for summarization and triage analytics in `api/pydantic_models.py` with unit tests
- [x] Task 5: Multi-format session export presenter updates with resolution details in `api/presenters.py` with unit tests
- [x] Task 6: API routes `POST /sessions/{session_id}/summarize`, `GET /sessions/triage-analytics`, and extended `PATCH /sessions/{session_id}` in `api/main.py` with unit tests
- [x] Task 7: Client helpers `summarize_session`, `get_support_triage_analytics`, and extended `update_session` in `app/api_utils.py` with unit tests
- [x] Task 8: Streamlit UI support triage analytics widget and session resolution/summary panel in `app/sidebar.py` with unit tests
- [x] Task 9: Documentation updates (`docs/API.md`, `README.md`, `pyproject.toml`, `api/settings.py`) and final verification gate

## v0.28.0 plan — Webhook Dispatch & Escalation Alerting Engine ✅ COMPLETED

Deliver an automated webhook event notification engine with secure HMAC-SHA256 signature verification, event filtering, delivery audit logging, and administrative management in the Streamlit UI:
external notifications for escalated and resolved support sessions and negative CSAT feedback dispatched in real time to external systems (Slack, Zendesk, incident management, or custom HTTP endpoints).

### Scope & Objectives
- **Webhook Dispatcher Engine**: `api/webhooks.py` providing HMAC-SHA256 signature calculation (`X-Webhook-Signature`, `X-Webhook-Timestamp`, `X-Webhook-Event`), structured event envelope construction (`id`, `event`, `timestamp`, `data`), synchronous and background dispatch execution with timeout resilience, delivery audit recording, and test pinging (`ping_webhook`).
- **Database Persistence & Delivery Audit**:
  - SQLite schema migration: add `webhooks` table (endpoint URL, subscribed events, optional secret, active flag, failure count) and `webhook_delivery_logs` table (webhook ID, event, HTTP status code, success flag, payload preview, error details, delivered timestamp).
  - DB operations in `api/db_utils.py`: register, list, retrieve, update, and delete webhooks, record delivery attempts, and query delivery history.
- **Pydantic Schemas**:
  - `WebhookCreateRequest`, `WebhookUpdateRequest`, `WebhookResponse`, `WebhookDeliveryLogItem`, and `WebhookPingResponse` in `api/pydantic_models.py`.
- **FastAPI Endpoints**:
  - `POST /webhooks`: register a new webhook with URL validation and event filtering.
  - `GET /webhooks`: list registered webhooks.
  - `GET /webhooks/{webhook_id}`: get webhook details and recent delivery logs.
  - `PATCH /webhooks/{webhook_id}`: update webhook URL, events, active flag, or secret.
  - `DELETE /webhooks/{webhook_id}`: delete webhook and its delivery logs.
  - `POST /webhooks/{webhook_id}/ping`: test dispatch a verification event.
  - `GET /webhooks/deliveries`: query recent delivery audit logs across all webhooks.
- **Event Trigger Wiring**:
  - `session.escalated`: triggered on session status update to `escalated`.
  - `session.resolved`: triggered on session status update to `resolved`.
  - `feedback.negative`: triggered when user submits negative rating (`-1`).
- **Client & Streamlit UI Integration**:
  - Client methods in `app/api_utils.py`: `create_webhook()`, `list_webhooks()`, `update_webhook()`, `delete_webhook()`, `ping_webhook()`, `list_webhook_deliveries()`.
  - Streamlit UI in `app/sidebar.py`: Webhooks & Alerts management panel with webhook listing, event pills, one-click test ping, registration form, and delivery audit log viewer.
- **Quality Gates**: Maintain test coverage >= 80%, zero ruff errors, zero mypy errors.

### Explicit Exclusions (Deferred to v0.29.0+)
- Distributed Celery/RabbitMQ background queue brokers (runs in-process with FastAPI background tasks).
- OAuth2 token exchange with third-party webhook receivers.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.28.0 plan specification
- [x] Task 2: Database schema migration and CRUD operations for webhooks and delivery logs in `api/db_utils.py` with unit tests
- [x] Task 3: Webhook dispatcher engine in `api/webhooks.py` with unit tests
- [x] Task 4: Pydantic schemas in `api/pydantic_models.py` with unit tests
- [x] Task 5: API routes in `api/main.py` and event trigger wiring with unit tests
- [x] Task 6: Client helpers in `app/api_utils.py` with unit tests
- [x] Task 7: Streamlit UI webhook manager and delivery audit viewer in `app/sidebar.py` with unit tests
- [x] Task 8: Documentation updates (`docs/API.md`, `README.md`, `ROADMAP.md`, `pyproject.toml`, `api/settings.py`), version bump to 0.28.0, and final verification gate

## v0.29.0 plan — Support Canned Responses & Action Macro Templates Engine ✅ COMPLETED

Deliver an enterprise-grade canned responses and action macro templates engine for real estate customer support operations:
pre-approved response templates with category classification, shortcut triggers, dynamic variable substitution (`{customer_name}`, `{session_id}`, `{unit_id}`, `{agent_name}`, `{date}`, `{support_contact}`), safe template rendering, quick action execution (automated status transitions to `resolved` or `escalated` with webhook triggers, tag assignment, conversation injection), and an interactive Quick Responses & Macros panel in the Streamlit UI.

### Scope & Objectives
- **Macro Template Rendering Engine**: `api/macros.py` providing template parsing, parameter extraction, and safe string substitution with fallback defaults for missing parameters, built-in system variables (`date`, `current_time`, `support_contact`), and domain-specific pre-seeded property management templates (Lease Renewal, Emergency Maintenance, Rent Payment Instructions, Move-Out Inspection).
- **Database Persistence & Seed Migration**:
  - SQLite schema migration: add `support_macros` table (`id`, `title`, `shortcut`, `category`, `content`, `tags` JSON, `status_action`, `created_at`, `updated_at`) with index on `category`.
  - Auto-seed property management standard templates on empty table initialization.
  - DB operations in `api/db_utils.py`: create macro, list macros (with optional `category`, `tag`, and `search` filters), get macro by ID or shortcut, update macro, delete macro, and list distinct categories.
- **Pydantic Schemas**:
  - `MacroCreateRequest`, `MacroUpdateRequest`, `MacroResponse`, `MacroRenderRequest`, `MacroRenderResponse`, `MacroApplyRequest`, and `MacroApplyResponse` in `api/pydantic_models.py`.
- **FastAPI Endpoints**:
  - `POST /macros`: register a new macro template with shortcut uniqueness validation.
  - `GET /macros`: list macro templates with optional category, tag, or search filtering.
  - `GET /macros/categories`: list distinct categories across all templates.
  - `GET /macros/{macro_id}`: get macro template details.
  - `PATCH /macros/{macro_id}`: update title, shortcut, category, content, tags, or status_action.
  - `DELETE /macros/{macro_id}`: delete macro template.
  - `POST /macros/{macro_id}/render`: preview rendered macro template with given variables without applying to session.
  - `POST /sessions/{session_id}/apply-macro`: apply macro directly to an active session: render variables, insert agent response into chat history, apply status transition and tag updates, trigger webhooks (e.g. `session.resolved` or `session.escalated`), and return applied summary.
- **Client & Streamlit UI Integration**:
  - Client methods in `app/api_utils.py`: `create_macro()`, `list_macros()`, `list_macro_categories()`, `get_macro()`, `update_macro()`, `delete_macro()`, `render_macro()`, `apply_macro_to_session()`.
  - Streamlit UI in `app/sidebar.py`: Quick Responses & Macros expander featuring category filtering, template selector with shortcut pill, interactive variable customization input, template preview, 1-click "Apply to Active Session" action button, and "Create New Template" form.
- **Quality Gates**: Maintain test coverage >= 80%, zero ruff errors, zero mypy errors.

### Explicit Exclusions (Deferred to v0.30.0+)
- Role-based permissions on macro creation/deletion (requires multi-tenant identity model).
- Automated AI macro suggestion matching incoming tenant queries using vector similarity.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.29.0 plan specification and current state update
- [x] Task 2: Database schema migration, CRUD operations, and domain seeding for `support_macros` in `api/db_utils.py` with unit tests
- [x] Task 3: Macro template rendering engine in `api/macros.py` with unit tests
- [x] Task 4: Pydantic schemas in `api/pydantic_models.py` with unit tests
- [x] Task 5: FastAPI routes in `api/main.py` and session macro application with webhook trigger wiring with unit tests
- [x] Task 6: Client helpers in `app/api_utils.py` with unit tests
- [x] Task 7: Streamlit UI Quick Responses & Macros panel in `app/sidebar.py` with unit tests
- [x] Task 8: Documentation updates (`docs/API.md`, `README.md`, `ROADMAP.md`, `pyproject.toml`, `api/settings.py`), version bump to 0.29.0, and final verification gate

## v0.30.0 plan — Automated AI Macro Suggestions & Query Intent Classification Engine ✅ COMPLETED

Deliver an automated AI macro suggestion and query intent classification engine that matches incoming tenant inquiries to relevant property management canned responses, scores relevance confidence, automatically extracts query variables (e.g., unit IDs, resident names, dates), and provides 1-click preview and application in both the API and Streamlit UI.

### Scope & Objectives
- **Intent Classification & Entity Extraction Engine**: `api/macro_suggestions.py`
  - Detect property management customer intent taxonomies (`maintenance_emergency`, `maintenance_routine`, `rent_payment`, `lease_renewal`, `move_out`, `general_inquiry`) with confidence scores using hybrid heuristic pattern matching and domain triggers.
  - Extract domain-specific template entities (`unit_id`, `customer_name`, `issue_description`) from raw tenant messages to pre-populate macro placeholder variables.
  - Multi-factor macro recommendation scoring: evaluate candidate macros against user queries via shortcut triggers, intent category alignment, token/keyword overlap, and tag matching, normalizing confidence to `0.0` - `1.0`.
  - Provide human-readable match explanations (e.g., `"Matched emergency maintenance intent"`, `"Keywords matched: leak, water"`) for explainable operator recommendations.
- **Database Query Helper**:
  - `get_session_latest_user_query(session_id)` in `api/db_utils.py` to inspect the most recent user turn from `application_logs` for an active session.
- **Pydantic Schemas**:
  - `MacroSuggestionItem`, `MacroSuggestRequest`, `MacroSuggestResponse`, and `SessionMacroSuggestionsResponse` in `api/pydantic_models.py`.
- **FastAPI Endpoints**:
  - `POST /macros/suggest`: evaluate arbitrary query text (with optional category, threshold, and limit filters), returning ranked macro suggestions with rendered previews and suggested variables.
  - `GET /sessions/{session_id}/macro-suggestions`: inspect active session's latest turn, compute tailored suggestions, automatically filling `{session_id}` and extracted entities.
- **Client & Streamlit UI Integration**:
  - Client methods in `app/api_utils.py`: `suggest_macros()` and `get_session_macro_suggestions()` with error handling and API key forwarding.
  - Streamlit UI in `app/sidebar.py`:
    - Real-time "Smart Suggestions" card inside the Quick Responses & Macros expander when active sessions contain messages.
    - Top recommendation pill with confidence score (e.g. `92% Match`), detected intent, and match reasons.
    - One-click "Apply Suggestion" button that pre-fills template variables and loads the template for instant review and dispatch.
    - Interactive "Query Match Tester" expander enabling support agents to test queries and see real-time matching suggestions.
- **Quality Gates**: Maintain test coverage floor >= 80%, zero ruff lint errors, zero mypy type errors.

### Explicit Exclusions (Deferred to v0.31.0+)
- Role-based multi-tenant permissions on macro creation/deletion.
- Fine-tuned transformer model training pipelines in background Celery workers.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.30.0 plan specification and current state update
- [x] Task 2: Core intent classification, entity extraction, and smart macro suggestion engine in `api/macro_suggestions.py` with unit tests in `tests/test_macro_suggestions.py`
- [x] Task 3: Pydantic schemas in `api/pydantic_models.py` with unit tests in `tests/test_models.py`
- [x] Task 4: Database helper `get_session_latest_user_query` in `api/db_utils.py` with unit tests in `tests/test_db_utils.py`
- [x] Task 5: FastAPI routes in `api/main.py` (`POST /macros/suggest`, `GET /sessions/{session_id}/macro-suggestions`) with unit tests in `tests/test_main.py`
- [x] Task 6: Client helpers in `app/api_utils.py` with unit tests in `tests/test_api_utils.py`
- [x] Task 7: Streamlit UI Smart Macro Suggestions and Query Tester in `app/sidebar.py` with unit tests in `tests/test_app_ui.py`
- [x] Task 8: Documentation updates (`docs/API.md`, `README.md`, `ROADMAP.md`, `pyproject.toml`, `api/settings.py`), version bump to 0.30.0, and final verification gate

## v0.31.0 plan — Customer Support SLA Policies, Priority Triage & Automated Escalation Alerts Engine ✅ COMPLETED

Deliver an operational Service Level Agreement (SLA) policy and priority triage tracking engine for real estate customer support operations:
configurable SLA target times per priority and category, session priority assignment (`urgent`, `high`, `medium`, `low`), automated deadline and breach calculations (`response_due_at`, `resolution_due_at`, `breach_status`), real-time webhook alerting triggers on approaching SLA breach (`sla.approaching_breach`) and breached deadlines (`sla.breached`), and Streamlit UI priority badges, SLA countdown timers, and operational SLA compliance analytics.

### Scope & Objectives
- **SLA Policy Management**:
  - SQLite table `sla_policies` (`id`, `name`, `priority`, `category`, `response_time_minutes`, `resolution_time_minutes`, `is_active`, `created_at`, `updated_at`) with unique index on `(priority, category)`.
  - Default property management SLA policies seeded on initialization:
    - Urgent Maintenance (priority: urgent, category: maintenance, response: 15m, resolution: 120m)
    - Urgent General (priority: urgent, category: general, response: 30m, resolution: 240m)
    - High Maintenance (priority: high, category: maintenance, response: 60m, resolution: 480m)
    - High General (priority: high, category: general, response: 120m, resolution: 720m)
    - Medium General (priority: medium, category: general, response: 240m, resolution: 1440m)
    - Low General (priority: low, category: general, response: 1440m, resolution: 2880m)
  - DB operations in `api/db_utils.py`: create, get, list, update, delete, and match best policy.
- **Session Priority Triage**:
  - Schema migration: add `priority TEXT NOT NULL DEFAULT 'medium'` to `session_labels`.
  - Priority validation (`urgent`, `high`, `medium`, `low`) and default handling.
  - Update `update_session_metadata()`, `get_session_metadata()`, and session queries to include priority.
- **Core SLA Engine (`api/sla.py`)**:
  - `calculate_session_sla_status(session_id, current_time=None)`:
    - Inferred category from session tags or query, matching active SLA policy.
    - Calculates `response_due_at`, `resolution_due_at`, `response_met`, `resolution_met`, `response_breached`, `resolution_breached`, `response_approaching`, `resolution_approaching`, `breach_status`, and remaining minutes.
  - `evaluate_and_dispatch_sla_alerts(approaching_threshold_minutes=30)`:
    - Evaluates all active sessions, dispatches `sla.approaching_breach` and `sla.breached` webhook events via `webhooks.dispatch_event`.
  - `get_sla_compliance_analytics()`:
    - Operational compliance rate (%), total tracked sessions, breached/approaching counts, priority breakdown.
- **Webhook Event Integration**:
  - Extend `VALID_WEBHOOK_EVENTS` in `api/db_utils.py` to allow `"sla.approaching_breach"` and `"sla.breached"`.
- **FastAPI Endpoints (`api/main.py`)**:
  - `GET /sla/policies`: list SLA policies with optional priority/category/active filters.
  - `POST /sla/policies`: create a new SLA policy.
  - `GET /sla/policies/{policy_id}`: get SLA policy by ID.
  - `PATCH /sla/policies/{policy_id}`: update policy targets or status.
  - `DELETE /sla/policies/{policy_id}`: delete SLA policy.
  - `GET /sessions/{session_id}/sla`: get real-time SLA status and deadlines for a session.
  - `POST /sla/evaluate-alerts`: scan sessions, evaluate deadlines, and dispatch webhook alerts.
  - `GET /sla/analytics`: get SLA compliance analytics.
  - Update session metadata routes to support updating `priority`.
- **Client & Streamlit UI Integration**:
  - Client methods in `app/api_utils.py`: `list_sla_policies()`, `create_sla_policy()`, `get_sla_policy()`, `update_sla_policy()`, `delete_sla_policy()`, `get_session_sla()`, `evaluate_sla_alerts()`, `get_sla_analytics()`.
  - Streamlit UI in `app/sidebar.py`:
    - Priority selector in session metadata panel with priority badges (🔴 Urgent, 🟠 High, 🟡 Medium, 🔵 Low).
    - Real-time SLA Status card on active session showing policy, target response/resolution due times, countdowns, and breach status.
    - "SLA Policies & Compliance" expander with compliance metrics, policy table/creator form, and one-click alert evaluation trigger.
- **Quality Gates**: Maintain test coverage floor >= 80%, zero ruff errors, zero mypy errors.

### Acceptance Criteria
1. `sla_policies` table exists, auto-seeds default real estate policies on initialization, and supports CRUD with `(priority, category)` resolution.
2. `session_labels` table migrates to include `priority TEXT NOT NULL DEFAULT 'medium'` column with validation for `urgent`, `high`, `medium`, `low`.
3. `calculate_session_sla_status()` matches the best policy, calculates `response_due_at`, `resolution_due_at`, evaluates met/breached/approaching status based on message timestamps and session lifecycle status.
4. Webhook events `sla.approaching_breach` and `sla.breached` are recognized and dispatched to registered webhooks when alerts are evaluated.
5. FastAPI endpoints `/sla/policies`, `/sessions/{session_id}/sla`, `/sla/evaluate-alerts`, and `/sla/analytics` are functional and schema-validated.
6. Client helpers in `app/api_utils.py` provide reliable access with authentication and error handling.
7. Streamlit UI displays priority badges, active session SLA countdown card, and SLA Policies & Compliance analytics panel.
8. Full test suite passes with >= 80% coverage and zero ruff / mypy errors.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.31.0 plan specification and `docs/PROGRESS.md` record initialization
- [x] Task 2: Database schema migration, `sla_policies` CRUD, and priority support in `api/db_utils.py`
- [x] Task 3: Unit tests for database priority migration and SLA policy CRUD in `tests/test_db_utils.py`
- [x] Task 4: Pydantic schemas in `api/pydantic_models.py`
- [x] Task 5: Unit tests for SLA Pydantic models in `tests/test_models.py`
- [x] Task 6: Core SLA calculation, breach detection, alert dispatching, and compliance analytics engine in `api/sla.py`
- [x] Task 7: Unit tests for SLA engine in `tests/test_sla.py`
- [x] Task 8: FastAPI routes in `api/main.py` and session priority update handling
- [x] Task 9: Integration and endpoint tests for FastAPI SLA routes in `tests/test_api_routes.py`
- [x] Task 10: Client helpers in `app/api_utils.py` with unit tests in `tests/test_api_utils.py`
- [x] Task 11: Streamlit UI priority triage, SLA countdown card, and compliance panel in `app/sidebar.py`
- [x] Task 12: Streamlit UI unit tests in `tests/test_app_ui.py`
- [x] Task 13: Documentation updates in `docs/API.md` and `README.md`
- [x] Task 14: Version bump to 0.31.0 in `pyproject.toml` and `api/settings.py`
- [x] Task 15: Final verification, progress record completion, and review audit

## v0.32.0 plan — Customer Support Agent Assignment, Tiered Escalation Routing & Operating Business Hours Engine ✅ COMPLETED

Deliver an operational support agent directory, tiered session routing, workload balancing, and operating business hours engine:
support agent profiles (`support_agents` table: ID, name, email, tier, department/specialty, status), session assignment and escalation tiers (`assigned_agent` and `escalation_tier` on `session_labels`), assignment audit tracking (`session_assignment_history` table), intelligent workload-balanced auto-assignment, real-time assignment and tier escalation webhook triggers (`session.assigned`, `session.tier_escalated`), operating business hours engine (`api/business_hours.py`) calculating business-minute aware SLA deadlines and operating state, and Streamlit UI assignment controls, agent workload dashboard, and queue filters.

### Scope & Objectives
- **Support Agent Directory & Profile Management**:
  - SQLite table `support_agents` (`id`, `name`, `email`, `tier`, `department`, `is_active`, `created_at`, `updated_at`).
  - Pre-seeded default property management agent profiles across tiers:
    - Frontline (Tier 1): `agent_sarah` (Sarah Connor, general_leasing), `agent_david` (David Miller, maintenance)
    - Senior Operations (Tier 2): `agent_elena` (Elena Vance, maintenance), `agent_marcus` (Marcus Brody, billing)
    - Management & Legal (Tier 3): `agent_rachel` (Rachel Green, management)
  - DB CRUD operations in `api/db_utils.py`: create, get, list, update, and delete support agents.
- **Session Agent Assignment & Tiered Routing**:
  - Schema migration on `session_labels`:
    - Add `assigned_agent TEXT DEFAULT NULL`
    - Add `escalation_tier TEXT NOT NULL DEFAULT 'tier_1'` (`tier_1`, `tier_2`, `tier_3`)
  - Schema table `session_assignment_history` (`id`, `session_id`, `assigned_by`, `previous_agent`, `new_agent`, `previous_tier`, `new_tier`, `reason`, `assigned_at`).
  - Core assignment module `api/assignment.py`:
    - `assign_session(session_id, agent_id=None, tier=None, assigned_by=None, reason=None)`: validates agent, tier, updates session, logs history, and dispatches webhooks.
    - `auto_assign_session(session_id, strategy="least_busy")`: assigns least-busy eligible active agent for the session's category and tier.
    - `get_agent_workload_analytics()`: computes active sessions per agent, pending tickets per tier, and unassigned queue count.
  - Webhook integration: extend `VALID_WEBHOOK_EVENTS` to support `"session.assigned"` and `"session.tier_escalated"`.
- **Operating Business Hours Engine (`api/business_hours.py`)**:
  - Configurable weekly schedule: Monday to Friday 09:00 - 18:00 (default), with weekend/holiday boundary crossing.
  - `is_within_business_hours(dt, schedule=None) -> bool`.
  - `get_next_business_window_start(dt, schedule=None) -> datetime`.
  - `add_business_minutes(start_dt, minutes, schedule=None) -> datetime`: advances timestamps strictly through open business minutes.
  - `get_business_hours_status(current_time=None) -> BusinessHoursStatus`: returns live open/closed indicator, next opening time, and schedule summary.
  - SLA policy enhancement: add `use_business_hours INTEGER NOT NULL DEFAULT 0` column to `sla_policies` and wire into `calculate_session_sla_status()`.
- **FastAPI Endpoints (`api/main.py`)**:
  - `GET /agents`: list all agents with filters for `tier`, `department`, `is_active`.
  - `POST /agents`: create a new support agent profile.
  - `GET /agents/{agent_id}`: get agent profile.
  - `PATCH /agents/{agent_id}`: update agent profile.
  - `DELETE /agents/{agent_id}`: delete/deactivate agent.
  - `GET /agents/workload`: get team workload analytics and queue distribution.
  - `POST /sessions/{session_id}/assign`: assign or reassign session to agent / tier.
  - `POST /sessions/{session_id}/auto-assign`: auto-assign least-busy eligible agent.
  - `GET /sessions/{session_id}/assignment-history`: fetch assignment audit history.
  - `GET /business-hours/status`: get current operating hours status and schedule.
- **Client & Streamlit UI Integration**:
  - Client methods in `app/api_utils.py`: `list_agents()`, `create_agent()`, `get_agent()`, `update_agent()`, `delete_agent()`, `get_agent_workload()`, `assign_session()`, `auto_assign_session()`, `get_session_assignment_history()`, `get_business_hours_status()`.
  - Streamlit UI in `app/sidebar.py`:
    - Operating Hours status badge (🟢 Open / 🌙 Closed) in sidebar header.
    - Session Assignee & Escalation Tier controls in session metadata panel with 1-click Auto-Assign button.
    - Assignment history audit viewer expander for active session.
    - Past Sessions queue filters: All, Unassigned, Assigned to Me, Escalated (Tier 2/3).
    - Team Workload & Agent Directory management expander.
- **Quality Gates**: Maintain test coverage floor >= 80%, zero ruff errors, zero mypy errors.

### Acceptance Criteria
1. `support_agents` table exists, pre-seeds 5 default real estate agents on initialization, and supports full CRUD.
2. `session_labels` table migrates to include `assigned_agent TEXT DEFAULT NULL` and `escalation_tier TEXT NOT NULL DEFAULT 'tier_1'` with validation for `tier_1`, `tier_2`, `tier_3`.
3. `session_assignment_history` table records audit log transitions for agent and tier re-assignments with timestamps, actors, and reasons.
4. `api/assignment.py` supports manual assignment and least-busy auto-assignment with webhook notifications (`session.assigned`, `session.tier_escalated`).
5. `api/business_hours.py` accurately evaluates business hours status and advances deadlines across nights and weekends for business-hours SLA policies.
6. FastAPI endpoints `/agents`, `/agents/workload`, `/sessions/{id}/assign`, `/sessions/{id}/auto-assign`, `/sessions/{id}/assignment-history`, and `/business-hours/status` are functional and schema-validated.
7. Client helpers in `app/api_utils.py` provide typed API methods with error handling.
8. Streamlit UI displays operating hours indicator, assignee/tier controls, auto-assign action, queue filters, and team workload panel.
9. Full test suite passes with >= 80% coverage and zero ruff / mypy errors.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.32.0 plan specification and `docs/PROGRESS.md` initialization
- [x] Task 2: Database schema migration, `support_agents` CRUD, `session_assignment_history` in `api/db_utils.py`
- [x] Task 3: Unit tests for database agent CRUD, assignment history, and migrations in `tests/test_db_utils.py`
- [x] Task 4: Operating business hours engine in `api/business_hours.py`
- [x] Task 5: Unit tests for business hours calculation in `tests/test_business_hours.py`
- [x] Task 6: Pydantic schemas in `api/pydantic_models.py`
- [x] Task 7: Unit tests for new Pydantic models in `tests/test_models.py`
- [x] Task 8: Core assignment, tiered routing, workload analytics, and SLA business hours integration in `api/assignment.py` and `api/sla.py`
- [x] Task 9: Unit tests for assignment and workload engine in `tests/test_assignment.py`
- [x] Task 10: FastAPI routes in `api/main.py`
- [x] Task 11: Integration and endpoint tests for FastAPI agent and assignment routes in `tests/test_api_routes.py`
- [x] Task 12: Client helpers in `app/api_utils.py` with unit tests in `tests/test_api_utils.py` and `tests/test_app_api_utils.py`
- [x] Task 13: Streamlit UI assignee/tier controls, auto-assign button, queue filters, and workload panel in `app/sidebar.py`
- [x] Task 14: Streamlit UI unit tests in `tests/test_app_ui.py`
- [x] Task 15: Documentation updates in `docs/API.md` and `README.md`
- [x] Task 16: Version bump to 0.32.0 in `pyproject.toml` and `api/settings.py`
- [x] Task 17: Final verification gate, progress record completion, and self-review audit

## v0.33.0 plan — Multi-Criteria CSAT Feedback, Review Queues & Performance Analytics Engine ✅ COMPLETED

Deliver an advanced Customer Satisfaction (CSAT) feedback rating, operator review queue, and agent performance scorecard engine for property management customer service:
5-star multi-criteria CSAT ratings (overall score 1-5, resolution satisfaction 1-5, agent helpfulness 1-5, response speed 1-5), tenant feedback review queue with triage statuses (`pending_review`, `reviewed`, `followup_required`, `archived`) and resolution notes, automated alert triggers on low CSAT (`feedback.low_csat`), agent scorecard analytics attributing ratings to assigned agents and escalation tiers, and Streamlit UI 5-star rating widget and feedback management review panel.

### Scope & Objectives
- **Multi-Criteria CSAT Feedback Schema & Persistence**:
  - Enhance `feedback` table schema via SQLite migration in `api/db_utils.py`:
    - Add `score INTEGER DEFAULT NULL` (1 to 5 star rating, alongside backward-compatible `rating` -1/1)
    - Add `resolution_satisfaction INTEGER DEFAULT NULL` (1 to 5)
    - Add `agent_helpfulness INTEGER DEFAULT NULL` (1 to 5)
    - Add `response_speed INTEGER DEFAULT NULL` (1 to 5)
    - Add `review_status TEXT NOT NULL DEFAULT 'pending_review'` (`pending_review`, `reviewed`, `followup_required`, `archived`)
    - Add `assigned_agent TEXT DEFAULT NULL` (automatically captured from session metadata at feedback submission)
    - Add `escalation_tier TEXT NOT NULL DEFAULT 'tier_1'` (captured from session metadata)
    - Add `reviewer_notes TEXT DEFAULT NULL`
    - Add `reviewed_at TEXT DEFAULT NULL`
    - Add `reviewed_by TEXT DEFAULT NULL`
  - DB operations in `api/db_utils.py`:
    - `submit_csat_feedback()`: records multi-criteria scores, captures active session assignee and tier, and auto-sets review status.
    - `list_feedback_review_queue()`: filters by `review_status`, `assigned_agent`, `min_score`, `max_score`, `escalation_tier`, and pagination.
    - `update_feedback_review()`: updates `review_status`, `reviewer_notes`, `reviewed_by`, and `reviewed_at`.
    - `get_agent_performance_analytics()`: calculates average CSAT, total ratings, 5-star distributions, resolution score, helpfulness score, and speed score grouped by agent and tier.
- **CSAT Analytics & Alerting Engine (`api/csat.py`)**:
  - `calculate_csat_summary()`: overall CSAT score (%), Net Promoter/Satisfaction Score, rating breakdown (1-5 stars), response rate, and category satisfaction trends.
  - `evaluate_low_csat_alert()`: dispatches real-time `feedback.low_csat` webhook event when feedback score <= 2 or rating == -1.
- **Webhook Integration**:
  - Extend `VALID_WEBHOOK_EVENTS` in `api/db_utils.py` to support `"feedback.low_csat"`.
- **Pydantic Schemas (`api/pydantic_models.py`)**:
  - `CSATFeedbackSubmitRequest`, `FeedbackReviewUpdateRequest`, `CSATSummaryResponse`, `AgentPerformanceScorecardItem`, `AgentPerformanceAnalyticsResponse`, and `FeedbackReviewItemResponse`.
- **FastAPI Endpoints (`api/main.py`)**:
  - `POST /feedback/csat`: submit multi-criteria 5-star CSAT rating with comments.
  - `GET /feedback/queue`: query feedback items with filter options for `review_status`, `assigned_agent`, `min_score`, `max_score`.
  - `PATCH /feedback/{feedback_id}/review`: update triage status and operator review notes on feedback.
  - `GET /feedback/csat-summary`: aggregated CSAT score percentages, star distribution, and criteria averages.
  - `GET /feedback/agent-scorecards`: agent and tier performance scorecards with CSAT attribution.
- **Client & Streamlit UI Integration**:
  - Client methods in `app/api_utils.py`: `submit_csat_feedback()`, `get_feedback_queue()`, `update_feedback_review()`, `get_csat_summary()`, `get_agent_scorecards()`.
  - Streamlit UI in `app/chat_interface.py`:
    - Interactive 5-star CSAT survey widget at conversation end or on resolved sessions (overall rating, resolution, agent helpfulness, speed, and optional tenant comment).
  - Streamlit UI in `app/sidebar.py`:
    - Enhanced Feedback Review Panel: filter by review status, score, agent; review actions (`Mark Reviewed`, `Request Follow-up`); reviewer note editor.
    - Agent CSAT Scorecards & Performance dashboard: display average CSAT, ratings count, and performance breakdown by tier.
- **Quality Gates**: Maintain test coverage floor >= 80%, zero ruff errors, zero mypy errors.

### Acceptance Criteria
1. `feedback` table schema migrates to support `score` (1-5), sub-criteria (`resolution_satisfaction`, `agent_helpfulness`, `response_speed`), `review_status`, `assigned_agent`, `escalation_tier`, `reviewer_notes`, `reviewed_at`, and `reviewed_by`.
2. `submit_csat_feedback()` persists multi-criteria feedback, captures current session's assigned agent and tier, and dispatches `feedback.low_csat` webhook when score <= 2.
3. `update_feedback_review()` allows operators to update `review_status` (`pending_review`, `reviewed`, `followup_required`, `archived`) and append reviewer notes.
4. `get_agent_performance_analytics()` and `calculate_csat_summary()` accurately compute aggregate metrics, star distributions, and agent scorecards.
5. FastAPI endpoints `/feedback/csat`, `/feedback/queue`, `/feedback/{id}/review`, `/feedback/csat-summary`, and `/feedback/agent-scorecards` are functional and schema-validated.
6. Client helpers in `app/api_utils.py` provide typed methods with authentication and error handling.
7. Streamlit UI supports 5-star multi-criteria CSAT submission in chat and administrative review queue & agent scorecard dashboard in the sidebar.
8. Full test suite passes with >= 80% coverage and zero ruff / mypy errors.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.33.0 plan specification and `docs/PROGRESS.md` initialization
- [x] Task 2: Database schema migration and CRUD operations for CSAT & review queue in `api/db_utils.py`
- [x] Task 3: Unit tests for CSAT database schema, queries, and migrations in `tests/test_db_utils.py`
- [x] Task 4: Core CSAT calculation, agent scorecard analytics, and alert engine in `api/csat.py`
- [x] Task 5: Unit tests for CSAT calculation engine in `tests/test_csat.py`
- [x] Task 6: Pydantic schemas in `api/pydantic_models.py`
- [x] Task 7: Unit tests for CSAT Pydantic schemas in `tests/test_models.py`
- [x] Task 8: FastAPI routes in `api/main.py`
- [x] Task 9: Integration and endpoint tests for FastAPI CSAT routes in `tests/test_api_routes.py`
- [x] Task 10: Client helpers in `app/api_utils.py` with unit tests in `tests/test_api_utils.py` and `tests/test_app_api_utils.py`
- [x] Task 11: Streamlit chat interface 5-star CSAT survey widget in `app/chat_interface.py`
- [x] Task 12: Streamlit sidebar feedback review queue and agent performance scorecard in `app/sidebar.py`
- [x] Task 13: Streamlit UI unit tests in `tests/test_app_ui.py`
- [x] Task 14: Documentation updates in `docs/API.md` and `README.md`
- [x] Task 15: Version bump to 0.33.0 in `pyproject.toml` and `api/settings.py`
- [x] Task 16: Final verification gate, progress record completion, and self-review audit

## v0.34.0 plan — Knowledge Base Gap Detection, FAQ Article Drafting & Self-Service Deflection Engine ✅ COMPLETED

Deliver an end-to-end Knowledge Base Gap Detection, FAQ Article Drafting, and Self-Service Deflection Engine that closes the loop between customer support sessions/CSAT feedback and the RAG vector knowledge base:
automated and manual tracking of unanswered or low-confidence tenant queries (`knowledge_gaps` table with recurring query deduplication and frequency tracking), automated gap scanning across escalated and low-CSAT (`<= 2` stars) sessions, 1-click structured Markdown Knowledge Base / FAQ article drafting from resolved support sessions or knowledge gaps (`knowledge_articles` table + `api/knowledge_base.py`), 1-click publishing of KB articles directly into the persistent document store (`document_store` / `document_sources` + Chroma indexing) with automatic gap resolution and webhook notifications (`knowledge.gap_detected`, `knowledge.article_published`), self-service coverage & deflection analytics, and Streamlit UI controls for drafting articles from sessions and managing the Knowledge Base Gaps & Article Studio panel.

### Objective & Expected Outcome
Close the knowledge loop between customer support operations and the RAG retrieval corpus so that recurring tenant questions, escalated tickets, and low-CSAT sessions are systematically identified as knowledge gaps, converted into structured Markdown FAQ / Knowledge Base articles, and published directly into the searchable document library to deflect future tickets.

### Scope & Objectives
- **Knowledge Base Gaps & Articles Persistence (`api/db_utils.py`)**:
  - SQLite table `knowledge_gaps`:
    - `id INTEGER PRIMARY KEY AUTOINCREMENT`
    - `query TEXT NOT NULL`
    - `normalized_query TEXT NOT NULL` (for recurring query deduplication & frequency incrementing)
    - `category TEXT NOT NULL DEFAULT 'general'` (`general`, `maintenance`, `lease`, `billing`, `policy`)
    - `source_type TEXT NOT NULL DEFAULT 'unanswered_query'` (`unanswered_query`, `low_csat`, `escalated_session`, `manual`)
    - `session_id TEXT DEFAULT NULL`
    - `frequency INTEGER NOT NULL DEFAULT 1`
    - `priority TEXT NOT NULL DEFAULT 'medium'` (`urgent`, `high`, `medium`, `low`)
    - `status TEXT NOT NULL DEFAULT 'open'` (`open`, `drafting`, `resolved`, `dismissed`)
    - `linked_article_id INTEGER DEFAULT NULL`
    - `notes TEXT DEFAULT ''`
    - `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
    - `updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
  - SQLite table `knowledge_articles`:
    - `id INTEGER PRIMARY KEY AUTOINCREMENT`
    - `title TEXT NOT NULL`
    - `category TEXT NOT NULL DEFAULT 'general'`
    - `question_pattern TEXT NOT NULL DEFAULT ''`
    - `content_markdown TEXT NOT NULL`
    - `tags TEXT NOT NULL DEFAULT ''`
    - `source_session_id TEXT DEFAULT NULL`
    - `source_gap_id INTEGER DEFAULT NULL`
    - `status TEXT NOT NULL DEFAULT 'draft'` (`draft`, `published`, `archived`)
    - `author TEXT NOT NULL DEFAULT 'support_agent'`
    - `published_file_id INTEGER DEFAULT NULL`
    - `published_collection TEXT DEFAULT NULL`
    - `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
    - `updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
  - DB CRUD operations in `api/db_utils.py`:
    - `record_knowledge_gap()`, `get_knowledge_gap()`, `list_knowledge_gaps()`, `update_knowledge_gap()`, `delete_knowledge_gap()`
    - `create_knowledge_article()`, `get_knowledge_article()`, `list_knowledge_articles()`, `update_knowledge_article()`, `delete_knowledge_article()`
- **Knowledge Base Gap Detection, Article Synthesis & Publishing Engine (`api/knowledge_base.py`)**:
  - `is_unanswered_or_fallback_response(answer: str, sources_count: int = 0) -> bool`: detects fallback/low-coverage answers.
  - `scan_sessions_for_knowledge_gaps() -> dict`: scans escalated sessions, low-CSAT (`<= 2` stars or `rating == -1`) sessions, and unanswered chat logs to register/increment knowledge gaps and dispatch `knowledge.gap_detected` webhooks.
  - `draft_article_from_session(session_id: str, author: str = 'support_agent', category: str | None = None, link_gap_id: int | None = None) -> dict`: synthesizes a structured Markdown FAQ / KB article from a session's tenant inquiry, assistant answers, `summary`, and `resolution_notes` (100% offline deterministic builder with optional LLM refinement), persists it in `knowledge_articles`, and links any associated knowledge gap (`status = 'drafting'`).
  - `publish_knowledge_article(article_id: int, collection: str = 'default', chunking_strategy: str = 'markdown', chunk_size: int = 1000, chunk_overlap: int = 200) -> dict`: writes the article Markdown into `document_store` and `document_sources`, indexes chunks into Chroma (with graceful fallback if embeddings are offline), updates `status = 'published'` and `published_file_id`, transitions linked `knowledge_gaps` to `resolved`, and dispatches `knowledge.article_published` webhook.
  - `get_knowledge_base_analytics() -> dict`: aggregates gap counts by status/priority/category, recurring frequency totals, article counts (`draft`, `published`, `archived`), gap resolution rate (%), and estimated self-service ticket deflection metrics.
- **Webhook Integration (`api/db_utils.py`)**:
  - Extend `VALID_WEBHOOK_EVENTS` with `"knowledge.gap_detected"` and `"knowledge.article_published"`.
- **FastAPI Endpoints (`api/main.py` & `api/pydantic_models.py`)**:
  - `POST /knowledge/gaps`: create/log a knowledge gap (or increment recurring match).
  - `GET /knowledge/gaps`: list knowledge gaps with filters (`status`, `category`, `priority`, `source_type`, `limit`).
  - `GET /knowledge/gaps/{gap_id}`: retrieve a knowledge gap by ID.
  - `PATCH /knowledge/gaps/{gap_id}`: update gap status, priority, category, linked article, or notes.
  - `DELETE /knowledge/gaps/{gap_id}`: delete a knowledge gap.
  - `POST /knowledge/gaps/scan`: scan sessions & feedback for knowledge gaps.
  - `POST /knowledge/articles`: create a new KB article draft.
  - `POST /sessions/{session_id}/draft-article`: draft a KB article from a support session's dialogue and resolution notes.
  - `GET /knowledge/articles`: list KB articles with filters (`status`, `category`, `search`).
  - `GET /knowledge/articles/{article_id}`: get a KB article by ID.
  - `PATCH /knowledge/articles/{article_id}`: update a KB article.
  - `DELETE /knowledge/articles/{article_id}`: delete a KB article.
  - `POST /knowledge/articles/{article_id}/publish`: publish a KB article into the RAG document store and resolve linked gaps.
  - `GET /knowledge/analytics`: retrieve KB gap and self-service coverage analytics.
- **Client & Streamlit UI Integration (`app/api_utils.py` & `app/sidebar.py`)**:
  - Client helpers in `app/api_utils.py` for all `/knowledge/*` and `/sessions/{id}/draft-article` routes with `X-API-Key` propagation.
  - Session Resolution Panel (`app/sidebar.py`): 1-click **"📝 Draft KB Article"** button to synthesize a KB draft from the selected session.
  - Dedicated **"📚 Knowledge Gaps & Article Studio"** sidebar expander displaying coverage KPIs, 1-click gap scanner, knowledge gap triage queue, and KB article draft editor / 1-click RAG publisher.

### Acceptance Criteria
1. `knowledge_gaps` and `knowledge_articles` SQLite tables are created and support full CRUD, recurring query deduplication (`normalized_query` frequency incrementing), and validation (`tests/test_db_utils.py`).
2. `api/knowledge_base.py` accurately detects unanswered/fallback responses, scans escalated/low-CSAT sessions for gaps, synthesizes structured Markdown KB drafts from sessions, publishes articles into `document_store`/`document_sources` (resolving linked gaps), and dispatches `knowledge.gap_detected` and `knowledge.article_published` webhooks (`tests/test_knowledge_base.py`).
3. Pydantic schemas in `api/pydantic_models.py` validate all knowledge gap, article drafting, publishing, and analytics payloads (`tests/test_models.py`).
4. FastAPI endpoints `/knowledge/gaps`, `/knowledge/gaps/scan`, `/knowledge/gaps/{id}`, `/knowledge/articles`, `/knowledge/articles/{id}`, `/knowledge/articles/{id}/publish`, `/sessions/{id}/draft-article`, and `/knowledge/analytics` are wired and verified (`tests/test_api_routes.py`).
5. Client helpers in `app/api_utils.py` provide typed methods with `X-API-Key` header forwarding and error handling (`tests/test_app_api_utils.py`).
6. Streamlit UI in `app/sidebar.py` provides 1-click session KB article drafting and the "📚 Knowledge Gaps & Article Studio" management panel (`tests/test_app_ui.py`).
7. Documentation (`README.md`, `docs/API.md`, `ROADMAP.md`, `docs/PROGRESS.md`) and version (`0.34.0`) are updated and accurate.
8. Full verification suite (`pytest` with >= 80% coverage, `ruff check`, `mypy`) passes with zero regressions.

### Validation Plan
- Focused unit tests per micro-step (`tests/test_db_utils.py`, `tests/test_knowledge_base.py`, `tests/test_models.py`, `tests/test_api_routes.py`, `tests/test_app_api_utils.py`, `tests/test_app_ui.py`).
- Full suite verification: `python -m pytest`, `python -m ruff check api/ app/ tests/ scripts/`, `python -m mypy api/ app/ scripts/`.
- End-to-end API workflow verification exercising gap detection -> session article drafting -> article publishing into `document_store` -> gap resolution -> analytics verification.

### Exclusions
- External third-party CMS synchronization (e.g., Confluence, Notion, Zendesk Guide APIs) — excluded to keep the system 100% local-first and keyless.
- Automated unreviewed publishing of LLM-generated articles without operator trigger — excluded to preserve knowledge base curation safety.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.34.0 plan specification and `docs/PROGRESS.md` initialization
- [x] Task 2: Database schema & CRUD operations for `knowledge_gaps` in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 3: Database schema & CRUD operations for `knowledge_articles` in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 4: Core knowledge gap detection, session scanner, and webhook alerts in `api/knowledge_base.py` + unit tests in `tests/test_knowledge_base.py`
- [x] Task 5: Session-to-KB Markdown article synthesis, RAG publishing, and coverage analytics in `api/knowledge_base.py` + unit tests in `tests/test_knowledge_base.py`
- [x] Task 6: Pydantic request/response models for knowledge gaps, articles, publishing, and analytics in `api/pydantic_models.py` + unit tests in `tests/test_models.py`
- [x] Task 7: FastAPI endpoints for knowledge gaps (`/knowledge/gaps*`) in `api/main.py` + route tests in `tests/test_api_routes.py`
- [x] Task 8: FastAPI endpoints for knowledge articles, session drafting, publishing, and analytics (`/knowledge/articles*`, `/sessions/{id}/draft-article`, `/knowledge/analytics`) in `api/main.py` + route tests in `tests/test_api_routes.py`
- [x] Task 9: Streamlit client API helpers in `app/api_utils.py` + unit tests in `tests/test_app_api_utils.py`
- [x] Task 10: Streamlit UI session KB drafting button and "📚 Knowledge Gaps & Article Studio" sidebar panel in `app/sidebar.py` + UI tests in `tests/test_app_ui.py`
- [x] Task 11: Documentation updates (`docs/API.md`, `README.md`) and version bump to `0.34.0` (`pyproject.toml`, `api/settings.py`)
- [x] Task 12: Final verification gate, self-review audit, progress record completion, and draft PR delivery

## v0.35.0 plan — Tenant Profiles, Property Unit Directory & Context Grounding Engine ✅ COMPLETED

Transform the customer support experience into a tenant-aware, property-grounded care platform. Maintain a structured directory of property units and tenant profiles with lease dates, rent amounts, and balances; link support sessions directly to tenants; inject verified tenant and property unit context into RAG query prompts for personalized tenant answers; auto-populate macro variables (`{customer_name}`, `{unit_id}`, `{tenant_email}`, `{monthly_rent}`, `{balance_due}`); and deliver a dedicated Tenant & Property Directory dashboard in Streamlit.

### Objective & Expected Outcome
Enable personalized, context-rich property management customer support by linking support conversations to persistent tenant and property unit entities. The RAG agent can answer tenant-specific inquiries (rent due, lease terms, amenities, parking, access codes), canned macro templates are auto-populated without manual entry, and property operators have an integrated directory of units, tenants, and comprehensive support histories.

### Scope & Objectives
- **Database Schema & Migrations (`api/db_utils.py`)**:
  - SQLite table `units`:
    - `id TEXT PRIMARY KEY`
    - `property_name TEXT NOT NULL`
    - `unit_number TEXT NOT NULL`
    - `building_name TEXT DEFAULT ''`
    - `floor INTEGER DEFAULT 1`
    - `address TEXT NOT NULL`
    - `city TEXT NOT NULL`
    - `state TEXT NOT NULL`
    - `zip_code TEXT NOT NULL`
    - `monthly_rent REAL NOT NULL DEFAULT 0.0`
    - `parking_spot TEXT DEFAULT ''`
    - `gate_code TEXT DEFAULT ''`
    - `wifi_ssid TEXT DEFAULT ''`
    - `trash_day TEXT DEFAULT ''`
    - `notes TEXT DEFAULT ''`
    - `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
    - `updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
  - SQLite table `tenants`:
    - `id TEXT PRIMARY KEY`
    - `first_name TEXT NOT NULL`
    - `last_name TEXT NOT NULL`
    - `email TEXT NOT NULL UNIQUE`
    - `phone TEXT NOT NULL`
    - `unit_id TEXT REFERENCES units(id)`
    - `lease_start TEXT NOT NULL` (YYYY-MM-DD)
    - `lease_end TEXT NOT NULL` (YYYY-MM-DD)
    - `monthly_rent REAL NOT NULL DEFAULT 0.0`
    - `balance_due REAL NOT NULL DEFAULT 0.0`
    - `status TEXT NOT NULL DEFAULT 'active'` (`active`, `pending`, `past_due`, `moved_out`, `evicted`)
    - `emergency_contact_name TEXT DEFAULT ''`
    - `emergency_contact_phone TEXT DEFAULT ''`
    - `notes TEXT DEFAULT ''`
    - `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
    - `updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
  - SQLite schema migration for `session_labels`:
    - Add `tenant_id TEXT DEFAULT NULL`
    - Add `unit_id TEXT DEFAULT NULL`
  - Pre-seeding: seed initial property units and tenant profiles on DB initialization for turnkey out-of-the-box operation.
  - CRUD & query methods in `api/db_utils.py`:
    - Units: `create_unit()`, `get_unit()`, `list_units()`, `update_unit()`, `delete_unit()`
    - Tenants: `create_tenant()`, `get_tenant()`, `list_tenants()`, `update_tenant()`, `delete_tenant()`
    - Linking: `link_session_tenant()`, `get_session_tenant_context()`, `get_tenant_support_history()`
- **Tenant Context Grounding & Macro Enhancement (`api/tenant_context.py` & `api/macros.py`)**:
  - `build_tenant_rag_context(tenant_id: str | None, unit_id: str | None) -> str`: produces a concise, structured system context block from tenant and unit profiles for injection into RAG prompt contexts.
  - Variable auto-population: enhance macro rendering in `api/macros.py` and `api/db_utils.py` to automatically resolve `{customer_name}`, `{unit_id}`, `{tenant_email}`, `{monthly_rent}`, `{balance_due}`, `{lease_end}`, `{parking_spot}`, and `{gate_code}` from the session's linked tenant.
  - Webhooks: extend `VALID_WEBHOOK_EVENTS` with `"tenant.created"`, `"tenant.updated"`, and `"tenant.balance_overdue"`.
- **Pydantic Models (`api/pydantic_models.py`)**:
  - Request and response schemas for Units (`UnitCreateRequest`, `UnitUpdateRequest`, `UnitResponse`, `UnitListResponse`).
  - Request and response schemas for Tenants (`TenantCreateRequest`, `TenantUpdateRequest`, `TenantResponse`, `TenantListResponse`).
  - Request and response schemas for Session Tenant Linking & Context (`SessionTenantLinkRequest`, `SessionTenantContextResponse`, `TenantSupportHistoryResponse`).
- **FastAPI Endpoints (`api/main.py`)**:
  - `/units`: CRUD endpoints (`POST /units`, `GET /units`, `GET /units/{id}`, `PATCH /units/{id}`, `DELETE /units/{id}`).
  - `/tenants`: CRUD endpoints (`POST /tenants`, `GET /tenants`, `GET /tenants/{id}`, `PATCH /tenants/{id}`, `DELETE /tenants/{id}`).
  - `/sessions/{id}/link-tenant`: link/unlink tenant and unit to a session.
  - `/sessions/{id}/tenant-context`: retrieve live tenant and property unit card for the session.
  - `/tenants/{id}/support-history`: retrieve all sessions, CSAT feedback ratings, and notes for a tenant.
- **Client & Streamlit UI Integration (`app/api_utils.py` & `app/sidebar.py`)**:
  - Client SDK methods in `app/api_utils.py` with `X-API-Key` propagation and resilient error handling.
  - Streamlit Session Metadata Panel (`app/sidebar.py`): Tenant Context Card & 1-click **"👤 Link Tenant"** modal/selector showing active lease, balance due, and unit details.
  - Streamlit **"🏢 Tenant & Property Directory"** expander panel (`app/sidebar.py`):
    - Unit directory tab/section: search, filter by property, register units.
    - Tenant directory tab/section: search, filter by lease status, register tenants.
    - Tenant Support History viewer: inspect cross-session tickets and CSAT ratings by tenant.
  - Quick Responses & Macros integration: auto-populate tenant details into macro inputs.

### Acceptance Criteria
1. `units` and `tenants` SQLite tables are created, seeded with defaults, supported with full CRUD and validation, and `session_labels` is migrated with `tenant_id` and `unit_id` columns (`tests/test_db_utils.py`).
2. `api/tenant_context.py` accurately generates structured RAG context blocks from tenant and unit records, and macro variable resolution automatically populates tenant details (`tests/test_tenant_context.py`).
3. Pydantic schemas in `api/pydantic_models.py` validate unit creation, tenant management, session linking, and tenant context payloads (`tests/test_models.py`).
4. FastAPI endpoints `/units*`, `/tenants*`, `/sessions/{id}/link-tenant`, `/sessions/{id}/tenant-context`, and `/tenants/{id}/support-history` are wired and verified with complete HTTP status codes (`tests/test_api_routes.py`).
5. Client helpers in `app/api_utils.py` provide typed methods with `X-API-Key` header forwarding and error handling (`tests/test_app_api_utils.py`).
6. Streamlit UI in `app/sidebar.py` provides the Tenant Context Card in session metadata and the "🏢 Tenant & Property Directory" management panel (`tests/test_app_ui.py`).
7. Documentation (`README.md`, `docs/API.md`, `ROADMAP.md`, `docs/PROGRESS.md`) and version (`0.35.0`) are updated and accurate.
8. Full verification suite (`pytest` with >= 80% coverage, `ruff check`, `mypy`) passes with zero regressions.

### Validation Plan
- Focused unit tests per micro-step (`tests/test_db_utils.py`, `tests/test_tenant_context.py`, `tests/test_models.py`, `tests/test_api_routes.py`, `tests/test_app_api_utils.py`, `tests/test_app_ui.py`).
- Full suite verification: `python -m pytest`, `python -m ruff check api/ app/ tests/ scripts/`, `python -m mypy api/ app/ scripts/`.
- End-to-end workflow verification exercising unit creation -> tenant registration -> session linking -> tenant context generation -> macro variable resolution -> support history retrieval.

### Exclusions
- External property management software integrations (e.g. Yardi Voyager, AppFolio, RealPage APIs) — excluded to maintain 100% offline, local-first operation.
- Payment gateway card processing (e.g. Stripe, Plaid) — balance tracking is informational; live merchant banking is out of scope.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.35.0 plan specification and `docs/PROGRESS.md` initialization
- [x] Task 2: Database schema & CRUD operations for `units` in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 3: Database schema & CRUD operations for `tenants` in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 4: Session tenant linking, migration, and support history queries in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 5: Core tenant context grounding engine and macro variable auto-resolution in `api/tenant_context.py` & `api/macros.py` + unit tests in `tests/test_tenant_context.py`
- [x] Task 6: Pydantic request/response models for units, tenants, linking, and context in `api/pydantic_models.py` + unit tests in `tests/test_models.py`
- [x] Task 7: FastAPI endpoints for property units (`/units*`) in `api/main.py` + route tests in `tests/test_api_routes.py`
- [x] Task 8: FastAPI endpoints for tenants, session linking, tenant context, and history (`/tenants*`, `/sessions/{id}/link-tenant`, `/sessions/{id}/tenant-context`) in `api/main.py` + route tests in `tests/test_api_routes.py`
- [x] Task 9: Streamlit client API helpers in `app/api_utils.py` + unit tests in `tests/test_app_api_utils.py`
- [x] Task 10: Streamlit UI session tenant context card, tenant linking, and "🏢 Tenant & Property Directory" sidebar panel in `app/sidebar.py` + UI tests in `tests/test_app_ui.py`
- [x] Task 11: Documentation updates (`docs/API.md`, `README.md`) and version bump to `0.35.0` (`pyproject.toml`, `api/settings.py`)
- [x] Task 12: Final verification gate, self-review audit, progress record completion, and draft PR delivery

## v0.36.0 plan — Maintenance Work Orders, Service Requests & Resident Dispatch Engine ✅ COMPLETED

Empower property operators and residents with an integrated maintenance work order and dispatch system. Automatically convert resident support inquiries into structured service requests with category triage (HVAC, plumbing, electrical, appliance, pest, structural, security, general) and urgency prioritization (`low`, `medium`, `high`, `emergency`). Ground RAG chat responses with live work order statuses so tenants can check repair schedules in conversation, automatically dispatch emergency escalation webhooks (`work_order.emergency_escalated`), and provide an interactive maintenance board in Streamlit for technician dispatch and status tracking.

### Objective & Expected Outcome
Bridge the gap between tenant communication and property operations. Maintenance issues raised in support conversations can be converted into trackable work orders with 1 click, open work orders are automatically injected into the LLM context for real-time status inquiry resolution, and operators gain a unified maintenance board with status progression, vendor assignment, and KPI tracking.

### Scope & Objectives
- **Database Schema & Migrations (`api/db_utils.py`)**:
  - SQLite table `work_orders`:
    - `id TEXT PRIMARY KEY` (prefixed `wo_` or UUID)
    - `unit_id TEXT NOT NULL REFERENCES units(id)`
    - `tenant_id TEXT REFERENCES tenants(id)`
    - `session_id TEXT` (optional link to originating chat session)
    - `title TEXT NOT NULL`
    - `description TEXT NOT NULL`
    - `category TEXT NOT NULL` (`plumbing`, `hvac`, `electrical`, `appliance`, `pest`, `structural`, `security`, `general`)
    - `priority TEXT NOT NULL DEFAULT 'medium'` (`low`, `medium`, `high`, `emergency`)
    - `status TEXT NOT NULL DEFAULT 'submitted'` (`submitted`, `scheduled`, `in_progress`, `on_hold`, `completed`, `cancelled`)
    - `entry_permission TEXT NOT NULL DEFAULT 'permission_granted'` (`permission_granted`, `call_first`, `appointment_only`)
    - `assigned_to TEXT` (technician or vendor name)
    - `scheduled_date TEXT` (scheduled repair date/time ISO string)
    - `completed_at TEXT` (timestamp of completion)
    - `resolution_notes TEXT`
    - `estimated_cost REAL`
    - `actual_cost REAL`
    - `created_at TEXT NOT NULL`
    - `updated_at TEXT NOT NULL`
  - Pre-seeded maintenance records for test units (`unit_101`, `unit_204`).
  - Helper functions: `create_work_order`, `get_work_order`, `list_work_orders`, `update_work_order`, `delete_work_order`, `get_unit_work_orders`, `get_tenant_work_orders`, `get_work_order_summary_metrics`.
- **RAG Context Grounding Engine Integration (`api/tenant_context.py`)**:
  - Extend `build_tenant_grounding_context()` to query active/open work orders for the linked session/tenant/unit.
  - Inject an `[ACTIVE MAINTENANCE WORK ORDERS]` block into prompt contexts so the assistant can answer status questions ("is someone coming to fix my sink?").
- **Webhooks & Escalations (`api/webhooks.py`)**:
  - Support `work_order.created`, `work_order.emergency_escalated`, and `work_order.status_changed` webhook triggers.
- **Pydantic Validation Models (`api/pydantic_models.py`)**:
  - Enums and schemas for creation, update, listing, metrics, and session conversion.
- **FastAPI Endpoints (`api/main.py`)**:
  - `POST /work-orders`, `GET /work-orders`, `GET /work-orders/metrics`, `GET /work-orders/{id}`, `PATCH /work-orders/{id}`, `DELETE /work-orders/{id}`.
  - `POST /sessions/{id}/create-work-order` (1-click conversion from chat conversation).
  - `GET /units/{unit_id}/work-orders`, `GET /tenants/{tenant_id}/work-orders`.
- **Streamlit Client Helpers (`app/api_utils.py`)**:
  - Typed helper functions forwarding `X-API-Key` headers for all work order endpoints.
- **Streamlit UI Components (`app/sidebar.py`)**:
  - "🛠️ Maintenance & Work Orders" sidebar panel with KPI metric cards, status progression actions, vendor assignment, and new ticket form.
  - 1-click "🛠️ Create Work Order" dispatch button inside the active session resident card.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.36.0 plan specification and `docs/PROGRESS.md` initialization
- [x] Task 2: Database schema, table creation, default seed data, and CRUD operations for `work_orders` in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 3: Context grounding engine integration for open maintenance work orders in `api/tenant_context.py` + unit tests in `tests/test_tenant_context.py`
- [x] Task 4: Pydantic request/response schemas in `api/pydantic_models.py` + unit tests in `tests/test_models.py`
- [x] Task 5: FastAPI endpoints for work orders, metrics, and session conversion in `api/main.py` + route tests in `tests/test_api_routes.py`
- [x] Task 6: Streamlit client API helpers in `app/api_utils.py` + unit tests in `tests/test_app_api_utils.py`
- [x] Task 7: Streamlit UI components in `app/sidebar.py` (session work order conversion & "🛠️ Maintenance & Work Orders" board) + UI tests in `tests/test_app_ui.py`
- [x] Task 8: Documentation updates (`docs/API.md`, `README.md`) and version bump to `0.36.0` (`pyproject.toml`, `api/settings.py`)
- [x] Task 9: Final verification gate (`pytest` >= 80% coverage, `ruff check`, `mypy`), progress record completion, and draft PR delivery

## v0.37.0 plan — Resident Billing, Rent Ledgers, Invoices & Payment Operations Engine ✅ COMPLETED

Empower property operators and residents with a complete financial ledger, billing, and payment operations engine. Enable tracking of charges (rent, security deposits, late fees, utilities, pet rent, parking, maintenance) and payments (ACH, credit/debit, check, portal) with balance reconciliation; ground LLM chat responses with real-time financial statements and overdue charge breakdowns; auto-populate financial macro variables (`{last_payment_date}`, `{last_payment_amount}`, `{overdue_balance}`, `{payment_reference}`); provide automated financial webhook triggers (`billing.payment_received`, `billing.charge_posted`, `billing.late_fee_assessed`, `billing.overdue_escalated`); and deliver a dedicated "💰 Billing & Rent Ledgers" dashboard in Streamlit with 1-click resident payment recording and charge posting.

### Objective & Expected Outcome
Equip the customer support platform to answer billing disputes, provide real-time ledger statements, verify payment receipts, assess late fees, and record resident payments directly from support conversations. This resolves the second-most frequent operational support workload in property management after maintenance, with zero third-party dependencies and 100% local-first reliability.

### Scope & Objectives
- **Database Schema & Persistence (`api/db_utils.py`)**:
  - SQLite table `billing_transactions`:
    - `id TEXT PRIMARY KEY` (`tx_` prefix)
    - `tenant_id TEXT NOT NULL REFERENCES tenants(id)`
    - `unit_id TEXT NOT NULL REFERENCES units(id)`
    - `session_id TEXT` (optional link to originating chat session)
    - `transaction_type TEXT NOT NULL` (`rent`, `security_deposit`, `late_fee`, `utility`, `parking_fee`, `pet_rent`, `maintenance_charge`, `payment`, `credit_refund`)
    - `amount REAL NOT NULL` (positive for charges, positive magnitude for payments/credits)
    - `status TEXT NOT NULL DEFAULT 'posted'` (`posted`, `pending`, `paid`, `overdue`, `waived`, `refunded`)
    - `due_date TEXT` (YYYY-MM-DD)
    - `paid_at TEXT` (ISO timestamp when payment was recorded)
    - `payment_method TEXT` (`ach`, `credit_card`, `debit_card`, `check`, `money_order`, `online_portal`)
    - `reference_number TEXT` (transaction receipt or check number)
    - `description TEXT NOT NULL`
    - `notes TEXT DEFAULT ''`
    - `created_at TEXT NOT NULL`
    - `updated_at TEXT NOT NULL`
  - Pre-seeded default ledger transactions for existing test units/tenants (`unit_101`, `unit_204`, etc.).
  - Database operations:
    - `create_billing_transaction()`
    - `get_billing_transaction()`
    - `list_billing_transactions()` (filters: `tenant_id`, `unit_id`, `transaction_type`, `status`, `start_date`, `end_date`)
    - `update_billing_transaction()`
    - `delete_billing_transaction()`
    - `record_tenant_payment()`: atomic transaction recording payment, auto-reconciling tenant `balance_due`, marking matching overdue charges paid
    - `get_tenant_ledger_summary()`: computes total billed, total paid, current balance, overdue amount, transaction count
    - `get_billing_summary_metrics()`: portfolio metrics (total billed, total collected, collection rate %, total outstanding, overdue accounts count)
- **RAG Context Grounding & Macro Engine Integration (`api/tenant_context.py` & `api/macros.py`)**:
  - Extend `build_tenant_rag_context()` to query active financial balances, overdue charges, and last payment details.
  - Inject a structured `[RESIDENT BILLING & PAYMENT LEDGER]` block into prompt contexts so the assistant can answer balance inquiries ("How much do I owe?", "Did my rent payment go through?").
  - Auto-resolve macro variables: `{last_payment_date}`, `{last_payment_amount}`, `{overdue_balance}`, `{payment_reference}`.
- **Webhooks & Financial Alerting (`api/webhooks.py`, `api/db_utils.py`)**:
  - Support `billing.payment_received`, `billing.charge_posted`, `billing.late_fee_assessed`, and `billing.overdue_escalated`.
- **Pydantic Validation Models (`api/pydantic_models.py`)**:
  - Request/response schemas for transactions, payments, ledger summaries, filters, and portfolio metrics.
- **FastAPI Endpoints (`api/main.py`)**:
  - `POST /billing/transactions`: post a new charge or transaction
  - `GET /billing/transactions`: list transactions with filters
  - `GET /billing/metrics`: portfolio billing & collection metrics
  - `GET /billing/transactions/{id}`: get transaction by ID
  - `PATCH /billing/transactions/{id}`: update transaction status or details
  - `DELETE /billing/transactions/{id}`: void/delete transaction
  - `POST /tenants/{id}/payments`: record a resident payment with automatic balance reconciliation
  - `GET /tenants/{id}/ledger`: retrieve resident ledger statement with running balance
  - `POST /sessions/{id}/record-payment`: 1-click recording of a payment from active support session
- **Streamlit Client Helpers (`app/api_utils.py`)**:
  - Typed helper functions forwarding `X-API-Key` headers for all billing and ledger endpoints.
- **Streamlit UI Components (`app/sidebar.py`)**:
  - "💰 Billing & Rent Ledgers" sidebar panel with portfolio KPI cards, searchable ledger browser with 1-click status transitions (`Mark Paid`, `Waive`, `Void`), charge posting form, and payment recording form.
  - 1-click "💳 Record Payment" widget directly inside the active session resident card.

### Acceptance Criteria
1. `billing_transactions` SQLite table is created, pre-seeded with defaults, and supported with full CRUD, filtering, ledger summaries, and portfolio metrics in `api/db_utils.py`.
2. `api/tenant_context.py` augments grounding prompt context with `[RESIDENT BILLING & PAYMENT LEDGER]` and auto-resolves billing macro variables.
3. Webhook events `billing.payment_received`, `billing.charge_posted`, `billing.late_fee_assessed`, and `billing.overdue_escalated` trigger correctly on transaction events.
4. Pydantic schemas in `api/pydantic_models.py` validate transaction creation, payments, ledger queries, and summary responses.
5. FastAPI endpoints `/billing/*`, `/tenants/{id}/payments`, `/tenants/{id}/ledger`, and `/sessions/{id}/record-payment` are wired and tested.
6. Client helpers in `app/api_utils.py` provide typed methods with `X-API-Key` forwarding and resilient error handling.
7. Streamlit UI in `app/sidebar.py` provides the 1-click payment recording widget in session card and the "💰 Billing & Rent Ledgers" management panel.
8. Documentation (`README.md`, `docs/API.md`, `ROADMAP.md`, `docs/PROGRESS.md`) and version bump to `0.37.0` (`pyproject.toml`, `api/settings.py`) are complete.
9. Full verification suite (`pytest` with >= 80% coverage, `ruff check`, `mypy`) passes with zero regressions.

### Validation Plan
- Unit tests in `tests/test_db_utils.py` covering transactions CRUD, payment reconciliation, balance math, and portfolio metrics.
- Unit tests in `tests/test_tenant_context.py` covering billing prompt injection and macro resolution.
- Unit tests in `tests/test_models.py` covering Pydantic models.
- Route tests in `tests/test_api_routes.py` covering all billing endpoints.
- Client tests in `tests/test_app_api_utils.py` covering billing API methods.
- UI tests in `tests/test_app_ui.py` covering the billing sidebar panel and session payment widget.
- Full verification suite: `python -m pytest`, `python -m ruff check api/ app/ tests/ scripts/`, `python -m mypy api/ app/ scripts/`.

### Exclusions
- Third-party payment gateway integration (Stripe, Plaid, Authorize.net) — financial records and reconciliation are local-first.
- Automated banking ACH clearinghouse transmissions.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.37.0 plan specification and `docs/PROGRESS.md` initialization
- [x] Task 2: Database schema, table creation, default seed data, and CRUD operations for `billing_transactions` in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 3: Payment recording and tenant balance reconciliation logic in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 4: Context grounding engine integration for billing & ledgers in `api/tenant_context.py` + unit tests in `tests/test_tenant_context.py`
- [x] Task 5: Pydantic request/response schemas in `api/pydantic_models.py` + unit tests in `tests/test_models.py`
- [x] Task 6: FastAPI endpoints for billing transactions, ledger statements, and session payment recording in `api/main.py` + route tests in `tests/test_api_routes.py`
- [x] Task 7: Streamlit client API helpers in `app/api_utils.py` + unit tests in `tests/test_app_api_utils.py`
- [x] Task 8: Streamlit UI components in `app/sidebar.py` (session payment recording & "💰 Billing & Rent Ledgers" panel) + UI tests in `tests/test_app_ui.py`
- [x] Task 9: Documentation updates (`docs/API.md`, `README.md`) and version bump to `0.37.0` (`pyproject.toml`, `api/settings.py`)
- [x] Task 10: Final verification gate (`pytest` >= 80% coverage, `ruff check`, `mypy`), progress record completion, and draft PR delivery

## v0.38.0 plan — Lease Renewal Offers, Addenda, Digital Agreements & E-Sign Engine ✅ COMPLETED

Empower property operators and residents with a complete digital lease renewal lifecycle, addenda generator, and agreement execution engine. Enable tracking of renewal offers with customizable term lengths (6, 12, 18, 24 months, month-to-month), proposed rent, rent changes, concession discounts, security deposit adjustments, renewal deadlines, and status progression (`draft`, `offered`, `negotiating`, `accepted`, `signed`, `declined`, `expired`); support simulated electronic signatures (`signature_name`, `signature_ip`, `signed_at`) with automatic tenant lease date updates; generate structured Markdown lease renewal contracts with 1-click publishing directly into the RAG document store (`document_store` / `document_sources` + Chroma vector store); ground active support sessions with live renewal offers and pending addenda (`[LEASE RENEWAL OFFERS & AGREEMENTS]`); auto-populate renewal macro variables (`{renewal_proposed_rent}`, `{renewal_term_months}`, `{renewal_status}`, `{renewal_expires_at}`); provide automated real-time leasing webhook alerts (`lease_renewal.offered`, `lease_renewal.accepted`, `lease_renewal.signed`, `lease_renewal.declined`); and deliver a dedicated "📝 Lease Renewals & Documents" dashboard in Streamlit with 1-click resident renewal offer creation from active support sessions.

### Objective & Expected Outcome
Equip the customer support platform to answer lease expiration and renewal inquiries ("When does my lease expire?", "Can I renew for 12 months?", "What is my renewal rate?"), generate renewal contracts with custom concessions, record simulated digital signatures, update resident lease terms automatically, and publish binding lease addenda into the RAG knowledge base. This closes the third primary customer service pillar in property management (after maintenance and billing), operating 100% locally with zero external dependencies.

### Scope & Objectives
- **Database Schema & Persistence (`api/db_utils.py`)**:
  - SQLite table `lease_renewals`:
    - `id TEXT PRIMARY KEY` (`lr_` prefix)
    - `tenant_id TEXT NOT NULL REFERENCES tenants(id)`
    - `unit_id TEXT NOT NULL REFERENCES units(id)`
    - `session_id TEXT` (optional link to originating chat session)
    - `current_rent REAL NOT NULL`
    - `proposed_rent REAL NOT NULL`
    - `term_months INTEGER NOT NULL DEFAULT 12`
    - `start_date TEXT NOT NULL` (YYYY-MM-DD)
    - `end_date TEXT NOT NULL` (YYYY-MM-DD)
    - `concession_amount REAL NOT NULL DEFAULT 0.0`
    - `concession_notes TEXT DEFAULT ''`
    - `security_deposit_change REAL NOT NULL DEFAULT 0.0`
    - `status TEXT NOT NULL DEFAULT 'offered'` (`draft`, `offered`, `negotiating`, `accepted`, `signed`, `declined`, `expired`)
    - `expires_at TEXT` (YYYY-MM-DD offer expiration deadline)
    - `signature_name TEXT DEFAULT ''`
    - `signature_ip TEXT DEFAULT ''`
    - `signed_at TEXT` (ISO timestamp)
    - `notes TEXT DEFAULT ''`
    - `document_file_id INTEGER DEFAULT NULL` (optional link to published `document_store`)
    - `created_at TEXT NOT NULL`
    - `updated_at TEXT NOT NULL`
  - Pre-seeded default renewal records for existing test tenants (`tenant_sarah`, `tenant_marcus`, etc.).
  - Database operations in `api/db_utils.py`:
    - `create_lease_renewal()`
    - `get_lease_renewal()`
    - `list_lease_renewals()` (filters: `tenant_id`, `unit_id`, `status`)
    - `update_lease_renewal()`
    - `delete_lease_renewal()`
    - `sign_lease_renewal()`: records simulated e-signature, transitions status to `signed`, updates `tenants.lease_start`, `tenants.lease_end`, and `tenants.monthly_rent` automatically.
    - `get_tenant_lease_renewals()`: fetches renewals for a specific tenant.
    - `get_lease_renewal_summary_metrics()`: portfolio metrics (total offers, pending/offered, signed, renewal rate %, average rent increase %).
- **Lease Document Generator & Knowledge Base Integration (`api/lease_renewals.py`)**:
  - `generate_lease_renewal_markdown(renewal_id: str) -> str`: synthesizes a legally structured, human-readable Markdown lease renewal agreement and addendum with resident names, unit address, terms, rent schedule, concessions, and execution signature block.
  - `publish_lease_renewal_document(renewal_id: str, collection: str = 'default') -> dict`: saves agreement Markdown into `document_store` and `document_sources`, indexes into Chroma vector store, and links `document_file_id`.
- **RAG Context Grounding & Macro Engine Integration (`api/tenant_context.py` & `api/macros.py`)**:
  - Extend `build_tenant_rag_context()` to query active/pending lease renewals.
  - Inject a structured `[LEASE RENEWAL OFFERS & AGREEMENTS]` block into prompt contexts so the assistant can answer renewal inquiries accurately.
  - Auto-resolve macro variables: `{renewal_proposed_rent}`, `{renewal_term_months}`, `{renewal_status}`, `{renewal_expires_at}`, `{renewal_start_date}`, `{renewal_end_date}`.
- **Webhooks & Leasing Alerting (`api/webhooks.py`, `api/db_utils.py`)**:
  - Support `lease_renewal.offered`, `lease_renewal.accepted`, `lease_renewal.signed`, and `lease_renewal.declined`.
- **Pydantic Validation Models (`api/pydantic_models.py`)**:
  - Request/response schemas for renewal creation, updates, digital signing, filters, and portfolio metrics.
- **FastAPI Endpoints (`api/main.py`)**:
  - `POST /lease-renewals`: create a renewal offer
  - `GET /lease-renewals`: list renewal offers with filters
  - `GET /lease-renewals/metrics`: portfolio renewal metrics
  - `GET /lease-renewals/{id}`: get renewal by ID
  - `PATCH /lease-renewals/{id}`: update renewal details or status
  - `DELETE /lease-renewals/{id}`: delete/cancel renewal offer
  - `POST /lease-renewals/{id}/sign`: digitally sign agreement and update tenant lease records
  - `POST /lease-renewals/{id}/publish-document`: generate Markdown agreement and publish to RAG document store
  - `POST /sessions/{id}/create-lease-renewal`: 1-click renewal offer creation from active support session
  - `GET /tenants/{id}/lease-renewals`: retrieve renewal offers for a tenant
- **Streamlit Client Helpers (`app/api_utils.py`)**:
  - Typed helper functions forwarding `X-API-Key` headers for all lease renewal endpoints.
- **Streamlit UI Components (`app/sidebar.py`)**:
  - "📝 Lease Renewals & Documents" sidebar panel with portfolio renewal KPI cards, searchable agreement table with 1-click status transitions (`Offer`, `Sign / Execute`, `Decline`), digital signing form, and renewal offer generator.
  - 1-click "📄 Generate Renewal Offer" widget directly inside the active session resident card.

### Acceptance Criteria
1. `lease_renewals` SQLite table is created, pre-seeded with defaults, and supported with full CRUD, filtering, signing, and portfolio metrics in `api/db_utils.py`.
2. `sign_lease_renewal()` records digital signature and automatically updates tenant's `lease_start`, `lease_end`, and `monthly_rent` in `tenants`.
3. `api/lease_renewals.py` synthesizes structured Markdown renewal agreements and publishes them into `document_store` and Chroma.
4. `api/tenant_context.py` augments grounding prompt context with `[LEASE RENEWAL OFFERS & AGREEMENTS]` and auto-resolves renewal macro variables.
5. Webhook events `lease_renewal.offered`, `lease_renewal.accepted`, `lease_renewal.signed`, and `lease_renewal.declined` trigger correctly on renewal events.
6. Pydantic schemas in `api/pydantic_models.py` validate renewal creation, updates, signing, and summary responses.
7. FastAPI endpoints `/lease-renewals/*`, `/sessions/{id}/create-lease-renewal`, and `/tenants/{id}/lease-renewals` are wired and tested.
8. Client helpers in `app/api_utils.py` provide typed methods with `X-API-Key` forwarding and resilient error handling.
9. Streamlit UI in `app/sidebar.py` provides the 1-click renewal offer generator in session card and the "📝 Lease Renewals & Documents" management panel.
10. Documentation (`README.md`, `docs/API.md`, `ROADMAP.md`, `docs/PROGRESS.md`) and version bump to `0.38.0` (`pyproject.toml`, `api/settings.py`) are complete.
11. Full verification suite (`pytest` with >= 80% coverage, `ruff check`, `mypy`) passes with zero regressions.

### Validation Plan
- Unit tests in `tests/test_db_utils.py` covering renewal CRUD, signing transition, tenant term updates, and portfolio metrics.
- Unit tests in `tests/test_lease_renewals.py` covering agreement Markdown generation and RAG publication.
- Unit tests in `tests/test_tenant_context.py` covering renewal prompt grounding injection and macro resolution.
- Unit tests in `tests/test_models.py` covering Pydantic models.
- Route tests in `tests/test_api_routes.py` covering all lease renewal endpoints.
- Client tests in `tests/test_app_api_utils.py` covering lease renewal API methods.
- UI tests in `tests/test_app_ui.py` covering the lease renewals sidebar panel and session offer widget.
- Full verification suite: `python -m pytest`, `python -m ruff check api/ app/ tests/ scripts/`, `python -m mypy api/ app/ scripts/`.

### Exclusions
- Integration with external DocuSign, HelloSign, or Adobe Sign APIs — digital signing simulation is local-first.
- Automated notary public or court filing workflows.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.38.0 plan specification and `docs/PROGRESS.md` initialization
- [x] Task 2: Database schema, table creation, default seed data, and CRUD operations for `lease_renewals` in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 3: Digital signing and tenant lease update logic in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 4: Agreement Markdown synthesis and RAG document publishing in `api/lease_renewals.py` + unit tests in `tests/test_lease_renewals.py`
- [x] Task 5: Context grounding engine integration for lease renewals in `api/tenant_context.py` + unit tests in `tests/test_tenant_context.py`
- [x] Task 6: Pydantic request/response schemas in `api/pydantic_models.py` + unit tests in `tests/test_models.py`
- [x] Task 7: FastAPI endpoints for lease renewals, signing, and session offer creation in `api/main.py` + route tests in `tests/test_api_routes.py`
- [x] Task 8: Streamlit client API helpers in `app/api_utils.py` + unit tests in `tests/test_app_api_utils.py`
- [x] Task 9: Streamlit UI components in `app/sidebar.py` (session renewal offer widget & "📝 Lease Renewals & Documents" panel) + UI tests in `tests/test_app_ui.py`
- [x] Task 10: Documentation updates (`docs/API.md`, `README.md`) and version bump to `0.38.0` (`pyproject.toml`, `api/settings.py`)
- [x] Task 11: Final verification gate (`pytest` >= 80% coverage, `ruff check`, `mypy`), progress record completion, and draft PR delivery

## v0.39.0 plan — Resident Move-In/Move-Out Inspections, Turnover Punchlists & Security Deposit Accounting Engine ✅ COMPLETED

Empower property operators and residents with a complete digital move-in, move-out, and turnover inspection engine, itemized punchlist deficiency tracking, maintenance work order dispatch integration, and security deposit deduction and refund accounting. Enable tracking of unit inspections with configurable inspection types (`move_in`, `move_out`, `routine`, `annual`, `pre_move_out`), scheduled and completed dates, inspector attribution, overall condition rating (`excellent`, `good`, `fair`, `poor`, `damaged`), room-by-room itemized checklists (condition, notes, estimated repair cost, action required), key and access device return tracking (`pending`, `returned`, `missing_keys`, `not_applicable`), and automated security deposit settlement calculation; support direct conversion of punchlist deficiencies into maintenance work orders (`work_orders`); generate structured Markdown inspection condition & deposit settlement reports with 1-click publishing into the RAG knowledge base (`document_store` / `document_sources` + Chroma vector store); ground active support sessions with live inspection and deposit settlement status (`[RESIDENT INSPECTIONS, MOVE-IN/OUT & DEPOSIT SETTLEMENT]`); auto-populate inspection macro variables (`{inspection_type}`, `{inspection_scheduled_date}`, `{inspection_status}`, `{inspection_deposit_deductions}`, `{inspection_deposit_refund}`, `{key_return_status}`); provide real-time leasing & turnover webhook alerts (`inspection.scheduled`, `inspection.completed`, `inspection.deposit_deductions_assessed`, `inspection.keys_returned`); and deliver a dedicated "📋 Move-In/Out & Inspections" dashboard in Streamlit with 1-click resident inspection scheduling from active support sessions.

### Objective & Expected Outcome
Equip the customer support platform to handle all move-in and move-out inquiries ("When is my move-out inspection?", "What was noted on my move-in report?", "Why was $150 deducted from my deposit?", "How do I return keys?"), track turnover condition items, bridge punchlist repair needs to maintenance work orders, calculate deposit refunds deterministically, and publish inspection records into RAG knowledge stores. This completes the essential move-in/move-out lifecycle in property management customer support, running 100% locally with zero external dependencies.

### Scope & Objectives
- **Database Schema & Persistence (`api/db_utils.py`)**:
  - SQLite table `inspections`:
    - `id TEXT PRIMARY KEY` (`insp_` prefix)
    - `tenant_id TEXT NOT NULL REFERENCES tenants(id)`
    - `unit_id TEXT NOT NULL REFERENCES units(id)`
    - `session_id TEXT` (optional link to originating chat session)
    - `inspection_type TEXT NOT NULL` (`move_in`, `move_out`, `routine`, `annual`, `pre_move_out`)
    - `scheduled_date TEXT NOT NULL` (YYYY-MM-DD)
    - `completed_date TEXT` (YYYY-MM-DD or ISO timestamp)
    - `inspector_name TEXT NOT NULL`
    - `status TEXT NOT NULL DEFAULT 'scheduled'` (`scheduled`, `in_progress`, `completed`, `cancelled`)
    - `overall_condition TEXT NOT NULL DEFAULT 'good'` (`excellent`, `good`, `fair`, `poor`, `damaged`)
    - `items_json TEXT NOT NULL DEFAULT '[]'` (JSON array of inspection checklist items: room, item_name, condition, notes, photo_count, action_needed, estimated_cost)
    - `deposit_deduction_total REAL NOT NULL DEFAULT 0.0`
    - `deposit_refund_amount REAL NOT NULL DEFAULT 0.0`
    - `key_return_status TEXT NOT NULL DEFAULT 'pending'` (`pending`, `returned`, `missing_keys`, `not_applicable`)
    - `notes TEXT DEFAULT ''`
    - `document_file_id INTEGER DEFAULT NULL` (optional link to published `document_store`)
    - `created_at TEXT NOT NULL`
    - `updated_at TEXT NOT NULL`
  - Pre-seeded default inspection records for sample test tenants (`tenant_sarah`, `tenant_marcus`, etc.).
  - Database operations in `api/db_utils.py`:
    - `create_inspection()`
    - `get_inspection()`
    - `list_inspections()` (filters: `tenant_id`, `unit_id`, `inspection_type`, `status`)
    - `update_inspection()`
    - `delete_inspection()`
    - `complete_inspection()`: computes deduction totals and refund amount, updates status to `completed`.
    - `convert_inspection_item_to_work_order()`: bridges punchlist item directly into a new maintenance work order.
    - `get_tenant_inspections()`: fetches inspections for a specific tenant.
    - `get_unit_inspections()`: fetches inspections for a specific unit.
    - `get_inspection_summary_metrics()`: portfolio metrics (total inspections, scheduled, completed, move-in vs move-out, total deductions assessed, average condition).
- **Inspection Report Generator & RAG Publication (`api/inspections.py`)**:
  - `generate_inspection_report_markdown(inspection_id: str) -> str`: synthesizes a comprehensive, human-readable Markdown condition report and deposit settlement statement.
  - `publish_inspection_document(inspection_id: str, collection: str = 'default') -> dict`: saves inspection Markdown into `document_store` and `document_sources`, indexes into Chroma vector store, and links `document_file_id`.
- **RAG Context Grounding & Macro Engine Integration (`api/tenant_context.py` & `api/macros.py`)**:
  - Extend `build_tenant_rag_context()` with `[RESIDENT INSPECTIONS, MOVE-IN/OUT & DEPOSIT SETTLEMENT]`.
  - Auto-resolve macro variables: `{inspection_type}`, `{inspection_scheduled_date}`, `{inspection_status}`, `{inspection_deposit_deductions}`, `{inspection_deposit_refund}`, `{key_return_status}`.
- **Webhooks & Leasing Alerting (`api/webhooks.py`, `api/db_utils.py`)**:
  - Support `inspection.scheduled`, `inspection.completed`, `inspection.deposit_deductions_assessed`, and `inspection.keys_returned`.
- **Pydantic Validation Models (`api/pydantic_models.py`)**:
  - Request/response schemas for inspection creation, checklist items, updates, completion, work order dispatch, filters, and portfolio metrics.
- **FastAPI Endpoints (`api/main.py`)**:
  - `POST /inspections`: schedule a new inspection
  - `GET /inspections`: list inspections with filters
  - `GET /inspections/metrics`: portfolio turnover & inspection metrics
  - `GET /inspections/{id}`: get inspection details
  - `PATCH /inspections/{id}`: update inspection
  - `DELETE /inspections/{id}`: cancel/delete inspection
  - `POST /inspections/{id}/complete`: finalize inspection and calculate deposit settlement
  - `POST /inspections/{id}/convert-to-work-order`: create maintenance work order from punchlist item
  - `POST /inspections/{id}/publish-document`: generate Markdown report and publish to RAG document store
  - `POST /sessions/{id}/create-inspection`: 1-click inspection creation from active chat session
  - `GET /tenants/{id}/inspections`: list inspections for tenant
  - `GET /units/{id}/inspections`: list inspections for unit
- **Streamlit Client Helpers (`app/api_utils.py`)**:
  - Typed helper functions forwarding `X-API-Key` headers for all inspection endpoints.
- **Streamlit UI Components (`app/sidebar.py`)**:
  - "📋 Move-In/Out & Inspections" sidebar panel with turnover KPI cards, searchable inspection table with 1-click status actions (`Start`, `Complete`, `Delete`), itemized checklist viewer, report generator, and punchlist-to-work-order dispatch.
  - 1-click "📋 Schedule Move-In/Out Inspection" widget inside the active session resident card.

### Acceptance Criteria
1. `inspections` SQLite table is created, pre-seeded with defaults, and supported with full CRUD, filtering, completion, and portfolio metrics in `api/db_utils.py`.
2. `complete_inspection()` calculates total itemized deposit deductions, net deposit refund, and records completion timestamp.
3. `convert_inspection_item_to_work_order()` converts an inspection deficiency item into an active maintenance work order in `work_orders`.
4. `api/inspections.py` synthesizes structured Markdown inspection condition & deposit reports and publishes them into `document_store` and Chroma.
5. `api/tenant_context.py` augments grounding prompt context with `[RESIDENT INSPECTIONS, MOVE-IN/OUT & DEPOSIT SETTLEMENT]` and auto-resolves inspection macro variables.
6. Webhook events `inspection.scheduled`, `inspection.completed`, `inspection.deposit_deductions_assessed`, and `inspection.keys_returned` trigger correctly on inspection events.
7. Pydantic schemas in `api/pydantic_models.py` validate inspection creation, items, updates, completion, and summary responses.
8. FastAPI endpoints `/inspections/*`, `/sessions/{id}/create-inspection`, `/tenants/{id}/inspections`, and `/units/{id}/inspections` are wired and tested.
9. Client helpers in `app/api_utils.py` provide typed methods with `X-API-Key` forwarding and resilient error handling.
10. Streamlit UI in `app/sidebar.py` provides the 1-click inspection scheduling widget in session card and the "📋 Move-In/Out & Inspections" management panel.
11. Documentation (`README.md`, `docs/API.md`, `ROADMAP.md`, `docs/PROGRESS.md`) and version bump to `0.39.0` (`pyproject.toml`, `api/settings.py`) are complete.
12. All local CI-parity checks and remote CI workflow runs pass 100%.

### Validation Plan
- Unit tests in `tests/test_db_utils.py` covering inspections CRUD, item validation, deposit calculation, work order conversion, and portfolio metrics.
- Unit tests in `tests/test_inspections.py` covering inspection report Markdown generation and RAG publication.
- Unit tests in `tests/test_tenant_context.py` covering inspection prompt grounding injection and macro resolution.
- Unit tests in `tests/test_models.py` covering Pydantic models.
- Route tests in `tests/test_api_routes.py` covering all inspection endpoints.
- Client tests in `tests/test_app_api_utils.py` covering inspection API methods.
- UI tests in `tests/test_app_ui.py` covering the inspections sidebar panel and session inspection widget.
- Full verification suite: `python -m pytest`, `python -m ruff check api/ app/ tests/ scripts/`, `python -m mypy api/ app/ scripts/`.

### Exclusions
- External digital camera / smart lock hardware integration — photo counts and key states are recorded digitally in local SQLite records.
- Formal court eviction legal filings.

### Granular Task Breakdown
- [x] Task 1: `ROADMAP.md` v0.39.0 plan specification and `docs/PROGRESS.md` initialization
- [x] Task 2: Database schema, table creation, default seed data, and CRUD operations for `inspections` in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 3: Inspection completion, deposit deduction accounting, and punchlist-to-work-order conversion in `api/db_utils.py` + unit tests in `tests/test_db_utils.py`
- [x] Task 4: Inspection report Markdown synthesis and RAG document publishing in `api/inspections.py` + unit tests in `tests/test_inspections.py`
- [x] Task 5: Context grounding engine integration for inspections in `api/tenant_context.py` + unit tests in `tests/test_tenant_context.py`
- [x] Task 6: Pydantic request/response schemas in `api/pydantic_models.py` + unit tests in `tests/test_models.py`
- [x] Task 7: FastAPI endpoints for inspections, completion, work order dispatch, and session linking in `api/main.py` + route tests in `tests/test_api_routes.py`
- [x] Task 8: Streamlit client API helpers in `app/api_utils.py` + unit tests in `tests/test_app_api_utils.py`
- [x] Task 9: Streamlit UI components in `app/sidebar.py` (session inspection widget & "📋 Move-In/Out & Inspections" panel) + UI tests in `tests/test_app_ui.py`
- [x] Task 10: Documentation updates (`docs/API.md`, `README.md`) and version bump to `0.39.0` (`pyproject.toml`, `api/settings.py`)
- [x] Task 11: Final verification gate (`pytest` >= 80% coverage, `ruff check`, `mypy`), progress record completion, and draft PR delivery

## v0.40.0 plan — Maintenance Vendor Directory, Work Order Vendor Dispatch & Vendor Performance Metrics ✅ COMPLETED

Give property operators a local vendor/contractor directory and let support agents dispatch maintenance work orders (v0.36.0) to a vendor, record the agreed and final cost, rate the completed job, and see per-vendor performance metrics.

### Objective & Demonstrable End-to-End Outcome
Via the API (and Streamlit client helpers) an operator can register a plumbing vendor, dispatch an open work order to that vendor (work order moves to `scheduled`, `assigned_to` is set to the vendor name), complete the dispatch with a final cost and 1-5 rating (work order moves to `completed`, `actual_cost` recorded), and read vendor metrics (jobs, completion rate, average rating, total spend). Webhooks `vendor.dispatched` and `vendor.job_completed` fire on those events. Runs 100% locally on SQLite with no new dependencies.

### Scope
- `api/vendors.py` (new module; self-contained so existing `db_utils` and work-order models are not modified):
  - SQLite tables `vendors` (`vnd_` ids; name, trade, contact, email, phone, hourly_rate, status `active|inactive|blacklisted`, notes) and `vendor_dispatches` (`vdp_` ids; vendor_id, work_order_id, status `dispatched|completed|cancelled`, agreed_cost, final_cost, rating, feedback, timestamps), plus pre-seeded sample vendors.
  - Validation/normalization helpers, CRUD (`create_vendor`, `get_vendor`, `list_vendors`, `update_vendor`, `delete_vendor`).
  - `dispatch_vendor()`, `complete_dispatch()`, `list_dispatches()`, `get_vendor_summary_metrics()`.
- `api/db_utils.py`: register webhook events `vendor.dispatched`, `vendor.job_completed`.
- `api/pydantic_models.py`: request/response schemas.
- `api/main.py`: `/vendors` CRUD, `/vendors/metrics`, `/work-orders/{id}/dispatch-vendor`, `/vendor-dispatches/{id}/complete`, `/vendors/{id}/dispatches`.
- `app/api_utils.py`: typed client helpers forwarding `X-API-Key`.
- Docs: `docs/API.md`, `README.md`, `docs/PROGRESS.md`; version bump to `0.40.0`.

### Acceptance Criteria
1. `vendors` and `vendor_dispatches` tables are created idempotently, seeded with sample vendors, and vendor CRUD with filters/validation works.
2. `dispatch_vendor()` rejects unknown/inactive vendors, unknown/closed work orders, and duplicate active dispatches; on success it sets `assigned_to` and moves a `submitted` work order to `scheduled`.
3. `complete_dispatch()` records final cost and rating (1-5), completes the work order with `actual_cost`, and rejects double completion.
4. `get_vendor_summary_metrics()` reports vendor counts, dispatch counts, completion rate, average rating and total spend, overall and per vendor.
5. Webhook events `vendor.dispatched` and `vendor.job_completed` are accepted by webhook registration and fired by the routes.
6. Pydantic schemas validate vendor/dispatch payloads (including rating bounds).
7. FastAPI endpoints are wired and covered by a route lifecycle test.
8. Client helpers in `app/api_utils.py` are typed, forward `X-API-Key` and handle errors resiliently.
9. Documentation, roadmap, progress record and version bump (`0.40.0`) are complete.
10. All local CI-parity checks and remote CI workflow runs pass 100%.

### Validation & CI Plan
`python -m pytest` (coverage >= 80%), `python -m ruff check api/ app/ tests/ scripts/`, `python -m mypy api/ app/ scripts/`, secret scan grep from `.github/workflows/ci.yml`; real end-to-end run of the API (uvicorn + HTTP requests) for the dispatch lifecycle; remote CI (`test` and `e2e` jobs) green on the phase branch.

### Exclusions
- Streamlit sidebar vendor panel, vendor macro variables, RAG grounding of vendor data, vendor invoices/payments (deferred to a later phase: UI-heavy or require billing integration).
- External vendor portals, email/SMS notification to vendors.

### Granular Task Breakdown
- [x] Task 1: ROADMAP v0.40.0 plan and `docs/PROGRESS.md` re-initialization
- [x] Task 2: `api/vendors.py` constants, table schema, bootstrap and seeds + tests
- [x] Task 3: Vendor validation helpers + create/get vendor + tests
- [x] Task 4: list/update/delete vendor + tests
- [x] Task 5: dispatch_vendor + tests
- [x] Task 6: complete_dispatch, list_dispatches + tests
- [x] Task 7: vendor summary metrics + tests
- [x] Task 8: webhook events registration + test
- [x] Task 9: Pydantic models + tests
- [x] Task 10: FastAPI routes + route lifecycle test
- [x] Task 11: client helpers + tests
- [x] Task 12: docs, version bump
- [x] Task 13: final verification, e2e run, remote CI green, draft PR

## v0.41.0 plan — Maintenance Vendor Operations Board, Work Order Dispatch UI & Grounded Vendor Macro Variables ✅ COMPLETED

Deliver an end-to-end interactive Streamlit operations board for maintenance vendors, 1-click vendor dispatch and job completion directly on work orders, and conversational RAG prompt grounding & macro variable resolution for dispatched maintenance vendors.

### Objective & Demonstrable End-to-End Outcome
Via the Streamlit UI, property operators can:
1. Browse and search maintenance contractors in a dedicated "Vendors & Dispatches" board with trade/status filtering, hourly rates, contact info, and star rating badges.
2. Register a new vendor with validation via a streamlined registration form.
3. Dispatch an active vendor to any open work order directly from the work orders board or session widget with agreed cost and scheduled date.
4. Complete a dispatched work order directly from the UI, recording final cost, 1-5 rating, and feedback.
5. Review vendor performance metrics (completion rates, average ratings, spend) in an interactive dashboard.
Additionally, when residents ask questions in chat (e.g., "Who is coming to fix my heater?"), the conversational grounding engine in pi/tenant_context.py automatically injects assigned vendor name, trade, contact phone, and dispatch status into the LLM prompt, and resolves {vendor_name}, {vendor_trade}, {vendor_phone}, and {vendor_dispatch_status} macro variables.

### Scope
- pi/tenant_context.py:
  - Extend work order prompt grounding in _format_work_orders_lines to include assigned vendor name, trade, phone, and dispatch status when work orders have active vendor dispatches.
  - Extend extract_tenant_macro_variables to extract vendor variables: {vendor_name}, {vendor_trade}, {vendor_phone}, {vendor_hourly_rate}, {vendor_dispatch_status}, {vendor_agreed_cost} from active work orders.
- pp/sidebar.py:
  - Add "Vendors & Dispatches" view options to _render_maintenance_board() (Directory, Register Vendor, Performance KPIs).
  - Add inline vendor dispatch controls (_render_work_order_vendor_dispatch) on open work orders: vendor selector filtered by trade, agreed cost, scheduled date, and 1-click dispatch.
  - Add inline dispatch completion controls on dispatched work orders: final cost, 1-5 star rating, feedback notes, and 1-click complete.
  - Add _render_vendors_directory_tab() and _render_register_vendor_tab().
  - Add _render_vendor_performance_tab() displaying KPI cards and per-contractor performance table.
- Tests:
  - Unit tests in 	ests/test_tenant_context.py for vendor grounding in prompt context and macro variable extraction.
  - UI tests in 	ests/test_app_ui.py covering vendor tabs, registration, dispatch, and completion rendering.
- Docs & Version:
  - Update docs/API.md, README.md, docs/PROGRESS.md; bump version to  .41.0.

### Acceptance Criteria
1. When a resident has a work order with an assigned vendor, uild_tenant_rag_context formats the vendor name, trade, and dispatch status in [ACTIVE MAINTENANCE WORK ORDERS].
2. extract_tenant_macro_variables resolves {vendor_name}, {vendor_trade}, {vendor_phone}, and {vendor_dispatch_status} from active work order dispatches.
3. In pp/sidebar.py, _render_maintenance_board() provides tabs for "Work Orders", "Create Order", "Vendors", "Register Vendor", and "Metrics & Costs".
4. The Vendors directory tab renders vendor cards with trade badges, status, hourly rates, contact info, and rating stars.
5. The Register Vendor tab renders form inputs and calls create_vendor_api with feedback on success/failure.
6. Open work orders in _render_work_orders_board_tab offer a 1-click dispatch action to select an active vendor and dispatch via dispatch_vendor_api.
7. Dispatched work orders offer an inline completion action with final cost, rating (1-5), and feedback via complete_vendor_dispatch_api.
8. The vendor metrics tab renders portfolio vendor KPIs (total vendors, dispatches, completion rate, average rating, total spend) and per-vendor summaries.
9. All local CI-parity checks (pytest, 
uff, mypy, secret scan) and remote CI workflow runs pass 100%.

### Validation & CI Plan
python -m pytest (coverage >= 80%), python -m ruff check api/ app/ tests/ scripts/, python -m mypy api/ app/ scripts/; verified UI execution with fake streamlit harness; remote CI (	est and e2e jobs) green on phase/v0.41.0-vendor-operations-ui.

### Exclusions
- Third-party vendor marketplace integrations (Angi, Thumbtack, TaskRabbit).
- SMS gateway dispatching (Twilio) — local simulation only.
- Invoicing and payment payouts (Stripe Connect).

### Granular Task Breakdown
- [x] Task 1: Update ROADMAP.md (mark v0.40.0 complete, add v0.41.0 plan) & initialize docs/PROGRESS.md
- [x] Task 2: Grounding engine: vendor dispatch info in prompt context + tests in tests/test_tenant_context.py
- [x] Task 3: Macro variable resolution: vendor variables + tests in tests/test_tenant_context.py
- [x] Task 4: Streamlit UI: vendor directory tab + tests in tests/test_app_ui.py
- [x] Task 5: Streamlit UI: register vendor tab + tests in tests/test_app_ui.py
- [x] Task 6: Streamlit UI: work order inline vendor dispatch & completion + tests in tests/test_app_ui.py
- [x] Task 7: Streamlit UI: vendor performance KPIs tab + tests in tests/test_app_ui.py
- [x] Task 8: Streamlit UI: integrate vendor navigation into maintenance board + tests in tests/test_app_ui.py
- [x] Task 9: Documentation (docs/API.md, README.md) & version bump to 0.41.0
- [x] Task 10: Final verification gate (pytest, ruff, mypy, remote CI green) & Draft PR delivery

## v0.42.0 plan — Resident Package & Parcel Delivery Locker Management Engine ✅ COMPLETED

Give property management staff and residents an automated package intake and secure parcel locker delivery management engine. Operators log incoming carrier deliveries with tracking numbers, locker/storage bay locations, and auto-generated secure pickup PINs. Residents receive webhook alerts (`package.delivered`), retrieve deliveries securely with PIN verification (`package.picked_up`), and support conversations automatically ground active deliveries into prompt context (`[RESIDENT PACKAGES & PARCEL DELIVERIES]`) and macro variables (`{package_carrier}`, `{package_tracking_number}`, `{package_status}`, `{package_pickup_pin}`, `{package_location}`, `{pending_packages_count}`).

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers can:
1. Log package intakes for residents across major carriers (Amazon, UPS, FedEx, USPS, DHL, OnTrac, Other) with tracking number, storage locker location, and 6-digit pickup PIN.
2. View and filter incoming deliveries across carriers and statuses (`delivered`, `picked_up`, `returned`, `expired`).
3. Securely verify resident pickup PINs to release packages and record pickup timestamps.
4. Review locker occupancy and parcel delivery turnaround metrics (total packages, pending pickups, completed pickups, average pickup hours, carrier breakdowns).
5. Ground active resident chat sessions with package delivery status and resolve `{package_*}` macro variables automatically.

### Scope
- `api/packages.py`:
  - SQLite table `packages` (`pkg_` id, `tenant_id`, `unit_id`, `carrier`, `tracking_number`, `pickup_pin`, `location`, `status`, `delivered_at`, `picked_up_at`, `notes`, `created_at`, `updated_at`).
  - Helper functions: `create_package`, `get_package`, `list_packages`, `update_package`, `pickup_package`, `delete_package`, `get_package_summary_metrics`.
- `api/db_utils.py`:
  - Register webhook events `package.delivered` and `package.picked_up`.
- `api/pydantic_models.py`:
  - `PackageCarrier`, `PackageStatus`, `PackageCreateRequest`, `PackageUpdateRequest`, `PackagePickupRequest`, `PackageResponse`, `PackageListResponse`, `PackageMetricsResponse`.
- `api/main.py`:
  - Endpoints: `POST /packages`, `GET /packages`, `GET /packages/metrics`, `GET /packages/{id}`, `PATCH /packages/{id}`, `DELETE /packages/{id}`, `POST /packages/{id}/pickup`, `GET /tenants/{id}/packages`, `POST /sessions/{id}/intake-package`.
- `api/tenant_context.py`:
  - Add `[RESIDENT PACKAGES & PARCEL DELIVERIES]` section to resident prompt context grounding.
  - Resolve macro variables `{package_carrier}`, `{package_tracking_number}`, `{package_status}`, `{package_pickup_pin}`, `{package_location}`, `{pending_packages_count}`.
- `app/api_utils.py`:
  - Typed client helpers for package CRUD, pickup, metrics, and session intake.
- `app/sidebar.py`:
  - Streamlit sidebar expander `📦 Packages & Parcel Lockers` (Deliveries Board, Package Intake Form, Locker & Delivery KPIs).
  - Quick package intake expander on the active session resident card.
- Tests:
  - Unit tests in `tests/test_packages.py`, `tests/test_package_routes.py`, `tests/test_tenant_context.py`, `tests/test_app_api_utils.py`, `tests/test_app_ui.py`.
- Docs & Version:
  - Update `docs/API.md`, `README.md`, `docs/PROGRESS.md`; bump version to `0.42.0` in `pyproject.toml` and `api/settings.py`.

### Acceptance Criteria
1. `packages` SQLite table is created idempotently with proper indices on `tenant_id`, `unit_id`, and `status`.
2. Package intake (`create_package`) validates carrier, generates secure 6-digit PIN if unspecified, sets status to `delivered`, and fires `package.delivered` webhook.
3. Package pickup (`pickup_package`) verifies secure PIN; valid PIN sets status to `picked_up`, records `picked_up_at`, and fires `package.picked_up` webhook; invalid PIN or already picked up package is rejected.
4. Summary metrics calculate total packages, pending count, picked up count, return count, carrier breakdown, and average pickup turnaround hours.
5. Resident prompt context automatically includes `[RESIDENT PACKAGES & PARCEL DELIVERIES]` when deliveries exist.
6. Macro variables `{package_carrier}`, `{package_tracking_number}`, `{package_status}`, `{package_pickup_pin}`, `{package_location}`, `{pending_packages_count}` resolve accurately.
7. Streamlit UI renders Deliveries Board, Package Intake Form, Locker Metrics, and Session Quick Intake widget with full interactive controls.
8. 100% CI parity: local pytest (>=80% coverage), ruff clean, mypy clean, secret scan clean, real E2E API run, and remote GitHub Actions CI green.

### Granular Task Breakdown
- [x] Task 1: Update ROADMAP.md (mark v0.41.0 complete, add v0.42.0 plan) & initialize docs/PROGRESS.md
- [x] Task 2: Package database engine & metrics (`api/packages.py`) + tests in `tests/test_packages.py`
- [x] Task 3: Pydantic models & webhook event registration in `api/pydantic_models.py` and `api/db_utils.py`
- [x] Task 4: FastAPI endpoints in `api/main.py` + route tests in `tests/test_package_routes.py`
- [x] Task 5: Context grounding & macro variable resolution in `api/tenant_context.py` + tests in `tests/test_tenant_context.py`
- [x] Task 6: Streamlit client API helpers in `app/api_utils.py` + unit tests in `tests/test_app_api_utils.py`
- [x] Task 7: Streamlit UI components in `app/sidebar.py` (Package intake, deliveries board, metrics, session card widget) + tests in `tests/test_app_ui.py`
- [x] Task 8: Documentation updates (`docs/API.md`, `README.md`) and version bump to `0.42.0` (`pyproject.toml`, `api/settings.py`)
- [x] Task 9: Final verification gate (`pytest` >= 80% coverage, `ruff`, `mypy`, secret scan, real E2E run) & Draft PR delivery

## v0.43.0 plan — Community Amenity Reservations & Common Area Bookings Engine ✅ COMPLETED

Give property managers, leasing staff, and residents an automated community amenity catalog and conflict-free reservation engine. Operators define amenities (clubhouse, rooftop terrace, BBQ pavilion, guest suites, fitness studio) with capacity limits, operating hours, hourly rates, and deposit requirements. Residents request bookings with time slots, attendee counts, and fee calculations. Conflicting overlapping bookings are strictly prevented. Active resident chat conversations automatically ground reservations into prompt context (`[COMMUNITY AMENITY RESERVATIONS]`) and resolve canned response macros (`{amenity_name}`, `{reservation_start}`, `{reservation_end}`, `{reservation_status}`, `{reservation_fee}`, `{reservation_deposit}`). Webhook events (`amenity_reservation.created`, `amenity_reservation.confirmed`, `amenity_reservation.cancelled`) alert staff in real time.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers can:
1. Browse and configure community amenities with operational parameters: name, category, capacity, hourly rate, deposit, opening hour, closing hour, and rules.
2. Submit amenity reservation requests for residents with automatic conflict checking preventing double-booking of any amenity during overlapping time intervals.
3. Manage reservation lifecycle states: `pending`, `confirmed`, `cancelled`, and `completed`.
4. Review amenity booking KPIs: total reservations, confirmed count, revenue collected, deposits held, utilization rate, and popular amenities.
5. Ground active resident chat sessions with current amenity bookings and resolve `{amenity_*}` and `{reservation_*}` macro variables dynamically.

### Scope
- `api/amenities.py`:
  - SQLite tables `amenities` and `amenity_reservations` with indices on `amenity_id`, `tenant_id`, and `reservation_date`/`time_slot`.
  - Helpers: `create_amenity`, `get_amenity`, `list_amenities`, `update_amenity`, `create_reservation`, `get_reservation`, `list_reservations`, `update_reservation_status`, `check_reservation_conflict`, `get_amenity_summary_metrics`.
- `api/db_utils.py`:
  - Register webhook events `amenity_reservation.created`, `amenity_reservation.confirmed`, `amenity_reservation.cancelled`.
- `api/pydantic_models.py`:
  - `AmenityCategory`, `ReservationStatus`, `AmenityCreateRequest`, `AmenityResponse`, `AmenityListResponse`, `ReservationCreateRequest`, `ReservationUpdateRequest`, `ReservationResponse`, `ReservationListResponse`, `AmenityMetricsResponse`, `SessionCreateReservationRequest`.
- `api/main.py`:
  - Endpoints: `POST /amenities`, `GET /amenities`, `GET /amenities/{id}`, `POST /amenity-reservations`, `GET /amenity-reservations`, `GET /amenity-reservations/{id}`, `PATCH /amenity-reservations/{id}`, `GET /amenity-reservations/metrics`, `GET /tenants/{id}/amenity-reservations`, `POST /sessions/{id}/create-reservation`.
- `api/tenant_context.py`:
  - Ground active session tenant reservations under `[COMMUNITY AMENITY RESERVATIONS]`.
  - Resolve macro variables `{amenity_name}`, `{reservation_start}`, `{reservation_end}`, `{reservation_status}`, `{reservation_fee}`, `{reservation_deposit}`.
- `app/api_utils.py`:
  - Typed client helpers for amenities CRUD, reservations, conflict checking, metrics, and session booking.
- `app/sidebar.py`:
  - Streamlit sidebar expander `🏊 Amenity Reservations & Common Areas` (Reservations Board, Book Amenity Form, Amenity Catalog & Rules, Utilization KPIs).
  - Quick amenity booking expander on the active session resident card.
- Tests:
  - Unit tests in `tests/test_amenities.py`, `tests/test_amenity_routes.py`, `tests/test_tenant_context.py`, `tests/test_app_api_utils.py`, `tests/test_app_ui.py`.
- Docs & Version:
  - Update `docs/API.md`, `README.md`, `docs/PROGRESS.md`; bump version to `0.43.0` in `pyproject.toml` and `api/settings.py`.

### Acceptance Criteria
1. `amenities` and `amenity_reservations` SQLite tables created idempotently with proper indices and pre-seeded default amenities (Clubhouse, Rooftop Terrace, BBQ Pavilion, Guest Suite, Fitness Studio).
2. Reservation creation checks for overlapping bookings for the same amenity and rejects conflicts with HTTP 409 Conflict.
3. Total reservation fees and deposits are calculated automatically based on duration (hours) and amenity rates.
4. Reservation status transitions (`pending` -> `confirmed`, `cancelled`, `completed`) trigger corresponding webhooks (`amenity_reservation.confirmed`, `amenity_reservation.cancelled`).
5. Summary metrics report total reservations, confirmed count, cancelled count, total revenue, held deposits, and per-amenity utilization counts.
6. Active resident chat prompt context automatically injects `[COMMUNITY AMENITY RESERVATIONS]` when bookings exist for active session tenant.
7. Canned macro variables `{amenity_name}`, `{reservation_start}`, `{reservation_end}`, `{reservation_status}`, `{reservation_fee}`, `{reservation_deposit}` resolve accurately.
8. Streamlit UI renders Reservations Board, Book Amenity Form, Amenity Catalog, Utilization Metrics, and Session Quick Booking widget with full interactive controls.
9. 100% CI parity: local pytest (>=80% coverage), ruff clean, mypy clean, secret scan clean, real E2E API run, and remote GitHub Actions CI green.

### Granular Task Breakdown
- [x] Task 1: Update ROADMAP.md & initialize docs/PROGRESS.md with v0.43.0 plan
- [x] Task 2: Amenity & reservation database engine (`api/amenities.py`) + tests in `tests/test_amenities.py`
- [x] Task 3: Pydantic models & webhook event registration in `api/pydantic_models.py` and `api/db_utils.py`
- [x] Task 4: FastAPI endpoints in `api/main.py` + route tests in `tests/test_amenity_routes.py`
- [x] Task 5: Context grounding & macro variable resolution in `api/tenant_context.py` + tests in `tests/test_tenant_context.py`
- [x] Task 6: Streamlit client API helpers in `app/api_utils.py` + unit tests in `tests/test_app_api_utils.py`
- [x] Task 7: Streamlit UI components in `app/sidebar.py` (Reservations board, booking form, catalog, metrics, session widget) + tests in `tests/test_app_ui.py`
- [x] Task 8: Documentation updates (`docs/API.md`, `README.md`) and version bump to `0.43.0` (`pyproject.toml`, `api/settings.py`)
- [x] Task 9: Final verification gate (`pytest` >= 80% coverage, `ruff`, `mypy`, secret scan, real E2E run) & Draft PR delivery

## v0.44.0 plan — Parking Management, Permit Passes & Vehicle Directory Engine ✅ COMPLETED

Give property managers, leasing staff, and residents an automated parking spot directory, resident vehicle registration, visitor parking pass generator, and violation tracking engine. Operators define parking stalls and garages (assigned resident spots, visitor parking, EV charging stations, handicap stalls) with zone allocations, unit assignments, and operational status. Residents register household vehicles with license plate, make, model, color, and permit decal numbers. Staff issue digital visitor parking passes with custom validity windows and security passcodes. Parking violations (unauthorized parking, expired visitor passes, blocking stalls) are recorded with fine tracking and dispute statuses. Active resident chat conversations automatically ground assigned spots, vehicle permits, and active visitor passes into prompt context (`[RESIDENT VEHICLES & PARKING PASSES]`) and resolve canned response macros (`{assigned_parking_spot}`, `{vehicle_plate}`, `{vehicle_make_model}`, `{permit_number}`, `{active_visitor_pass}`, `{visitor_pass_code}`, `{visitor_pass_expires}`). Webhook events (`parking_pass.issued`, `parking_violation.logged`, `parking_permit.revoked`) alert staff and gate operations in real time.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers can:
1. Browse and configure parking stalls with zones, stall types, unit assignments, and operational status.
2. Register and manage resident vehicles with license plate, make, model, and permit decal numbers.
3. Issue digital visitor parking passes with custom validity windows, vehicle info, and unique pass codes.
4. Record and manage parking violations with violation categories, fines, vehicle plates, and status updates.
5. Review parking KPIs: total stalls, assigned stalls, visitor spots, registered vehicles, active visitor passes, and open violations.
6. Ground active resident chat sessions with parking details and resolve `{parking_*}` and `{vehicle_*}` macro variables dynamically.

### Scope
- `api/parking.py`:
  - SQLite tables `parking_spots`, `resident_vehicles`, `visitor_parking_passes`, and `parking_violations` with appropriate indexes.
  - Helpers: `create_parking_spot`, `get_parking_spot`, `list_parking_spots`, `update_parking_spot`, `register_vehicle`, `get_vehicle`, `list_vehicles`, `update_vehicle`, `delete_vehicle`, `issue_visitor_pass`, `get_visitor_pass`, `list_visitor_passes`, `update_visitor_pass`, `record_violation`, `get_violation`, `list_violations`, `update_violation`, and `get_parking_metrics`.
- `api/db_utils.py`:
  - Register webhook events `parking_pass.issued`, `parking_violation.logged`, `parking_permit.revoked`.
- `api/pydantic_models.py`:
  - Spot, vehicle, visitor pass, and violation schemas and request/response models.
- `api/main.py`:
  - Endpoints: `POST/GET /parking/spots`, `GET/PATCH /parking/spots/{id}`, `POST/GET /parking/vehicles`, `GET/PATCH/DELETE /parking/vehicles/{id}`, `GET /tenants/{id}/vehicles`, `POST/GET /parking/visitor-passes`, `GET/PATCH /parking/visitor-passes/{id}`, `POST /sessions/{id}/issue-visitor-pass`, `POST/GET /parking/violations`, `GET/PATCH /parking/violations/{id}`, `GET /parking/metrics`.
- `api/tenant_context.py`:
  - Ground resident vehicles and parking passes under `[RESIDENT VEHICLES & PARKING PASSES]`.
  - Resolve macro variables `{assigned_parking_spot}`, `{vehicle_plate}`, `{vehicle_make_model}`, `{permit_number}`, `{active_visitor_pass}`, `{visitor_pass_code}`, `{visitor_pass_expires}`.
- `app/api_utils.py`:
  - Typed client helpers for parking spots, vehicles, visitor passes, violations, and metrics.
- `app/sidebar.py`:
  - Streamlit sidebar expander `🚗 Parking Management & Vehicle Passes` (Spots Directory, Vehicles, Visitor Passes, Violations, Parking KPIs).
  - Quick visitor pass issuance widget in the active session resident card.
- Tests:
  - Unit tests in `tests/test_parking.py`, `tests/test_parking_routes.py`, `tests/test_tenant_context.py`, `tests/test_app_api_utils.py`, `tests/test_app_ui.py`.
- Docs & Version:
  - Update `docs/API.md`, `README.md`, `docs/PROGRESS.md`; bump version to `0.44.0` in `pyproject.toml` and `api/settings.py`.

### Acceptance Criteria
1. SQLite tables `parking_spots`, `resident_vehicles`, `visitor_parking_passes`, and `parking_violations` created idempotently with proper indices and pre-seeded default parking spots.
2. Vehicle registration enforces unique license plate validation and associates vehicle with tenant and unit.
3. Visitor parking pass issuance generates unique pass codes and enforces expiration windows.
4. Parking violations record incident details, license plates, violation types, and fine amounts.
5. Summary metrics report total spots, occupied spots, registered vehicles, active visitor passes, and pending violations.
6. Active resident chat prompt context automatically injects `[RESIDENT VEHICLES & PARKING PASSES]` when parking or vehicle records exist.
7. Canned macro variables `{assigned_parking_spot}`, `{vehicle_plate}`, `{vehicle_make_model}`, `{permit_number}`, `{active_visitor_pass}`, `{visitor_pass_code}`, `{visitor_pass_expires}` resolve accurately.
8. Streamlit UI renders Spots Directory, Vehicles, Visitor Passes, Violations, Metrics, and Session Quick Pass widget.
9. 100% CI parity: local pytest (>=80% coverage), ruff clean, mypy clean, secret scan clean, real E2E API run, and remote GitHub Actions CI green.

### Granular Task Breakdown
- [x] Task 1: Update ROADMAP.md & initialize docs/PROGRESS.md with v0.44.0 plan
- [x] Task 2: Parking engine database schema & helpers (`api/parking.py`) + tests in `tests/test_parking.py`
- [x] Task 3: Pydantic schemas & webhook registration in `api/pydantic_models.py` and `api/db_utils.py` + tests in `tests/test_models.py`
- [x] Task 4: FastAPI endpoints in `api/main.py` + route tests in `tests/test_parking_routes.py`
- [x] Task 5: Context grounding & macro variable resolution in `api/tenant_context.py` + tests in `tests/test_tenant_context.py`
- [x] Task 6: Streamlit client API helpers in `app/api_utils.py` + unit tests in `tests/test_app_api_utils.py`
- [x] Task 7: Streamlit UI components in `app/sidebar.py` + UI tests in `tests/test_app_ui.py`
- [x] Task 8: Documentation updates (`docs/API.md`, `README.md`) and version bump to `0.44.0` (`pyproject.toml`, `api/settings.py`)
- [x] Task 9: Final verification gate (`pytest` >= 80% coverage, `ruff`, `mypy`, secret scan, real E2E run) & Draft PR delivery



## v0.45.0 plan — Resident Pet Registry, Animal Policies, Vaccination Records & Service Animal Verification Engine ✅ COMPLETED

Give property managers, leasing staff, and residents an automated pet directory, vaccination tracker, service/assistance animal (ESA) documentation, community policy compliance, and pet incident logging engine. Operators configure building-level pet policies (allowed species, weight thresholds, maximum pets per unit, breed restrictions, monthly pet rent, and one-time deposits). Residents register pets with photos, breed details, weight, license numbers, rabies tag numbers, and vaccination expiration dates. Staff and security track barking/noise complaints, off-leash incidents, and waste infractions with fine accounting. Active resident chat conversations automatically ground registered household pets, vaccination health statuses, and applicable community policies into prompt context (`[RESIDENT PETS & ANIMAL POLICIES]`) and resolve canned response macros (`{registered_pets_count}`, `{pet_names}`, `{primary_pet_breed}`, `{pet_vaccination_status}`, `{pet_rent_monthly}`, `{pet_deposit_amount}`, `{service_animal_verified}`). Real-time webhook events (`pet.registered`, `pet_vaccination.expiring`, `pet_incident.logged`, `pet_policy.updated`) keep leasing and maintenance teams synchronized.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers can:
1. Browse and manage registered household pets with breed, weight, rabies tag, vaccination dates, and service/ESA status.
2. Configure and enforce property pet policies, breed restrictions, monthly pet rent fees, and one-time pet deposits.
3. Track upcoming vaccination expirations with 30-day proactive alert badges.
4. Record and resolve pet infractions (noise/barking, off-leash, waste cleanup) with fine assessment and dispute workflows.
5. Review portfolio pet analytics: total pets, species distribution, service/ESA animal ratio, upcoming expiring records, and monthly pet rent roll.
6. Ground active resident chat sessions with pet details and resolve `{pet_*}` macro variables dynamically.

### Scope
- `api/pets.py`:
  - SQLite tables `resident_pets`, `pet_policies`, and `pet_incidents` with indexes and foreign keys.
  - Category enums: `PetType`, `PetStatus`, `IncidentType`, `IncidentStatus`.
  - Helpers: `create_pet`, `get_pet`, `list_pets`, `update_pet`, `delete_pet`, `get_tenant_pets`, `create_pet_policy`, `get_pet_policy`, `list_pet_policies`, `update_pet_policy`, `record_pet_incident`, `get_pet_incident`, `list_pet_incidents`, `update_pet_incident`, `get_pet_summary_metrics`.
- `api/db_utils.py`:
  - Register webhook events `pet.registered`, `pet_vaccination.expiring`, `pet_incident.logged`, `pet_policy.updated`.
- `api/pydantic_models.py`:
  - Pet, policy, and incident schemas and request/response models.
- `api/main.py`:
  - Endpoints: `POST/GET /pets`, `GET/PATCH/DELETE /pets/{id}`, `GET /tenants/{id}/pets`, `POST /sessions/{id}/register-pet`, `POST/GET /pet-policies`, `GET/PATCH /pet-policies/{id}`, `POST/GET /pet-incidents`, `GET/PATCH /pet-incidents/{id}`, `GET /pets/metrics`.
- `api/tenant_context.py`:
  - Ground resident pets and building policy terms under `[RESIDENT PETS & ANIMAL POLICIES]`.
  - Resolve macro variables `{registered_pets_count}`, `{pet_names}`, `{primary_pet_breed}`, `{pet_vaccination_status}`, `{pet_rent_monthly}`, `{pet_deposit_amount}`, `{service_animal_verified}`.
- `app/api_utils.py`:
  - Typed client helpers for pets, policies, incidents, metrics, and session pet registration.
- `app/sidebar.py`:
  - Streamlit sidebar expander `🐾 Pet Registry & Animal Policies` (Pets Directory, Community Policies, Incidents & Complaints, Vaccination Watch, Pet KPIs).
  - Quick pet registration widget on active session resident card (`🐾 Quick Pet Registration`).
- Tests:
  - Unit tests in `tests/test_pets.py`, `tests/test_pet_routes.py`, `tests/test_models.py`, `tests/test_tenant_context.py`, `tests/test_app_api_utils.py`, `tests/test_app_ui.py`.
- Docs & Version:
  - Update `docs/API.md`, `README.md`, `docs/PROGRESS.md`; bump version to `0.45.0` in `pyproject.toml` and `api/settings.py`.

### Acceptance Criteria
- [x] Task 1: Update ROADMAP.md & initialize docs/PROGRESS.md with v0.45.0 plan
- [x] Task 2: Pet Database Schema, Policy Rules & Seed Engine (`api/pets.py`)
- [x] Task 3: Pydantic Validation Models & Webhook Events (`api/pydantic_models.py`, `api/db_utils.py`)
- [x] Task 4: FastAPI Route Handlers & 1-Click Session Registration (`api/main.py`)
- [x] Task 5: Conversational RAG Prompt Grounding & Macro Variable Resolution (`api/tenant_context.py`)
- [x] Task 6: Frontend API Client Helpers (`app/api_utils.py`)
- [x] Task 7: Streamlit Pet Registry Board & 1-Click Session Widget (`app/sidebar.py`)
- [x] Task 8: Documentation Updates & Version Bump (`docs/API.md`, `README.md`, `pyproject.toml`, `api/settings.py`)
- [x] Task 9: Verification Gate (ruff, mypy, pytest >= 80%, secret scan, real E2E run) & Draft PR delivery

## v0.46.0 plan — Smart Access Control, Key Fobs, Digital Mobile Keys, Intercom & Guest Passes Engine (COMPLETED)

Give property managers, leasing staff, and residents an automated access credential directory, temporary visitor guest pass generator, callbox/intercom directory, and lost fob deactivation engine. Operators issue and manage key fobs, RFID cards, mobile keys, and PIN codes linked to units and residents. Residents generate visitor PIN passes for deliveries, guests, and dog walkers with custom validity windows and access zone permissions (lobby, elevator, garage, unit door). Staff and security handle lost or stolen fobs with instant credential revocation and automated replacement fee assessment ($50 replacement fee). Active resident chat conversations automatically ground access credentials, intercom buzzer codes, and active guest passes into prompt context (`[RESIDENTIAL ACCESS CREDENTIALS & GUEST PASSES]`) and resolve canned response macros (`{active_fob_count}`, `{primary_fob_number}`, `{guest_pass_code}`, `{guest_pass_expires}`, `{access_zones}`, `{intercom_code}`, `{fob_replacement_fee}`). Real-time webhook events (`access.credential_issued`, `access.credential_deactivated`, `access.guest_pass_generated`, `access.fob_reported_lost`) keep security, leasing, and front desk teams synchronized.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers and residents can:
1. Browse and manage access credentials (key fobs, access cards, mobile digital keys, PIN codes) with status, access levels, and issued/expiration dates.
2. Issue temporary guest passes with 6-digit access PIN codes, expiration times, and zone permissions.
3. Maintain the building intercom/callbox directory with unit codes and resident forwarding phone numbers.
4. Report lost/stolen fobs with instant deactivation and automatic replacement billing.
5. Review access control KPIs: total active credentials, lost fobs, active guest passes, and replacement fee revenue.
6. Ground active resident chat sessions with credential data and resolve `{access_*}` and `{guest_pass_*}` macro variables dynamically.

### Scope
- `api/access_control.py`:
  - SQLite tables `access_credentials`, `guest_passes`, and `intercom_directory` with indexes and foreign keys.
  - Enums: `CredentialType`, `CredentialStatus`, `AccessLevel`, `GuestPassType`, `GuestPassStatus`.
  - CRUD operations and metrics aggregator `get_access_control_summary_metrics()`.
  - Seed data: credentials, guest pass, and intercom directory entry for Elena Rostova (`tenant_3`, `unit_PH1`).
- `api/pydantic_models.py`:
  - Pydantic models for credentials, guest passes, intercom entries, session actions, and metrics.
- `api/db_utils.py`:
  - Webhook event types for access control lifecycle.
- `api/main.py`:
  - REST endpoints for `/access/credentials`, `/access/guest-passes`, `/access/intercom`, `/access/metrics`, and session 1-click actions `POST /sessions/{id}/generate-guest-pass` and `POST /sessions/{id}/report-lost-fob`.
- `api/tenant_context.py`:
  - RAG prompt grounding block `[RESIDENTIAL ACCESS CREDENTIALS & GUEST PASSES]` and macro variables.
- `app/api_utils.py`:
  - Typed client API wrappers for access control endpoints.
- `app/sidebar.py`:
  - Streamlit `🔑 Access Control & Key Fobs` sidebar management panel (Credentials, Guest Passes, Intercom, KPIs) and 1-click resident profile guest pass & lost fob actions.
- Tests:
  - Unit tests for engine, models, tenant context, routes, app client, and UI.

### Acceptance Criteria
- [x] AC1: Core SQLite database schema & migrations in `api/access_control.py` with foreign keys to `tenants` and `units` and seeds.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and webhook event definitions in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints in `api/main.py` including session 1-click guest pass and lost fob reporting.
- [x] AC4: Tenant RAG context prompt grounding and dynamic macro variable expansion in `api/tenant_context.py`.
- [x] AC5: Streamlit API client utilities in `app/api_utils.py`.
- [x] AC6: Streamlit UI components in `app/sidebar.py` (access management board & session widget).
- [x] AC7: Comprehensive unit and integration test suites passing with >= 80% coverage.
- [x] AC8: Documentation updates in `docs/API.md`, `README.md`, `pyproject.toml`, `api/settings.py`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks and remote CI workflow runs pass 100%.

### Micro-Task Breakdown
- [x] Task 1: Document v0.46.0 scope, acceptance criteria, and checklist in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/access_control.py` database schema, models, CRUD helpers, metrics, and seed data with unit tests in `tests/test_access_control.py`.
- [x] Task 3: Define Pydantic request/response schemas in `api/pydantic_models.py` and webhook events in `api/db_utils.py` with schema tests in `tests/test_models.py`.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route tests in `tests/test_access_control_routes.py`.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests in `tests/test_tenant_context.py`.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests in `tests/test_app_api_utils.py`.
- [x] Task 7: Implement Streamlit UI access board and session resident widget in `app/sidebar.py` with tests in `tests/test_app_ui.py`.
- [x] Task 8: Version bump to `0.46.0` and documentation updates in `docs/API.md` and `README.md`.
- [x] Task 9: Final local and remote CI verification, Draft PR delivery, and final delivery report.

## v0.60.0 — Unit Turnovers, Make-Ready Checklists & Vacancy Readiness Engine (COMPLETED)

### Objective
Deliver an end-to-end **Unit Turnovers, Make-Ready Checklists & Vacancy Readiness Engine** (`api/turnovers.py`) enabling property teams and support agents to manage vacant unit turn pipelines, itemized trade make-ready checklists, turnaround cost tracking, QC readiness inspections, overdue SLA alerts, portfolio turnaround KPIs, real-time webhooks, conversational RAG grounding, template macros, and a Streamlit operations board.

### Scope
- **Core Engine (`api/turnovers.py`):** SQLite `unit_turnovers` and `turnover_tasks` tables with indexes, foreign keys to `units`/`tenants`, StrEnums (`TurnoverReason`, `TurnoverStatus`, `MakeReadyTrade`, `TurnoverTaskStatus`, `TurnoverQCStatus`), deterministic seed data, CRUD, default make-ready task generation, task completion & automatic cost rollups, QC inspection gate (auto-advances to `rent_ready` on pass), mark-occupied workflow, unit/tenant readiness summaries, and portfolio turnaround KPIs.
- **Webhooks & Schemas (`api/db_utils.py`, `api/pydantic_models.py`):** 6 `turnover.*` webhook events and 12 Pydantic validation models.
- **FastAPI Routes (`api/main.py`):** 12 REST endpoints covering metrics, CRUD, make-ready task creation/updates, QC inspection recording, mark-occupied, unit turnover summary, and 1-click session submission.
- **Conversational RAG & Macros (`api/tenant_context.py`):** `[UNIT TURNOVER & MAKE-READY STATUS]` context block and 5 auto-resolving prompt macros (`{turnover_active_count}`, `{turnover_latest_status}`, `{turnover_target_ready_date}`, `{turnover_tasks_completed}`, `{turnover_qc_status}`).
- **Streamlit Client & UI (`app/api_utils.py`, `app/sidebar.py`):** 10 typed API client helpers, 3-tab `🛠️ Unit Turnovers & Make-Ready` sidebar board (`Active Turnovers`, `New Turnover`, `Turnaround KPIs`), and 1-click session quick-turnover widget.
- **Tests & Docs:** Unit, model, route, RAG, client, and UI tests; version bump to `0.60.0`; updated `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.

### Exclusions
- Automated vendor dispatch work-order auto-creation from make-ready tasks and automatic lease-start date shifting on overdue turns are deferred to a future phase to keep `turnovers.py` decoupled and reversible.

### Acceptance Criteria
- [x] **AC1: Core Engine & SQLite Schema (`api/turnovers.py`)** — Tables `unit_turnovers` and `turnover_tasks`, indexes, enums, deterministic seeds, CRUD, checklist tasks, cost rollups, QC gate, mark-occupied, summaries, and turnaround KPIs.
- [x] **AC2: Pydantic Schemas & Webhooks (`api/pydantic_models.py`, `api/db_utils.py`)** — 12 validation models and 6 `turnover.*` webhook events registered.
- [x] **AC3: FastAPI Endpoints & 1-Click Session Submission (`api/main.py`)** — All 12 `/turnovers/*`, `/units/{id}/turnovers/summary`, and `/sessions/{id}/turnovers/submit` endpoints working with 400/404 validation.
- [x] **AC4: Conversational RAG Grounding & Macros (`api/tenant_context.py`)** — Context block and 5 template macros injected and verified.
- [x] **AC5: Streamlit Client Wrappers (`app/api_utils.py`)** — 10 typed API client wrappers with unit and error-path tests.
- [x] **AC6: Streamlit UI Board & Session Widget (`app/sidebar.py`)** — 3-tab `🛠️ Unit Turnovers & Make-Ready` board and 1-click session widget rendered without errors.
- [x] **AC7: Automated Tests (`tests/`)** — Full unit/integration coverage across engine, models, routes, RAG, client, and UI with total coverage >= 80%.
- [x] **AC8: Version Bump & Documentation** — Version bumped to `0.60.0` in `pyproject.toml` and `api/settings.py`; `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md` updated.
- [x] **AC9: 100% Green Local CI Parity & Remote GitHub Actions** — `ruff`, `mypy`, secret scan, full `pytest` (>= 80% coverage), and remote GitHub Actions CI (`test` + `e2e`) pass 100% on `HEAD`.

### Validation & CI Plan
- `python -m ruff check api/ app/ tests/ scripts/`
- `python -m mypy api/ app/ scripts/`
- Secret scan regex across tracked files
- `python -m pytest` (enforces `--cov=api --cov=app --cov-fail-under=80`)
- Remote GitHub Actions CI (`test` + Playwright `e2e`) on Draft PR

### Micro-Task Breakdown
- [x] Task 1: Define `v0.60.0` phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/turnovers.py` (enums, schema, seeds, CRUD, checklist tasks, cost rollups, QC gate, mark-occupied, summaries, KPIs) with unit tests.
- [x] Task 3: Register 6 `turnover.*` webhook events in `api/db_utils.py` and add 12 Pydantic schemas in `api/pydantic_models.py` with tests.
- [x] Task 4: Implement 12 FastAPI endpoints in `api/main.py` with integration tests.
- [x] Task 5: Implement RAG prompt grounding and 5 macro variables in `api/tenant_context.py` with tests.
- [x] Task 6: Implement 10 Streamlit API client helpers in `app/api_utils.py` with tests.
- [x] Task 7: Implement Streamlit 3-tab `🛠️ Unit Turnovers & Make-Ready` board and 1-click session widget in `app/sidebar.py` with UI tests.
- [x] Task 8: Bump version to `0.60.0` and update `docs/API.md`, `README.md`, and `ROADMAP.md`.
- [x] Task 9: Run full local CI-parity checks, open Draft PR, verify 100% green remote CI on `HEAD`, and finalize `docs/PROGRESS.md`.

---

## v0.59.0 — Resident Unit Transfers, Internal Upgrades & Waitlist Management Engine (COMPLETED)

### Objective
Deliver an end-to-end **Resident Unit Transfers, Internal Upgrades & Waitlist Management Engine** (`api/unit_transfers.py`) enabling property teams and support agents to manage internal resident unit transfer requests, priority waitlists, unit offers and resident responses, pre-transfer inspections, transfer fees/waivers, retention KPIs, real-time webhooks, conversational RAG grounding, template macros, and a Streamlit operations board.

### Scope
- **Core Engine (`api/unit_transfers.py`):** SQLite `unit_transfer_requests` table with indexes, foreign keys to `tenants`/`units`, StrEnums (`TransferReason`, `TransferStatus`, `WaitlistPriority`, `PreTransferInspectionStatus`), deterministic seed data, CRUD, unit offering, resident offer response, pre-transfer inspection tracking, completion & fee waiver handling, tenant/unit summaries, and portfolio retention KPIs.
- **Webhooks & Schemas (`api/db_utils.py`, `api/pydantic_models.py`):** 6 `transfer.*` webhook events and 11 Pydantic validation models.
- **FastAPI Routes (`api/main.py`):** 12 REST endpoints covering metrics, CRUD, offer-unit, respond-offer, inspection, complete, tenant/unit summaries, and 1-click session submission.
- **Conversational RAG & Macros (`api/tenant_context.py`):** `[RESIDENT UNIT TRANSFERS & INTERNAL WAITLIST]` context block and 5 auto-resolving prompt macros (`{transfer_active_count}`, `{transfer_latest_status}`, `{transfer_waitlist_position}`, `{transfer_target_unit}`, `{transfer_inspection_status}`).
- **Streamlit Client & UI (`app/api_utils.py`, `app/sidebar.py`):** 9 typed API client helpers, 3-tab `🔄 Unit Transfers & Waitlist` sidebar board (`Active Transfers`, `New Transfer`, `Retention KPIs`), and 1-click session quick-transfer widget.
- **Tests & Docs:** Unit, model, route, RAG, client, and UI tests; version bump to `0.59.0`; updated `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.

### Exclusions
- Automated physical lease-reassignment of tenant records and prorated security-deposit ledger transfers are deferred to a future phase to keep `unit_transfers.py` decoupled and reversible.

### Acceptance Criteria
- [x] **AC1: Core Engine & SQLite Schema (`api/unit_transfers.py`)** — Table `unit_transfer_requests`, indexes, enums, deterministic seeds, CRUD, offer/response/inspection/completion workflows, summaries, and retention KPIs.
- [x] **AC2: Pydantic Schemas & Webhooks (`api/pydantic_models.py`, `api/db_utils.py`)** — 11 validation models and 6 `transfer.*` webhook events registered.
- [x] **AC3: FastAPI Endpoints & 1-Click Session Submission (`api/main.py`)** — All 12 `/transfers/*`, `/tenants/{id}/transfers/summary`, `/units/{id}/transfers/summary`, and `/sessions/{id}/transfers/submit` endpoints working with 400/404 validation.
- [x] **AC4: Conversational RAG Grounding & Macros (`api/tenant_context.py`)** — Context block and 5 template macros injected and verified.
- [x] **AC5: Streamlit Client Wrappers (`app/api_utils.py`)** — 9 typed API client wrappers with unit and error-path tests.
- [x] **AC6: Streamlit UI Board & Session Widget (`app/sidebar.py`)** — 3-tab `🔄 Unit Transfers & Waitlist` board and 1-click session widget rendered without errors.
- [x] **AC7: Automated Tests (`tests/`)** — Full unit/integration coverage across engine, models, routes, RAG, client, and UI with total coverage >= 80%.
- [x] **AC8: Version Bump & Documentation** — Version bumped to `0.59.0` in `pyproject.toml` and `api/settings.py`; `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md` updated.
- [x] **AC9: 100% Green Local CI Parity & Remote GitHub Actions** — `ruff`, `mypy`, secret scan, full `pytest` (>= 80% coverage), and remote GitHub Actions CI (`test` + `e2e`) pass 100% on `HEAD`.

### Validation & CI Plan
- `python -m ruff check api/ app/ tests/ scripts/`
- `python -m mypy api/ app/ scripts/`
- Secret scan regex across tracked files
- `python -m pytest` (enforces `--cov=api --cov=app --cov-fail-under=80`)
- Remote GitHub Actions CI (`test` + Playwright `e2e`) on Draft PR

### Micro-Task Breakdown
- [x] Task 1: Define `v0.59.0` phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/unit_transfers.py` (enums, schema, seeds, CRUD, offer/response, inspection, completion, summaries, KPIs) with unit tests.
- [x] Task 3: Register 6 `transfer.*` webhook events in `api/db_utils.py` and add 11 Pydantic schemas in `api/pydantic_models.py` with tests.
- [x] Task 4: Implement 12 FastAPI endpoints in `api/main.py` with integration tests.
- [x] Task 5: Implement RAG prompt grounding and 5 macro variables in `api/tenant_context.py` with tests.
- [x] Task 6: Implement 9 Streamlit API client helpers in `app/api_utils.py` with tests.
- [x] Task 7: Implement Streamlit 3-tab `🔄 Unit Transfers & Waitlist` board and 1-click session widget in `app/sidebar.py` with UI tests.
- [x] Task 8: Bump version to `0.59.0` and update `docs/API.md`, `README.md`, and `ROADMAP.md`.
- [x] Task 9: Run full local CI-parity checks, open Draft PR, verify 100% green remote CI on `HEAD`, and finalize `docs/PROGRESS.md`.

---

## v0.58.0 — Fair Housing & ADA Reasonable Accommodation / Modification Requests Engine (COMPLETED)

Deliver an end-to-end Fair Housing Act (FHA) & ADA Reasonable Accommodation and Physical Unit Modification Requests Engine (`api/accommodations.py`). The system tracks resident accommodation and modification requests (`accommodation_requests` across `assistance_animal`, `accessible_parking`, `physical_unit_modification`, `lease_policy_exception`, `communication_aid`, `transfer_accessible_unit`, and `other`), manages the statutory interactive process and 10-day response SLA (`response_due_date`, `is_response_overdue`), tracks disability-nexus verification status (`not_required`, `pending`, `received`, `verified`, `insufficient`) without storing sensitive medical diagnoses, supports approval, alternative-accommodation offers, denial, and completion workflows, dispatches 6 real-time webhooks (`accommodation.submitted`, `accommodation.verification_requested`, `accommodation.approved`, `accommodation.denied`, `accommodation.completed`, `accommodation.sla_overdue`), grounds active requests into conversational RAG context (`[FAIR HOUSING & ADA ACCOMMODATION REQUESTS]`), resolves 5 compliance macro variables (`{accommodation_active_count}`, `{accommodation_latest_title}`, `{accommodation_latest_status}`, `{accommodation_verification_status}`, `{accommodation_response_due}`), and provides a 3-tab Streamlit operations board plus 1-click resident session submission.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers, Fair Housing compliance officers, and support agents can:
1. Intake, filter, and track resident reasonable accommodation and physical modification requests with 10-day interactive-process response deadlines.
2. Request and record third-party verification status (`pending`, `received`, `verified`, `insufficient`) while maintaining Fair Housing privacy boundaries.
3. Record interactive-process decisions (`approved`, `approved_alternative`, `denied`) and mark approved modifications completed.
4. Inspect tenant/unit accommodation summaries and portfolio compliance KPIs (open requests, overdue SLAs, approval rate, SLA compliance rate).
5. Ground active resident support sessions with FHA/ADA request status and auto-resolve 5 accommodation template macros.
6. Manage Fair Housing & ADA requests from a 3-tab Streamlit sidebar board (`♿ Fair Housing & ADA`) and 1-click session widget.

### Scope
- `api/accommodations.py`: SQLite table `accommodation_requests` with indexes, foreign keys, enums, deterministic seeds, CRUD, verification workflow, decisioning, completion, summaries, and portfolio KPIs.
- `api/pydantic_models.py`: Request/response Pydantic models for accommodation requests, verification, decisions, completion, session actions, summaries, and metrics.
- `api/db_utils.py`: Register 6 `accommodation.*` webhook event types.
- `api/main.py`: REST endpoints for `/accommodations/*`, `/tenants/{id}/accommodations/summary`, `/units/{id}/accommodations/summary`, and 1-click session submission.
- `api/tenant_context.py`: RAG prompt grounding block `[FAIR HOUSING & ADA ACCOMMODATION REQUESTS]` and 5 macro variables.
- `app/api_utils.py`: Typed Streamlit API client wrappers for all accommodation endpoints.
- `app/sidebar.py`: 3-tab `♿ Fair Housing & ADA` sidebar board and 1-click session submission widget.
- Tests & Docs: Unit/integration tests across engine, models, routes, RAG context, API client, and UI; version bump to `0.58.0`; updated `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.

### Exclusions
- Storing raw medical diagnoses or HIPAA-regulated clinical attachments (only verification status and provider category are tracked in compliance with Fair Housing guidelines).

### Acceptance Criteria
- [ ] AC1: Core SQLite schema, enums, seeds, CRUD, verification, decisioning, completion, summaries, and KPIs in `api/accommodations.py`.
- [ ] AC2: Pydantic schemas in `api/pydantic_models.py` and 6 `accommodation.*` webhook events in `api/db_utils.py`.
- [ ] AC3: RESTful FastAPI endpoints and 1-click session submission in `api/main.py`.
- [ ] AC4: Conversational RAG grounding and 5 macro variables in `api/tenant_context.py`.
- [ ] AC5: Typed Streamlit API client helpers in `app/api_utils.py`.
- [ ] AC6: Streamlit 3-tab Fair Housing & ADA board and 1-click session widget in `app/sidebar.py`.
- [ ] AC7: Comprehensive unit and integration tests passing with >= 80% total coverage.
- [ ] AC8: Version bump to `0.58.0` and documentation updates in `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [ ] AC9: All local CI-parity checks (pytest, ruff, mypy, secret scan) and remote GitHub Actions CI runs pass 100%.

### Validation & CI Plan
- Local CI-parity commands:
  - `python -m pytest` (includes >= 80% coverage gate)
  - `python -m ruff check api/ app/ tests/ scripts/`
  - `python -m mypy api/ app/ scripts/`
  - Secret scan regex matching `.github/workflows/ci.yml`
- End-to-end verification: Exercise full intake -> verification -> approval -> completion lifecycle via FastAPI TestClient and Streamlit FakeStreamlit harness.

### Micro-Task Breakdown
- [x] Task 1: Define v0.58.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/accommodations.py` (enums, schema, seeds, CRUD, verification, decisioning, completion, summaries, KPIs) with unit tests.
- [x] Task 3: Register `accommodation.*` webhook events in `api/db_utils.py` and add Pydantic models in `api/pydantic_models.py` with tests.
- [x] Task 4: Implement FastAPI endpoints and 1-click session submission in `api/main.py` with route integration tests.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests.
- [x] Task 7: Implement Streamlit 3-tab operations board and session widget in `app/sidebar.py` with UI tests.
- [x] Task 8: Bump version to `0.58.0` and update `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] Task 9: Final self-review, full local CI-parity verification, remote CI green check, and Draft PR delivery.

## v0.57.0 — Eviction Compliance, Legal Notices, Court Filings & Payment Plan Workouts Engine (COMPLETED)

Deliver an end-to-end Eviction Compliance, Statutory Legal Notices, Court Filing Milestones & Resident Payment Plan Workouts Engine (`api/evictions.py`). The system tracks delinquency and lease-breach eviction cases (`eviction_cases` across `pay_or_quit`, `cure_or_quit`, `unconditional_quit`, and `non_renewal` notices with statutory delivery methods and cure deadlines), manages court filing milestones (`court_case_number`, `court_name`, `filing_date`, `hearing_date`, `attorney_name`) and case closure (`cured_dismissed`, `evicted_closed`), administers structured resident repayment workouts (`payment_plans` with auto-computed installments, payment tracking, automatic case cure on completion, and default handling), dispatches 6 real-time webhooks (`eviction.notice_served`, `eviction.court_filed`, `eviction.case_closed`, `eviction.payment_plan_created`, `eviction.plan_installment_paid`, `eviction.plan_defaulted`), grounds active legal notices and repayment schedules into conversational RAG context (`[EVICTION COMPLIANCE, LEGAL NOTICES & PAYMENT PLANS]`), resolves 5 delinquency/workout macro variables (`{eviction_case_status}`, `{eviction_cure_deadline}`, `{eviction_arrears_amount}`, `{payment_plan_status}`, `{payment_plan_next_due}`), and provides a 3-tab Streamlit operations board plus 1-click resident session actions.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers, compliance officers, and support agents can:
1. Serve and track statutory legal notices (`pay_or_quit`, `cure_or_quit`, `unconditional_quit`, `non_renewal`) with automatic cure deadline calculation and expiry flags.
2. Record formal court filings, hearing dates, and attorney assignments, or dismiss/close cases with audit notes.
3. Establish structured resident payment plan workouts, log installment payments that automatically cure linked delinquency cases upon completion, or flag defaulted plans.
4. Inspect tenant/unit eviction summaries and portfolio compliance KPIs (active cases, court filings, active payment plans, total arrears under workout, cure rate %).
5. Ground active resident support sessions with delinquency/workout status and auto-resolve 5 legal/repayment template macros.
6. Manage legal notices, court cases, and payment plans from a 3-tab Streamlit sidebar board (`⚖️ Evictions & Payment Plans`) and 1-click session widget.

### Scope
- `api/evictions.py`: SQLite tables `eviction_cases` and `payment_plans` with indexes, foreign keys, enums, deterministic seeds, CRUD, court filing, case closure, payment plan creation/installment/default, summaries, and portfolio KPIs.
- `api/pydantic_models.py`: Request/response Pydantic models for eviction cases, court filings, closures, payment plans, installments, session actions, summaries, and metrics.
- `api/db_utils.py`: Register 6 `eviction.*` webhook event types.
- `api/main.py`: REST endpoints for `/evictions/*`, `/tenants/{id}/evictions/summary`, `/units/{id}/evictions/summary`, and 1-click session actions.
- `api/tenant_context.py`: RAG prompt grounding block `[EVICTION COMPLIANCE, LEGAL NOTICES & PAYMENT PLANS]` and 5 macro variables.
- `app/api_utils.py`: Typed Streamlit API client wrappers for all eviction and payment plan endpoints.
- `app/sidebar.py`: 3-tab `⚖️ Evictions & Payment Plans` sidebar board and 1-click session delinquency/workout widget.
- Tests & Docs: Unit/integration tests across engine, models, routes, RAG context, API client, and UI; version bump to `0.57.0`; updated `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.

### Exclusions
- Electronic court e-filing gateway integration (court case numbers, filing dates, and hearing dates are recorded in the compliance audit trail).

### Acceptance Criteria
- [x] AC1: Core SQLite schema, enums, seeds, eviction case CRUD, court filings, closures, payment plans, summaries, and KPIs in `api/evictions.py`.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and 6 `eviction.*` webhook events in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints and 1-click session actions in `api/main.py`.
- [x] AC4: Conversational RAG grounding and 5 macro variables in `api/tenant_context.py`.
- [x] AC5: Typed Streamlit API client helpers in `app/api_utils.py`.
- [x] AC6: Streamlit 3-tab Evictions & Payment Plans board and 1-click session widget in `app/sidebar.py`.
- [x] AC7: Comprehensive unit and integration tests passing with >= 80% total coverage.
- [x] AC8: Version bump to `0.57.0` and documentation updates in `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks (pytest, ruff, mypy, secret scan) and remote GitHub Actions CI runs pass 100%.

### Validation & CI Plan
- Local CI-parity commands:
  - `python -m pytest` (includes >= 80% coverage gate)
  - `python -m ruff check api/ app/ tests/ scripts/`
  - `python -m mypy api/ app/ scripts/`
  - Secret scan regex matching `.github/workflows/ci.yml`
- End-to-end verification: Exercise full notice -> payment plan -> installment -> auto-cure & court filing lifecycle via FastAPI TestClient and Streamlit FakeStreamlit harness.

### Micro-Task Breakdown
- [x] Task 1: Define v0.57.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/evictions.py` (enums, schema, seeds, cases, court filings, closures, payment plans, summaries, KPIs) with unit tests.
- [x] Task 3: Register `eviction.*` webhook events in `api/db_utils.py` and add Pydantic models in `api/pydantic_models.py` with tests.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route integration tests.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests.
- [x] Task 7: Implement Streamlit 3-tab operations board and session widget in `app/sidebar.py` with UI tests.
- [x] Task 8: Bump version to `0.57.0` and update `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] Task 9: Final self-review, full local CI-parity verification, remote CI green check, and Draft PR delivery.

## v0.56.0 — Property Owner Portals, Monthly Disbursement Statements, CapEx Reserve Tracking & Owner Approvals Engine (COMPLETED)

Deliver an end-to-end Property Owner Portal, Monthly Disbursement Statements, CapEx Reserve Accounting & Owner Approvals Engine (`api/owner_portal.py`). The system manages property owners and holding entities (`property_owners` with management fee percentage, CapEx reserve balances/targets, and disbursement methods), generates itemized monthly financial disbursement statements (`owner_statements` auto-calculating management fees, reserve contributions, and net owner payouts with Markdown statement rendering), tracks CapEx and major repair approval requests (`owner_approvals` linked to owners and units with approve/reject/more-info workflows), dispatches 6 real-time webhooks (`owner.created`, `owner.statement_generated`, `owner.disbursement_sent`, `owner.approval_requested`, `owner.approval_approved`, `owner.approval_rejected`), grounds unit-level pending owner approvals into conversational RAG context (`[OWNER CAPEX & MAJOR REPAIR APPROVALS]`), resolves 5 owner-approval macro variables (`{owner_pending_approvals_count}`, `{owner_latest_approval_title}`, `{owner_latest_approval_status}`, `{owner_latest_approval_cost}`, `{owner_capex_status}`), and provides a 3-tab Streamlit operations board plus 1-click session approval escalation.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers and asset managers can:
1. Register and manage property owners/holding entities with management fee rates, CapEx reserve balances, and payout preferences (`ach`, `wire`, `check`).
2. Generate monthly owner statements with automated management fee & net disbursement calculations, formatted Markdown statements, and 1-click disbursement recording that credits reserve balances.
3. Submit, track, and adjudicate CapEx and major repair owner approval requests (`pending`, `approved`, `rejected`, `more_info_requested`) tied to property units.
4. Inspect owner portfolio summaries, unit-level approval summaries, and portfolio financial KPIs (total reserves, total net disbursed, pending CapEx exposure, approval rate).
5. Ground active resident support sessions with unit CapEx/major repair approval status and auto-resolve 5 owner approval template macros.
6. Operate owners, statements, and CapEx approvals from a 3-tab Streamlit sidebar board (`🏛️ Owner Portal & Disbursements`) and 1-click session escalation widget.

### Scope
- `api/owner_portal.py`: SQLite tables `property_owners`, `owner_statements`, and `owner_approvals` with indexes, foreign keys, enums, deterministic seeds, CRUD, statement generation/Markdown rendering/disbursement, approval workflow, summaries, and portfolio KPIs.
- `api/pydantic_models.py`: Request/response Pydantic models for owners, statements, approvals, session actions, summaries, and metrics.
- `api/db_utils.py`: Register 6 `owner.*` webhook event types.
- `api/main.py`: REST endpoints for `/owners/*`, `/units/{id}/owner-approvals/summary`, and 1-click session escalation.
- `api/tenant_context.py`: RAG prompt grounding block `[OWNER CAPEX & MAJOR REPAIR APPROVALS]` and 5 macro variables.
- `app/api_utils.py`: Typed Streamlit API client wrappers for all owner portal endpoints.
- `app/sidebar.py`: 3-tab `🏛️ Owner Portal & Disbursements` sidebar board and 1-click session approval widget.
- Tests & Docs: Unit/integration tests across engine, models, routes, RAG context, API client, and UI; version bump to `0.56.0`; updated `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.

### Exclusions
- Live ACH/wire banking rails and IRS 1099-MISC e-filing (disbursements and management fees are recorded in the internal ledger for accounting export).

### Acceptance Criteria
- [x] AC1: Core SQLite schema, enums, seeds, owner CRUD, statement generation/disbursement, approval workflow, summaries, and KPIs in `api/owner_portal.py`.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and 6 `owner.*` webhook events in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints and 1-click session escalation in `api/main.py`.
- [x] AC4: Conversational RAG grounding and 5 macro variables in `api/tenant_context.py`.
- [x] AC5: Typed Streamlit API client helpers in `app/api_utils.py`.
- [x] AC6: Streamlit 3-tab Owner Portal board and 1-click session widget in `app/sidebar.py`.
- [x] AC7: Comprehensive unit and integration tests passing with >= 80% total coverage.
- [x] AC8: Version bump to `0.56.0` and documentation updates in `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks (pytest, ruff, mypy, secret scan) and remote GitHub Actions CI runs pass 100%.

### Validation & CI Plan
- Local CI-parity commands:
  - `python -m pytest` (includes >= 80% coverage gate)
  - `python -m ruff check api/ app/ tests/ scripts/`
  - `python -m mypy api/ app/ scripts/`
  - Secret scan regex matching `.github/workflows/ci.yml`
- End-to-end verification: Exercise full owner -> monthly statement -> disbursement -> CapEx approval lifecycle via FastAPI TestClient and Streamlit FakeStreamlit harness.

### Micro-Task Breakdown
- [x] Task 1: Define v0.56.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/owner_portal.py` (enums, schema, seeds, owner CRUD, statements, disbursements, CapEx approvals, summaries, KPIs) with unit tests.
- [x] Task 3: Register `owner.*` webhook events in `api/db_utils.py` and add Pydantic models in `api/pydantic_models.py` with tests.
- [x] Task 4: Implement FastAPI endpoints and 1-click session escalation in `api/main.py` with route integration tests.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests.
- [x] Task 7: Implement Streamlit 3-tab operations board and session widget in `app/sidebar.py` with UI tests.
- [x] Task 8: Bump version to `0.56.0` and update `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] Task 9: Final self-review, full local CI-parity verification, remote CI green check, and Draft PR delivery.

## v0.55.0 — Prospective Leasing CRM, Property Tours, Rental Applications & Applicant Screening Engine (COMPLETED)

Deliver an end-to-end Prospective Leasing CRM, Property Tour Scheduling, Rental Application Intake & Automated Applicant Screening Engine (`api/leasing_crm.py`). The system tracks prospective renter leads (`leasing_prospects` with source attribution, desired bedrooms/budget, move-in target date, and funnel stage progression), schedules unit tours (`property_tours` across `in_person`, `virtual`, and `self_guided` formats with completion feedback), manages formal rental applications (`rental_applications` with monthly income, credit score, background/eviction screening, automated 3.0x income-to-rent qualification calculation, and approval/denial decisions), dispatches 6 real-time webhooks (`leasing.prospect_created`, `leasing.tour_scheduled`, `leasing.tour_completed`, `leasing.application_submitted`, `leasing.application_approved`, `leasing.application_denied`), grounds unit leasing demand into conversational RAG context (`[PROSPECTIVE LEASING, TOURS & APPLICATIONS]`), resolves 5 leasing macro variables (`{leasing_prospect_count}`, `{leasing_active_applications}`, `{leasing_next_tour_date}`, `{leasing_unit_demand_status}`, `{leasing_income_requirement}`), and provides a 3-tab Streamlit operations board plus 1-click resident/session actions.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, leasing agents and property managers can:
1. Capture, search, filter, and advance prospective renter leads through the leasing funnel (`new` -> `contacted` -> `tour_scheduled` -> `toured` -> `applied` -> `approved` -> `leased` / `lost`).
2. Schedule, complete, and cancel unit tours (`in_person`, `virtual`, `self_guided`) with prospect feedback and automatic funnel stage updates.
3. Submit rental applications, run automated credit/background/income-to-rent (3.0x) screening evaluations, and record approval or denial decisions with clear underwriting notes.
4. Inspect unit-level leasing demand summaries and portfolio-wide conversion funnel KPIs (total prospects, tours scheduled/completed, active applications, approval rate, conversion rate).
5. Ground active support sessions with unit leasing pipeline context and auto-resolve 5 leasing template macros.
6. Operate the full leasing pipeline from a 3-tab Streamlit sidebar board (`🏢 Leasing CRM & Applications`) and 1-click session actions.

### Scope
- `api/leasing_crm.py`: SQLite tables `leasing_prospects`, `property_tours`, and `rental_applications` with indexes, foreign keys, enums, deterministic seeds, CRUD, tour lifecycle, automated screening & decisioning, unit summaries, and portfolio funnel KPIs.
- `api/pydantic_models.py`: Request/response Pydantic models for prospects, tours, applications, screening, decisions, session actions, summaries, and metrics.
- `api/db_utils.py`: Register 6 `leasing.*` webhook event types.
- `api/main.py`: REST endpoints for `/leasing/*`, `/units/{id}/leasing/summary`, and 1-click session actions.
- `api/tenant_context.py`: RAG prompt grounding block `[PROSPECTIVE LEASING, TOURS & APPLICATIONS]` and 5 macro variables.
- `app/api_utils.py`: Typed Streamlit API client wrappers for all leasing CRM endpoints.
- `app/sidebar.py`: 3-tab `🏢 Leasing CRM & Applications` sidebar board and 1-click session leasing widget.
- Tests & Docs: Unit/integration tests across engine, models, routes, RAG context, API client, and UI; version bump to `0.55.0`; updated `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.

### Exclusions
- Live third-party credit bureau (TransUnion/Experian) API calls (simulated via structured screening record and deterministic underwriting score/income thresholds).
- Automated MLS/Zillow feed syndication (lead source attribution is tracked explicitly per prospect).

### Acceptance Criteria
- [x] AC1: Core SQLite schema, enums, seeds, prospect CRUD, tour scheduling/completion, application intake, automated screening/decisioning, unit summary, and funnel KPIs in `api/leasing_crm.py`.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and 6 `leasing.*` webhook events in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints and 1-click session actions in `api/main.py`.
- [x] AC4: Conversational RAG grounding and 5 macro variables in `api/tenant_context.py`.
- [x] AC5: Typed Streamlit API client helpers in `app/api_utils.py`.
- [x] AC6: Streamlit 3-tab Leasing CRM board and 1-click session widget in `app/sidebar.py`.
- [x] AC7: Comprehensive unit and integration tests passing with >= 80% total coverage.
- [x] AC8: Version bump to `0.55.0` and documentation updates in `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks (pytest, ruff, mypy, secret scan) and remote GitHub Actions CI runs pass 100%.

### Validation & CI Plan
- Local CI-parity commands:
  - `python -m pytest` (includes >= 80% coverage gate)
  - `python -m ruff check api/ app/ tests/ scripts/`
  - `python -m mypy api/ app/ scripts/`
  - Secret scan regex matching `.github/workflows/ci.yml`
- End-to-end verification: Exercise full prospect -> tour -> application -> screening -> approval lifecycle via FastAPI TestClient and Streamlit FakeStreamlit harness.

### Micro-Task Breakdown
- [x] Task 1: Define v0.55.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/leasing_crm.py` (enums, schema, seeds, prospects, tours, applications, screening, decisioning, summaries, KPIs) with unit tests.
- [x] Task 3: Register `leasing.*` webhook events in `api/db_utils.py` and add Pydantic models in `api/pydantic_models.py` with tests.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route integration tests.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests.
- [x] Task 7: Implement Streamlit 3-tab operations board and session widget in `app/sidebar.py` with UI tests.
- [x] Task 8: Bump version to `0.55.0` and update `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] Task 9: Final self-review, full local CI-parity verification, remote CI green check, and Draft PR delivery.

## v0.54.0 — Security Deposit Escrow, Itemized Deductions, Statutory Disposition & Dispute Resolution Engine (COMPLETED)

Deliver an end-to-end Security Deposit Escrow, Itemized Deductions, Statutory Return Deadline Compliance & Resident Dispute Resolution Engine (`api/security_deposits.py`). The system manages security deposits (`security_deposits` per unit and tenant across `standard_security`, `pet_deposit`, `key_deposit`, and `last_month_rent`), tracks escrow references, accrued statutory interest, move-out dates, and statutory return deadlines, itemizes move-out deductions (`deposit_deductions` with category, amount, and optional inspection/work-order evidence reference), generates formatted statutory itemized disposition statements, records refund disbursements (`check`, `ach`, `direct_deposit`, `applied_to_balance`), manages formal resident deposit disputes (`deposit_disputes`), grounds deposit balances in conversational RAG context (`[SECURITY DEPOSIT & REFUND DISPOSITION]`), resolves template macros (`{deposit_amount}`, `{deposit_status}`, `{deposit_deductions_total}`, `{deposit_net_refund}`, `{deposit_deadline_date}`), dispatches real-time webhooks (`deposit.created`, `deposit.deduction_added`, `deposit.statement_issued`, `deposit.refund_issued`, `deposit.dispute_opened`, `deposit.dispute_resolved`), and provides a 3-tab Streamlit operations board plus 1-click resident session actions.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers, accounting staff, and residents can:
1. Record and manage security deposits in escrow with principal, accrued interest, move-out date, and statutory return deadline tracking.
2. Add, list, and remove itemized move-out deductions linked to optional inspection or work-order evidence references.
3. Generate statutory itemized disposition statements (with formatted Markdown summary) and disburse net refunds while tracking overdue statutory deadlines.
4. Open, review, and resolve resident deposit disputes with optional refund adjustments and full audit trail.
5. Ground active resident support sessions with deposit escrow status, deductions, net refundable amount, and statutory deadline, and auto-resolve 5 deposit macro variables.
6. Manage deposits, itemized deductions, and disputes in an interactive Streamlit sidebar operations board with 1-click session actions.

### Scope
- `api/security_deposits.py`: SQLite tables `security_deposits`, `deposit_deductions`, and `deposit_disputes` with indexes, foreign keys, enums, seeds, CRUD, disposition statements, refund disbursement, dispute resolution, summaries, and portfolio KPI metrics.
- `api/pydantic_models.py`: Request/response Pydantic models for deposits, deductions, statements, refunds, disputes, session actions, summaries, and metrics.
- `api/db_utils.py`: Register 6 `deposit.*` webhook event types.
- `api/main.py`: REST endpoints for `/deposits/*`, `/units/{id}/deposits/summary`, `/tenants/{id}/deposits/summary`, and 1-click session actions.
- `api/tenant_context.py`: RAG prompt grounding block `[SECURITY DEPOSIT & REFUND DISPOSITION]` and 5 macro variables.
- `app/api_utils.py`: Typed Streamlit API client wrappers for all deposit endpoints.
- `app/sidebar.py`: 3-tab `🏦 Security Deposits & Refunds` sidebar board and 1-click resident session action widget.
- Tests & Docs: Unit/integration tests across engine, models, routes, RAG context, API client, and UI; version bump to `0.54.0`; updated `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.

### Exclusions
- Live bank ACH/wire disbursement gateway integration (simulated via disbursement record and reference tracking).
- State-by-state statutory interest rate tables (interest is tracked explicitly per deposit record).

### Acceptance Criteria
- [x] AC1: Core SQLite schema, enums, seeds, CRUD, deductions, disposition statements, refunds, disputes, summaries, and metrics in `api/security_deposits.py`.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and 6 `deposit.*` webhook events in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints and 1-click session actions in `api/main.py`.
- [x] AC4: Conversational RAG grounding and 5 macro variables in `api/tenant_context.py`.
- [x] AC5: Typed Streamlit API client helpers in `app/api_utils.py`.
- [x] AC6: Streamlit 3-tab Security Deposits board and 1-click resident session widget in `app/sidebar.py`.
- [x] AC7: Comprehensive unit and integration tests passing with >= 80% total coverage.
- [x] AC8: Version bump to `0.54.0` and documentation updates in `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks (pytest, ruff, mypy, secret scan) and remote GitHub Actions CI runs pass 100%.

### Validation & CI Plan
- Local CI-parity commands:
  - `python -m pytest` (includes >= 80% coverage gate)
  - `python -m ruff check api/ app/ tests/ scripts/`
  - `python -m mypy api/ app/ scripts/`
  - Secret scan regex matching `.github/workflows/ci.yml`
- End-to-end verification: Exercise full deposit -> deduction -> statement -> dispute -> resolution -> refund lifecycle via FastAPI TestClient and Streamlit FakeStreamlit harness.

### Micro-Task Breakdown
- [x] Task 1: Define v0.54.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/security_deposits.py` (enums, schema, seeds, deposit CRUD, deductions, disposition statements, refunds, disputes, summaries, metrics) with unit tests.
- [x] Task 3: Register `deposit.*` webhook events in `api/db_utils.py` and add Pydantic models in `api/pydantic_models.py` with tests.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route integration tests.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests.
- [x] Task 7: Implement Streamlit 3-tab operations board and resident session widget in `app/sidebar.py` with UI tests.
- [x] Task 8: Bump version to `0.54.0` and update `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] Task 9: Final self-review, full local CI-parity verification, remote CI green check, and Draft PR delivery.

## v0.53.0 — Preventative Maintenance, Seasonal HVAC/Fire Safety & Unit Compliance Engine (COMPLETED)

Fix the date-dependent baseline CI failure in `tests/test_move_logistics.py`, and deliver an end-to-end Preventative Maintenance, Seasonal HVAC/Fire Safety Inspections & Unit Compliance Engine (`api/preventative_maintenance.py`). The system manages recurring property-wide and unit-level preventative maintenance programs (HVAC filter replacements, smoke/CO detector testing, fire sprinkler/extinguisher checks, water heater flushes, seasonal winterization), scheduled unit inspection tasks (`pm_schedules`, `pm_tasks`), formal 24h/48h legal Notice of Entry tracking (`entry_notice_sent`, `entry_notice_at`, `resident_consent_status`), automatic conversion of failed inspections into maintenance work orders (`work_orders`), conversational RAG grounding (`[PREVENTATIVE MAINTENANCE & SAFETY COMPLIANCE]`), template macro resolution (`{pm_next_inspection_date}`, `{pm_schedule_type}`, `{pm_compliance_status}`, `{pm_entry_notice_status}`, `{pm_overdue_count}`), real-time webhooks (`pm.schedule_created`, `pm.task_scheduled`, `pm.entry_notice_sent`, `pm.task_completed`, `pm.task_failed`, `pm.compliance_overdue`), and a Streamlit operations board with 1-click resident entry notice & scheduling actions.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers, maintenance supervisors, and residents can:
1. Run a 100% green, date-deterministic CI baseline (fixing the `tests/test_move_logistics.py` seed date collision).
2. Create and manage preventative maintenance programs (`pm_schedules`) by category (`hvac_filter`, `smoke_co_detector`, `fire_safety`, `plumbing_flush`, `winterization`, `pest_prevention`, `appliance_check`) and frequency (`monthly`, `quarterly`, `semi_annual`, `annual`).
3. Generate, assign, and track unit-level preventative maintenance tasks (`pm_tasks`) with status workflows (`scheduled`, `notice_sent`, `in_progress`, `passed`, `failed`, `deferred`, `cancelled`), technician assignment, and checklist results.
4. Issue formal 24h/48h legal Notices of Entry and track resident consent (`pending`, `granted`, `reschedule_requested`, `denied`).
5. Automatically escalate failed safety/HVAC inspections into persistent maintenance `work_orders` and dispatch webhooks.
6. Ground active resident chat sessions with preventative maintenance & safety compliance context and auto-resolve `{pm_next_inspection_date}`, `{pm_schedule_type}`, `{pm_compliance_status}`, `{pm_entry_notice_status}`, and `{pm_overdue_count}` macros.
7. Manage schedules, unit compliance tasks, entry notices, and safety KPIs in an interactive Streamlit operations board.

### Scope
- **CI Baseline Repair**: Fix `tests/test_move_logistics.py` hardcoded date collision with dynamic seed date.
- `api/preventative_maintenance.py`: SQLite tables `pm_schedules` and `pm_tasks` with indexes, foreign keys to `units` and `tenants`, seed data, CRUD helpers, entry notice workflow, inspection pass/fail + work order escalation, and `get_pm_metrics_summary()`.
- `api/pydantic_models.py` & `api/db_utils.py`: Request/response schemas, enums, and 6 new `pm.*` webhook event types.
- `api/main.py`: REST endpoints for `/pm/schedules*`, `/pm/tasks*`, `/pm/metrics`, `/units/{id}/pm/summary`, `/tenants/{id}/pm/summary`, and 1-click session actions `POST /sessions/{id}/send-pm-entry-notice` and `POST /sessions/{id}/schedule-pm-task`.
- `api/tenant_context.py`: RAG prompt grounding block `[PREVENTATIVE MAINTENANCE & SAFETY COMPLIANCE]` and 5 macro variables.
- `app/api_utils.py` & `app/sidebar.py`: Typed client API wrappers, 4-tab `🔧 Preventative Maintenance` sidebar board, and 1-click resident profile PM action widget.
- Tests: `tests/test_preventative_maintenance.py`, `tests/test_pm_routes.py`, plus updates to `tests/test_models.py`, `tests/test_tenant_context.py`, `tests/test_app_api_utils.py`, `tests/test_app_ui.py`.

### Validation & CI Plan
- Local CI-parity: `python -m ruff check api/ app/ tests/ scripts/`, `python -m mypy api/ app/ scripts/`, secret scan, and `python -m pytest --cov=api --cov=app tests/ -q` (>= 80% coverage).
- Remote CI: GitHub Actions `test` and `e2e` jobs 100% green on `phase/v0.53.0-preventative-maintenance-compliance`.

### Exclusions
- Automated SMS/email delivery via external Twilio/SendGrid gateways (handled via webhook payload dispatch; out of scope for local-first core).
- IoT smart thermostat telemetry ingestion (covered separately by `api/utilities.py` submetering).

### Acceptance Criteria
- [x] AC1: Baseline CI failure in `tests/test_move_logistics.py` fixed and verified deterministic across all dates.
- [x] AC2: Core SQLite schema, enums, CRUD, entry notice, work-order escalation, metrics, and seeds in `api/preventative_maintenance.py`.
- [x] AC3: Pydantic schemas in `api/pydantic_models.py` and webhook event types in `api/db_utils.py`.
- [x] AC4: RESTful FastAPI endpoints and 1-click session actions in `api/main.py`.
- [x] AC5: RAG prompt grounding and macro variable resolution in `api/tenant_context.py`.
- [x] AC6: Streamlit API client wrappers in `app/api_utils.py`.
- [x] AC7: Streamlit UI Preventative Maintenance board and 1-click resident widget in `app/sidebar.py`.
- [x] AC8: Comprehensive unit and integration tests passing with >= 80% coverage.
- [x] AC9: Version bump to `0.53.0` and documentation updates in `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] AC10: All local CI-parity checks and remote CI workflow runs pass 100%.

### Micro-Task Breakdown
- [x] Task 1: Fix flaky date collision in `tests/test_move_logistics.py` to restore 100% green baseline CI.
- [x] Task 2: Implement `api/preventative_maintenance.py` schema, enums, seeds, CRUD, entry notice, fail-to-work-order escalation, and metrics in atomic micro-commits with tests in `tests/test_preventative_maintenance.py`.
- [x] Task 3: Add Pydantic schemas in `api/pydantic_models.py` and webhook events in `api/db_utils.py` with tests in `tests/test_models.py`.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with tests in `tests/test_pm_routes.py`.
- [x] Task 5: Implement RAG prompt grounding and macro variables in `api/tenant_context.py` with tests in `tests/test_tenant_context.py`.
- [x] Task 6: Implement Streamlit client API helpers in `app/api_utils.py` with tests in `tests/test_app_api_utils.py`.
- [x] Task 7: Implement Streamlit UI operations board and session widget in `app/sidebar.py` with tests in `tests/test_app_ui.py`.
- [x] Task 8: Version bump to `0.53.0` and update `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] Task 9: Final self-review, local CI-parity verification, remote CI green check, and Draft PR delivery.

## v0.52.0 — Resident Subletting, Lease Assignment & Guest Room Occupancy Verification Engine (COMPLETED)

Provide property managers, leasing coordinators, and residents with an end-to-end resident subletting lifecycle, roommate replacement workflows, guest room occupancy tracking, short-term rental / Airbnb violation detection, administrative fee assessment to rent ledgers, conversational RAG grounding, and Streamlit management operations hub. The system coordinates sublet requests (`sublet_requests` per tenant and unit with subtenant identity, sublet type [full_unit, partial_room, roommate_replacement], lease term, monthly rent, administrative review fee, approval status), registered occupants and temporary long-term guests (`sublet_occupants` tracking ID verification, background checks, check-in and check-out dates), short-term rental violation alerts (`unauthorized_rental_alerts`), administrative fee posting directly to resident rent ledgers (`billing_transactions`), grounds active sublet and occupancy status in conversational turns (`[RESIDENT SUBLETTING, LEASE ASSIGNMENT & GUEST OCCUPANCY]`), and resolves canned template macros (`{sublet_status}`, `{sublet_start_date}`, `{sublet_end_date}`, `{subtenant_name}`, `{sublet_fee}`, `{max_occupancy_limit}`, `{current_occupancy_count}`). Real-time webhooks (`sublet.requested`, `sublet.approved`, `sublet.rejected`, `sublet.cancelled`, `sublet.violation_detected`, `sublet.fee_assessed`) keep property operations and leasing teams alerted.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers and residents can:
1. Submit, view, verify, and process resident sublet requests (`sublets`) with sublet type (`full_unit`, `partial_room`, `roommate_replacement`), subtenant personal/contact info, proposed dates, and approval workflow (`pending`, `background_check`, `approved`, `rejected`, `active`, `completed`, `cancelled`).
2. Register and track subtenants and long-term guests (`sublet_occupants`) with ID verification, background check status, relationship to leaseholder, check-in and check-out dates, and active occupancy counting.
3. Automatically assess administrative review / lease assignment fees ($150.00 default) directly to resident rent ledgers (`billing_transactions` via `api/billing.py`) upon sublet authorization.
4. Detect, investigate, and record unauthorized short-term rental listings (e.g. Airbnb, VRBO) with alert statuses (`suspected`, `investigating`, `confirmed_violation`, `cleared`) and violation fine assessments.
5. Calculate unit occupancy thresholds (2 persons per bedroom + 1) and flag over-occupancy compliance risks.
6. Ground active resident chat sessions with sublet and occupancy status and resolve `{sublet_status}`, `{sublet_start_date}`, `{sublet_end_date}`, `{subtenant_name}`, `{sublet_fee}`, `{max_occupancy_limit}`, `{current_occupancy_count}` macros.
7. Manage sublet requests, registered occupants, unauthorized rental alerts, and occupancy KPIs in an interactive Streamlit operations board.

### Scope
- `api/sublets.py`:
  - SQLite tables `sublet_requests`, `sublet_occupants`, and `unauthorized_rental_alerts` with indexes, foreign keys to `tenants` and `units`, and realistic seed records.
  - Enums: `SubletType`, `SubletStatus`, `OccupantType`, `OccupantStatus`, `RentalAlertStatus`.
  - CRUD operations, approval/rejection workflow, fee posting helper, occupant registration, occupancy limit calculation, and metrics summary `get_sublet_metrics_summary()`.
- `api/pydantic_models.py`:
  - Request/response schemas for sublets, occupants, alerts, session actions, and summary metrics.
- `api/db_utils.py`:
  - Webhook event types for sublet lifecycle, violations, and fee assessments.
- `api/main.py`:
  - REST endpoints for `/sublets`, `/sublets/{id}/approve`, `/sublets/{id}/reject`, `/sublets/{id}/occupants`, `/sublets/unauthorized-alerts`, `/sublets/metrics`, unit/tenant sublets, and 1-click session actions `POST /sessions/{id}/submit-sublet-request` and `POST /sessions/{id}/report-unauthorized-rental`.
- `api/tenant_context.py`:
  - RAG prompt grounding block `[RESIDENT SUBLETTING, LEASE ASSIGNMENT & GUEST OCCUPANCY]` and macro variable resolution.
- `app/api_utils.py`:
  - Typed client API wrappers for subletting and occupancy endpoints.
- `app/sidebar.py`:
  - Streamlit `🤝 Subletting & Guest Occupancy` sidebar board with 4 tabs and resident profile quick subletting action widget.
- Tests:
  - Unit tests for engine, models, tenant context, routes, app client, and UI.

### Acceptance Criteria
- [x] AC1: Core SQLite database schema & migrations in `api/sublets.py` with foreign keys to `units` and `tenants` and seeds.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and webhook event definitions in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints in `api/main.py` including session 1-click sublet submission and rental report actions.
- [x] AC4: Tenant RAG context prompt grounding and dynamic macro variable expansion in `api/tenant_context.py`.
- [x] AC5: Streamlit API client utilities in `app/api_utils.py`.
- [x] AC6: Streamlit UI components in `app/sidebar.py` (subletting board & session resident widget).
- [x] AC7: Comprehensive unit and integration test suites passing with >= 80% coverage.
- [x] AC8: Documentation updates in `docs/API.md`, `README.md`, `pyproject.toml`, `api/settings.py`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks and remote CI workflow runs pass 100%.

### Micro-Task Execution Checklist
- [x] Task 1: Document v0.52.0 scope, acceptance criteria, and checklist in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/sublets.py` database schema, models, CRUD helpers, approval workflow, fee posting, occupant management, rental alerts, metrics, and seed data with unit tests in `tests/test_sublets.py`.
- [x] Task 3: Define Pydantic request/response schemas in `api/pydantic_models.py` and webhook events in `api/db_utils.py` with schema tests in `tests/test_models.py`.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route tests in `tests/test_sublet_routes.py`.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests in `tests/test_tenant_context.py`.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests in `tests/test_app_api_utils.py`.
- [x] Task 7: Implement Streamlit UI subletting board and session resident widget in `app/sidebar.py` with tests in `tests/test_app_ui.py`.
- [x] Task 8: Version bump to `0.52.0` and documentation updates in `docs/API.md` and `README.md`.
- [x] Task 9: Final local and remote CI verification, Draft PR delivery, and final delivery report.


## v0.51.0 — Resident Renters Insurance Compliance, Policy Verification & Claims Engine (COMPLETED)

Provide property managers, leasing staff, and residents with an end-to-end renters insurance compliance, COI policy verification, coverage lapse detection, automatic non-compliance fee assessment, resident claim filing, conversational RAG grounding, and Streamlit management operations hub. The system coordinates insurance policy records (`insurance_policies` per tenant and unit with liability coverage limit, personal property limit, carrier name, policy number, start/expiry dates, interested party verification), automated lapse detection, non-compliance fee assessment directly to resident rent ledgers (`billing_transactions`), insurance claim logging (`water_damage`, `fire_smoke`, `theft_burglary`, `liability`, `storm`, `other`), grounds active insurance compliance status in conversational turns (`[RESIDENT RENTERS INSURANCE & COVERAGE COMPLIANCE]`), and resolves canned template macros (`{insurance_policy_status}`, `{insurance_carrier}`, `{insurance_policy_number}`, `{insurance_liability_coverage}`, `{insurance_expiration_date}`, `{insurance_compliance_fee}`). Real-time webhooks (`insurance.policy_submitted`, `insurance.policy_verified`, `insurance.policy_expired`, `insurance.claim_filed`, `insurance.fee_assessed`) keep operations and residents alerted.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers and residents can:
1. Register, view, verify, and inspect renters insurance policies (`policies`) per resident and unit with carrier name, policy number, liability limits (minimum $100,000 required), personal property limits, and additional interested party status.
2. Automatically flag expiring (within 30 days) and expired policies with status transitions (`active`, `expiring_soon`, `expired`, `lapsed`, `pending_verification`, `rejected`).
3. Automatically assess non-compliance force-placed coverage fees ($25.00/mo default) directly to resident rent ledgers (`api/billing.py`) when policies lapse.
4. File and track resident insurance claims with incident summaries, estimated losses, deductible amounts, adjuster contact info, and claim statuses (`submitted`, `under_review`, `approved`, `settled`, `denied`).
5. Ground active resident chat sessions with insurance policy status and resolve `{insurance_policy_status}`, `{insurance_carrier}`, `{insurance_liability_coverage}`, `{insurance_expiration_date}`, `{insurance_compliance_fee}`, and related template macros.
6. Manage insurance policies, compliance verification queue, active resident claims, and portfolio compliance KPIs in an interactive Streamlit operations board.

### Scope
- `api/insurance.py`:
  - SQLite tables `insurance_policies` and `insurance_claims` with indexes, foreign keys to `tenants` and `units`, and default seed records.
  - Enums: `InsurancePolicyStatus`, `InsuranceClaimType`, `InsuranceClaimStatus`.
  - CRUD operations, verification workflow, lapse check helper, fee posting helper, and metrics aggregator `get_insurance_metrics_summary()`.
  - Default seed data for property units and residents.
- `api/pydantic_models.py`:
  - Request/response schemas for policies, verification, claims, session actions, and summary metrics.
- `api/db_utils.py`:
  - Webhook event types for insurance compliance and claims lifecycle.
- `api/main.py`:
  - REST endpoints for `/insurance/policies`, `/insurance/claims`, `/insurance/metrics`, unit/tenant summaries, and session actions `POST /sessions/{id}/submit-insurance` and `POST /sessions/{id}/file-insurance-claim`.
- `api/tenant_context.py`:
  - RAG prompt grounding block `[RESIDENT RENTERS INSURANCE & COVERAGE COMPLIANCE]` and macro variables.
- `app/api_utils.py`:
  - Typed client API wrappers for insurance endpoints.
- `app/sidebar.py`:
  - Streamlit `🛡️ Renters Insurance & Compliance` sidebar board with 4 tabs and resident profile quick insurance actions.
- Tests:
  - Unit tests for engine, models, tenant context, routes, app client, and UI.

### Acceptance Criteria
- [x] AC1: Core SQLite database schema & migrations in `api/insurance.py` with foreign keys to `units` and `tenants` and seeds.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and webhook event definitions in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints in `api/main.py` including session 1-click insurance submission and claim filing actions.
- [x] AC4: Tenant RAG context prompt grounding and dynamic macro variable expansion in `api/tenant_context.py`.
- [x] AC5: Streamlit API client utilities in `app/api_utils.py`.
- [x] AC6: Streamlit UI components in `app/sidebar.py` (insurance board & session resident widget).
- [x] AC7: Comprehensive unit and integration test suites passing with >= 80% coverage.
- [x] AC8: Documentation updates in `docs/API.md`, `README.md`, `pyproject.toml`, `api/settings.py`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks and remote CI workflow runs pass 100%.

### Micro-Task Breakdown
- [x] Task 1: Document v0.51.0 scope, acceptance criteria, and checklist in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/insurance.py` database schema, models, CRUD helpers, verification, fee assessment, metrics, and seed data with unit tests in `tests/test_insurance.py`.
- [x] Task 3: Define Pydantic request/response schemas in `api/pydantic_models.py` and webhook events in `api/db_utils.py` with schema tests in `tests/test_models.py`.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route tests in `tests/test_insurance_routes.py`.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests in `tests/test_tenant_context.py`.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests in `tests/test_app_api_utils.py`.
- [x] Task 7: Implement Streamlit UI insurance board and session resident widget in `app/sidebar.py` with tests in `tests/test_app_ui.py`.
- [x] Task 8: Version bump to `0.51.0` and documentation updates in `docs/API.md` and `README.md`.
- [x] Task 9: Final local and remote CI verification, Draft PR delivery, and final delivery report.


## v0.50.0 — Resident Utility Submetering, Energy & Water Consumption & Billing Splits Engine (COMPLETED)

Provide property managers, facility engineers, and residents with an end-to-end utility submetering, meter reading telemetry, consumption anomaly and water leak detection, ratio utility billing (RUBS), conversational RAG grounding, and Streamlit management operations hub. The system coordinates submeter registry (`electricity`, `water`, `gas`, `sewer`, `trash`), records periodic meter readings, flags consumption spikes and leak anomalies (>50% variance from historical average), computes utility billing splits and invoices linked to resident rent ledgers (`billing_transactions`), grounds active utility and meter context in conversational turns (`[RESIDENT UTILITY METERS, USAGE & SUBMETERING]`), and resolves canned template macros (`{primary_meter_status}`, `{latest_electric_kwh}`, `{latest_water_gallons}`, `{latest_utility_total}`, `{utility_anomaly_alert}`, `{utility_invoice_status}`). Real-time webhooks (`utility.meter_registered`, `utility.reading_recorded`, `utility.anomaly_detected`, `utility.invoice_posted`, `utility.dispute_opened`) keep facilities and residents alerted.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers and residents can:
1. Register, view, and inspect submeters per unit (`electricity`, `water`, `gas`, `sewer`, `trash`) with serial numbers, measurement units, and operational status (`active`, `inactive`, `faulty`).
2. Log manual audits, smart telemetry, and resident self-reported meter readings with prior-reading validation and consumption delta computation.
3. Automatically flag abnormal consumption spikes and potential plumbing leaks (>50% variance against rolling baseline) with anomaly alert notes.
4. Generate monthly utility statements and post charges directly to resident rent ledgers (`api/billing.py`).
5. Ground active resident chat sessions with utility usage and resolve `{latest_electric_kwh}`, `{latest_water_gallons}`, `{utility_anomaly_alert}`, and related template macros.
6. Manage utility telemetry, monthly billing statements, leak alarms, and portfolio consumption KPIs in an interactive Streamlit operations board.

### Scope
- `api/utilities.py`:
  - SQLite tables `utility_meters`, `utility_readings`, `utility_invoices`, and `utility_disputes` with indexes, foreign keys to `units` and `tenants`, and seed records.
  - Enums: `UtilityMeterType`, `MeterStatus`, `ReadingSource`, `UtilityInvoiceStatus`, `DisputeStatus`.
  - CRUD operations, consumption delta calculation, anomaly detection, ledger posting helper, and metrics aggregator `get_utility_metrics_summary()`.
  - Default seed data for property units and residents.
- `api/pydantic_models.py`:
  - Request/response schemas for meters, readings, invoices, disputes, session actions, and summary metrics.
- `api/db_utils.py`:
  - Webhook event types for utility submetering lifecycle.
- `api/main.py`:
  - REST endpoints for `/utilities/meters`, `/utilities/readings`, `/utilities/invoices`, `/utilities/metrics`, unit/tenant summaries, and session actions `POST /sessions/{id}/record-meter-reading` and `POST /sessions/{id}/report-utility-leak`.
- `api/tenant_context.py`:
  - RAG prompt grounding block `[RESIDENT UTILITY METERS, USAGE & SUBMETERING]` and macro variables.
- `app/api_utils.py`:
  - Typed client API wrappers for utility endpoints.
- `app/sidebar.py`:
  - Streamlit `⚡ Utilities & Submetering` sidebar board with 4 tabs and resident profile quick utility actions.
- Tests:
  - Unit tests for engine, models, tenant context, routes, app client, and UI.

### Acceptance Criteria
- [x] AC1: Core SQLite database schema & migrations in `api/utilities.py` with foreign keys to `units` and `tenants` and seeds.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and webhook event definitions in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints in `api/main.py` including session 1-click meter reading and leak reporting actions.
- [x] AC4: Tenant RAG context prompt grounding and dynamic macro variable expansion in `api/tenant_context.py`.
- [x] AC5: Streamlit API client utilities in `app/api_utils.py`.
- [x] AC6: Streamlit UI components in `app/sidebar.py` (utility board & session resident widget).
- [x] AC7: Comprehensive unit and integration test suites passing with >= 80% coverage.
- [x] AC8: Documentation updates in `docs/API.md`, `README.md`, `pyproject.toml`, `api/settings.py`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks and remote CI workflow runs pass 100%.

### Micro-Task Breakdown
- [x] Task 1: Document v0.50.0 scope, acceptance criteria, and checklist in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/utilities.py` database schema, models, CRUD helpers, anomaly detection, metrics, and seed data with unit tests in `tests/test_utilities.py`.
- [x] Task 3: Define Pydantic request/response schemas in `api/pydantic_models.py` and webhook events in `api/db_utils.py` with schema tests in `tests/test_models.py`.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route tests in `tests/test_utility_routes.py`.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests in `tests/test_tenant_context.py`.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests in `tests/test_app_api_utils.py`.
- [x] Task 7: Implement Streamlit UI utility board and session resident widget in `app/sidebar.py` with tests in `tests/test_app_ui.py`.
- [x] Task 8: Version bump to `0.50.0` and documentation updates in `docs/API.md` and `README.md`.
- [x] Task 9: Final local and remote CI verification, Draft PR delivery, and final delivery report.


## v0.49.0 — Resident Move-In / Move-Out Logistics, Freight Elevator Bookings & Key Handover Engine (COMPLETED)

Provide property managers, leasing coordinators, and residents with an end-to-end move-in/move-out logistics orchestration engine. The system coordinates elevator reservations, loading dock access, moving company insurance/COI tracking, checklist verification, key handovers, and condition sign-offs. Active resident chat conversations automatically ground upcoming move logistics into prompt context (`[MOVE-IN / MOVE-OUT LOGISTICS & ELEVATOR RESERVATIONS]`) and resolve canned response macros (`{move_logistics_type}`, `{move_date}`, `{elevator_slot}`, `{loading_dock_status}`, `{move_checklist_progress}`, `{move_status}`). Real-time webhook events (`move_logistics.scheduled`, `move_logistics.elevator_reserved`, `move_logistics.coi_approved`, `move_logistics.completed`) keep on-site operations and residents aligned.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers and residents can:
1. Schedule and track move-in and move-out events linked to tenants and units with moving types (`move_in`, `move_out`, `internal_transfer`), scheduled dates, and moving companies.
2. Book dedicated freight elevator time windows (`08:00-12:00`, `12:00-16:00`, `16:00-20:00`) and loading dock permits preventing scheduling collisions.
3. Track Certificate of Insurance (COI) verification status (`pending`, `verified`, `waived`, `rejected`) and mover contact information.
4. Execute interactive move checklists (key handover, security deposit verification, walk-through inspection linkage, forwarding address confirmation) with progress percentage.
5. Ground active resident chat sessions with move logistics and resolve `{move_*}` template macros.
6. Track portfolio logistics metrics (scheduled moves, active elevator reservations, pending COIs, completed moves this month).

### Scope
- `api/move_logistics.py`:
  - SQLite tables `move_logistics_events` and `freight_elevator_bookings` with indexes, foreign keys to `tenants` and `units`, and seed records.
  - Enums: `MoveType`, `MoveStatus`, `ElevatorSlot`, `COIStatus`, `ChecklistStep`.
  - CRUD operations and metrics aggregator `get_move_logistics_metrics_summary()`.
  - Conflict prevention for freight elevator slots and loading dock slots.
  - Seed records for Elena Rostova (`tenant_3`, `unit_PH1`).
- `api/pydantic_models.py`:
  - Pydantic models for move logistics events, elevator bookings, checklist updates, session actions, and summary metrics.
- `api/db_utils.py`:
  - Webhook event types for move logistics lifecycle (`move_logistics.scheduled`, `move_logistics.elevator_reserved`, `move_logistics.coi_approved`, `move_logistics.completed`).
- `api/main.py`:
  - REST endpoints for `/move-logistics`, `/move-logistics/{id}`, `/move-logistics/{id}/elevator-booking`, `/move-logistics/{id}/checklist`, `/move-logistics/metrics`, and session 1-click actions `POST /sessions/{id}/schedule-move` and `POST /sessions/{id}/reserve-freight-elevator`.
- `api/tenant_context.py`:
  - RAG prompt grounding block `[MOVE-IN / MOVE-OUT LOGISTICS & ELEVATOR RESERVATIONS]` and macro variables.
- `app/api_utils.py`:
  - Typed client API wrappers for move logistics and elevator booking endpoints.
- `app/sidebar.py`:
  - Streamlit `📦 Move Logistics & Freight Elevators` sidebar management panel (Scheduled Moves, Book Move / Elevator, Mover COI Tracker, Logistics KPIs) and 1-click resident profile move scheduling & elevator reservation actions.
- Tests:
  - Unit tests for engine, models, tenant context, routes, app client, and UI.

### Acceptance Criteria
- [x] AC1: Core SQLite database schema & migrations in `api/move_logistics.py` with foreign keys to `tenants` and `units` and seeds.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and webhook event definitions in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints in `api/main.py` including session 1-click move scheduling and elevator reservation actions.
- [x] AC4: Tenant RAG context prompt grounding and dynamic macro variable expansion in `api/tenant_context.py`.
- [x] AC5: Streamlit API client utilities in `app/api_utils.py`.
- [x] AC6: Streamlit UI components in `app/sidebar.py` (move logistics board & session resident widget).
- [x] AC7: Comprehensive unit and integration test suites passing with >= 80% coverage.
- [x] AC8: Documentation updates in `docs/API.md`, `README.md`, `pyproject.toml`, `api/settings.py`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks and remote CI workflow runs pass 100%.

### Micro-Task Breakdown
- [x] Task 1: Document v0.49.0 scope, acceptance criteria, and checklist in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/move_logistics.py` database schema, models, CRUD helpers, metrics, and seed data with unit tests in `tests/test_move_logistics.py`.
- [x] Task 3: Define Pydantic request/response schemas in `api/pydantic_models.py` and webhook events in `api/db_utils.py` with schema tests in `tests/test_models.py`.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route tests in `tests/test_move_logistics_routes.py`.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests in `tests/test_tenant_context.py`.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests in `tests/test_app_api_utils.py`.
- [x] Task 7: Implement Streamlit UI move logistics board and session resident widget in `app/sidebar.py` with tests in `tests/test_app_ui.py`.
- [x] Task 8: Version bump to `0.49.0` and documentation updates in `docs/API.md` and `README.md`.
- [x] Task 9: Final local and remote CI verification, Draft PR delivery, and final delivery report.

## v0.48.0 — Community Announcements, Emergency Broadcast Alerts & Resident Concierge Requests Engine (COMPLETED)

Provide property managers and residents with a full-lifecycle community announcements, emergency building broadcast alerts, resident acknowledgment tracking, and concierge service request management engine. Operators publish building notices (emergency repairs, elevator maintenance, severe weather, social events, policy reminders), broadcast urgent alerts requiring resident acknowledgment, monitor read/acknowledgment rates, and fulfill resident concierge requests (dry cleaning, package holds, contractor entry permissions, special assistance). Active resident chat conversations automatically ground open announcements, emergency alerts, and concierge requests into prompt context (`[COMMUNITY ANNOUNCEMENTS & ACTIVE BUILDING ALERTS]`) and resolve canned response macros (`{active_announcements_count}`, `{active_emergency_alerts_count}`, `{latest_alert_headline}`, `{latest_alert_priority}`, `{alert_acknowledgment_status}`, `{concierge_requests_count}`). Real-time webhook events (`announcement.published`, `emergency_alert.broadcast`, `announcement.acknowledged`, `concierge.requested`, `concierge.fulfilled`) keep on-site staff, concierge, and residents continuously aligned.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers and residents can:
1. Publish, filter, and manage community announcements and emergency alerts with classifications, priority levels, visibility windows, and target audience scopes (portfolio-wide, building-wide, or unit-specific).
2. Broadcast urgent/emergency building notices that track individual resident acknowledgment timestamps.
3. Submit and fulfill resident concierge service requests (package holding, dry cleaning, service vendor entry permits, key checkouts) with tracking numbers (`CON-2026-XXXX`).
4. Ground active resident chat sessions with active building notices and resolve `{announcement_*}` and `{alert_*}` template macros.
5. Track portfolio broadcast compliance and concierge operational metrics (active alerts, acknowledgment rates, pending concierge tasks).

### Scope
- `api/announcements.py`:
  - SQLite tables `community_announcements`, `announcement_acknowledgments`, and `concierge_requests` with indexes, foreign keys, and seed records.
  - Enums: `AnnouncementCategory`, `AnnouncementPriority`, `AnnouncementScope`, `AnnouncementStatus`, `ConciergeType`, `ConciergeStatus`.
  - CRUD operations and metrics aggregator `get_announcements_metrics_summary()`.
  - Seed records for Elena Rostova (`tenant_3`, `unit_PH1`).
- `api/pydantic_models.py`:
  - Pydantic models for announcements, acknowledgments, concierge requests, session actions, and metrics.
- `api/db_utils.py`:
  - Webhook event types for announcement and concierge lifecycle.
- `api/main.py`:
  - REST endpoints for `/announcements`, `/announcements/{id}/acknowledge`, `/concierge`, `/announcements/metrics`, and session 1-click actions `POST /sessions/{id}/acknowledge-alert` and `POST /sessions/{id}/request-concierge`.
- `api/tenant_context.py`:
  - RAG prompt grounding block `[COMMUNITY ANNOUNCEMENTS & ACTIVE BUILDING ALERTS]` and macro variables.
- `app/api_utils.py`:
  - Typed client API wrappers for announcement and concierge endpoints.
- `app/sidebar.py`:
  - Streamlit `📢 Announcements & Emergency Alerts` sidebar management panel (Active Notices, Publish Notice, Concierge Desk, Broadcast KPIs) and 1-click resident profile alert acknowledgment & concierge actions.
- Tests:
  - Unit tests for engine, models, tenant context, routes, app client, and UI.

### Acceptance Criteria
- [x] AC1: Core SQLite database schema & migrations in `api/announcements.py` with foreign keys to `tenants` and `units` and seeds.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and webhook event definitions in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints in `api/main.py` including session 1-click alert acknowledgment and concierge request actions.
- [x] AC4: Tenant RAG context prompt grounding and dynamic macro variable expansion in `api/tenant_context.py`.
- [x] AC5: Streamlit API client utilities in `app/api_utils.py`.
- [x] AC6: Streamlit UI components in `app/sidebar.py` (announcements board & session resident widget).
- [x] AC7: Comprehensive unit and integration test suites passing with >= 80% coverage.
- [x] AC8: Documentation updates in `docs/API.md`, `README.md`, `pyproject.toml`, `api/settings.py`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks and remote CI workflow runs pass 100%.

### Micro-Task Breakdown
- [x] Task 1: Document v0.48.0 scope, acceptance criteria, and checklist in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/announcements.py` database schema, models, CRUD helpers, metrics, and seed data with unit tests in `tests/test_announcements.py`.
- [x] Task 3: Define Pydantic request/response schemas in `api/pydantic_models.py` and webhook events in `api/db_utils.py` with schema tests in `tests/test_models.py`.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route tests in `tests/test_announcement_routes.py`.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests in `tests/test_tenant_context.py`.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests in `tests/test_app_api_utils.py`.
- [x] Task 7: Implement Streamlit UI announcements board and session resident widget in `app/sidebar.py` with tests in `tests/test_app_ui.py`.
- [x] Task 8: Version bump to `0.48.0` and documentation updates in `docs/API.md` and `README.md`.
- [x] Task 9: Final local and remote CI verification, Draft PR delivery, and final delivery report.

## v0.47.0 plan — Resident Incident Reports, Community Violations, Security Patrols & Notice-to-Cure Engine ✅ COMPLETED

Give property managers, leasing staff, and residents an automated incident reporting, community violation notice, notice-to-cure, fine assessment, appeal review, and security patrol log engine. Operators log community incidents (noise complaints, common area damage, smoking infractions, pet waste, unauthorized alterations), issue formal notices to cure with statutory deadlines (e.g. 3-day notice, 7-day cure window), assess standard violation fines to the resident billing ledger, review appeals submitted by residents, and monitor compliance KPIs. Active resident chat conversations automatically ground open incidents, violation notices, and appeal statuses into prompt context (`[RESIDENTIAL INCIDENTS & COMMUNITY VIOLATIONS]`) and resolve canned response macros (`{active_violations_count}`, `{primary_violation_type}`, `{notice_type}`, `{cure_deadline}`, `{fine_amount}`, `{appeal_status}`). Real-time webhook events (`incident.reported`, `violation.notice_issued`, `violation.fine_assessed`, `violation.appeal_resolved`) keep property operations, security, and legal teams synchronized.

### Objective & Demonstrable End-to-End Outcome
Via the API and Streamlit UI, property managers and residents can:
1. Log and review property incidents (incident type, severity, reporting party, description, unit/location).
2. Issue formal community violation notices to residents with violation classifications, notice types (`warning`, `first_cure_notice`, `final_cure_notice`, `fine_notice`), cure deadlines, and fine amounts.
3. Automatically assess violation fines directly into the tenant's unit billing ledger.
4. Process resident violation appeals with status tracking (`submitted`, `under_review`, `waived`, `upheld`).
5. Track property compliance and security metrics (total incidents, open violations, assessed fines, collected fines, active appeals).
6. Ground active resident chat sessions with violation notices and resolve `{violation_*}` and `{notice_*}` macro variables dynamically.

### Scope
- `api/incidents.py`:
  - SQLite tables `community_incidents`, `violation_notices`, and `violation_appeals` with indexes and foreign keys.
  - Enums: `IncidentType`, `IncidentSeverity`, `IncidentStatus`, `NoticeType`, `ViolationStatus`, `AppealStatus`.
  - CRUD operations and metrics aggregator `get_incident_metrics_summary()`.
  - Seed data: sample noise incident, cure notice, and appeal for Elena Rostova (`tenant_3`, `unit_PH1`).
- `api/pydantic_models.py`:
  - Pydantic models for incidents, notices, appeals, session actions, and metrics.
- `api/db_utils.py`:
  - Webhook event types for incident and violation lifecycle.
- `api/main.py`:
  - REST endpoints for `/incidents`, `/violations`, `/appeals`, `/incidents/metrics`, and session 1-click actions `POST /sessions/{id}/issue-violation-notice` and `POST /sessions/{id}/submit-violation-appeal`.
- `api/tenant_context.py`:
  - RAG prompt grounding block `[RESIDENTIAL INCIDENTS & COMMUNITY VIOLATIONS]` and macro variables.
- `app/api_utils.py`:
  - Typed client API wrappers for incident and violation endpoints.
- `app/sidebar.py`:
  - Streamlit `🚨 Incidents & Community Violations` sidebar management panel (Incidents, Notices, Appeals, KPIs) and 1-click resident profile violation notice & appeal actions.
- Tests:
  - Unit tests for engine, models, tenant context, routes, app client, and UI.

### Acceptance Criteria
- [x] AC1: Core SQLite database schema & migrations in `api/incidents.py` with foreign keys to `tenants` and `units` and seeds.
- [x] AC2: Pydantic schemas in `api/pydantic_models.py` and webhook event definitions in `api/db_utils.py`.
- [x] AC3: RESTful FastAPI endpoints in `api/main.py` including session 1-click issue-notice and submit-appeal actions.
- [x] AC4: Tenant RAG context prompt grounding and dynamic macro variable expansion in `api/tenant_context.py`.
- [x] AC5: Streamlit API client utilities in `app/api_utils.py`.
- [x] AC6: Streamlit UI components in `app/sidebar.py` (incidents & violations board & session widget).
- [x] AC7: Comprehensive unit and integration test suites passing with >= 80% coverage.
- [x] AC8: Documentation updates in `docs/API.md`, `README.md`, `pyproject.toml`, `api/settings.py`, and `docs/PROGRESS.md`.
- [x] AC9: All local CI-parity checks and remote CI workflow runs pass 100%.

### Micro-Task Breakdown
- [x] Task 1: Document v0.47.0 scope, acceptance criteria, and checklist in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/incidents.py` database schema, models, CRUD helpers, metrics, and seed data with unit tests in `tests/test_incidents.py`.
- [x] Task 3: Define Pydantic request/response schemas in `api/pydantic_models.py` and webhook events in `api/db_utils.py` with schema tests in `tests/test_models.py`.
- [x] Task 4: Implement FastAPI endpoints and 1-click session actions in `api/main.py` with route tests in `tests/test_incident_routes.py`.
- [x] Task 5: Implement RAG prompt grounding and macro variable resolution in `api/tenant_context.py` with tests in `tests/test_tenant_context.py`.
- [x] Task 6: Implement Streamlit API client wrappers in `app/api_utils.py` with tests in `tests/test_app_api_utils.py`.
- [x] Task 7: Implement Streamlit UI incident board and session resident widget in `app/sidebar.py` with tests in `tests/test_app_ui.py`.
- [x] Task 8: Version bump to `0.47.0` and documentation updates in `docs/API.md` and `README.md`.
- [x] Task 9: Final local and remote CI verification, Draft PR delivery, and final delivery report.

## v0.6.0 plan — Document collections ✅ COMPLETED

Big update: user-defined collections scope documents, retrieval, and the UI
(multi-tenancy stepping stone, no new deps).

- [x] DB: `collection` column on `document_store` with migration for existing DBs
- [x] Chroma: `collection` chunk metadata + filter support
- [x] API: `collection` on upload, `collections[]` filter on chat, `?collection=` on list
- [x] UI: collection picker scoping upload, chat, and document list
- [x] Per-IP daily token quotas (`TOKEN_DAILY_BUDGET_EST`, 0 = off)
- [x] Code-quality pass: dead code, import hygiene, warning-free tests

---

## Phase 1: Code Quality & Developer Experience (Week 1) ✅ COMPLETED

### 1.1 Add linting and formatting
- [x] Add `ruff` for fast Python linting
- [x] Add `black` for code formatting
- [x] Add `mypy` for type checking
- [x] Configure pre-commit hooks
- [x] Update CI to run linting/type-checking

### 1.2 Improve project structure
- [x] Add `pyproject.toml` with modern Python packaging
- [x] Move config to `pyproject.toml` (ruff, black, mypy, pytest)
- [x] Add `uv` support for faster dependency management

### 1.3 Enhance testing
- [x] Add integration tests for full RAG pipeline
- [x] Add test coverage reporting
- [x] Add contract tests for API schemas

---

## Phase 2: Core Features & Reliability (Week 2)

### 2.1 Streaming responses ✅ COMPLETED
- [x] Implement streaming chat endpoint (`/chat/stream`)
- [x] Update Streamlit UI for streaming display
- [x] Add Server-Sent Events (SSE) support

### 2.2 Document processing improvements ✅ COMPLETED
- [x] Add configurable chunking strategies (semantic, recursive, markdown-aware)
- [x] Extract and store document metadata (author, date, page count)
- [x] Add document preview/thumbnails
- [x] Support more file types (txt, md, csv)

### 2.3 Search & retrieval enhancements ✅ COMPLETED (scoped)
- [x] Add hybrid search helper (BM25 + vector, lazy import + vector fallback)
- [x] Add metadata filtering helper (by file_id / filename)
- [x] Wire file_ids / hybrid flags through `/chat` + RAG chain
- [x] Query expansion with RRF fusion (v0.8.0, dependency-free)
- [x] Lexical rerank retriever (v0.10.0, dependency-free baseline)
- [ ] Cross-encoder reranking (deferred: needs new model dependency)

### 2.4 Error handling & resilience ✅ COMPLETED
- [x] Add retry with exponential backoff for Chroma indexing
- [x] Add request-ID middleware (X-Request-ID echo/generate)
- [x] Add upload size limits + chunk-param validation
- [x] Improve error messages and codes (400/404/413/502 plus validation)

---

## Phase 3: Observability & Monitoring (Week 3, IN PROGRESS)

### 3.1 Logging improvements ✅ COMPLETED
- [x] Structured JSON logging (opt-in via LOG_FORMAT=json)
- [x] Correlation IDs for request tracing (X-Request-ID middleware)
- [x] Log levels via LOG_LEVEL (root logger)

### 3.2 Metrics & tracing ✅ COMPLETED (scoped)
- [x] Add lightweight `/metrics` + `/metrics.json` (in-memory counters)
- [x] Add per-route latency averages (no new deps)
- [x] Surface backend metrics in the Streamlit sidebar
- [x] Approximate token-usage counters (char-based estimate)
- [x] Ops dashboard = Streamlit metrics panel + `/metrics` scrape endpoint
- [ ] Integrate OpenTelemetry (deferred: needs py3.11/3.12 verification)
- [ ] Add LangSmith/LangFuse integration (already env-supported)

### 3.3 Health checks ✅ COMPLETED
- [x] Deep health checks (`/health/ready`: DB + Chroma dir; `/health/live`)
- [x] Readiness/liveness probes for Kubernetes (`/health/live`, `/health/ready`)

---

## Phase 4: Security & Production Hardening (Week 4, IN PROGRESS)

### 4.1 Authentication & Authorization (opt-in, no new deps) ✅ COMPLETED (scoped)
- [x] Optional API-key auth (`API_KEY` env; `X-API-Key` on chat/upload/delete)
- [ ] JWT token support (deferred: needs new dep + key management)
- [ ] Role-based access control (deferred: needs identity model)

### 4.2 Rate limiting & quotas (opt-in, no new deps) ✅ COMPLETED (scoped)
- [x] Per-IP sliding-window rate limiting (`RATE_LIMIT_PER_MIN`, 0 = off)
- [x] Approximate token-usage metering (char-based estimate in metrics)
- [x] Daily token quotas per IP (`TOKEN_DAILY_BUDGET_EST` + `GET /quota`)
- [x] Request size limits (`MAX_UPLOAD_MB` enforced → 413)

### 4.3 Data protection (PARTIAL)
- [x] PII redaction in file logs (emails, phones, SSN-like patterns)
- [ ] Encryption at rest for SQLite/Chroma (deferred: needs key management)
- [ ] Secure secret management (`.env` gitignored + secret scan in CI ✅)

---

## Phase 5: Advanced Features (Week 5+)

### 5.1 Multi-tenancy (PARTIAL)
- [x] Collection-scoped stores, retrieval, and UI (v0.6.0 stepping stone)
- [ ] Fully isolated document stores per tenant (deferred: needs identity model)
- [ ] Tenant-aware routing (deferred: needs identity model)

### 5.2 Agentic capabilities
- [ ] Tool use (web search, calculator, SQL)
- [ ] Multi-step reasoning
- [ ] Autonomous document analysis

### 5.3 Evaluation framework (PARTIAL)
- [x] Manual retrieval eval script + golden dataset (`docs/eval/`, needs `OPENAI_API_KEY`)
- [x] Prompt regression tests (fallback + contact + groundedness invariants)
- [ ] Automated RAG evaluation in CI (deferred: needs API credits + fixtures)

### 5.4 UI/UX improvements ✅ COMPLETED (scoped)
- [x] Conversation history sidebar (past sessions via `GET /sessions` + history)
- [x] Accept md/txt/csv in the Streamlit uploader (backend already supports them)
- [x] Dark mode (`.streamlit/config.toml`, shipped in the image)
- [ ] Document annotation/highlighting (deferred)
- [ ] Mobile responsive design (deferred)

---

## Phase 6: DevOps & Deployment (Ongoing)

### 6.1 Containerization ✅ COMPLETED (scoped)
- [x] Multi-stage Dockerfile
- [x] Docker Compose for local dev
- [x] Generic Kubernetes manifests (deployment + service + PVC, live/ready probes)

### 6.2 CI/CD ✅ COMPLETED (scoped)
- [x] Tag-triggered release workflow (tests + GitHub release)
- [x] Staging/production compose overlays + environment matrix
- [x] Database migrations (`migrate_document_store()` + table bootstrapping)

### 6.3 Documentation (PARTIAL)
- [x] API reference (`docs/API.md`; OpenAPI/Swagger auto-served at `/docs`)
- [x] Architecture notes (`docs/ARCHITECTURE.md`)
- [x] Contribution guide (`docs/CONTRIBUTING.md`)
- [x] Architecture decision records (`docs/adr/001-lazy-langchain-imports.md`)
- [x] Runbooks (`docs/RUNBOOK.md`)
---

## v0.61.0 — Appliance & Asset Warranty Registry, Lifecycle Tracking & Replacement Planning Engine (COMPLETED)

Deliver an end-to-end Appliance & Asset Warranty Registry, Lifecycle Tracking & Replacement Planning Engine (pi/assets.py) integrated with FastAPI, conversational RAG grounding, template macros, real-time webhooks, and the Streamlit operations hub.

### Scope & Outcome
Via the API and Streamlit UI, property managers and maintenance teams can:
1. Register and track unit appliances and capital assets (unit_assets) with category, manufacturer, model, serial number, install date, purchase price, expected lifespan, warranty expiry, and condition.
2. Track warranty health (ctive, expiring_soon, expired, 
one) and automatic repair-vs-replace recommendations based on cumulative repair spend (>= 50% of purchase price) or end-of-life status.
3. Log service and repair records (sset_service_logs) with automatic repair-cost rollups and webhook notifications.
4. Decommission or replace assets and inspect unit-level summaries and portfolio KPIs (total asset value, expiring warranties, needs-attention count, repair spend, replacement candidates).
5. Ground active resident support sessions with [UNIT APPLIANCES & WARRANTIES] RAG context and auto-resolve 5 macro variables ({asset_count}, {asset_warranty_active_count}, {asset_warranty_expiring_count}, {asset_needs_attention_count}, {asset_latest_warranty_expiry}).
6. Operate assets, service logs, and warranty alerts from a 3-tab Streamlit sidebar board (🔧 Assets & Warranties) and 1-click session quick-issue widget.

### Acceptance Criteria
- [x] **AC1**: Core engine & SQLite schema (pi/assets.py) with unit_assets and sset_service_logs, seeds, CRUD, service logs, cost rollups, replacement flag, decommission, summaries, and KPIs.
- [x] **AC2**: 12 Pydantic request/response schemas (pi/pydantic_models.py) and 6 sset.* webhook events (pi/db_utils.py).
- [x] **AC3**: FastAPI endpoints for /assets/*, /units/{id}/assets/summary, and /sessions/{id}/assets/submit.
- [x] **AC4**: RAG prompt grounding block [UNIT APPLIANCES & WARRANTIES] and 5 macro variables (pi/tenant_context.py).
- [x] **AC5**: Streamlit API client helpers (pp/api_utils.py).
- [x] **AC6**: 3-tab Streamlit sidebar board (🔧 Assets & Warranties) and 1-click session quick-log widget (pp/sidebar.py).
- [x] **AC7**: Unit and integration tests with >= 80% total coverage.
- [x] **AC8**: Version bumped to  .61.0 and docs updated (docs/API.md, README.md, ROADMAP.md, docs/PROGRESS.md).
- [x] **AC9**: All local CI-parity checks and remote GitHub Actions CI workflow runs pass 100%.

### Validation & CI Plan
- python -m ruff check api/ app/ tests/ scripts/
- python -m mypy api/ app/ scripts/
- python -m pytest (enforces >= 80% coverage)
- Secret scan regex matching .github/workflows/ci.yml
- Remote GitHub Actions CI (	est and e2e jobs)

### Exclusions
- External manufacturer warranty lookup APIs (local-first design, zero new dependencies).
- Receipt/invoice OCR scanning (deferred to future document intelligence phase).

### Micro-Task Breakdown
- [x] Task 1: Define v0.61.0 phase scope in ROADMAP.md and docs/PROGRESS.md.
- [x] Task 2: Implement pi/assets.py with unit tests.
- [x] Task 3: Register sset.* webhook events and add Pydantic schemas with tests.
- [x] Task 4: Add FastAPI endpoints and session submission route with integration tests.
- [x] Task 5: Add RAG prompt grounding and macro variables with tests.
- [x] Task 6: Add Streamlit client API helpers with tests.
- [x] Task 7: Add Streamlit UI operations board and session widget with UI tests.
- [x] Task 8: Bump version to  .61.0 and update documentation.
- [x] Task 9: Self-review, local CI-parity verification, push, remote CI green check, and Draft PR.

---

## v0.62.0 — Pest Control, Treatment Schedules & Extermination Compliance Engine (COMPLETED)

Deliver an end-to-end Pest Control, Treatment Schedules & Extermination Compliance Engine (`api/pest_control.py`) integrated with FastAPI, conversational RAG grounding, template macros, real-time webhooks, and the Streamlit operations hub.

### Scope & Outcome
Via the API and Streamlit UI, property managers and maintenance teams can:
1. Create and track unit pest control reports (`pest_reports`) with pest type, severity, status lifecycle, inspection/treatment dates, entry-notice compliance flag, resident prep confirmation, vendor details, and follow-up scheduling.
2. Log itemized extermination treatments (`pest_treatments`) with treatment method/product, area treated, applicator, re-entry hours, cost, and automatic cost rollup onto the parent report.
3. Advance reports through lifecycle states (`reported` → `inspecting` → `scheduled` → `treated` → `follow_up_needed` → `resolved` / `cancelled`) with automatic overdue follow-up detection and resolution timestamps.
4. Query unit-level pest control summaries and portfolio-wide KPIs (open reports, critical/high severity, overdue follow-ups, pending entry notices, total treatment spend, average resolution days).
5. Ground active resident support sessions with `[UNIT PEST CONTROL & TREATMENTS]` RAG context and auto-resolve 5 macro variables (`{pest_open_count}`, `{pest_critical_count}`, `{pest_follow_up_count}`, `{pest_next_treatment_date}`, `{pest_last_resolved_date}`).
6. Operate pest reports, treatment logs, and compliance alerts from a 3-tab Streamlit sidebar board (`🐛 Pest Control`) and 1-click session quick-report widget.

### Acceptance Criteria
- [x] **AC1**: Core engine & SQLite schema (`api/pest_control.py`) with `pest_reports` and `pest_treatments`, deterministic seeds, CRUD, treatment logging, cost rollups, follow-up/overdue flags, resolve/cancel, unit summaries, and KPIs.
- [x] **AC2**: 12 Pydantic request/response schemas (`api/pydantic_models.py`) and 6 `pest.*` webhook events (`api/db_utils.py`).
- [x] **AC3**: FastAPI endpoints for `/pest-control/*`, `/units/{unit_id}/pest-control/summary`, and `/sessions/{session_id}/pest-control/submit`.
- [x] **AC4**: RAG prompt grounding block `[UNIT PEST CONTROL & TREATMENTS]` and 5 macro variables (`api/tenant_context.py`).
- [x] **AC5**: Streamlit API client helpers (`app/api_utils.py`).
- [x] **AC6**: 3-tab Streamlit sidebar board (`🐛 Pest Control`) and 1-click session quick-report widget (`app/sidebar.py`).
- [x] **AC7**: Unit, model, route, RAG, client, and UI tests with >= 80% total coverage.
- [x] **AC8**: Version bumped to `0.62.0` and docs updated (`docs/API.md`, `README.md`, `ROADMAP.md`, `docs/PROGRESS.md`).
- [x] **AC9**: All local CI-parity checks and remote GitHub Actions CI workflow runs pass 100%.

### Validation & CI Plan
- `python -m ruff check api/ app/ tests/ scripts/`
- `python -m mypy api/ app/ scripts/`
- `python -m pytest` (enforces >= 80% coverage)
- Secret scan regex matching `.github/workflows/ci.yml`
- Remote GitHub Actions CI (`test` and `e2e` jobs)

### Exclusions
- External pest-vendor portal integrations or SMS reminders (local-first design, zero new dependencies).
- Chemical SDS PDF parsing or municipal health-department e-filing (deferred to future compliance automation phase).

### Micro-Task Breakdown
- [x] Task 1: Define v0.62.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/pest_control.py` with unit tests.
- [x] Task 3: Register `pest.*` webhook events and add Pydantic schemas with tests.
- [x] Task 4: Add FastAPI endpoints and session submission route with integration tests.
- [x] Task 5: Add RAG prompt grounding and macro variables with tests.
- [x] Task 6: Add Streamlit client API helpers with tests.
- [x] Task 7: Add Streamlit UI operations board and session widget with UI tests.
- [x] Task 8: Bump version to `0.62.0` and update documentation.
- [x] Task 9: Self-review, local CI-parity verification, push, remote CI green check, and Draft PR.

---

## v0.63.0 — Key & Lockbox Inventory, Master-Key Audit & Rekeying Engine (IN PROGRESS)

Deliver an end-to-end Key & Lockbox Inventory, Master-Key Audit & Rekeying Engine (`api/keys.py`) integrated with FastAPI, conversational RAG grounding, template macros, real-time webhooks, and the Streamlit operations hub.

### Scope & Outcome
Via the API and Streamlit UI, property managers, leasing agents, and maintenance teams can:
1. Register and track physical keys and lockboxes (`key_inventory`) across units and common areas (`unit`, `mailbox`, `storage`, `master`, `gate`, `lockbox`, `other`) with key tag, bitting/serial reference, status (`available`, `checked_out`, `lost`, `rekey_pending`, `retired`), holder info, lockbox location, and rekey cost.
2. Check out keys with chain-of-custody audit logs (`key_checkouts`) including borrower name, role, purpose, due date, automatic overdue detection, and return processing.
3. Mark keys as lost (automatically flagging rekey need) and complete rekeying workflows with cost tracking and webhook notifications.
4. Query unit-level key summaries and portfolio-wide KPIs (total keys, active master keys, checked-out count, overdue returns, lost keys, rekey pending, total rekey cost).
5. Ground active resident support sessions with `[UNIT KEYS & LOCKBOXES]` RAG context and auto-resolve 5 macro variables (`{key_total_count}`, `{key_checked_out_count}`, `{key_overdue_count}`, `{key_lost_count}`, `{key_rekey_pending_count}`).
6. Operate physical keys, checkouts, returns, and lost/rekey alerts from a 3-tab Streamlit sidebar board (`🔑 Keys & Lockboxes`) and 1-click session quick-report widget.

### Acceptance Criteria
- [x] **AC1**: Core engine & SQLite schema (`api/keys.py`) with `key_inventory` and `key_checkouts`, deterministic seeds, CRUD, checkout/return lifecycle, overdue detection, lost/rekey workflow, unit summaries, and KPIs.
- [x] **AC2**: 13 Pydantic request/response schemas (`api/pydantic_models.py`) and 6 `key.*` webhook events (`api/db_utils.py`).
- [x] **AC3**: FastAPI endpoints for `/keys/*`, `/units/{unit_id}/keys/summary`, and `/sessions/{session_id}/keys/report-lost`.
- [x] **AC4**: RAG prompt grounding block `[UNIT KEYS & LOCKBOXES]` and 5 macro variables (`api/tenant_context.py`).
- [x] **AC5**: Streamlit API client helpers (`app/api_utils.py`).
- [x] **AC6**: 3-tab Streamlit sidebar board (`🔑 Keys & Lockboxes`) and 1-click session quick-report widget (`app/sidebar.py`).
- [x] **AC7**: Unit, route, RAG, client, and UI tests with >= 80% total coverage.
- [x] **AC8**: Version bumped to `0.63.0` and docs updated (`docs/API.md`, `README.md`, `ROADMAP.md`, `docs/PROGRESS.md`).
- [ ] **AC9**: All local CI-parity checks and remote GitHub Actions CI workflow runs pass 100%.

### Validation & CI Plan
- `python -m ruff check api/ app/ tests/ scripts/`
- `python -m mypy api/ app/ scripts/`
- `python -m pytest` (enforces >= 80% coverage)
- Secret scan regex matching `.github/workflows/ci.yml`
- Remote GitHub Actions CI (`test` and `e2e` jobs)

### Exclusions
- Smart-lock electronic credentials / guest PINs (already handled by `api/access_control.py`).
- Lockbox PIN encryption / hardware vendor sync (local-first design, zero new dependencies).

### Micro-Task Breakdown
- [x] Task 1: Define v0.63.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/keys.py` with unit tests.
- [x] Task 3: Register `key.*` webhook events and add Pydantic schemas.
- [x] Task 4: Add FastAPI endpoints and session lost-key route with integration tests.
- [x] Task 5: Add RAG prompt grounding and macro variables with tests.
- [x] Task 6: Add Streamlit client API helpers with tests.
- [x] Task 7: Add Streamlit UI operations board and session widget with UI tests.
- [x] Task 8: Bump version to `0.63.0` and update documentation.
- [ ] Task 9: Self-review, local CI-parity verification, push, remote CI green check, and Draft PR.

---

## v0.64.0 — Trash, Recycling & Bulk Pickup Compliance Engine (IN PROGRESS)

Deliver an end-to-end Trash, Recycling & Bulk Pickup Compliance Engine (`api/waste_compliance.py`) integrated with FastAPI, conversational RAG grounding, template macros, real-time webhooks, and the Streamlit operations hub.

### Scope & Outcome
Via the API and Streamlit UI, property managers, porters, and support agents can:
1. Create and track unit waste & recycling requests/violations (`waste_requests`) across categories (`bulk_pickup`, `missed_pickup`, `valet_violation`, `contamination`, `illegal_dumping`, `bin_replacement`, `recycling_inquiry`, `other`), severities (`low`, `medium`, `high`, `critical`), and statuses (`open`, `scheduled`, `in_progress`, `completed`, `fined`, `cancelled`).
2. Log itemized hauler/disposal charges (`waste_logs`) including action type, vendor/hauler name, volume/item description, disposal fee or fine amount, and automatic cost rollup onto the parent record.
3. Schedule pickup dates, flag overdue scheduled pickups automatically, assess fines, mark completed, or cancel requests with webhook events.
4. Query unit-level waste & recycling summaries and portfolio-wide KPIs (open requests, overdue pickups, active violations, bulk pickups scheduled, total disposal fees, total fines assessed).
5. Ground active resident support sessions with `[UNIT WASTE & RECYCLING COMPLIANCE]` RAG context and auto-resolve 5 macro variables (`{waste_open_count}`, `{waste_violation_count}`, `{waste_overdue_count}`, `{waste_next_pickup_date}`, `{waste_total_fines}`).
6. Operate requests, pickup completion, and compliance KPIs from a 3-tab Streamlit sidebar board (`♻️ Waste & Recycling`) and 1-click session quick-request widget.

### Acceptance Criteria
- [x] **AC1**: Core engine & SQLite schema (`api/waste_compliance.py`) with `waste_requests` and `waste_logs`, deterministic seeds, CRUD, itemized log/fee rollup, overdue pickup detection, fine/complete/cancel workflows, unit summaries, and KPIs.
- [x] **AC2**: 13 Pydantic request/response schemas (7 request, 6 response in `api/pydantic_models.py`) and 6 `waste.*` webhook events (`api/db_utils.py`).
- [x] **AC3**: FastAPI endpoints for `/waste/*`, `/units/{unit_id}/waste/summary`, and `/sessions/{session_id}/waste/submit`.
- [x] **AC4**: RAG prompt grounding block `[UNIT WASTE & RECYCLING COMPLIANCE]` and 5 macro variables (`api/tenant_context.py`).
- [x] **AC5**: Streamlit API client helpers (`app/api_utils.py`).
- [x] **AC6**: 3-tab Streamlit sidebar board (`♻️ Waste & Recycling`) and 1-click session quick-request widget (`app/sidebar.py`).
- [x] **AC7**: Unit, route, RAG, client, and UI tests with >= 80% total coverage.
- [x] **AC8**: Version bumped to `0.64.0` and docs updated (`docs/API.md`, `README.md`, `ROADMAP.md`, `docs/PROGRESS.md`).
- [ ] **AC9**: All local CI-parity checks and remote GitHub Actions CI workflow runs pass 100%.

### Validation & CI Plan
- `python -m ruff check api/ app/ tests/ scripts/`
- `python -m mypy api/ app/ scripts/`
- `python -m pytest` (enforces >= 80% coverage)
- Secret scan regex matching `.github/workflows/ci.yml`
- Remote GitHub Actions CI (`test` and `e2e` jobs)

### Exclusions
- External hauler EDI/API integrations or smart-dumpster IoT fill sensors (local-first design, zero new dependencies).
- Municipal portal auto-filing (deferred to future regulatory automation phase).

### Micro-Task Breakdown
- [x] Task 1: Define v0.64.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/waste_compliance.py` with unit tests.
- [x] Task 3: Register `waste.*` webhook events and add Pydantic schemas.
- [x] Task 4: Add FastAPI endpoints and session submission route with integration tests.
- [x] Task 5: Add RAG prompt grounding and macro variables with tests.
- [x] Task 6: Add Streamlit client API helpers with tests.
- [x] Task 7: Add Streamlit UI operations board and session widget with UI tests.
- [x] Task 8: Bump version to `0.64.0` and update documentation.
- [ ] Task 9: Self-review, local CI-parity verification, push, remote CI green check, and Draft PR.
