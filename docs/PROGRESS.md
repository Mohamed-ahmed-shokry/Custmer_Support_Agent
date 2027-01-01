# Phase Execution Progress: v0.64.0

## Phase Scope: Trash, Recycling & Bulk Pickup Compliance Engine
Deliver an end-to-end Trash, Recycling & Bulk Pickup Compliance Engine (`api/waste_compliance.py`) integrated with FastAPI, conversational RAG grounding, template macros, real-time webhooks, and the Streamlit operations hub.

## Acceptance Criteria Status

- [x] **AC1: Core Engine & SQLite Schema (`api/waste_compliance.py`)**
  - Tables `waste_requests` and `waste_logs` with indexes, enums, deterministic seeds, CRUD, itemized log/fee rollups, overdue pickup detection, fine/complete/cancel workflows, unit summaries, and KPIs.
- [x] **AC2: Pydantic Validation Schemas & Webhook Events (`api/pydantic_models.py`, `api/db_utils.py`)**
  - 13 request/response models (7 request, 6 response) and 6 `waste.*` webhook events registered.
- [x] **AC3: FastAPI Endpoints & 1-Click Session Submission (`api/main.py`)**
  - Endpoints for `/waste/*`, `/units/{unit_id}/waste/summary`, and `/sessions/{session_id}/waste/submit`.
- [x] **AC4: Conversational RAG Grounding & Prompt Macros (`api/tenant_context.py`)**
  - Context block `[UNIT WASTE & RECYCLING COMPLIANCE]` and 5 macro variables (`{waste_open_count}`, `{waste_violation_count}`, `{waste_overdue_count}`, `{waste_next_pickup_date}`, `{waste_total_fines}`).
- [x] **AC5: Streamlit API Client Helpers (`app/api_utils.py`)**
  - Typed client API wrappers for all waste & recycling endpoints.
- [x] **AC6: Streamlit UI Operations Board & Session Widget (`app/sidebar.py`)**
  - 3-tab `♻️ Waste & Recycling` sidebar expander and 1-click session quick-request widget.
- [x] **AC7: Automated Unit & Integration Tests (`tests/`)**
  - Full test coverage across engine, routes, RAG context, API client, and UI with >= 80% total coverage.
- [x] **AC8: Version Bump & Documentation Updates**
  - Version bumped to `0.64.0` in `pyproject.toml` and `api/settings.py`; docs updated in `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [ ] **AC9: 100% Green CI Parity & Remote Actions Pass**
  - Ruff, mypy, secret scan, pytest coverage, and remote GitHub Actions CI green on `HEAD`.

## Micro-Task Execution Checklist

- [x] Task 1: Define v0.64.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/waste_compliance.py` with unit tests.
- [x] Task 3: Register `waste.*` webhook events in `api/db_utils.py` and add Pydantic schemas in `api/pydantic_models.py`.
- [x] Task 4: Implement FastAPI endpoints and session submission route in `api/main.py` with route integration tests.
- [x] Task 5: Implement RAG prompt grounding and macro variables in `api/tenant_context.py` with tests.
- [x] Task 6: Implement Streamlit client API helpers in `app/api_utils.py` with tests.
- [x] Task 7: Implement Streamlit UI operations board and session widget in `app/sidebar.py` with UI tests.
- [x] Task 8: Version bump to `0.64.0` and update documentation.
- [ ] Task 9: Final self-review, local CI-parity verification, remote CI green check, and Draft PR delivery.

## Decision Log
- **D1: Branching from `phase/v0.63.0-key-lockbox-inventory` (`1136712`)**: PR #35 (`v0.63.0`) is open as a Draft PR with green CI (`#53154150662`). Branching `v0.64.0` from `1136712` keeps sequential versioning (`0.63.0 -> 0.64.0`) and a clean PR diff targeting `phase/v0.63.0-key-lockbox-inventory`.
- **D2: Two-Table Waste Schema (`waste_requests` + `waste_logs`)**: Separating unit waste requests/violations from itemized hauler/disposal fee logs (`ON DELETE CASCADE`) enables deterministic fee rollups and compliance auditing.
- **D3: Violation vs Service Categories**: Violation categories (`valet_violation`, `contamination`, `illegal_dumping`) are tracked explicitly for unit summaries, RAG grounding, and fine KPIs.
- **D4: Overdue Pickup Detection**: Any non-closed request with a `scheduled_date` earlier than today (UTC) is flagged `is_pickup_overdue=True` automatically.

## CI & Validation Log
- Baseline (`phase/v0.63.0-key-lockbox-inventory` @ `1136712`):
  - Remote CI Run `#53154150662` (PR #35) → `success` ✅
  - Local CI (`ruff`, `mypy`, secret scan, `pytest` 1263 passed / 91.35% coverage) → `success` ✅
