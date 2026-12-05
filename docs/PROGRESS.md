# Phase Execution Progress: v0.60.0

## Phase Scope: Unit Turnovers, Make-Ready Checklists & Vacancy Readiness Engine
Deliver an end-to-end Unit Turnovers, Make-Ready Checklists & Vacancy Readiness Engine (`api/turnovers.py`) integrated with FastAPI, conversational RAG grounding, template macros, real-time webhooks, and the Streamlit operations hub.

## Acceptance Criteria Status

- [x] **AC1: Core Engine & SQLite Schema (`api/turnovers.py`)**
  - Tables `unit_turnovers` and `turnover_tasks` with indexes, foreign keys, enums, deterministic seeds, CRUD, checklist tasks, cost rollups, QC gate, mark-occupied, summaries, and turnaround KPIs.
- [x] **AC2: Pydantic Validation Schemas & Webhook Events (`api/pydantic_models.py`, `api/db_utils.py`)**
  - 12 request/response models and 6 `turnover.*` webhook events registered.
- [x] **AC3: FastAPI Endpoints & 1-Click Session Submission (`api/main.py`)**
  - 12 endpoints for `/turnovers/*`, `/units/{id}/turnovers/summary`, and `/sessions/{id}/turnovers/submit`.
- [x] **AC4: Conversational RAG Grounding & Prompt Macros (`api/tenant_context.py`)**
  - Context block `[UNIT TURNOVER & MAKE-READY STATUS]` and 5 macro variables (`{turnover_active_count}`, `{turnover_latest_status}`, `{turnover_target_ready_date}`, `{turnover_tasks_completed}`, `{turnover_qc_status}`).
- [x] **AC5: Streamlit API Client Helpers (`app/api_utils.py`)**
  - 10 typed client API wrappers for all unit turnover endpoints.
- [x] **AC6: Streamlit UI Operations Board & Session Widget (`app/sidebar.py`)**
  - 3-tab `🛠️ Unit Turnovers & Make-Ready` sidebar expander and 1-click session quick-turnover widget.
- [x] **AC7: Automated Unit & Integration Tests (`tests/`)**
  - Full test coverage across engine, models, routes, RAG context, API client, and UI with >= 80% total coverage.
- [x] **AC8: Version Bump & Documentation Updates**
  - Version bumped to `0.60.0` in `pyproject.toml` and `api/settings.py`; docs updated in `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [x] **AC9: 100% Green CI Parity & Remote Actions Pass**
  - Ruff, mypy, secret scan, pytest coverage, and remote GitHub Actions CI green on `HEAD`.

## Micro-Task Execution Checklist

- [x] Task 1: Define v0.60.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/turnovers.py` (enums, schema, seeds, CRUD, checklist tasks, cost rollups, QC gate, mark-occupied, summaries, KPIs) with unit tests.
- [x] Task 3: Register `turnover.*` webhook events in `api/db_utils.py` and add Pydantic schemas in `api/pydantic_models.py` with tests.
- [x] Task 4: Implement FastAPI endpoints and 1-click session submission in `api/main.py` with route integration tests.
- [x] Task 5: Implement RAG prompt grounding and macro variables in `api/tenant_context.py` with tests.
- [x] Task 6: Implement Streamlit client API helpers in `app/api_utils.py` with tests.
- [x] Task 7: Implement Streamlit UI operations board and session widget in `app/sidebar.py` with UI tests.
- [x] Task 8: Version bump to `0.60.0` and update documentation.
- [x] Task 9: Final self-review, local CI-parity verification, remote CI green check, and Draft PR delivery.

## Decision Log
- **D1: Branching from `phase/v0.59.0-unit-transfers-waitlist`**: Because `v0.59.0` is complete with green CI and open Draft PR #31, branching `phase/v0.60.0-unit-turnovers-make-ready` from `v0.59.0` preserves sequential versioning (`0.59.0 -> 0.60.0`) and prevents merge conflicts with `v0.59.0`.
- **D2: Two-Table Make-Ready Schema (`unit_turnovers` + `turnover_tasks`)**: Separating turnover headers from itemized trade checklist tasks (`ON DELETE CASCADE`) enables per-trade vendor assignment, completion tracking, and automatic estimated/actual cost rollups.
- **D3: Automatic Default Checklist Generation**: Creating a turnover with `auto_populate_tasks=True` (default) seeds 5 standard make-ready tasks (`cleaning`, `painting`, `locks_rekey`, `safety_detectors`, `final_walkthrough`) so property teams have an immediately actionable board.
- **D4: QC Inspection Readiness Gate**: Recording a `passed` QC inspection automatically advances an active turnover (`in_make_ready` or `qc_inspection`) to `rent_ready`, stamps `actual_ready_date`, and dispatches both `turnover.qc_passed` and `turnover.rent_ready` webhooks; `failed` moves status back to `in_make_ready` and dispatches `turnover.qc_failed`.

## CI & Validation Log
- Baseline (`phase/v0.59.0-unit-transfers-waitlist` @ `237c346`):
  - `python -m ruff check api/ app/ tests/ scripts/` → exit 0 ✅
  - `python -m mypy api/ app/ scripts/` → exit 0 (51 source files) ✅
  - `python -m pytest -q` → `1208 passed, 21 deselected` (coverage 90.95%) ✅
  - Remote CI on `phase/v0.59.0-unit-transfers-waitlist` (`#47227197325`) → `success` ✅
- Final Verification (`phase/v0.60.0-unit-turnovers-make-ready` @ `71c1536`):
  - `python -m ruff check api/ app/ tests/ scripts/` → exit 0 ✅
  - `python -m mypy api/ app/ scripts/` → exit 0 (52 source files) ✅
  - Secret scan regex across tracked files → 0 hits, exit 0 ✅
  - `python -m pytest -q` → `1220 passed, 21 deselected` (Total coverage: **91.27%**, >= 80.0% required) ✅
  - End-to-end real workflow verification (`POST /turnovers` -> `PATCH /tasks/{id}` -> `POST /qc` -> `POST /mark-occupied` -> `GET /turnovers/metrics`) → exit 0 ✅
  - Remote GitHub Actions CI Run `#47460921485` (PR #32): `test` (3m50s) ✅, `e2e` (3m40s) ✅
  - Draft PR: https://github.com/Mohamed-ahmed-shokry/Custmer_Support_Agent/pull/32
