# Phase Execution Progress: v0.61.0

## Phase Scope: Appliance & Asset Warranty Registry, Lifecycle Tracking & Replacement Planning Engine
Deliver an end-to-end Appliance & Asset Warranty Registry, Lifecycle Tracking & Replacement Planning Engine (`api/assets.py`) integrated with FastAPI, conversational RAG grounding, template macros, real-time webhooks, and the Streamlit operations hub.

## Acceptance Criteria Status

- [x] **AC1: Core Engine & SQLite Schema (`api/assets.py`)**
  - Tables `unit_assets` and `asset_service_logs` with indexes, foreign keys, enums, deterministic seeds, CRUD, service logs, cost rollups, replacement recommendation flag, decommission/replace, summaries, and KPIs.
- [x] **AC2: Pydantic Validation Schemas & Webhook Events (`api/pydantic_models.py`, `api/db_utils.py`)**
  - 12 request/response models and 6 `asset.*` webhook events registered.
- [ ] **AC3: FastAPI Endpoints & 1-Click Session Submission (`api/main.py`)**
  - Endpoints for `/assets/*`, `/units/{id}/assets/summary`, and `/sessions/{id}/assets/submit`.
- [ ] **AC4: Conversational RAG Grounding & Prompt Macros (`api/tenant_context.py`)**
  - Context block `[UNIT APPLIANCES & WARRANTIES]` and 5 macro variables (`{asset_count}`, `{asset_warranty_active_count}`, `{asset_warranty_expiring_count}`, `{asset_needs_attention_count}`, `{asset_latest_warranty_expiry}`).
- [ ] **AC5: Streamlit API Client Helpers (`app/api_utils.py`)**
  - Typed client API wrappers for all asset endpoints.
- [ ] **AC6: Streamlit UI Operations Board & Session Widget (`app/sidebar.py`)**
  - 3-tab `🔧 Assets & Warranties` sidebar expander and 1-click session quick-log widget.
- [ ] **AC7: Automated Unit & Integration Tests (`tests/`)**
  - Full test coverage across engine, models, routes, RAG context, API client, and UI with >= 80% total coverage.
- [ ] **AC8: Version Bump & Documentation Updates**
  - Version bumped to `0.61.0` in `pyproject.toml` and `api/settings.py`; docs updated in `docs/API.md`, `README.md`, `ROADMAP.md`, and `docs/PROGRESS.md`.
- [ ] **AC9: 100% Green CI Parity & Remote Actions Pass**
  - Ruff, mypy, secret scan, pytest coverage, and remote GitHub Actions CI green on `HEAD`.

## Micro-Task Execution Checklist

- [x] Task 1: Define v0.61.0 phase scope in `ROADMAP.md` and `docs/PROGRESS.md`.
- [x] Task 2: Implement `api/assets.py` with unit tests.
- [x] Task 3: Register `asset.*` webhook events in `api/db_utils.py` and add Pydantic schemas in `api/pydantic_models.py` with tests.
- [ ] Task 4: Implement FastAPI endpoints and 1-click session submission in `api/main.py` with route integration tests.
- [ ] Task 5: Implement RAG prompt grounding and macro variables in `api/tenant_context.py` with tests.
- [ ] Task 6: Implement Streamlit client API helpers in `app/api_utils.py` with tests.
- [ ] Task 7: Implement Streamlit UI operations board and session widget in `app/sidebar.py` with UI tests.
- [ ] Task 8: Version bump to `0.61.0` and update documentation.
- [ ] Task 9: Final self-review, local CI-parity verification, remote CI green check, and Draft PR delivery.

## Decision Log
- **D1: Branching from `origin/main` (`86a7b1d`)**: PR #32 (`v0.60.0`) is merged into `main` with green CI (`#47786405752`). Branching `phase/v0.61.0-assets-warranties` from `origin/main` preserves sequential versioning (`0.60.0 -> 0.61.0`).
- **D2: Two-Table Asset Schema (`unit_assets` + `asset_service_logs`)**: Separating unit asset records from itemized repair/service logs (`ON DELETE CASCADE`) enables cumulative repair cost rollups and deterministic repair-vs-replace flagging.
- **D3: Repair-vs-Replace Threshold (`50%`)**: An asset is automatically flagged `recommend_replace=True` when `total_repair_cost >= 0.5 * purchase_price` (for positive purchase price) or when condition is `end_of_life`.
- **D4: Warranty Expiry Window (`30` days)**: Active warranties expiring within 30 days are classified as `expiring_soon` to surface proactive renewal/replacement planning in dashboards and RAG context.

## CI & Validation Log
- Baseline (`origin/main` @ `86a7b1d`):
  - Remote CI Run `#47786405752` → `success` ✅
  - `python -m ruff check api/ app/ tests/ scripts/` → exit 0 ✅
