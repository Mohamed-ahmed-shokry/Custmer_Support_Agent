import hashlib
import json
import logging
import os
import sqlite3
import tempfile
import time
import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse

from api import (
    access_control,
    accommodations,
    amenities,
    announcements,
    assets,
    assignment,
    business_hours,
    csat,
    db_utils,
    evictions,
    incidents,
    inspections,
    insurance,
    keys,
    knowledge_base,
    lease_renewals,
    leasing_crm,
    macro_suggestions,
    macros,
    move_logistics,
    owner_portal,
    packages,
    parking,
    pest_control,
    pets,
    preventative_maintenance,
    security_deposits,
    sla,
    sublets,
    tenant_context,
    turnovers,
    unit_transfers,
    utilities,
    vendors,
    waste_compliance,
    webhooks,
)
from api.chroma_utils import (
    ChunkingOptions,
    ChunkingStrategy,
    delete_collection_from_chroma,
    delete_doc_from_chroma,
    get_collection_chunk_analytics,
    get_collection_chunk_count,
    get_doc_chunks_from_chroma,
    index_document_to_chroma,
    load_document_source,
    rechunk_collection_in_chroma,
    reindex_chunks_in_chroma,
    rename_collection_in_chroma,
    select_retriever,
)
from api.collections import DEFAULT_COLLECTION, normalize_collection
from api.db_utils import (
    VALID_SESSION_STATUSES,
    create_macro,
    create_sla_policy,
    create_support_agent,
    create_webhook,
    delete_document_record,
    delete_document_source,
    delete_document_sources_by_collection,
    delete_documents_by_collection,
    delete_macro,
    delete_session,
    delete_sessions,
    delete_sla_policy,
    delete_support_agent,
    delete_webhook,
    get_agent_performance_analytics,
    get_all_collections,
    get_all_documents,
    get_all_sessions,
    get_chat_history,
    get_collections_details,
    get_document_by_hash,
    get_document_record,
    get_document_source,
    get_feedback_analytics,
    get_feedback_by_id,
    get_library_stats,
    get_macro,
    get_macro_by_shortcut,
    get_session_assignment_history,
    get_session_feedback,
    get_session_latest_user_query,
    get_session_metadata,
    get_sla_policy,
    get_support_agent,
    get_support_triage_analytics,
    get_webhook,
    get_webhook_delivery_logs,
    insert_application_logs,
    insert_document_record,
    insert_feedback,
    list_feedback,
    list_feedback_review_queue,
    list_macro_categories,
    list_macros,
    list_sla_policies,
    list_support_agents,
    list_webhooks,
    normalize_session_label,
    ping_db,
    prune_sessions_before,
    rename_collection,
    rename_session,
    save_document_source,
    search_sessions,
    submit_csat_feedback,
    truncate_history,
    update_feedback_review,
    update_macro,
    update_session_metadata,
    update_sla_policy,
    update_support_agent,
    update_webhook,
)
from api.observability import (
    estimate_tokens,
    increment,
    record_latency,
    render_prometheus,
    snapshot,
)
from api.pii import redact_pii
from api.presenters import (
    build_search_hits,
    build_sources,
    render_session_csv,
    render_session_json,
    render_session_markdown,
)
from api.pydantic_models import (
    AccessControlMetricsResponse,
    AccessCredentialCreateRequest,
    AccessCredentialItem,
    AccessCredentialListResponse,
    AccessCredentialResponse,
    AccessCredentialUpdateRequest,
    AccommodationCompleteRequest,
    AccommodationCreateRequest,
    AccommodationDecisionRequest,
    AccommodationEntitySummaryResponse,
    AccommodationItem,
    AccommodationListResponse,
    AccommodationMetricsResponse,
    AccommodationRecordVerificationRequest,
    AccommodationUpdateRequest,
    AccommodationVerificationRequest,
    AgentPerformanceScorecardsResponse,
    AgentScorecardItem,
    AgentWorkloadResponse,
    AmenityCreateRequest,
    AmenityItem,
    AmenityListResponse,
    AmenityMetricsResponse,
    AmenityResponse,
    AmenityUpdateRequest,
    AnnouncementAcknowledgeRequest,
    AnnouncementAcknowledgmentItem,
    AnnouncementAcknowledgmentListResponse,
    AnnouncementAcknowledgmentResponse,
    AnnouncementsMetricsResponse,
    AssetCreateRequest,
    AssetDecommissionRequest,
    AssetItem,
    AssetListResponse,
    AssetMetricsResponse,
    AssetServiceLogCreateRequest,
    AssetUpdateRequest,
    AutoAssignRequest,
    BillingMetricsResponse,
    BillingTransactionCreateRequest,
    BillingTransactionItem,
    BillingTransactionListResponse,
    BillingTransactionResponse,
    BillingTransactionUpdateRequest,
    BulkDeleteFileRequest,
    BulkDeleteFileResult,
    BulkDeleteResponse,
    BulkDeleteSessionRequest,
    BulkDeleteSessionResponse,
    BulkDeleteSessionResult,
    BulkUploadItem,
    BulkUploadResponse,
    BusinessHoursStatusResponse,
    ChatMessage,
    CollectionAnalyticsResponse,
    CollectionDetailResponse,
    CollectionRechunkRequest,
    CollectionRechunkResponse,
    CommunityAnnouncementCreateRequest,
    CommunityAnnouncementItem,
    CommunityAnnouncementListResponse,
    CommunityAnnouncementResponse,
    CommunityAnnouncementUpdateRequest,
    CommunityIncidentCreateRequest,
    CommunityIncidentItem,
    CommunityIncidentListResponse,
    CommunityIncidentResponse,
    CommunityIncidentUpdateRequest,
    ConciergeRequestCreateRequest,
    ConciergeRequestItem,
    ConciergeRequestListResponse,
    ConciergeRequestResponse,
    ConciergeRequestUpdateRequest,
    ConfigResponse,
    CourtFilingRequest,
    CSATFeedbackSubmitRequest,
    CSATSummaryResponse,
    DeleteDocumentResponse,
    DeleteFileRequest,
    DeleteSessionResponse,
    DepositDeductionCreateRequest,
    DepositDeductionItem,
    DepositDeductionListResponse,
    DepositDisputeCreateRequest,
    DepositDisputeItem,
    DepositDisputeListResponse,
    DepositDisputeResolveRequest,
    DepositEntitySummaryResponse,
    DepositMetricsResponse,
    DepositRefundRequest,
    DepositStatementRequest,
    DocumentChunkInfo,
    DocumentDetailResponse,
    DocumentInfo,
    DocumentRechunkItem,
    EvictionCaseCloseRequest,
    EvictionCaseCreateRequest,
    EvictionCaseItem,
    EvictionCaseListResponse,
    EvictionCaseUpdateRequest,
    EvictionEntitySummaryResponse,
    EvictionMetricsResponse,
    FeedbackAnalyticsResponse,
    FeedbackInput,
    FeedbackItem,
    FeedbackListResponse,
    FeedbackResponse,
    FeedbackReviewItemResponse,
    FeedbackReviewQueueResponse,
    FeedbackReviewUpdateRequest,
    FreightElevatorBookingCreateRequest,
    FreightElevatorBookingItem,
    FreightElevatorBookingListResponse,
    FreightElevatorBookingResponse,
    GuestPassCreateRequest,
    GuestPassItem,
    GuestPassListResponse,
    GuestPassResponse,
    GuestPassUpdateRequest,
    HealthResponse,
    IncidentMetricsResponse,
    InspectionCompleteRequest,
    InspectionCreateRequest,
    InspectionDocumentPublishRequest,
    InspectionDocumentPublishResponse,
    InspectionListResponse,
    InspectionMetricsResponse,
    InspectionRecord,
    InspectionResponse,
    InspectionUpdateRequest,
    InspectionWorkOrderConversionRequest,
    InsuranceClaimCreateRequest,
    InsuranceClaimItem,
    InsuranceClaimListResponse,
    InsuranceClaimResponse,
    InsuranceClaimUpdateRequest,
    InsuranceMetricsResponse,
    InsurancePolicyCreateRequest,
    InsurancePolicyFeeRequest,
    InsurancePolicyItem,
    InsurancePolicyListResponse,
    InsurancePolicyResponse,
    InsurancePolicyVerifyRequest,
    IntercomDirectoryCreateRequest,
    IntercomDirectoryItem,
    IntercomDirectoryListResponse,
    IntercomDirectoryResponse,
    IntercomDirectoryUpdateRequest,
    KeyCheckoutRequest,
    KeyCreateRequest,
    KeyDeleteResponse,
    KeyItem,
    KeyListResponse,
    KeyLostRequest,
    KeyMetricsResponse,
    KeyRekeyRequest,
    KeyReturnRequest,
    KeyUpdateRequest,
    KnowledgeArticleCreateRequest,
    KnowledgeArticleItem,
    KnowledgeArticleListResponse,
    KnowledgeArticlePublishRequest,
    KnowledgeArticlePublishResponse,
    KnowledgeArticleUpdateRequest,
    KnowledgeBaseAnalyticsResponse,
    KnowledgeGapCreateRequest,
    KnowledgeGapItem,
    KnowledgeGapListResponse,
    KnowledgeGapScanResponse,
    KnowledgeGapUpdateRequest,
    LeaseRenewalCreateRequest,
    LeaseRenewalDocumentPublishRequest,
    LeaseRenewalDocumentPublishResponse,
    LeaseRenewalItem,
    LeaseRenewalListResponse,
    LeaseRenewalMetricsResponse,
    LeaseRenewalResponse,
    LeaseRenewalSignRequest,
    LeaseRenewalUpdateRequest,
    LeasingMetricsResponse,
    LeasingProspectCreateRequest,
    LeasingProspectItem,
    LeasingProspectListResponse,
    LeasingProspectUpdateRequest,
    MacroApplyRequest,
    MacroApplyResponse,
    MacroCategoriesResponse,
    MacroCreateRequest,
    MacroRenderRequest,
    MacroRenderResponse,
    MacroResponse,
    MacroSuggestionItem,
    MacroSuggestRequest,
    MacroSuggestResponse,
    MacroUpdateRequest,
    MeterReadingCreateRequest,
    MeterReadingItem,
    MeterReadingListResponse,
    MeterReadingResponse,
    MoveChecklistToggleRequest,
    MoveLogisticsCreateRequest,
    MoveLogisticsItem,
    MoveLogisticsListResponse,
    MoveLogisticsMetricsResponse,
    MoveLogisticsResponse,
    MoveLogisticsUpdateRequest,
    OccupantCreateRequest,
    OccupantItem,
    OccupantListResponse,
    OccupantResponse,
    OccupantUpdateRequest,
    OwnerApprovalCreateRequest,
    OwnerApprovalDecisionRequest,
    OwnerApprovalItem,
    OwnerApprovalListResponse,
    OwnerPortalMetricsResponse,
    OwnerPortfolioSummaryResponse,
    OwnerStatementCreateRequest,
    OwnerStatementDetailResponse,
    OwnerStatementDisburseRequest,
    OwnerStatementItem,
    OwnerStatementListResponse,
    PackageCreateRequest,
    PackageItem,
    PackageListResponse,
    PackageMetricsResponse,
    PackagePickupRequest,
    PackageResponse,
    PackageUpdateRequest,
    ParkingMetricsResponse,
    ParkingSpotCreateRequest,
    ParkingSpotItem,
    ParkingSpotListResponse,
    ParkingSpotResponse,
    ParkingSpotUpdateRequest,
    ParkingViolationCreateRequest,
    ParkingViolationItem,
    ParkingViolationListResponse,
    ParkingViolationResponse,
    ParkingViolationUpdateRequest,
    PaymentPlanCreateRequest,
    PaymentPlanDefaultRequest,
    PaymentPlanInstallmentRequest,
    PaymentPlanItem,
    PaymentPlanListResponse,
    PestCancelRequest,
    PestDeleteResponse,
    PestMetricsResponse,
    PestReportCreateRequest,
    PestReportItem,
    PestReportListResponse,
    PestReportUpdateRequest,
    PestResolveRequest,
    PestTreatmentCreateRequest,
    PetCreateRequest,
    PetIncidentCreateRequest,
    PetIncidentItem,
    PetIncidentListResponse,
    PetIncidentResponse,
    PetIncidentUpdateRequest,
    PetItem,
    PetListResponse,
    PetMetricsResponse,
    PetPolicyCreateRequest,
    PetPolicyItem,
    PetPolicyListResponse,
    PetPolicyResponse,
    PetPolicyUpdateRequest,
    PetResponse,
    PetUpdateRequest,
    PMComplianceSummaryResponse,
    PMEntryNoticeRequest,
    PMMetricsResponse,
    PMScheduleCreateRequest,
    PMScheduleItem,
    PMScheduleListResponse,
    PMScheduleResponse,
    PMScheduleUpdateRequest,
    PMTaskCompleteRequest,
    PMTaskCreateRequest,
    PMTaskItem,
    PMTaskListResponse,
    PMTaskResponse,
    PMTaskUpdateRequest,
    PropertyOwnerCreateRequest,
    PropertyOwnerItem,
    PropertyOwnerListResponse,
    PropertyOwnerUpdateRequest,
    PropertyTourCompleteRequest,
    PropertyTourCreateRequest,
    PropertyTourItem,
    PropertyTourListResponse,
    PruneSessionsResponse,
    QueryInput,
    QueryResponse,
    QuotaInfo,
    RechunkDocumentRequest,
    RenameCollectionRequest,
    RenameCollectionResponse,
    RentalApplicationCreateRequest,
    RentalApplicationDecisionRequest,
    RentalApplicationItem,
    RentalApplicationListResponse,
    RentalApplicationScreenRequest,
    ReservationCreateRequest,
    ReservationItem,
    ReservationListResponse,
    ReservationResponse,
    ReservationUpdateRequest,
    SearchInput,
    SearchResponse,
    SecurityDepositCreateRequest,
    SecurityDepositItem,
    SecurityDepositListResponse,
    SecurityDepositStatementResponse,
    SecurityDepositUpdateRequest,
    SessionAcknowledgeAlertRequest,
    SessionAddDepositDeductionRequest,
    SessionAssetSubmitRequest,
    SessionAssignmentHistoryResponse,
    SessionAssignmentRecord,
    SessionAssignmentRequest,
    SessionCreateConciergeRequest,
    SessionCreatePaymentPlanRequest,
    SessionCreateReservationRequest,
    SessionDraftArticleRequest,
    SessionFileInsuranceClaimRequest,
    SessionGenerateGuestPassRequest,
    SessionInfo,
    SessionInspectionCreateRequest,
    SessionIntakePackageRequest,
    SessionIssueViolationNoticeRequest,
    SessionIssueVisitorPassRequest,
    SessionKeyLostRequest,
    SessionMacroSuggestionsResponse,
    SessionOpenDepositDisputeRequest,
    SessionPestSubmitRequest,
    SessionRecordMeterReadingRequest,
    SessionRegisterPetRequest,
    SessionReportLostFobRequest,
    SessionReportRentalRequest,
    SessionReportUtilityLeakRequest,
    SessionRequestOwnerApprovalRequest,
    SessionReserveElevatorRequest,
    SessionScheduleMoveRequest,
    SessionSchedulePMTaskRequest,
    SessionScheduleTourRequest,
    SessionSearchResponse,
    SessionSearchResult,
    SessionSendPMEntryNoticeRequest,
    SessionServeNoticeRequest,
    SessionSLAStatusResponse,
    SessionSubmitAccommodationRequest,
    SessionSubmitApplicationRequest,
    SessionSubmitInsuranceRequest,
    SessionSubmitSubletRequest,
    SessionSubmitTransferRequest,
    SessionSubmitTurnoverRequest,
    SessionSubmitViolationAppealRequest,
    SessionSummaryRequest,
    SessionSummaryResponse,
    SessionTenantContextResponse,
    SessionTenantLinkRequest,
    SessionWasteSubmitRequest,
    SLAAlertEvaluateRequest,
    SLAAlertEvaluateResponse,
    SLAAlertItem,
    SLAComplianceAnalyticsResponse,
    SLAPoliciesListResponse,
    SLAPolicyCreateRequest,
    SLAPolicyResponse,
    SLAPolicyUpdateRequest,
    StatsResponse,
    SubletApproveRequest,
    SubletCreateRequest,
    SubletFeeRequest,
    SubletItem,
    SubletListResponse,
    SubletMetricsResponse,
    SubletRejectRequest,
    SubletResponse,
    SubletUpdateRequest,
    SupportAgentCreateRequest,
    SupportAgentListResponse,
    SupportAgentResponse,
    SupportAgentUpdateRequest,
    SupportTriageAnalyticsResponse,
    TagCount,
    TenantCreateRequest,
    TenantInsuranceSummaryResponse,
    TenantItem,
    TenantLedgerSummaryResponse,
    TenantListResponse,
    TenantPaymentRequest,
    TenantPaymentResponse,
    TenantResponse,
    TenantSubletSummaryResponse,
    TenantSupportHistoryResponse,
    TenantSupportHistorySessionItem,
    TenantUpdateRequest,
    TenantUtilitiesSummaryResponse,
    TransferCompleteRequest,
    TransferCreateRequest,
    TransferEntitySummaryResponse,
    TransferInspectionRequest,
    TransferItem,
    TransferListResponse,
    TransferMetricsResponse,
    TransferOfferResponseRequest,
    TransferOfferUnitRequest,
    TransferUpdateRequest,
    TurnoverCreateRequest,
    TurnoverItem,
    TurnoverListResponse,
    TurnoverMarkOccupiedRequest,
    TurnoverMetricsResponse,
    TurnoverQCRecordRequest,
    TurnoverTaskCreateRequest,
    TurnoverTaskItem,
    TurnoverTaskUpdateRequest,
    TurnoverUpdateRequest,
    UnauthorizedRentalFineRequest,
    UnauthorizedRentalItem,
    UnauthorizedRentalListResponse,
    UnauthorizedRentalReportRequest,
    UnauthorizedRentalResponse,
    UnauthorizedRentalUpdateRequest,
    UnitAssetsSummaryResponse,
    UnitCreateRequest,
    UnitInsuranceSummaryResponse,
    UnitItem,
    UnitKeysSummaryResponse,
    UnitLeasingSummaryResponse,
    UnitListResponse,
    UnitOccupancyResponse,
    UnitOwnerApprovalsSummaryResponse,
    UnitPestSummaryResponse,
    UnitResponse,
    UnitSubletSummaryResponse,
    UnitTurnoverSummaryResponse,
    UnitUpdateRequest,
    UnitUtilitiesSummaryResponse,
    UnitWasteSummaryResponse,
    UpdateSessionRequest,
    UploadDocumentResponse,
    UtilityInvoiceCreateRequest,
    UtilityInvoiceItem,
    UtilityInvoiceListResponse,
    UtilityInvoiceResponse,
    UtilityInvoiceUpdateRequest,
    UtilityMeterCreateRequest,
    UtilityMeterItem,
    UtilityMeterListResponse,
    UtilityMeterResponse,
    UtilityMeterUpdateRequest,
    UtilityMetricsResponse,
    VehicleItem,
    VehicleListResponse,
    VehicleRegisterRequest,
    VehicleResponse,
    VehicleUpdateRequest,
    VendorCreateRequest,
    VendorDispatchCompleteRequest,
    VendorDispatchItem,
    VendorDispatchListResponse,
    VendorDispatchRequest,
    VendorDispatchResponse,
    VendorItem,
    VendorListResponse,
    VendorMetricsResponse,
    VendorResponse,
    VendorUpdateRequest,
    ViolationAppealCreateRequest,
    ViolationAppealItem,
    ViolationAppealListResponse,
    ViolationAppealResponse,
    ViolationAppealUpdateRequest,
    ViolationNoticeCreateRequest,
    ViolationNoticeItem,
    ViolationNoticeListResponse,
    ViolationNoticeResponse,
    ViolationNoticeUpdateRequest,
    VisitorPassCreateRequest,
    VisitorPassItem,
    VisitorPassListResponse,
    VisitorPassResponse,
    VisitorPassUpdateRequest,
    WasteCancelRequest,
    WasteCompleteRequest,
    WasteDeleteResponse,
    WasteFineRequest,
    WasteLogCreateRequest,
    WasteMetricsResponse,
    WasteRequestCreateRequest,
    WasteRequestItem,
    WasteRequestListResponse,
    WasteRequestUpdateRequest,
    WebhookCreateRequest,
    WebhookDeliveryLogItem,
    WebhookDeliveryLogsResponse,
    WebhookPingResponse,
    WebhookResponse,
    WebhookUpdateRequest,
    WorkOrderCreateRequest,
    WorkOrderFromSessionRequest,
    WorkOrderItem,
    WorkOrderListResponse,
    WorkOrderMetricsResponse,
    WorkOrderResponse,
    WorkOrderUpdateRequest,
)
from api.security import (
    WINDOW_SECONDS,
    check_api_key,
    check_rate_limit,
    check_token_quota,
    get_token_usage,
    is_public_path,
    record_token_usage,
)
from api.settings import settings
from api.summarization import summarize_dialogue


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "time": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def build_log_formatter() -> logging.Formatter:
    if settings.log_format == "json":
        return JsonLogFormatter()
    return logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")


def configure_logging() -> None:
    level = getattr(logging, settings.log_level, logging.INFO)
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(logging.StreamHandler())
    if settings.log_path:
        root.addHandler(logging.FileHandler(settings.log_path))
    root.setLevel(level)
    for handler in root.handlers:
        handler.setFormatter(build_log_formatter())


configure_logging()
logger = logging.getLogger(__name__)
app = FastAPI(
    title=settings.app_name,
    description="Document-grounded customer support assistant API.",
    version=settings.app_version,
)

vendors.create_vendors()

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".html", ".md", ".txt", ".csv"}


def _latency_group(path: str) -> str:
    if path == "/chat":
        return "chat"
    if path == "/chat/stream":
        return "stream"
    if path == "/search":
        return "search"
    if path in {"/upload-doc", "/upload-docs"}:
        return "upload"
    return "other"


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    if not is_public_path(request.url.path):
        if not check_api_key(request.headers.get("X-API-Key"), settings.api_key):
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid or missing API key."},
                headers={"X-Request-ID": request_id},
            )
        client_ip = request.client.host if request.client else "unknown"
        if not check_rate_limit(client_ip, settings.rate_limit_per_min):
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again later."},
                headers={
                    "X-Request-ID": request_id,
                    "Retry-After": str(int(WINDOW_SECONDS)),
                },
            )
    started = time.perf_counter()
    response = await call_next(request)
    record_latency(_latency_group(request.url.path), time.perf_counter() - started)
    response.headers["X-Request-ID"] = request_id
    return response


def sanitize_filename(filename: str) -> str:
    cleaned = filename.replace("\\", "/")
    return Path(cleaned).name.replace("\x00", "").strip()


MIN_CHUNK_SIZE = 100
MAX_CHUNK_SIZE = 4000


def validate_chunk_params(chunk_size: int, chunk_overlap: int) -> None:
    if not MIN_CHUNK_SIZE <= chunk_size <= MAX_CHUNK_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"chunk_size must be between {MIN_CHUNK_SIZE} and {MAX_CHUNK_SIZE}.",
        )
    if not 0 <= chunk_overlap < chunk_size:
        raise HTTPException(
            status_code=400,
            detail="chunk_overlap must be >= 0 and smaller than chunk_size.",
        )


def validate_upload_size(size_bytes: int) -> None:
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the {settings.max_upload_mb} MB upload limit.",
        )


def stage_upload_file(file_obj, suffix: str) -> tuple[str, str]:
    """Stream an upload to a temp file, returning (path, sha256 hex digest)."""
    digest = hashlib.sha256()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as buffer:
        while chunk := file_obj.read(1024 * 1024):
            digest.update(chunk)
            buffer.write(chunk)
        return buffer.name, digest.hexdigest()


def get_rag_chain_for_model(  # noqa: PLR0913, PLR0917 - explicit retrieval options
    model: str,
    file_ids: list[int] | None = None,
    source_filename: str | None = None,
    use_hybrid: bool | None = None,
    collections: list[str] | None = None,
    expand_query: bool | None = None,
    rerank: bool | None = None,
    use_cross_encoder_rerank: bool | None = None,
    cross_encoder_model: str | None = None,
):
    # ruff: noqa: PLC0415 - lazy import required for Python 3.14 compatibility
    from api.langchain_utils import get_rag_chain

    return get_rag_chain(
        model,
        file_ids=file_ids,
        source_filename=source_filename,
        use_hybrid=use_hybrid,
        collections=collections,
        expand_query=expand_query,
        rerank=rerank,
        use_cross_encoder_rerank=use_cross_encoder_rerank,
        cross_encoder_model=cross_encoder_model,
    )


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", app=settings.app_name, version=settings.app_version)


@app.get("/config", response_model=ConfigResponse)
def get_runtime_config():
    return ConfigResponse(
        app_name=settings.app_name,
        app_version=settings.app_version,
        default_model=settings.default_model,
        retriever_k=settings.retriever_k,
        max_history_turns=settings.max_history_turns,
        max_upload_mb=settings.max_upload_mb,
        max_bulk_files=settings.max_bulk_files,
        use_hybrid_retriever=settings.use_hybrid_retriever,
        use_query_expansion=settings.use_query_expansion,
        use_rerank=settings.use_rerank,
        api_key_required=bool(settings.api_key),
        rate_limit_per_min=settings.rate_limit_per_min,
        token_budget_configured=settings.token_daily_budget_est > 0,
    )


@app.get("/health/live")
def health_live():
    return {"status": "ok"}


@app.get("/health/ready")
def health_ready():
    checks: dict[str, str] = {}
    try:
        ping_db()
        checks["sqlite"] = "ok"
    except Exception as exc:
        checks["sqlite"] = f"error: {exc}"
    try:
        os.makedirs(settings.chroma_persist_dir, exist_ok=True)
        checks["chroma_dir"] = "ok"
    except Exception as exc:
        checks["chroma_dir"] = f"error: {exc}"
    ready = all(value == "ok" for value in checks.values())
    status_code = 200 if ready else 503
    return JSONResponse(status_code=status_code, content={"ready": ready, "checks": checks})


@app.get("/metrics")
def metrics():
    return PlainTextResponse(render_prometheus(), media_type="text/plain")


@app.get("/stats", response_model=StatsResponse)
def stats():
    return StatsResponse(**get_library_stats())


@app.get("/metrics.json")
def metrics_json():
    return snapshot()


@app.get("/quota", response_model=QuotaInfo)
def quota(request: Request):
    budget = settings.token_daily_budget_est
    if budget <= 0:
        return QuotaInfo(budget=0, used=0, remaining=None, unlimited=True)
    used = get_token_usage(_client_ip(request))
    return QuotaInfo(budget=budget, used=used, remaining=max(0, budget - used), unlimited=False)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _enforce_token_quota(client_ip: str, tokens: int) -> None:
    if not check_token_quota(client_ip, tokens, settings.token_daily_budget_est):
        raise HTTPException(
            status_code=429, detail="Daily token budget exceeded. Try again tomorrow."
        )


@app.post("/chat", response_model=QueryResponse)
def chat(query_input: QueryInput, request: Request):
    increment("chat_requests")
    client_ip = _client_ip(request)
    question_tokens = estimate_tokens(query_input.question)
    _enforce_token_quota(client_ip, question_tokens)
    session_id = query_input.session_id
    logger.info(
        "Session ID: %s, User Query: %s, Model: %s",
        session_id,
        redact_pii(query_input.question),
        query_input.model.value,
    )
    if not session_id:
        session_id = str(uuid.uuid4())

    chat_history = truncate_history(get_chat_history(session_id), settings.max_history_turns)
    rag_chain = get_rag_chain_for_model(
        query_input.model.value,
        file_ids=query_input.file_ids,
        source_filename=query_input.source_filename,
        use_hybrid=query_input.use_hybrid,
        collections=query_input.collections,
        expand_query=query_input.expand_query,
        rerank=query_input.rerank,
        use_cross_encoder_rerank=query_input.use_cross_encoder_rerank,
        cross_encoder_model=query_input.cross_encoder_model,
    )
    grounded_input = tenant_context.inject_tenant_context_into_prompt(
        query_input.question, session_id=session_id
    )
    try:
        result = rag_chain.invoke({"input": grounded_input, "chat_history": chat_history})
    except Exception as exc:
        increment("chat_errors")
        logger.exception("RAG chain failed for session_id %s", session_id)
        raise HTTPException(
            status_code=502, detail="Failed to generate a response from the retrieval pipeline."
        ) from exc

    answer: str | None
    if isinstance(result, str):
        answer = result
    elif isinstance(result, dict):
        answer = result.get("answer") if isinstance(result.get("answer"), str) else None
    else:
        answer = None
    if not isinstance(answer, str):
        increment("chat_errors")
        logger.error("RAG chain returned an invalid response for session_id %s", session_id)
        raise HTTPException(
            status_code=502, detail="The retrieval pipeline returned an invalid response."
        )

    sources = build_sources(result.get("context") if isinstance(result, dict) else [])

    insert_application_logs(session_id, query_input.question, answer, query_input.model.value)
    answer_tokens = estimate_tokens(answer)
    increment("prompt_tokens_est", question_tokens)
    increment("completion_tokens_est", answer_tokens)
    record_token_usage(client_ip, question_tokens + answer_tokens)
    logger.info("Session ID: %s, AI Response: %s", session_id, redact_pii(answer))
    return QueryResponse(
        answer=answer, session_id=session_id, model=query_input.model, sources=sources
    )


@app.post("/search", response_model=SearchResponse)
def search(search_input: SearchInput, request: Request):
    increment("search_requests")
    client_ip = _client_ip(request)
    question_tokens = estimate_tokens(search_input.question)
    _enforce_token_quota(client_ip, question_tokens)
    use_hybrid = search_input.use_hybrid
    if use_hybrid is None:
        use_hybrid = settings.use_hybrid_retriever
    expand = search_input.expand_query
    if expand is None:
        expand = settings.use_query_expansion
    rerank = search_input.rerank
    if rerank is None:
        rerank = settings.use_rerank
    use_cross_encoder = search_input.use_cross_encoder_rerank
    if use_cross_encoder is None:
        use_cross_encoder = settings.use_cross_encoder_rerank
    cross_encoder_model = search_input.cross_encoder_model
    if cross_encoder_model is None:
        cross_encoder_model = settings.cross_encoder_model
    retriever = select_retriever(
        k=search_input.k,
        file_ids=search_input.file_ids,
        source_filename=search_input.source_filename,
        use_hybrid=use_hybrid,
        bm25_weight=settings.hybrid_bm25_weight,
        vector_weight=settings.hybrid_vector_weight,
        collections=search_input.collections,
        expand_query=expand,
        llm=None,
        expansion_count=settings.expansion_count,
        rerank=rerank,
        use_cross_encoder_rerank=use_cross_encoder,
        cross_encoder_model=cross_encoder_model,
    )
    try:
        documents = retriever.invoke(search_input.question)
    except Exception as exc:
        logger.exception("Retrieval failed for search")
        raise HTTPException(
            status_code=502, detail="Failed to retrieve documents for the query."
        ) from exc
    increment("prompt_tokens_est", question_tokens)
    hits = build_search_hits(documents, score_threshold=search_input.score_threshold)
    return SearchResponse(hits=hits)


async def _stream_rag_response(
    query_input: QueryInput, chat_history: list, session_id: str
) -> AsyncGenerator[str, None]:
    """Stream RAG chain response as SSE events."""
    rag_chain = get_rag_chain_for_model(
        query_input.model.value,
        file_ids=query_input.file_ids,
        source_filename=query_input.source_filename,
        use_hybrid=query_input.use_hybrid,
        collections=query_input.collections,
        expand_query=query_input.expand_query,
        rerank=query_input.rerank,
        use_cross_encoder_rerank=query_input.use_cross_encoder_rerank,
        cross_encoder_model=query_input.cross_encoder_model,
    )
    grounded_input = tenant_context.inject_tenant_context_into_prompt(
        query_input.question, session_id=session_id
    )
    try:
        async for chunk in rag_chain.astream(
            {"input": grounded_input, "chat_history": chat_history}
        ):
            if isinstance(chunk, dict):
                if "answer" in chunk:
                    yield f"data: {chunk['answer']}\n\n"
                elif "context" in chunk:
                    sources = build_sources(chunk["context"])
                    if sources:
                        source_data = json.dumps([s.model_dump() for s in sources])
                        yield f"event: sources\ndata: {source_data}\n\n"
            elif isinstance(chunk, str):
                yield f"data: {chunk}\n\n"
    except Exception:
        logger.exception("RAG chain streaming failed for session_id %s", session_id)
        yield "event: error\ndata: Failed to generate response\n\n"


@app.post("/chat/stream")
async def chat_stream(query_input: QueryInput, request: Request):
    increment("stream_requests")
    client_ip = _client_ip(request)
    question_tokens = estimate_tokens(query_input.question)
    _enforce_token_quota(client_ip, question_tokens)
    session_id = query_input.session_id
    logger.info(
        "Stream Session ID: %s, User Query: %s, Model: %s",
        session_id,
        redact_pii(query_input.question),
        query_input.model.value,
    )
    if not session_id:
        session_id = str(uuid.uuid4())

    chat_history = truncate_history(get_chat_history(session_id), settings.max_history_turns)

    async def event_generator():
        full_answer = ""
        async for event in _stream_rag_response(query_input, chat_history, session_id):
            if event.startswith("data: "):
                full_answer += event[6:].strip()
            yield event

        # Log the complete interaction
        if full_answer:
            insert_application_logs(
                session_id, query_input.question, full_answer, query_input.model.value
            )
            answer_tokens = estimate_tokens(full_answer)
            increment("prompt_tokens_est", question_tokens)
            increment("completion_tokens_est", answer_tokens)
            record_token_usage(client_ip, question_tokens + answer_tokens)
            logger.info(
                "Stream Session ID: %s, AI Response: %s", session_id, redact_pii(full_answer)
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


FILE_REQUIRED = File(...)
FILES_REQUIRED = File(...)


def ingest_single_file(
    file: UploadFile,
    chunking_strategy: ChunkingStrategy,
    chunk_size: int,
    chunk_overlap: int,
    collection: str,
) -> UploadDocumentResponse:
    """Validate, stage, dedupe, and index one upload (raises HTTPException)."""
    safe_filename = sanitize_filename(file.filename or "")
    file_extension = os.path.splitext(safe_filename)[1].lower()

    if not safe_filename:
        raise HTTPException(status_code=400, detail="Uploaded file must have a filename.")

    if file_extension not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise HTTPException(
            status_code=400, detail=f"Unsupported file type. Allowed types are: {allowed}"
        )

    validate_chunk_params(chunk_size, chunk_overlap)
    collection_name = _normalize_collection_param(collection)

    options = ChunkingOptions(
        strategy=chunking_strategy, chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )

    temp_file_path = None

    try:
        temp_file_path, content_hash = stage_upload_file(file.file, file_extension)

        if os.path.getsize(temp_file_path) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file cannot be empty.")
        validate_upload_size(os.path.getsize(temp_file_path))

        duplicate = get_document_by_hash(content_hash)
        if duplicate is not None:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Identical content already indexed as '{duplicate['filename']}' "
                    f"(file_id {duplicate['id']})."
                ),
            )

        file_id = insert_document_record(safe_filename, collection_name, content_hash)
        try:
            source_text = load_document_source(temp_file_path)
            save_document_source(
                file_id,
                source_text,
                chunking_strategy.value,
                chunk_size,
                chunk_overlap,
            )
        except Exception:
            logger.exception(
                "Failed to store source text for %s; re-chunking will be unavailable",
                safe_filename,
            )
        success = index_document_to_chroma(
            temp_file_path,
            file_id,
            safe_filename,
            options=options,
            collection=collection_name,
        )

        if success:
            increment("uploads")
            return UploadDocumentResponse(
                message=f"File {safe_filename} has been successfully uploaded and indexed.",
                file_id=file_id,
            )

        increment("upload_errors")
        if not delete_document_record(file_id):
            logger.warning(
                "Failed to remove document metadata after indexing failed for file_id %s", file_id
            )
        delete_document_source(file_id)
        raise HTTPException(status_code=500, detail=f"Failed to index {safe_filename}.")
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)


@app.post("/upload-doc", response_model=UploadDocumentResponse)
def upload_and_index_document(
    file: UploadFile = FILE_REQUIRED,
    chunking_strategy: ChunkingStrategy = ChunkingStrategy.RECURSIVE,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    collection: str = DEFAULT_COLLECTION,
):
    return ingest_single_file(file, chunking_strategy, chunk_size, chunk_overlap, collection)


@app.post("/upload-docs", response_model=BulkUploadResponse)
def upload_many_documents(
    files: list[UploadFile] = FILES_REQUIRED,
    chunking_strategy: ChunkingStrategy = ChunkingStrategy.RECURSIVE,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    collection: str = DEFAULT_COLLECTION,
):
    if not files:
        raise HTTPException(status_code=400, detail="At least one file must be uploaded.")
    if len(files) > settings.max_bulk_files:
        raise HTTPException(
            status_code=400,
            detail=f"At most {settings.max_bulk_files} files can be uploaded at once.",
        )

    results = []
    for file in files:
        filename = file.filename or "unnamed"
        try:
            response = ingest_single_file(
                file, chunking_strategy, chunk_size, chunk_overlap, collection
            )
            results.append(
                BulkUploadItem(filename=filename, status="indexed", file_id=response.file_id)
            )
        except HTTPException as exc:
            detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
            results.append(BulkUploadItem(filename=filename, status="error", detail=detail))
        except Exception:
            logger.exception("Unexpected error while bulk-uploading %s", filename)
            results.append(
                BulkUploadItem(filename=filename, status="error", detail="Unexpected error.")
            )

    uploaded = sum(1 for item in results if item.status == "indexed")
    return BulkUploadResponse(results=results, uploaded=uploaded, failed=len(results) - uploaded)


@app.get("/list-docs", response_model=list[DocumentInfo])
def list_documents(collection: str | None = None):
    if collection is None:
        return get_all_documents()
    return get_all_documents(_normalize_collection_param(collection))


@app.get("/docs/{file_id}", response_model=DocumentDetailResponse)
def get_document_details(file_id: int):
    record = get_document_record(file_id)
    if record is None:
        raise HTTPException(
            status_code=404, detail=f"Document with file_id {file_id} was not found."
        )
    raw_chunks = get_doc_chunks_from_chroma(file_id)
    chunks = [DocumentChunkInfo(**chunk) for chunk in raw_chunks]
    source_record = get_document_source(file_id)
    return DocumentDetailResponse(
        id=record["id"],
        filename=record["filename"],
        collection=record.get("collection", DEFAULT_COLLECTION),
        sha256=record.get("sha256"),
        upload_timestamp=record.get("upload_timestamp"),
        chunk_count=len(chunks),
        chunks=chunks,
        chunking_strategy=source_record.get("strategy") if source_record else None,
        chunk_size=source_record.get("chunk_size") if source_record else None,
        chunk_overlap=source_record.get("chunk_overlap") if source_record else None,
    )


@app.post("/docs/{file_id}/rechunk", response_model=DocumentDetailResponse)
def rechunk_document_route(
    file_id: int,
    request: RechunkDocumentRequest | None = None,
):
    record = get_document_record(file_id)
    if record is None:
        raise HTTPException(
            status_code=404, detail=f"Document with file_id {file_id} was not found."
        )

    req = request or RechunkDocumentRequest()
    validate_chunk_params(req.chunk_size, req.chunk_overlap)

    source_record = get_document_source(file_id)
    if source_record is None or not source_record.get("source_text"):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Source text for document with file_id {file_id} is not available for re-chunking."
            ),
        )

    options = ChunkingOptions(
        strategy=req.chunking_strategy,
        chunk_size=req.chunk_size,
        chunk_overlap=req.chunk_overlap,
    )

    filename = record.get("filename", f"doc_{file_id}")
    collection = record.get("collection", DEFAULT_COLLECTION)
    source_text = source_record["source_text"]

    success = reindex_chunks_in_chroma(
        file_id=file_id,
        source_text=source_text,
        filename=filename,
        collection=collection,
        options=options,
    )
    if not success:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to re-chunk document '{filename}'.",
        )

    save_document_source(
        file_id=file_id,
        source_text=source_text,
        strategy=req.chunking_strategy.value,
        chunk_size=req.chunk_size,
        chunk_overlap=req.chunk_overlap,
    )

    raw_chunks = get_doc_chunks_from_chroma(file_id)
    chunks = [DocumentChunkInfo(**chunk) for chunk in raw_chunks]

    return DocumentDetailResponse(
        id=record["id"],
        filename=filename,
        collection=collection,
        sha256=record.get("sha256"),
        upload_timestamp=record.get("upload_timestamp"),
        chunk_count=len(chunks),
        chunks=chunks,
        chunking_strategy=req.chunking_strategy.value,
        chunk_size=req.chunk_size,
        chunk_overlap=req.chunk_overlap,
    )


@app.get("/collections", response_model=list[str])
def list_collections():
    return get_all_collections()


@app.get("/collections/details", response_model=list[CollectionDetailResponse])
def get_collections_details_route():
    details = get_collections_details()
    results = []
    for item in details:
        col = item["collection"]
        chunk_count = get_collection_chunk_count(col)
        results.append(
            CollectionDetailResponse(
                collection=col,
                document_count=item["document_count"],
                chunk_count=chunk_count,
                file_formats=item["file_formats"],
                earliest_upload=item["earliest_upload"],
                latest_upload=item["latest_upload"],
            )
        )
    return results


@app.patch("/collections/{collection}", response_model=RenameCollectionResponse)
def rename_collection_route(collection: str, request: RenameCollectionRequest):
    source = _normalize_collection_param(collection)
    target = request.collection
    if target != source and target in get_all_collections():
        raise HTTPException(
            status_code=409,
            detail=f"Collection {target} already exists; delete it first or pick another name.",
        )

    chunks = rename_collection_in_chroma(source, target)
    if chunks < 0:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to rename collection {source} in Chroma.",
        )

    documents = rename_collection(source, target)
    if chunks == 0 and documents == 0:
        raise HTTPException(status_code=404, detail=f"Collection {source} was not found.")

    increment("renames")
    return RenameCollectionResponse(
        message=f"Renamed collection {source} to {target}.",
        collection=target,
        documents=documents,
        chunks=chunks,
    )


@app.delete("/collections/{collection}", response_model=DeleteDocumentResponse)
def delete_collection_route(collection: str):
    collection_name = _normalize_collection_param(collection)
    if collection_name == DEFAULT_COLLECTION:
        raise HTTPException(
            status_code=400,
            detail="The default collection cannot be deleted; delete documents individually.",
        )

    chroma_chunks = delete_collection_from_chroma(collection_name)
    if chroma_chunks < 0:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete collection {collection_name} from Chroma.",
        )

    db_documents = delete_documents_by_collection(collection_name)
    if chroma_chunks == 0 and db_documents == 0:
        raise HTTPException(status_code=404, detail=f"Collection {collection_name} was not found.")

    delete_document_sources_by_collection(collection_name)
    increment("deletes")
    return DeleteDocumentResponse(
        message=(
            f"Deleted collection {collection_name}: "
            f"{db_documents} document(s), {chroma_chunks} chunk(s)."
        )
    )


@app.get(
    "/collections/{collection}/analytics",
    response_model=CollectionAnalyticsResponse,
)
def get_collection_analytics_route(collection: str):
    collection_name = _normalize_collection_param(collection)
    known = get_all_collections()
    if collection_name not in known:
        raise HTTPException(
            status_code=404,
            detail=f"Collection '{collection_name}' was not found.",
        )
    analytics = get_collection_chunk_analytics(collection_name)
    return CollectionAnalyticsResponse(**analytics)


@app.post(
    "/collections/{collection}/rechunk",
    response_model=CollectionRechunkResponse,
)
def rechunk_collection_route(
    collection: str,
    request: CollectionRechunkRequest | None = None,
):
    collection_name = _normalize_collection_param(collection)
    known = get_all_collections()
    if collection_name not in known:
        raise HTTPException(
            status_code=404,
            detail=f"Collection '{collection_name}' was not found.",
        )

    req = request or CollectionRechunkRequest()
    options = ChunkingOptions(
        strategy=req.chunking_strategy,
        chunk_size=req.chunk_size,
        chunk_overlap=req.chunk_overlap,
    )
    result = rechunk_collection_in_chroma(collection_name, options)
    increment("rechunks")
    return CollectionRechunkResponse(
        message=(
            f"Re-chunked collection '{collection_name}': "
            f"{result['rechunked_documents']} re-chunked, "
            f"{result['skipped_documents']} skipped, "
            f"{result['failed_documents']} failed."
        ),
        collection=collection_name,
        strategy=result["strategy"],
        chunk_size=result["chunk_size"],
        chunk_overlap=result["chunk_overlap"],
        total_documents=result["total_documents"],
        rechunked_documents=result["rechunked_documents"],
        skipped_documents=result["skipped_documents"],
        failed_documents=result["failed_documents"],
        total_chunks_created=result["total_chunks_created"],
        items=[DocumentRechunkItem(**item) for item in result["items"]],
    )


@app.get("/sessions", response_model=list[SessionInfo])
def list_sessions(
    status: str | None = None,
    tag: str | None = None,
    agent: str | None = None,
    tier: str | None = None,
):
    if status is not None:
        cleaned_status = status.strip().lower()
        if cleaned_status not in VALID_SESSION_STATUSES:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Invalid session status '{cleaned_status}'. "
                    f"Must be one of: {sorted(VALID_SESSION_STATUSES)}."
                ),
            )
        status = cleaned_status
    if tag is not None:
        cleaned_tag = tag.strip().lower()
        tag = cleaned_tag if cleaned_tag else None
    if agent is not None:
        cleaned_agent = agent.strip().lower()
        agent = cleaned_agent if cleaned_agent else None
    if tier is not None:
        cleaned_tier = tier.strip().lower()
        tier = cleaned_tier if cleaned_tier else None

    kwargs: dict[str, str | None] = {}
    if status is not None or tag is not None:
        kwargs["status"] = status
        kwargs["tag"] = tag
    if agent is not None:
        kwargs["assigned_agent"] = agent
    if tier is not None:
        kwargs["escalation_tier"] = tier
    return get_all_sessions(**kwargs)


MAX_SEARCH_LIMIT = 100


@app.get("/sessions/search", response_model=SessionSearchResponse)
def search_sessions_route(q: str, limit: int = 20):
    cleaned = q.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Query parameter 'q' must not be empty.")
    if limit <= 0 or limit > MAX_SEARCH_LIMIT:
        raise HTTPException(
            status_code=400,
            detail=f"Query parameter 'limit' must be between 1 and {MAX_SEARCH_LIMIT}.",
        )
    raw_results = search_sessions(cleaned, limit=limit)
    results = [SessionSearchResult(**r) for r in raw_results]
    return SessionSearchResponse(query=cleaned, results=results)


@app.get("/sessions/triage-analytics", response_model=SupportTriageAnalyticsResponse)
def support_triage_analytics():
    data = get_support_triage_analytics()
    return SupportTriageAnalyticsResponse(
        total_sessions=data["total_sessions"],
        active_count=data["active_count"],
        resolved_count=data["resolved_count"],
        escalated_count=data["escalated_count"],
        closed_count=data["closed_count"],
        resolution_rate=data["resolution_rate"],
        escalation_rate=data["escalation_rate"],
        avg_turns_per_session=data["avg_turns_per_session"],
        top_tags=[TagCount(**t) for t in data["top_tags"]],
    )


def _require_session_id(session_id: str) -> str:
    if not session_id.strip():
        raise HTTPException(status_code=400, detail="session_id must not be empty.")
    return session_id


def _normalize_collection_param(collection: str) -> str:
    try:
        return normalize_collection(collection)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _get_session_summary_or_404(session_id: str):
    summaries = [s for s in get_all_sessions() if s["session_id"] == session_id]
    if not summaries:
        raise HTTPException(status_code=404, detail=f"Session {session_id} was not found.")
    return summaries[0]


@app.get("/sessions/{session_id}/history", response_model=list[ChatMessage])
def session_history(session_id: str):
    _require_session_id(session_id)
    return [ChatMessage(**message) for message in get_chat_history(session_id)]


@app.get("/sessions/{session_id}/export")
def export_session(session_id: str, format: str = "markdown"):
    _require_session_id(session_id)
    export_format = format.strip().lower()
    if export_format not in {"markdown", "json", "csv"}:
        raise HTTPException(
            status_code=400,
            detail="Query parameter 'format' must be one of: markdown, json, csv.",
        )
    history = get_chat_history(session_id)
    if not history:
        raise HTTPException(status_code=404, detail=f"Session {session_id} was not found.")
    session_data = _get_session_summary_or_404(session_id)
    label = session_data.get("label")
    status = session_data.get("status")
    tags = session_data.get("tags")
    summary = session_data.get("summary")
    resolution_notes = session_data.get("resolution_notes")
    if export_format == "json":
        content = render_session_json(
            session_id,
            label,
            history,
            status=status,
            tags=tags,
            summary=summary,
            resolution_notes=resolution_notes,
        )
        media_type = "application/json"
        extension = "json"
    elif export_format == "csv":
        content = render_session_csv(
            session_id,
            label,
            history,
            status=status,
            tags=tags,
            summary=summary,
            resolution_notes=resolution_notes,
        )
        media_type = "text/csv"
        extension = "csv"
    else:
        content = render_session_markdown(
            session_id,
            label,
            history,
            status=status,
            tags=tags,
            summary=summary,
            resolution_notes=resolution_notes,
        )
        media_type = "text/markdown"
        extension = "md"

    return PlainTextResponse(
        content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{session_id}.{extension}"'},
    )


@app.delete("/sessions", response_model=PruneSessionsResponse)
def prune_sessions(before: str):
    """Delete sessions inactive since `before` (ISO datetime), with labels+feedback."""
    try:
        cutoff = datetime.fromisoformat(before)
    except ValueError as exc:
        raise HTTPException(
            status_code=400, detail="Query param 'before' must be an ISO datetime."
        ) from exc
    if cutoff.tzinfo is not None:
        cutoff = cutoff.astimezone(UTC).replace(tzinfo=None)
    cutoff_iso = cutoff.isoformat(sep=" ")
    deleted = prune_sessions_before(cutoff_iso)
    return PruneSessionsResponse(
        message=f"Pruned {deleted} session(s) inactive since {cutoff_iso}.",
        deleted_sessions=deleted,
    )


@app.delete("/sessions/{session_id}", response_model=DeleteSessionResponse)
def delete_session_route(session_id: str):
    _require_session_id(session_id)
    if not delete_session(session_id):
        raise HTTPException(status_code=404, detail=f"Session {session_id} was not found.")
    return DeleteSessionResponse(message=f"Session {session_id} deleted.")


@app.post("/delete-sessions", response_model=BulkDeleteSessionResponse)
def delete_many_sessions(request: BulkDeleteSessionRequest):
    results: list[BulkDeleteSessionResult] = []
    try:
        status_map = delete_sessions(request.session_ids)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete sessions: {str(exc)}",
        ) from exc

    for session_id in request.session_ids:
        status = status_map.get(session_id, "not_found")
        if status == "deleted":
            increment("deletes")
            results.append(BulkDeleteSessionResult(session_id=session_id, status="deleted"))
        elif status == "not_found":
            results.append(
                BulkDeleteSessionResult(
                    session_id=session_id,
                    status="not_found",
                    detail=f"Session {session_id} was not found.",
                )
            )
        else:
            results.append(
                BulkDeleteSessionResult(
                    session_id=session_id,
                    status="error",
                    detail=f"Failed to delete session {session_id}.",
                )
            )

    deleted_count = sum(1 for r in results if r.status == "deleted")
    return BulkDeleteSessionResponse(
        results=results,
        deleted=deleted_count,
        failed=len(results) - deleted_count,
    )


@app.post("/feedback", response_model=FeedbackResponse)
def submit_feedback(feedback: FeedbackInput, background_tasks: BackgroundTasks):
    if not get_chat_history(feedback.session_id):
        raise HTTPException(status_code=404, detail=f"Session {feedback.session_id} was not found.")
    feedback_id = insert_feedback(feedback.session_id, feedback.rating, feedback.comment)
    increment("feedback_up" if feedback.rating == 1 else "feedback_down")
    if feedback.rating == -1:
        background_tasks.add_task(
            webhooks.dispatch_event,
            "feedback.negative",
            {
                "session_id": feedback.session_id,
                "feedback_id": feedback_id,
                "rating": feedback.rating,
                "comment": feedback.comment,
            },
        )
    return FeedbackResponse(message="Feedback recorded.", feedback_id=feedback_id)


MAX_FEEDBACK_LIMIT = 100


@app.get("/feedback", response_model=FeedbackListResponse)
def list_feedback_route(
    rating: int | None = None,
    session_id: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    if rating is not None and rating not in (1, -1):
        raise HTTPException(status_code=400, detail="Query param 'rating' must be 1 or -1.")
    if limit <= 0 or limit > MAX_FEEDBACK_LIMIT:
        raise HTTPException(
            status_code=400,
            detail=f"Query param 'limit' must be between 1 and {MAX_FEEDBACK_LIMIT}.",
        )
    if offset < 0:
        raise HTTPException(status_code=400, detail="Query param 'offset' must be non-negative.")

    items, total = list_feedback(rating=rating, session_id=session_id, limit=limit, offset=offset)
    return FeedbackListResponse(
        items=[FeedbackItem(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


MAX_ANALYTICS_COMMENTS_LIMIT = 50


@app.get("/feedback/analytics", response_model=FeedbackAnalyticsResponse)
def feedback_analytics_route(recent_comments_limit: int = 5):
    if recent_comments_limit < 0 or recent_comments_limit > MAX_ANALYTICS_COMMENTS_LIMIT:
        raise HTTPException(
            status_code=400,
            detail=(
                "Query param 'recent_comments_limit' must be between 0 and "
                f"{MAX_ANALYTICS_COMMENTS_LIMIT}."
            ),
        )
    data = get_feedback_analytics(recent_comments_limit=recent_comments_limit)
    return FeedbackAnalyticsResponse(
        total_feedback=data["total_feedback"],
        positive_feedback=data["positive_feedback"],
        negative_feedback=data["negative_feedback"],
        satisfaction_rate=data["satisfaction_rate"],
        total_comments=data["total_comments"],
        comment_rate=data["comment_rate"],
        recent_comments=[FeedbackItem(**item) for item in data["recent_comments"]],
    )


@app.post("/feedback/csat", response_model=FeedbackResponse, status_code=201)
def submit_csat_feedback_route(
    request: CSATFeedbackSubmitRequest,
    background_tasks: BackgroundTasks,
):
    if not get_chat_history(request.session_id):
        raise HTTPException(status_code=404, detail=f"Session {request.session_id} was not found.")

    try:
        feedback_item = submit_csat_feedback(
            session_id=request.session_id,
            score=request.score,
            resolution_satisfaction=request.resolution_satisfaction,
            agent_helpfulness=request.agent_helpfulness,
            response_speed=request.response_speed,
            comment=request.comment,
            assigned_agent=request.assigned_agent,
            escalation_tier=request.escalation_tier,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    fb_id = feedback_item["id"]
    increment("feedback_up" if feedback_item.get("rating") == 1 else "feedback_down")

    # If low CSAT (<= 2 stars), schedule low_csat alert webhook
    if csat.is_low_csat(feedback_item):
        background_tasks.add_task(csat.dispatch_low_csat_alert_if_needed, feedback_item)

    return FeedbackResponse(
        message="CSAT feedback recorded.",
        feedback_id=fb_id,
    )


MAX_CSAT_SUMMARY_LIMIT = 10000


@app.get("/feedback/queue", response_model=FeedbackReviewQueueResponse)
def list_feedback_review_queue_route(  # noqa: PLR0913, PLR0917
    review_status: str | None = None,
    assigned_agent: str | None = None,
    escalation_tier: str | None = None,
    min_score: int | None = None,
    max_score: int | None = None,
    limit: int = 50,
    offset: int = 0,
):
    min_csat_star = 1
    max_csat_star = 5
    if min_score is not None and not (min_csat_star <= min_score <= max_csat_star):
        raise HTTPException(status_code=400, detail="Query param 'min_score' must be 1 to 5.")
    if max_score is not None and not (min_csat_star <= max_score <= max_csat_star):
        raise HTTPException(status_code=400, detail="Query param 'max_score' must be 1 to 5.")
    if limit <= 0 or limit > MAX_FEEDBACK_LIMIT:
        raise HTTPException(
            status_code=400,
            detail=f"Query param 'limit' must be between 1 and {MAX_FEEDBACK_LIMIT}.",
        )
    if offset < 0:
        raise HTTPException(status_code=400, detail="Query param 'offset' must be non-negative.")

    try:
        items, total = list_feedback_review_queue(
            review_status=review_status,
            assigned_agent=assigned_agent,
            escalation_tier=escalation_tier,
            min_score=min_score,
            max_score=max_score,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return FeedbackReviewQueueResponse(
        items=[FeedbackReviewItemResponse(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.patch("/feedback/{feedback_id}/review", response_model=FeedbackReviewItemResponse)
def update_feedback_review_route(feedback_id: int, request: FeedbackReviewUpdateRequest):
    existing = get_feedback_by_id(feedback_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Feedback {feedback_id} was not found.")

    try:
        updated = update_feedback_review(
            feedback_id=feedback_id,
            review_status=request.review_status,
            reviewer_notes=request.reviewer_notes,
            reviewed_by=request.reviewed_by,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if updated is None:
        raise HTTPException(status_code=404, detail=f"Feedback {feedback_id} was not found.")

    return FeedbackReviewItemResponse(**updated)


@app.get("/feedback/csat-summary", response_model=CSATSummaryResponse)
def get_csat_summary_route(limit: int = 1000):
    if limit <= 0 or limit > MAX_CSAT_SUMMARY_LIMIT:
        raise HTTPException(
            status_code=400,
            detail=f"Query param 'limit' must be between 1 and {MAX_CSAT_SUMMARY_LIMIT}.",
        )
    summary_data = csat.calculate_csat_summary(limit=limit)
    return CSATSummaryResponse(**summary_data)


@app.get("/feedback/agent-scorecards", response_model=AgentPerformanceScorecardsResponse)
def get_agent_scorecards_route():
    scorecards_data = get_agent_performance_analytics()
    return AgentPerformanceScorecardsResponse(
        scorecards=[AgentScorecardItem(**item) for item in scorecards_data],
        total_agents=len(scorecards_data),
    )


@app.get("/sessions/{session_id}/feedback", response_model=list[FeedbackItem])
def get_session_feedback_route(session_id: str):
    _require_session_id(session_id)
    if not get_chat_history(session_id):
        raise HTTPException(status_code=404, detail=f"Session {session_id} was not found.")
    items = get_session_feedback(session_id)
    return [FeedbackItem(**item) for item in items]


@app.patch("/sessions/{session_id}", response_model=SessionInfo)
def update_session_route(
    session_id: str,
    request: UpdateSessionRequest,
    background_tasks: BackgroundTasks,
):
    _require_session_id(session_id)
    prior_session = _get_session_summary_or_404(session_id)
    prior_status = (prior_session.get("status") or "active").lower()

    try:
        if (
            request.status is None
            and request.priority is None
            and request.tags is None
            and request.summary is None
            and request.resolution_notes is None
            and request.assigned_agent is None
            and request.escalation_tier is None
            and request.label is not None
        ):
            label = normalize_session_label(request.label)
            updated = rename_session(session_id, label)
        else:
            updated = update_session_metadata(
                session_id,
                label=request.label,
                status=request.status,
                priority=request.priority,
                tags=request.tags,
                summary=request.summary,
                resolution_notes=request.resolution_notes,
                assigned_agent=request.assigned_agent,
                escalation_tier=request.escalation_tier,
            )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Session {session_id} was not found.")

    new_session = _get_session_summary_or_404(session_id)
    new_status = (new_session.get("status") or "active").lower()

    if new_status != prior_status:
        if new_status == "escalated":
            background_tasks.add_task(
                webhooks.dispatch_event,
                "session.escalated",
                {
                    "session_id": session_id,
                    "previous_status": prior_status,
                    "status": "escalated",
                    "label": new_session.get("label"),
                    "tags": new_session.get("tags"),
                    "summary": new_session.get("summary"),
                },
            )
        elif new_status == "resolved":
            background_tasks.add_task(
                webhooks.dispatch_event,
                "session.resolved",
                {
                    "session_id": session_id,
                    "previous_status": prior_status,
                    "status": "resolved",
                    "label": new_session.get("label"),
                    "tags": new_session.get("tags"),
                    "summary": new_session.get("summary"),
                    "resolution_notes": new_session.get("resolution_notes"),
                },
            )

    return SessionInfo(**new_session)


@app.post("/sessions/{session_id}/summarize", response_model=SessionSummaryResponse)
def summarize_session_route(session_id: str, request: SessionSummaryRequest | None = None):
    _require_session_id(session_id)
    history = get_chat_history(session_id)
    if not history:
        raise HTTPException(status_code=404, detail=f"Session {session_id} was not found.")

    req = request or SessionSummaryRequest()
    summary_data = summarize_dialogue(history, model=req.model)

    saved = False
    if req.save_summary and summary_data.get("summary"):
        meta = get_session_metadata(session_id) or {}
        existing_tags = [t.strip() for t in (meta.get("tags") or "").split(",") if t.strip()]
        new_tags = sorted(set(existing_tags + summary_data.get("suggested_tags", [])))
        update_session_metadata(
            session_id,
            summary=summary_data["summary"],
            tags=new_tags if new_tags else None,
        )
        saved = True

    return SessionSummaryResponse(
        session_id=session_id,
        summary=summary_data["summary"],
        key_points=summary_data.get("key_points", []),
        sentiment=summary_data.get("sentiment", "neutral"),
        suggested_tags=summary_data.get("suggested_tags", []),
        saved=saved,
    )


@app.post("/delete-doc", response_model=DeleteDocumentResponse)
def delete_document(request: DeleteFileRequest):
    if get_document_record(request.file_id) is None:
        raise HTTPException(
            status_code=404, detail=f"Document with file_id {request.file_id} was not found."
        )

    chroma_delete_success = delete_doc_from_chroma(request.file_id)

    if not chroma_delete_success:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete document with file_id {request.file_id} from Chroma.",
        )

    db_delete_success = delete_document_record(request.file_id)
    if not db_delete_success:
        detail = (
            f"Deleted from Chroma but failed to delete document with file_id "
            f"{request.file_id} from the database."
        )
        raise HTTPException(status_code=500, detail=detail)

    delete_document_source(request.file_id)
    increment("deletes")
    return DeleteDocumentResponse(
        message=f"Successfully deleted document with file_id {request.file_id} from the system."
    )


@app.post("/delete-docs", response_model=BulkDeleteResponse)
def delete_many_documents(request: BulkDeleteFileRequest):
    results: list[BulkDeleteFileResult] = []
    for file_id in request.file_ids:
        if get_document_record(file_id) is None:
            results.append(
                BulkDeleteFileResult(
                    file_id=file_id,
                    status="not_found",
                    detail=f"Document with file_id {file_id} was not found.",
                )
            )
            continue

        if not delete_doc_from_chroma(file_id):
            results.append(
                BulkDeleteFileResult(
                    file_id=file_id,
                    status="error",
                    detail=f"Failed to delete document with file_id {file_id} from Chroma.",
                )
            )
            continue

        if not delete_document_record(file_id):
            results.append(
                BulkDeleteFileResult(
                    file_id=file_id,
                    status="error",
                    detail=(
                        f"Deleted from Chroma but failed to delete document with file_id "
                        f"{file_id} from the database."
                    ),
                )
            )
            continue

        delete_document_source(file_id)

        increment("deletes")
        results.append(BulkDeleteFileResult(file_id=file_id, status="deleted"))

    deleted_count = sum(1 for r in results if r.status == "deleted")
    return BulkDeleteResponse(
        results=results,
        deleted=deleted_count,
        failed=len(results) - deleted_count,
    )


MAX_WEBHOOK_DELIVERIES_LIMIT = 100


@app.post("/webhooks", response_model=WebhookResponse, status_code=201)
def register_webhook(request: WebhookCreateRequest):
    try:
        created = create_webhook(
            url=request.url,
            events=request.events,
            secret=request.secret,
            is_active=request.is_active,
        )
        return WebhookResponse(**created)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/webhooks", response_model=list[WebhookResponse])
def list_webhooks_route(active_only: bool = False, event: str | None = None):
    hooks = list_webhooks(active_only=active_only, event=event)
    return [WebhookResponse(**h) for h in hooks]


@app.get("/webhooks/deliveries", response_model=WebhookDeliveryLogsResponse)
def list_webhook_deliveries_route(
    webhook_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
):
    if limit <= 0 or limit > MAX_WEBHOOK_DELIVERIES_LIMIT:
        raise HTTPException(
            status_code=400,
            detail=f"Query param 'limit' must be between 1 and {MAX_WEBHOOK_DELIVERIES_LIMIT}.",
        )
    if offset < 0:
        raise HTTPException(status_code=400, detail="Query param 'offset' must be non-negative.")
    items, total = get_webhook_delivery_logs(webhook_id=webhook_id, limit=limit, offset=offset)
    return WebhookDeliveryLogsResponse(
        items=[WebhookDeliveryLogItem(**item) for item in items],
        total=total,
    )


@app.get("/webhooks/{webhook_id}", response_model=WebhookResponse)
def get_webhook_route(webhook_id: int):
    hook = get_webhook(webhook_id)
    if hook is None:
        raise HTTPException(status_code=404, detail=f"Webhook {webhook_id} was not found.")
    return WebhookResponse(**hook)


@app.patch("/webhooks/{webhook_id}", response_model=WebhookResponse)
def update_webhook_route(webhook_id: int, request: WebhookUpdateRequest):
    try:
        updated = update_webhook(
            webhook_id=webhook_id,
            url=request.url,
            events=request.events,
            secret=request.secret,
            is_active=request.is_active,
            reset_failures=request.reset_failures,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Webhook {webhook_id} was not found.")
    return WebhookResponse(**updated)


@app.delete("/webhooks/{webhook_id}")
def delete_webhook_route(webhook_id: int):
    deleted = delete_webhook(webhook_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Webhook {webhook_id} was not found.")
    return {"message": f"Webhook {webhook_id} deleted."}


@app.post("/webhooks/{webhook_id}/ping", response_model=WebhookPingResponse)
def ping_webhook_route(webhook_id: int):
    try:
        result = webhooks.ping_webhook(webhook_id)
        return WebhookPingResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# Canned Responses & Action Macro endpoints
@app.post("/macros", response_model=MacroResponse, status_code=201)
def create_macro_route(request: MacroCreateRequest):
    try:
        created = create_macro(
            title=request.title,
            shortcut=request.shortcut,
            category=request.category,
            content=request.content,
            tags=request.tags,
            status_action=request.status_action,
        )
        return MacroResponse(**created)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/macros", response_model=list[MacroResponse])
def list_macros_route(
    category: str | None = None,
    tag: str | None = None,
    search: str | None = None,
):
    macros_list = list_macros(category=category, tag=tag, search=search)
    return [MacroResponse(**m) for m in macros_list]


@app.get("/macros/categories", response_model=MacroCategoriesResponse)
def list_macro_categories_route():
    categories = list_macro_categories()
    return MacroCategoriesResponse(categories=categories)


@app.get("/macros/{macro_id}", response_model=MacroResponse)
def get_macro_route(macro_id: int):
    macro = get_macro(macro_id)
    if macro is None:
        raise HTTPException(status_code=404, detail=f"Macro {macro_id} was not found.")
    return MacroResponse(**macro)


@app.patch("/macros/{macro_id}", response_model=MacroResponse)
def update_macro_route(macro_id: int, request: MacroUpdateRequest):
    try:
        updated = update_macro(
            macro_id=macro_id,
            title=request.title,
            shortcut=request.shortcut,
            category=request.category,
            content=request.content,
            tags=request.tags,
            status_action=request.status_action,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Macro {macro_id} was not found.")
    return MacroResponse(**updated)


@app.delete("/macros/{macro_id}")
def delete_macro_route(macro_id: int):
    deleted = delete_macro(macro_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Macro {macro_id} was not found.")
    return {"message": f"Macro {macro_id} deleted."}


@app.post("/macros/{macro_id}/render", response_model=MacroRenderResponse)
def render_macro_route(macro_id: int, request: MacroRenderRequest):
    macro = get_macro(macro_id)
    if macro is None:
        raise HTTPException(status_code=404, detail=f"Macro {macro_id} was not found.")
    rendered, unresolved = macros.render_template(
        macro["content"],
        variables=request.variables,
        fallback_defaults=request.fallback_defaults,
    )
    return MacroRenderResponse(
        macro_id=macro_id,
        rendered_content=rendered,
        unresolved_variables=unresolved,
        status_action=macro["status_action"],
    )


def _resolve_macro_from_request(request: MacroApplyRequest) -> dict | None:
    if request.macro_id is not None:
        return get_macro(request.macro_id)
    if request.shortcut is not None:
        return get_macro_by_shortcut(request.shortcut)
    return None


def _dispatch_macro_status_webhook(
    background_tasks: BackgroundTasks,
    session_id: str,
    prior_session: dict,
    new_status: str,
    tags: list[str],
) -> None:
    prior_status = (prior_session.get("status") or "active").lower()
    if new_status == prior_status:
        return
    if new_status == "escalated":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "session.escalated",
            {
                "session_id": session_id,
                "previous_status": prior_status,
                "status": "escalated",
                "label": prior_session.get("label"),
                "tags": tags,
                "summary": prior_session.get("summary"),
            },
        )
    elif new_status == "resolved":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "session.resolved",
            {
                "session_id": session_id,
                "previous_status": prior_status,
                "status": "resolved",
                "label": prior_session.get("label"),
                "tags": tags,
                "summary": prior_session.get("summary"),
                "resolution_notes": prior_session.get("resolution_notes"),
            },
        )


@app.post("/sessions/{session_id}/apply-macro", response_model=MacroApplyResponse)
def apply_macro_to_session_route(
    session_id: str,
    request: MacroApplyRequest,
    background_tasks: BackgroundTasks,
):
    _require_session_id(session_id)
    prior_session = _get_session_summary_or_404(session_id)

    macro = _resolve_macro_from_request(request)
    if macro is None:
        target = request.macro_id if request.macro_id is not None else request.shortcut
        raise HTTPException(status_code=404, detail=f"Macro {target} was not found.")

    call_vars = {"session_id": session_id, **request.variables}
    rendered, unresolved = macros.render_template(
        macro["content"],
        variables=call_vars,
        fallback_defaults=request.fallback_defaults,
    )

    insert_application_logs(
        session_id=session_id,
        user_query=f"[Applied Macro: {macro['title']}]",
        gpt_response=rendered,
        model=request.model,
    )

    applied_status: str | None = None
    applied_tags: list[str] = []

    if request.update_status and macro["status_action"]:
        applied_status = macro["status_action"]

    if request.append_tags and macro["tags"]:
        raw_existing_tags = prior_session.get("tags")
        if isinstance(raw_existing_tags, list):
            existing_tags = raw_existing_tags
        elif isinstance(raw_existing_tags, str) and raw_existing_tags:
            existing_tags = [t.strip() for t in raw_existing_tags.split(",") if t.strip()]
        else:
            existing_tags = []
        applied_tags = list(dict.fromkeys(existing_tags + macro["tags"]))

    if applied_status or applied_tags:
        update_session_metadata(
            session_id=session_id,
            status=applied_status,
            tags=applied_tags if applied_tags else None,
        )

        if applied_status:
            _dispatch_macro_status_webhook(
                background_tasks=background_tasks,
                session_id=session_id,
                prior_session=prior_session,
                new_status=applied_status,
                tags=applied_tags,
            )

    return MacroApplyResponse(
        session_id=session_id,
        macro_id=macro["id"],
        macro_title=macro["title"],
        rendered_content=rendered,
        applied_status=applied_status,
        applied_tags=macro["tags"] if request.append_tags else [],
        unresolved_variables=unresolved,
        created_at=datetime.now(UTC).isoformat(),
    )


@app.post("/macros/suggest", response_model=MacroSuggestResponse)
def suggest_macros_route(request: MacroSuggestRequest):
    all_macros = list_macros(category=request.category)
    suggestions = macro_suggestions.suggest_macros_for_query(
        query=request.query,
        macros=all_macros,
        min_score=request.min_score,
        limit=request.top_k,
        category=request.category,
        session_id=request.session_id,
    )
    detected_intent, intent_conf = macro_suggestions.detect_query_intent(request.query)
    extracted_entities = macro_suggestions.extract_query_entities(request.query)
    if request.session_id:
        extracted_entities["session_id"] = request.session_id
    return MacroSuggestResponse(
        query=request.query,
        detected_intent=detected_intent,
        intent_confidence=intent_conf,
        extracted_variables=extracted_entities,
        suggestions=[MacroSuggestionItem(**s) for s in suggestions],
        total_matches=len(suggestions),
    )


@app.get(
    "/sessions/{session_id}/macro-suggestions",
    response_model=SessionMacroSuggestionsResponse,
)
def get_session_macro_suggestions_route(
    session_id: str,
    top_k: int = 3,
    min_score: float = 0.3,
    category: str | None = None,
):
    _require_session_id(session_id)
    _get_session_summary_or_404(session_id)
    latest_query = get_session_latest_user_query(session_id)
    if not latest_query:
        return SessionMacroSuggestionsResponse(
            session_id=session_id,
            latest_query=None,
            detected_intent="unknown",
            extracted_variables={"session_id": session_id},
            suggestions=[],
            total_matches=0,
        )
    all_macros = list_macros(category=category)
    suggestions = macro_suggestions.suggest_macros_for_query(
        query=latest_query,
        macros=all_macros,
        min_score=min_score,
        limit=top_k,
        category=category,
        session_id=session_id,
    )
    detected_intent, _ = macro_suggestions.detect_query_intent(latest_query)
    extracted_entities = macro_suggestions.extract_query_entities(latest_query)
    extracted_entities["session_id"] = session_id
    return SessionMacroSuggestionsResponse(
        session_id=session_id,
        latest_query=latest_query,
        detected_intent=detected_intent,
        extracted_variables=extracted_entities,
        suggestions=[MacroSuggestionItem(**s) for s in suggestions],
        total_matches=len(suggestions),
    )


# ============================================================================
# SLA Policies & Escalation Alerts Endpoints
# ============================================================================


@app.get("/sla/policies", response_model=SLAPoliciesListResponse)
def list_sla_policies_route(
    priority: str | None = None,
    category: str | None = None,
    active_only: bool = False,
):
    policies = list_sla_policies(
        priority=priority,
        category=category,
        active_only=active_only,
    )
    return SLAPoliciesListResponse(
        items=[SLAPolicyResponse(**p) for p in policies],
        total=len(policies),
    )


@app.post("/sla/policies", response_model=SLAPolicyResponse, status_code=201)
def create_sla_policy_route(request: SLAPolicyCreateRequest):
    try:
        policy_id = create_sla_policy(
            name=request.name,
            priority=request.priority,
            category=request.category,
            response_time_minutes=request.response_time_minutes,
            resolution_time_minutes=request.resolution_time_minutes,
            is_active=request.is_active,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    created = get_sla_policy(policy_id)
    if not created:
        raise HTTPException(status_code=500, detail="Failed to fetch created SLA policy.")
    return SLAPolicyResponse(**created)


@app.get("/sla/policies/{policy_id}", response_model=SLAPolicyResponse)
def get_sla_policy_route(policy_id: int):
    policy = get_sla_policy(policy_id)
    if not policy:
        raise HTTPException(
            status_code=404,
            detail=f"SLA policy {policy_id} was not found.",
        )
    return SLAPolicyResponse(**policy)


@app.patch("/sla/policies/{policy_id}", response_model=SLAPolicyResponse)
def update_sla_policy_route(policy_id: int, request: SLAPolicyUpdateRequest):
    is_active_int = 1 if request.is_active is True else (0 if request.is_active is False else None)
    try:
        updated = update_sla_policy(
            policy_id,
            name=request.name,
            priority=request.priority,
            category=request.category,
            response_time_minutes=request.response_time_minutes,
            resolution_time_minutes=request.resolution_time_minutes,
            is_active=is_active_int,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(
            status_code=404,
            detail=f"SLA policy {policy_id} was not found.",
        )
    policy = get_sla_policy(policy_id)
    if not policy:
        raise HTTPException(
            status_code=404,
            detail=f"SLA policy {policy_id} was not found.",
        )
    return SLAPolicyResponse(**policy)


@app.delete("/sla/policies/{policy_id}")
def delete_sla_policy_route(policy_id: int):
    deleted = delete_sla_policy(policy_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"SLA policy {policy_id} was not found.",
        )
    return {"message": f"SLA policy {policy_id} deleted."}


@app.get("/sessions/{session_id}/sla", response_model=SessionSLAStatusResponse)
def get_session_sla_route(session_id: str):
    _require_session_id(session_id)
    _get_session_summary_or_404(session_id)
    status = sla.calculate_session_sla_status(session_id)
    if not status:
        raise HTTPException(
            status_code=404,
            detail=f"SLA status not found for session {session_id}.",
        )
    return SessionSLAStatusResponse(**status)


@app.post("/sla/evaluate-alerts", response_model=SLAAlertEvaluateResponse)
def evaluate_sla_alerts_route(request: SLAAlertEvaluateRequest | None = None):
    approaching_minutes = request.approaching_threshold_minutes if request else 30
    eval_result = sla.evaluate_and_dispatch_sla_alerts(
        approaching_threshold_minutes=approaching_minutes
    )
    return SLAAlertEvaluateResponse(
        total_sessions_checked=eval_result["total_sessions_checked"],
        alerts_triggered=eval_result["alerts_triggered"],
        alerts=[SLAAlertItem(**a) for a in eval_result["alerts"]],
    )


@app.get("/sla/analytics", response_model=SLAComplianceAnalyticsResponse)
def get_sla_analytics_route():
    analytics = sla.get_sla_compliance_analytics()
    return SLAComplianceAnalyticsResponse(**analytics)


# =====================================================================
# Support Agents, Session Assignment & Business Hours Endpoints
# =====================================================================


@app.get("/agents", response_model=SupportAgentListResponse)
def list_agents_route(
    tier: str | None = None,
    department: str | None = None,
    active_only: bool = False,
):
    items = list_support_agents(tier=tier, department=department, active_only=active_only)
    return SupportAgentListResponse(
        items=[SupportAgentResponse(**item) for item in items],
        total=len(items),
    )


@app.post("/agents", response_model=SupportAgentResponse, status_code=201)
def create_agent_route(agent_in: SupportAgentCreateRequest):
    existing = get_support_agent(agent_in.id)
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Support agent with id '{agent_in.id}' already exists.",
        )
    created = create_support_agent(
        agent_id=agent_in.id,
        name=agent_in.name,
        email=agent_in.email,
        tier=agent_in.tier,
        department=agent_in.department,
        is_active=1 if agent_in.is_active else 0,
    )
    return SupportAgentResponse(**created)


@app.get("/agents/workload", response_model=AgentWorkloadResponse)
def get_agents_workload_route():
    analytics = assignment.get_agent_workload_analytics()
    return AgentWorkloadResponse(**analytics)


@app.get("/agents/{agent_id}", response_model=SupportAgentResponse)
def get_agent_route(agent_id: str):
    agent = get_support_agent(agent_id)
    if not agent:
        raise HTTPException(
            status_code=404,
            detail=f"Support agent '{agent_id}' was not found.",
        )
    return SupportAgentResponse(**agent)


@app.patch("/agents/{agent_id}", response_model=SupportAgentResponse)
def update_agent_route(agent_id: str, agent_in: SupportAgentUpdateRequest):
    existing = get_support_agent(agent_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail=f"Support agent '{agent_id}' was not found.",
        )
    update_support_agent(
        agent_id=agent_id,
        name=agent_in.name,
        email=agent_in.email,
        tier=agent_in.tier,
        department=agent_in.department,
        is_active=agent_in.is_active,
    )
    updated = get_support_agent(agent_id)
    if not updated:
        raise HTTPException(status_code=404, detail="Agent update failed.")
    return SupportAgentResponse(**updated)


@app.delete("/agents/{agent_id}")
def delete_agent_route(agent_id: str):
    deleted = delete_support_agent(agent_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Support agent '{agent_id}' was not found.",
        )
    return {"message": f"Support agent '{agent_id}' deleted."}


@app.post("/sessions/{session_id}/assign", response_model=SessionInfo)
def assign_session_route(session_id: str, assign_in: SessionAssignmentRequest):
    _require_session_id(session_id)
    _get_session_summary_or_404(session_id)
    try:
        res = assignment.assign_session(
            session_id=session_id,
            agent_id=assign_in.agent_id,
            tier=assign_in.tier,
            assigned_by=assign_in.assigned_by,
            reason=assign_in.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return SessionInfo(**res["metadata"])


@app.post("/sessions/{session_id}/auto-assign", response_model=SessionInfo)
def auto_assign_session_route(session_id: str, req: AutoAssignRequest | None = None):
    _require_session_id(session_id)
    _get_session_summary_or_404(session_id)
    strategy = req.strategy if req else "least_busy"
    target_tier = req.target_tier if req else None
    department = req.department if req else None
    assigned_by = req.assigned_by if req else "auto_dispatcher"

    try:
        res = assignment.auto_assign_session(
            session_id=session_id,
            strategy=strategy,
            target_tier=target_tier,
            department=department,
            assigned_by=assigned_by,
        )
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return SessionInfo(**res["metadata"])


@app.get(
    "/sessions/{session_id}/assignment-history",
    response_model=SessionAssignmentHistoryResponse,
)
def get_session_assignment_history_route(session_id: str, limit: int = 50):
    _require_session_id(session_id)
    _get_session_summary_or_404(session_id)
    history = get_session_assignment_history(session_id=session_id, limit=limit)
    return SessionAssignmentHistoryResponse(
        session_id=session_id,
        items=[SessionAssignmentRecord(**h) for h in history],
        total=len(history),
    )


@app.get("/business-hours/status", response_model=BusinessHoursStatusResponse)
def get_business_hours_status_route():
    status = business_hours.get_business_hours_status()
    return BusinessHoursStatusResponse(**status)


# ============================================================================
# Knowledge Base Gap Detection, FAQ Article Drafting & Deflection Routes
# ============================================================================


@app.post("/knowledge/gaps", response_model=KnowledgeGapItem, status_code=201)
def create_knowledge_gap_route(gap_in: KnowledgeGapCreateRequest):
    """Log or increment a detected knowledge base gap."""
    try:
        gap = db_utils.record_knowledge_gap(
            query=gap_in.query,
            category=gap_in.category or "general",
            source_type=gap_in.source_type or "manual",
            session_id=gap_in.session_id,
            priority=gap_in.priority or "medium",
            notes=gap_in.notes or "",
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not gap.get("deduplicated"):
        knowledge_base.dispatch_gap_detected_alert_if_needed(gap)

    return KnowledgeGapItem(**gap)


@app.get("/knowledge/gaps", response_model=KnowledgeGapListResponse)
def list_knowledge_gaps_route(  # noqa: PLR0913, PLR0917
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    source_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List knowledge gaps with filtering and pagination."""
    gaps, total = db_utils.list_knowledge_gaps(
        status=status,
        category=category,
        priority=priority,
        source_type=source_type,
        limit=limit,
        offset=offset,
    )
    return KnowledgeGapListResponse(
        items=[KnowledgeGapItem(**g) for g in gaps],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.post("/knowledge/gaps/scan", response_model=KnowledgeGapScanResponse)
def scan_knowledge_gaps_route(limit: int = 100):
    """Scan support sessions and low-CSAT feedback to automatically identify gaps."""
    res = knowledge_base.scan_sessions_for_knowledge_gaps(limit=limit)
    return KnowledgeGapScanResponse(
        scanned_sessions_count=res["scanned_sessions_count"],
        gaps_created=res["gaps_created"],
        gaps_incremented=res["gaps_incremented"],
        total_gaps_identified=res["total_gaps_identified"],
        gaps=[KnowledgeGapItem(**g) for g in res["gaps"]],
    )


@app.get("/knowledge/gaps/{gap_id}", response_model=KnowledgeGapItem)
def get_knowledge_gap_route(gap_id: int):
    """Retrieve details of a knowledge gap by ID."""
    gap = db_utils.get_knowledge_gap(gap_id)
    if gap is None:
        raise HTTPException(status_code=404, detail=f"Knowledge gap #{gap_id} not found.")
    return KnowledgeGapItem(**gap)


@app.patch("/knowledge/gaps/{gap_id}", response_model=KnowledgeGapItem)
def update_knowledge_gap_route(gap_id: int, gap_in: KnowledgeGapUpdateRequest):
    """Update knowledge gap status, priority, category, linked article, or notes."""
    try:
        updated = db_utils.update_knowledge_gap(
            gap_id=gap_id,
            status=gap_in.status,
            priority=gap_in.priority,
            category=gap_in.category,
            linked_article_id=gap_in.linked_article_id,
            notes=gap_in.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if updated is None:
        raise HTTPException(status_code=404, detail=f"Knowledge gap #{gap_id} not found.")
    return KnowledgeGapItem(**updated)


@app.delete("/knowledge/gaps/{gap_id}")
def delete_knowledge_gap_route(gap_id: int):
    """Delete a knowledge gap record."""
    deleted = db_utils.delete_knowledge_gap(gap_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Knowledge gap #{gap_id} not found.")
    return {"status": "deleted", "gap_id": gap_id}


@app.post("/knowledge/articles", response_model=KnowledgeArticleItem, status_code=201)
def create_knowledge_article_route(article_in: KnowledgeArticleCreateRequest):
    """Create a new knowledge base article draft."""
    try:
        article = db_utils.create_knowledge_article(
            title=article_in.title,
            content_markdown=article_in.content_markdown,
            category=article_in.category or "general",
            question_pattern=article_in.question_pattern or "",
            tags=article_in.tags or [],
            source_session_id=article_in.source_session_id,
            source_gap_id=article_in.source_gap_id,
            author=article_in.author or "support_agent",
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return KnowledgeArticleItem(**article)


@app.post(
    "/sessions/{session_id}/draft-article",
    response_model=KnowledgeArticleItem,
    status_code=201,
)
def draft_article_from_session_route(
    session_id: str,
    req: SessionDraftArticleRequest | None = None,
):
    """Synthesize a structured Markdown FAQ/article draft from a support session."""
    _require_session_id(session_id)
    _get_session_summary_or_404(session_id)

    author = req.author if req and req.author else "support_agent"
    category = req.category if req else None
    link_gap_id = req.link_gap_id if req else None

    try:
        article = knowledge_base.synthesize_article_from_session(
            session_id=session_id,
            author=author,
            category=category,
            link_gap_id=link_gap_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return KnowledgeArticleItem(**article)


@app.get("/knowledge/articles", response_model=KnowledgeArticleListResponse)
def list_knowledge_articles_route(
    status: str | None = None,
    category: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List knowledge articles with status/category/keyword filters."""
    articles, total = db_utils.list_knowledge_articles(
        status=status,
        category=category,
        search=search,
        limit=limit,
        offset=offset,
    )
    return KnowledgeArticleListResponse(
        items=[KnowledgeArticleItem(**a) for a in articles],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get("/knowledge/articles/{article_id}", response_model=KnowledgeArticleItem)
def get_knowledge_article_route(article_id: int):
    """Retrieve details of a knowledge base article by ID."""
    article = db_utils.get_knowledge_article(article_id)
    if article is None:
        raise HTTPException(status_code=404, detail=f"Knowledge article #{article_id} not found.")
    return KnowledgeArticleItem(**article)


@app.patch("/knowledge/articles/{article_id}", response_model=KnowledgeArticleItem)
def update_knowledge_article_route(article_id: int, article_in: KnowledgeArticleUpdateRequest):
    """Update knowledge base article fields."""
    try:
        updated = db_utils.update_knowledge_article(
            article_id=article_id,
            title=article_in.title,
            content_markdown=article_in.content_markdown,
            category=article_in.category,
            question_pattern=article_in.question_pattern,
            tags=article_in.tags,
            status=article_in.status,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if updated is None:
        raise HTTPException(status_code=404, detail=f"Knowledge article #{article_id} not found.")
    return KnowledgeArticleItem(**updated)


@app.delete("/knowledge/articles/{article_id}")
def delete_knowledge_article_route(article_id: int):
    """Delete a knowledge base article."""
    deleted = db_utils.delete_knowledge_article(article_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Knowledge article #{article_id} not found.")
    return {"status": "deleted", "article_id": article_id}


@app.post(
    "/knowledge/articles/{article_id}/publish",
    response_model=KnowledgeArticlePublishResponse,
)
def publish_knowledge_article_route(
    article_id: int,
    pub_in: KnowledgeArticlePublishRequest | None = None,
):
    """Publish a knowledge base article directly into RAG document store and resolve linked gaps."""
    collection = pub_in.collection if pub_in else "default"
    chunking_strategy = pub_in.chunking_strategy if pub_in else "markdown"
    chunk_size = pub_in.chunk_size if pub_in else 1000
    chunk_overlap = pub_in.chunk_overlap if pub_in else 200

    try:
        res = knowledge_base.publish_knowledge_article(
            article_id=article_id,
            collection=collection,
            chunking_strategy=chunking_strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
    except ValueError as exc:
        err_msg = str(exc)
        status_code = 404 if "not found" in err_msg.lower() else 422
        raise HTTPException(status_code=status_code, detail=err_msg) from exc

    return KnowledgeArticlePublishResponse(
        article=KnowledgeArticleItem(**res["article"]),
        file_id=res["file_id"],
        collection=res["collection"],
        indexed_in_vectorstore=res["indexed_in_vectorstore"],
        linked_gap_resolved=res["linked_gap_resolved"],
    )


@app.get("/knowledge/analytics", response_model=KnowledgeBaseAnalyticsResponse)
def get_knowledge_analytics_route():
    """Retrieve knowledge base gap and deflection analytics."""
    analytics = knowledge_base.get_knowledge_base_analytics()
    return KnowledgeBaseAnalyticsResponse(**analytics)


# --- Property Units Endpoints ---


@app.post("/units", response_model=UnitResponse, status_code=201)
def create_unit_route(request: UnitCreateRequest):
    """Register a new property unit."""
    try:
        created = db_utils.create_unit(
            unit_id=request.id,
            property_name=request.property_name,
            unit_number=request.unit_number,
            building_name=request.building_name or "",
            floor=request.floor if request.floor is not None else 1,
            address=request.address or "",
            city=request.city or "",
            state=request.state or "",
            zip_code=request.zip_code or "",
            monthly_rent=request.monthly_rent,
            parking_spot=request.parking_spot or "",
            gate_code=request.gate_code or "",
            wifi_ssid=request.wifi_ssid or "",
            trash_day=request.trash_day or "",
            notes=request.notes or "",
        )
        return UnitResponse(unit=UnitItem(**created))
    except ValueError as exc:
        status_code = 409 if "already exists" in str(exc).lower() else 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc


@app.get("/units", response_model=UnitListResponse)
def list_units_route(
    property_name: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List property units with optional filtering and pagination."""
    units, total = db_utils.list_units(
        property_name=property_name,
        search=search,
        limit=limit,
        offset=offset,
    )
    return UnitListResponse(
        items=[UnitItem(**u) for u in units],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get("/units/{unit_id}", response_model=UnitResponse)
def get_unit_route(unit_id: str):
    """Fetch details for a specific property unit."""
    unit = db_utils.get_unit(unit_id)
    if not unit:
        raise HTTPException(status_code=404, detail=f"Unit '{unit_id}' not found.")
    return UnitResponse(unit=UnitItem(**unit))


@app.patch("/units/{unit_id}", response_model=UnitResponse)
def update_unit_route(unit_id: str, request: UnitUpdateRequest):
    """Update fields of an existing property unit."""
    try:
        updated = db_utils.update_unit(
            unit_id=unit_id,
            property_name=request.property_name,
            unit_number=request.unit_number,
            building_name=request.building_name,
            floor=request.floor,
            address=request.address,
            city=request.city,
            state=request.state,
            zip_code=request.zip_code,
            monthly_rent=request.monthly_rent,
            parking_spot=request.parking_spot,
            gate_code=request.gate_code,
            wifi_ssid=request.wifi_ssid,
            trash_day=request.trash_day,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Unit '{unit_id}' not found.")
    return UnitResponse(unit=UnitItem(**updated))


@app.delete("/units/{unit_id}")
def delete_unit_route(unit_id: str):
    """Delete a property unit record."""
    deleted = db_utils.delete_unit(unit_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Unit '{unit_id}' not found.")
    return {"status": "deleted", "unit_id": unit_id}


# --- Tenants Endpoints ---


@app.post("/tenants", response_model=TenantResponse, status_code=201)
def create_tenant_route(request: TenantCreateRequest):
    """Register a new tenant profile."""
    try:
        created = db_utils.create_tenant(
            tenant_id=request.id,
            first_name=request.first_name,
            last_name=request.last_name,
            email=request.email,
            phone=request.phone,
            lease_start=request.lease_start,
            lease_end=request.lease_end,
            unit_id=request.unit_id,
            monthly_rent=request.monthly_rent,
            balance_due=request.balance_due,
            status=request.status,
            emergency_contact_name=request.emergency_contact_name or "",
            emergency_contact_phone=request.emergency_contact_phone or "",
            notes=request.notes or "",
        )
        return TenantResponse(tenant=TenantItem(**created))
    except ValueError as exc:
        status_code = 409 if "already exists" in str(exc).lower() else 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc


@app.get("/tenants", response_model=TenantListResponse)
def list_tenants_route(
    unit_id: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List tenant profiles with optional unit, status, and search filtering."""
    tenants, total = db_utils.list_tenants(
        unit_id=unit_id,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )
    return TenantListResponse(
        items=[TenantItem(**t) for t in tenants],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get("/tenants/{tenant_id}", response_model=TenantResponse)
def get_tenant_route(tenant_id: str):
    """Retrieve details of a specific tenant profile."""
    tenant = db_utils.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found.")
    return TenantResponse(tenant=TenantItem(**tenant))


@app.patch("/tenants/{tenant_id}", response_model=TenantResponse)
def update_tenant_route(tenant_id: str, request: TenantUpdateRequest):
    """Update fields on an existing tenant profile."""
    try:
        updated = db_utils.update_tenant(
            tenant_id=tenant_id,
            first_name=request.first_name,
            last_name=request.last_name,
            email=request.email,
            phone=request.phone,
            unit_id=request.unit_id,
            lease_start=request.lease_start,
            lease_end=request.lease_end,
            monthly_rent=request.monthly_rent,
            balance_due=request.balance_due,
            status=request.status,
            emergency_contact_name=request.emergency_contact_name,
            emergency_contact_phone=request.emergency_contact_phone,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found.")
    return TenantResponse(tenant=TenantItem(**updated))


@app.delete("/tenants/{tenant_id}")
def delete_tenant_route(tenant_id: str):
    """Delete a tenant profile."""
    deleted = db_utils.delete_tenant(tenant_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found.")
    return {"status": "deleted", "tenant_id": tenant_id}


# --- Session Tenant Linking & Context Endpoints ---


@app.post("/sessions/{session_id}/link-tenant", response_model=SessionTenantContextResponse)
def link_session_tenant_route(session_id: str, request: SessionTenantLinkRequest):
    """Link a support session to a tenant and/or property unit."""
    try:
        db_utils.link_session_tenant(
            session_id=session_id,
            tenant_id=request.tenant_id,
            unit_id=request.unit_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    ctx = db_utils.get_session_tenant_context(session_id)
    if not ctx:
        return SessionTenantContextResponse(session_id=session_id)
    return SessionTenantContextResponse(
        session_id=session_id,
        tenant_id=ctx.get("tenant_id"),
        unit_id=ctx.get("unit_id"),
        tenant=TenantItem(**ctx["tenant"]) if ctx.get("tenant") else None,
        unit=UnitItem(**ctx["unit"]) if ctx.get("unit") else None,
    )


@app.get("/sessions/{session_id}/tenant-context", response_model=SessionTenantContextResponse)
def get_session_tenant_context_route(session_id: str):
    """Retrieve the grounded tenant and property unit context for a support session."""
    ctx = db_utils.get_session_tenant_context(session_id)
    if not ctx:
        return SessionTenantContextResponse(session_id=session_id)
    return SessionTenantContextResponse(
        session_id=session_id,
        tenant_id=ctx.get("tenant_id"),
        unit_id=ctx.get("unit_id"),
        tenant=TenantItem(**ctx["tenant"]) if ctx.get("tenant") else None,
        unit=UnitItem(**ctx["unit"]) if ctx.get("unit") else None,
    )


@app.get("/tenants/{tenant_id}/support-history", response_model=TenantSupportHistoryResponse)
def get_tenant_support_history_route(tenant_id: str):
    """Retrieve full support ticket/session history for a specific tenant."""
    try:
        history = db_utils.get_tenant_support_history(tenant_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return TenantSupportHistoryResponse(
        tenant=TenantItem(**history["tenant"]),
        total_sessions=history["total_sessions"],
        sessions=[TenantSupportHistorySessionItem(**s) for s in history["sessions"]],
    )


# --- Maintenance Work Orders & Dispatch Endpoints ---


@app.post("/work-orders", response_model=WorkOrderResponse, status_code=201)
def create_work_order_route(
    request: WorkOrderCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Create a new maintenance work order."""
    wo_id = request.id or f"wo_{uuid.uuid4().hex[:8]}"
    try:
        created = db_utils.create_work_order(
            work_order_id=wo_id,
            unit_id=request.unit_id,
            title=request.title,
            description=request.description,
            category=request.category,
            priority=request.priority,
            status=request.status,
            tenant_id=request.tenant_id,
            session_id=request.session_id,
            entry_permission=request.entry_permission,
            assigned_to=request.assigned_to,
            scheduled_date=request.scheduled_date,
            resolution_notes=request.resolution_notes,
            estimated_cost=request.estimated_cost,
            actual_cost=request.actual_cost,
        )
    except ValueError as exc:
        status_code = 409 if "already exists" in str(exc).lower() else 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "work_order.created",
        {
            "work_order_id": created["id"],
            "unit_id": created["unit_id"],
            "tenant_id": created["tenant_id"],
            "session_id": created["session_id"],
            "title": created["title"],
            "category": created["category"],
            "priority": created["priority"],
            "status": created["status"],
            "assigned_to": created["assigned_to"],
            "scheduled_date": created["scheduled_date"],
            "estimated_cost": created["estimated_cost"],
        },
    )
    if created["priority"] == "emergency":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "work_order.emergency_escalated",
            {
                "work_order_id": created["id"],
                "unit_id": created["unit_id"],
                "tenant_id": created["tenant_id"],
                "priority": "emergency",
                "title": created["title"],
                "category": created["category"],
            },
        )

    return WorkOrderResponse(work_order=WorkOrderItem(**created))


@app.get("/work-orders/metrics", response_model=WorkOrderMetricsResponse)
def get_work_order_metrics_route():
    """Retrieve aggregate maintenance metrics, KPIs, and status counts."""
    metrics = db_utils.get_work_order_summary_metrics()
    return WorkOrderMetricsResponse(**metrics)


@app.get("/work-orders", response_model=WorkOrderListResponse)
def list_work_orders_route(  # noqa: PLR0913, PLR0917
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List maintenance work orders with optional filtering and pagination."""
    items, total = db_utils.list_work_orders(
        unit_id=unit_id,
        tenant_id=tenant_id,
        status=status,
        priority=priority,
        category=category,
        search=search,
        limit=limit,
        offset=offset,
    )
    return WorkOrderListResponse(
        items=[WorkOrderItem(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get("/work-orders/{work_order_id}", response_model=WorkOrderResponse)
def get_work_order_route(work_order_id: str):
    """Retrieve details of a specific maintenance work order."""
    item = db_utils.get_work_order(work_order_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Work order '{work_order_id}' not found.")
    return WorkOrderResponse(work_order=WorkOrderItem(**item))


@app.patch("/work-orders/{work_order_id}", response_model=WorkOrderResponse)
def update_work_order_route(
    work_order_id: str,
    request: WorkOrderUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Update fields on an existing work order."""
    prior = db_utils.get_work_order(work_order_id)
    if not prior:
        raise HTTPException(status_code=404, detail=f"Work order '{work_order_id}' not found.")

    try:
        updated = db_utils.update_work_order(
            work_order_id=work_order_id,
            title=request.title,
            description=request.description,
            category=request.category,
            priority=request.priority,
            status=request.status,
            entry_permission=request.entry_permission,
            assigned_to=request.assigned_to,
            scheduled_date=request.scheduled_date,
            completed_at=request.completed_at,
            resolution_notes=request.resolution_notes,
            estimated_cost=request.estimated_cost,
            actual_cost=request.actual_cost,
            unit_id=request.unit_id,
            tenant_id=request.tenant_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not updated:
        raise HTTPException(status_code=404, detail=f"Work order '{work_order_id}' not found.")

    if updated["status"] != prior["status"]:
        background_tasks.add_task(
            webhooks.dispatch_event,
            "work_order.status_changed",
            {
                "work_order_id": updated["id"],
                "unit_id": updated["unit_id"],
                "tenant_id": updated["tenant_id"],
                "previous_status": prior["status"],
                "new_status": updated["status"],
                "priority": updated["priority"],
                "category": updated["category"],
                "resolution_notes": updated["resolution_notes"],
                "actual_cost": updated["actual_cost"],
            },
        )

    if updated["priority"] == "emergency" and prior["priority"] != "emergency":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "work_order.emergency_escalated",
            {
                "work_order_id": updated["id"],
                "unit_id": updated["unit_id"],
                "tenant_id": updated["tenant_id"],
                "priority": "emergency",
                "title": updated["title"],
                "category": updated["category"],
            },
        )

    return WorkOrderResponse(work_order=WorkOrderItem(**updated))


@app.delete("/work-orders/{work_order_id}")
def delete_work_order_route(work_order_id: str):
    """Delete a maintenance work order."""
    deleted = db_utils.delete_work_order(work_order_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Work order '{work_order_id}' not found.")
    return {"status": "deleted", "work_order_id": work_order_id}


@app.post(
    "/sessions/{session_id}/create-work-order",
    response_model=WorkOrderResponse,
    status_code=201,
)
def create_work_order_from_session_route(
    session_id: str,
    request: WorkOrderFromSessionRequest,
    background_tasks: BackgroundTasks,
):
    """Convert a support session into a maintenance work order with auto-resolved unit/tenant."""
    target_unit = request.unit_id
    target_tenant = request.tenant_id

    if not target_unit or not target_tenant:
        ctx = db_utils.get_session_tenant_context(session_id)
        if ctx:
            if not target_unit:
                target_unit = ctx.get("unit_id")
            if not target_tenant:
                target_tenant = ctx.get("tenant_id")

    if not target_unit:
        raise HTTPException(
            status_code=422,
            detail="unit_id is required either in request body or linked to session context.",
        )

    wo_id = f"wo_{uuid.uuid4().hex[:8]}"
    try:
        created = db_utils.create_work_order(
            work_order_id=wo_id,
            unit_id=target_unit,
            title=request.title,
            description=request.description,
            category=request.category,
            priority=request.priority,
            status="submitted",
            tenant_id=target_tenant,
            session_id=session_id,
            entry_permission=request.entry_permission,
            assigned_to=request.assigned_to,
            scheduled_date=request.scheduled_date,
            estimated_cost=request.estimated_cost,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "work_order.created",
        {
            "work_order_id": created["id"],
            "unit_id": created["unit_id"],
            "tenant_id": created["tenant_id"],
            "session_id": created["session_id"],
            "title": created["title"],
            "category": created["category"],
            "priority": created["priority"],
            "status": created["status"],
            "assigned_to": created["assigned_to"],
            "scheduled_date": created["scheduled_date"],
            "estimated_cost": created["estimated_cost"],
        },
    )
    if created["priority"] == "emergency":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "work_order.emergency_escalated",
            {
                "work_order_id": created["id"],
                "unit_id": created["unit_id"],
                "tenant_id": created["tenant_id"],
                "priority": "emergency",
                "title": created["title"],
                "category": created["category"],
            },
        )

    return WorkOrderResponse(work_order=WorkOrderItem(**created))


@app.get("/units/{unit_id}/work-orders", response_model=WorkOrderListResponse)
def get_unit_work_orders_route(unit_id: str, open_only: bool = False):
    """Retrieve maintenance work orders for a specific unit."""
    items = db_utils.get_unit_work_orders(unit_id, open_only=open_only)
    return WorkOrderListResponse(
        items=[WorkOrderItem(**item) for item in items],
        total=len(items),
        limit=len(items),
        offset=0,
    )


@app.get("/tenants/{tenant_id}/work-orders", response_model=WorkOrderListResponse)
def get_tenant_work_orders_route(tenant_id: str, open_only: bool = False):
    """Retrieve maintenance work orders for a specific tenant."""
    items = db_utils.get_tenant_work_orders(tenant_id, open_only=open_only)
    return WorkOrderListResponse(
        items=[WorkOrderItem(**item) for item in items],
        total=len(items),
        limit=len(items),
        offset=0,
    )


# ---------------------------------------------------------------------------
# Resident Billing, Rent Ledgers, Invoices & Payment Operations
# ---------------------------------------------------------------------------


@app.post("/billing/transactions", response_model=BillingTransactionResponse, status_code=201)
def create_billing_transaction_route(
    request: BillingTransactionCreateRequest, background_tasks: BackgroundTasks
):
    tx_id = request.id or f"tx_{uuid.uuid4().hex[:10]}"
    try:
        created = db_utils.create_billing_transaction(
            transaction_id=tx_id,
            tenant_id=request.tenant_id,
            unit_id=request.unit_id,
            description=request.description,
            amount=request.amount,
            transaction_type=request.transaction_type,
            status=request.status,
            due_date=request.due_date,
            paid_at=request.paid_at,
            payment_method=request.payment_method,
            reference_number=request.reference_number,
            session_id=request.session_id,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    event_name = (
        "billing.payment_received"
        if created["transaction_type"] == "payment"
        else "billing.charge_posted"
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        event_name,
        {
            "transaction_id": created["id"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "transaction_type": created["transaction_type"],
            "amount": created["amount"],
            "status": created["status"],
            "due_date": created["due_date"],
            "payment_method": created["payment_method"],
        },
    )
    if created["status"] == "overdue":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "billing.overdue_escalated",
            {
                "transaction_id": created["id"],
                "tenant_id": created["tenant_id"],
                "unit_id": created["unit_id"],
                "amount": created["amount"],
                "due_date": created["due_date"],
            },
        )
    elif created["transaction_type"] == "late_fee":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "billing.late_fee_assessed",
            {
                "transaction_id": created["id"],
                "tenant_id": created["tenant_id"],
                "unit_id": created["unit_id"],
                "amount": created["amount"],
            },
        )

    return BillingTransactionResponse(transaction=BillingTransactionItem(**created))


@app.get("/billing/transactions", response_model=BillingTransactionListResponse)
def list_billing_transactions_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    transaction_type: str | None = None,
    status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List billing transactions with optional filtering and pagination."""
    items, total = db_utils.list_billing_transactions(
        tenant_id=tenant_id,
        unit_id=unit_id,
        transaction_type=transaction_type,
        status=status,
        start_date=start_date,
        end_date=end_date,
        search=search,
        limit=limit,
        offset=offset,
    )
    return BillingTransactionListResponse(
        items=[BillingTransactionItem(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get("/billing/metrics", response_model=BillingMetricsResponse)
def get_billing_metrics_route():
    """Retrieve portfolio billing and payment financial metrics."""
    metrics = db_utils.get_billing_summary_metrics()
    return BillingMetricsResponse(**metrics)


@app.get("/billing/transactions/{transaction_id}", response_model=BillingTransactionResponse)
def get_billing_transaction_route(transaction_id: str):
    """Retrieve a single billing transaction by ID."""
    item = db_utils.get_billing_transaction(transaction_id)
    if not item:
        raise HTTPException(
            status_code=404,
            detail=f"Billing transaction '{transaction_id}' not found.",
        )
    return BillingTransactionResponse(transaction=BillingTransactionItem(**item))


@app.patch("/billing/transactions/{transaction_id}", response_model=BillingTransactionResponse)
def update_billing_transaction_route(
    transaction_id: str,
    request: BillingTransactionUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Update billing transaction details (status, notes, payment info)."""
    item = db_utils.update_billing_transaction(
        transaction_id=transaction_id,
        status=request.status,
        description=request.description,
        due_date=request.due_date,
        paid_at=request.paid_at,
        payment_method=request.payment_method,
        reference_number=request.reference_number,
        notes=request.notes,
    )
    if not item:
        raise HTTPException(
            status_code=404,
            detail=f"Billing transaction '{transaction_id}' not found.",
        )

    if request.status == "paid":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "billing.payment_received",
            {
                "transaction_id": item["id"],
                "tenant_id": item["tenant_id"],
                "unit_id": item["unit_id"],
                "amount": item["amount"],
                "status": "paid",
            },
        )
    elif request.status == "overdue":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "billing.overdue_escalated",
            {
                "transaction_id": item["id"],
                "tenant_id": item["tenant_id"],
                "unit_id": item["unit_id"],
                "amount": item["amount"],
            },
        )

    return BillingTransactionResponse(transaction=BillingTransactionItem(**item))


@app.delete("/billing/transactions/{transaction_id}")
def delete_billing_transaction_route(transaction_id: str):
    """Delete a billing transaction record."""
    deleted = db_utils.delete_billing_transaction(transaction_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Billing transaction '{transaction_id}' not found.",
        )
    return {"message": f"Billing transaction '{transaction_id}' deleted successfully."}


@app.post("/tenants/{tenant_id}/payments", response_model=TenantPaymentResponse, status_code=201)
def record_tenant_payment_route(
    tenant_id: str,
    request: TenantPaymentRequest,
    background_tasks: BackgroundTasks,
):
    """Record a tenant payment, reconciling tenant balance and overdue charges."""
    try:
        result = db_utils.record_tenant_payment(
            tenant_id=tenant_id,
            amount=request.amount,
            payment_method=request.payment_method,
            reference_number=request.reference_number,
            description=request.description,
            session_id=request.session_id,
            notes=request.notes,
            transaction_id=request.transaction_id,
        )
    except ValueError as exc:
        if "does not exist" in str(exc).lower():
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not result:
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found.")

    tx = result["transaction"]
    background_tasks.add_task(
        webhooks.dispatch_event,
        "billing.payment_received",
        {
            "transaction_id": tx["id"],
            "tenant_id": tx["tenant_id"],
            "unit_id": tx["unit_id"],
            "amount": tx["amount"],
            "payment_method": tx["payment_method"],
            "previous_balance": result["previous_balance"],
            "new_balance": result["new_balance"],
        },
    )

    return TenantPaymentResponse(
        transaction=BillingTransactionItem(**tx),
        previous_balance=result["previous_balance"],
        new_balance=result["new_balance"],
        amount_paid=result["amount_paid"],
        tenant_status=result["tenant_status"],
    )


@app.get("/tenants/{tenant_id}/ledger", response_model=TenantLedgerSummaryResponse)
def get_tenant_ledger_route(tenant_id: str):
    """Retrieve a tenant's complete ledger summary, charges, payments, and balance."""
    ledger = db_utils.get_tenant_ledger_summary(tenant_id)
    if not ledger:
        raise HTTPException(
            status_code=404,
            detail=f"Tenant '{tenant_id}' not found or has no billing record.",
        )
    last_payment = (
        BillingTransactionItem(**ledger["last_payment"]) if ledger.get("last_payment") else None
    )
    recent_transactions = [
        BillingTransactionItem(**item) for item in ledger.get("recent_transactions", [])
    ]
    return TenantLedgerSummaryResponse(
        tenant_id=ledger["tenant_id"],
        unit_id=ledger["unit_id"],
        current_balance=ledger["current_balance"],
        monthly_rent=ledger["monthly_rent"],
        total_charges=ledger["total_charges"],
        total_payments=ledger["total_payments"],
        overdue_amount=ledger["overdue_amount"],
        overdue_count=ledger["overdue_count"],
        tenant_status=ledger["tenant_status"],
        last_payment=last_payment,
        recent_transactions=recent_transactions,
    )


@app.post(
    "/sessions/{session_id}/record-payment",
    response_model=TenantPaymentResponse,
    status_code=201,
)
def record_session_payment_route(
    session_id: str,
    request: TenantPaymentRequest,
    background_tasks: BackgroundTasks,
):
    """Record a payment directly from an active support session for its linked tenant."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' has no linked tenant to record payment for.",
        )
    tenant_id = context["tenant"]["id"]
    try:
        result = db_utils.record_tenant_payment(
            tenant_id=tenant_id,
            amount=request.amount,
            payment_method=request.payment_method,
            reference_number=request.reference_number,
            description=request.description,
            session_id=session_id,
            notes=request.notes,
            transaction_id=request.transaction_id,
        )
    except ValueError as exc:
        if "does not exist" in str(exc).lower():
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not result:
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found.")

    tx = result["transaction"]
    background_tasks.add_task(
        webhooks.dispatch_event,
        "billing.payment_received",
        {
            "transaction_id": tx["id"],
            "tenant_id": tx["tenant_id"],
            "unit_id": tx["unit_id"],
            "session_id": session_id,
            "amount": tx["amount"],
            "previous_balance": result["previous_balance"],
            "new_balance": result["new_balance"],
        },
    )

    return TenantPaymentResponse(
        transaction=BillingTransactionItem(**tx),
        previous_balance=result["previous_balance"],
        new_balance=result["new_balance"],
        amount_paid=result["amount_paid"],
        tenant_status=result["tenant_status"],
    )


# ============================================================================
# Lease Renewals & Digital Agreements Endpoints
# ============================================================================


@app.post("/lease-renewals", response_model=LeaseRenewalResponse, status_code=201)
def create_lease_renewal_route(
    request: LeaseRenewalCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Create a new lease renewal offer, generating default dates/rent if omitted."""
    try:
        item = db_utils.create_lease_renewal(
            tenant_id=request.tenant_id,
            unit_id=request.unit_id,
            proposed_rent=request.proposed_rent,
            current_rent=request.current_rent,
            term_months=request.term_months,
            start_date=request.start_date,
            end_date=request.end_date,
            concession_amount=request.concession_amount,
            concession_notes=request.concession_notes,
            security_deposit_change=request.security_deposit_change,
            status=request.status,
            expires_at=request.expires_at,
            session_id=request.session_id,
            notes=request.notes,
            lr_id=request.renewal_id,
        )
    except ValueError as exc:
        if "does not exist" in str(exc).lower():
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "lease_renewal.offered",
        {
            "renewal_id": item["id"],
            "tenant_id": item["tenant_id"],
            "unit_id": item["unit_id"],
            "proposed_rent": item["proposed_rent"],
            "term_months": item["term_months"],
            "status": item["status"],
            "expires_at": item["expires_at"],
        },
    )

    return LeaseRenewalResponse(renewal=LeaseRenewalItem(**item))


@app.get("/lease-renewals", response_model=LeaseRenewalListResponse)
def list_lease_renewals_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List lease renewals with filtering by tenant, unit, status, and search."""
    items, total = db_utils.list_lease_renewals(
        tenant_id=tenant_id,
        unit_id=unit_id,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )
    return LeaseRenewalListResponse(
        items=[LeaseRenewalItem(**r) for r in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get("/lease-renewals/metrics", response_model=LeaseRenewalMetricsResponse)
def get_lease_renewal_metrics_route():
    """Retrieve portfolio lease renewal metrics (totals, renewal rate, terms)."""
    metrics = db_utils.get_lease_renewal_summary_metrics()
    return LeaseRenewalMetricsResponse(**metrics)


@app.get("/lease-renewals/{renewal_id}", response_model=LeaseRenewalResponse)
def get_lease_renewal_route(renewal_id: str):
    """Retrieve a single lease renewal record by its ID."""
    item = db_utils.get_lease_renewal(renewal_id)
    if not item:
        raise HTTPException(
            status_code=404,
            detail=f"Lease renewal '{renewal_id}' not found.",
        )
    return LeaseRenewalResponse(renewal=LeaseRenewalItem(**item))


@app.patch("/lease-renewals/{renewal_id}", response_model=LeaseRenewalResponse)
def update_lease_renewal_route(
    renewal_id: str,
    request: LeaseRenewalUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Update lease renewal terms, financial fields, or status."""
    try:
        item = db_utils.update_lease_renewal(
            renewal_id=renewal_id,
            proposed_rent=request.proposed_rent,
            term_months=request.term_months,
            start_date=request.start_date,
            end_date=request.end_date,
            concession_amount=request.concession_amount,
            concession_notes=request.concession_notes,
            security_deposit_change=request.security_deposit_change,
            status=request.status,
            expires_at=request.expires_at,
            notes=request.notes,
            document_file_id=request.document_file_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not item:
        raise HTTPException(
            status_code=404,
            detail=f"Lease renewal '{renewal_id}' not found.",
        )

    if request.status == "accepted":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "lease_renewal.accepted",
            {"renewal_id": item["id"], "tenant_id": item["tenant_id"]},
        )
    elif request.status == "declined":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "lease_renewal.declined",
            {"renewal_id": item["id"], "tenant_id": item["tenant_id"]},
        )

    return LeaseRenewalResponse(renewal=LeaseRenewalItem(**item))


@app.delete("/lease-renewals/{renewal_id}")
def delete_lease_renewal_route(renewal_id: str):
    """Delete a lease renewal record."""
    deleted = db_utils.delete_lease_renewal(renewal_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Lease renewal '{renewal_id}' not found.",
        )
    return {"message": f"Lease renewal '{renewal_id}' deleted successfully."}


@app.post("/lease-renewals/{renewal_id}/sign", response_model=LeaseRenewalResponse)
def sign_lease_renewal_route(
    renewal_id: str,
    request: LeaseRenewalSignRequest,
    background_tasks: BackgroundTasks,
):
    """Execute digital e-signature on renewal, updating tenant lease dates and rent."""
    try:
        item = db_utils.sign_lease_renewal(
            renewal_id=renewal_id,
            signature_name=request.signature_name,
            signature_ip=request.signature_ip,
            signed_at=request.signed_at,
            notes=request.notes,
        )
    except ValueError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "lease_renewal.signed",
        {
            "renewal_id": item["id"],
            "tenant_id": item["tenant_id"],
            "unit_id": item["unit_id"],
            "proposed_rent": item["proposed_rent"],
            "term_months": item["term_months"],
            "signed_at": item["signed_at"],
            "signature_name": item["signature_name"],
        },
    )

    return LeaseRenewalResponse(renewal=LeaseRenewalItem(**item))


@app.post(
    "/lease-renewals/{renewal_id}/publish-document",
    response_model=LeaseRenewalDocumentPublishResponse,
)
def publish_lease_renewal_document_route(
    renewal_id: str,
    request: LeaseRenewalDocumentPublishRequest,
):
    """Synthesize legal renewal agreement in Markdown and index into RAG vector store."""
    try:
        result = lease_renewals.publish_lease_renewal_document(
            renewal_id=renewal_id,
            collection=request.collection,
            chunking_strategy=request.chunking_strategy,
            chunk_size=request.chunk_size,
            chunk_overlap=request.chunk_overlap,
        )
    except ValueError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return LeaseRenewalDocumentPublishResponse(**result)


@app.post(
    "/sessions/{session_id}/create-lease-renewal",
    response_model=LeaseRenewalResponse,
    status_code=201,
)
def create_session_lease_renewal_route(
    session_id: str,
    request: LeaseRenewalCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Generate a 1-click renewal offer from active support session for linked resident."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' has no linked tenant to create lease renewal for.",
        )
    tenant = context["tenant"]
    resolved_tenant_id = tenant["id"]
    resolved_unit_id = request.unit_id or tenant.get("unit_id")

    try:
        item = db_utils.create_lease_renewal(
            tenant_id=resolved_tenant_id,
            unit_id=resolved_unit_id,
            proposed_rent=request.proposed_rent,
            current_rent=request.current_rent,
            term_months=request.term_months,
            start_date=request.start_date,
            end_date=request.end_date,
            concession_amount=request.concession_amount,
            concession_notes=request.concession_notes,
            security_deposit_change=request.security_deposit_change,
            status=request.status,
            expires_at=request.expires_at,
            session_id=session_id,
            notes=request.notes,
            lr_id=request.renewal_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "lease_renewal.offered",
        {
            "renewal_id": item["id"],
            "tenant_id": item["tenant_id"],
            "unit_id": item["unit_id"],
            "session_id": session_id,
            "proposed_rent": item["proposed_rent"],
            "term_months": item["term_months"],
            "status": item["status"],
            "expires_at": item["expires_at"],
        },
    )

    return LeaseRenewalResponse(renewal=LeaseRenewalItem(**item))


@app.get("/tenants/{tenant_id}/lease-renewals", response_model=LeaseRenewalListResponse)
def get_tenant_lease_renewals_route(tenant_id: str):
    """Retrieve all lease renewals associated with a specific resident."""
    tenant = db_utils.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(
            status_code=404,
            detail=f"Tenant '{tenant_id}' not found.",
        )
    items, total = db_utils.list_lease_renewals(tenant_id=tenant_id, limit=100)
    return LeaseRenewalListResponse(
        items=[LeaseRenewalItem(**r) for r in items],
        total=total,
        limit=100,
        offset=0,
    )


# ---------------------------------------------------------------------------
# Move-In/Move-Out Inspections & Turnover Endpoints (v0.39.0)
# ---------------------------------------------------------------------------


@app.post("/inspections", response_model=InspectionResponse, status_code=201)
def create_inspection_route(
    request: InspectionCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Schedule and create a new resident move-in/out or turnover inspection."""
    try:
        item = db_utils.create_inspection(
            tenant_id=request.tenant_id,
            unit_id=request.unit_id,
            inspection_type=request.inspection_type,
            scheduled_date=request.scheduled_date,
            inspector_name=request.inspector_name,
            status=request.status,
            overall_condition=request.overall_condition,
            items=[i.model_dump() for i in request.items] if request.items else None,
            deposit_deduction_total=request.deposit_deduction_total,
            deposit_refund_amount=request.deposit_refund_amount,
            key_return_status=request.key_return_status,
            notes=request.notes,
            session_id=request.session_id,
            insp_id=request.insp_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "inspection.scheduled",
        {
            "inspection_id": item["id"],
            "tenant_id": item["tenant_id"],
            "unit_id": item["unit_id"],
            "inspection_type": item["inspection_type"],
            "scheduled_date": item["scheduled_date"],
            "status": item["status"],
            "inspector_name": item["inspector_name"],
        },
    )

    return InspectionResponse(inspection=InspectionRecord(**item))


@app.get("/inspections", response_model=InspectionListResponse)
def list_inspections_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    inspection_type: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List inspections with filtering by tenant, unit, type, and status."""
    items, total = db_utils.list_inspections(
        tenant_id=tenant_id,
        unit_id=unit_id,
        inspection_type=inspection_type,
        status=status,
        limit=limit,
        offset=offset,
    )
    return InspectionListResponse(
        items=[InspectionRecord(**r) for r in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get("/inspections/metrics", response_model=InspectionMetricsResponse)
def get_inspection_metrics_route():
    """Retrieve aggregated portfolio move-in/out and turnover inspection KPIs."""
    metrics = db_utils.get_inspection_summary_metrics()
    return InspectionMetricsResponse(**metrics)


@app.get("/inspections/{inspection_id}", response_model=InspectionResponse)
def get_inspection_route(inspection_id: str):
    """Retrieve detailed move-in/out inspection record by ID."""
    item = db_utils.get_inspection(inspection_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Inspection '{inspection_id}' not found.")
    return InspectionResponse(inspection=InspectionRecord(**item))


@app.patch("/inspections/{inspection_id}", response_model=InspectionResponse)
def update_inspection_route(
    inspection_id: str,
    request: InspectionUpdateRequest,
):
    """Update inspection details, checklist items, key return, or notes."""
    try:
        item = db_utils.update_inspection(
            insp_id=inspection_id,
            scheduled_date=request.scheduled_date,
            completed_date=request.completed_date,
            inspector_name=request.inspector_name,
            status=request.status,
            overall_condition=request.overall_condition,
            items=[i.model_dump() for i in request.items] if request.items is not None else None,
            deposit_deduction_total=request.deposit_deduction_total,
            deposit_refund_amount=request.deposit_refund_amount,
            key_return_status=request.key_return_status,
            notes=request.notes,
            document_file_id=request.document_file_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not item:
        raise HTTPException(status_code=404, detail=f"Inspection '{inspection_id}' not found.")
    return InspectionResponse(inspection=InspectionRecord(**item))


@app.delete("/inspections/{inspection_id}")
def delete_inspection_route(inspection_id: str):
    """Cancel and delete an inspection record."""
    deleted = db_utils.delete_inspection(inspection_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Inspection '{inspection_id}' not found.")
    return {"status": "deleted", "id": inspection_id}


@app.post("/inspections/{inspection_id}/complete", response_model=InspectionResponse)
def complete_inspection_route(
    inspection_id: str,
    request: InspectionCompleteRequest,
    background_tasks: BackgroundTasks,
):
    """Finalize an inspection, calculate itemized deductions, and assess deposit refund."""
    try:
        item = db_utils.complete_inspection(
            insp_id=inspection_id,
            security_deposit_base=request.deposit_held,
            key_return_status=request.key_return_status,
            overall_condition=request.overall_condition,
            notes=request.notes,
            items=[i.model_dump() for i in request.items] if request.items is not None else None,
        )
    except ValueError as exc:
        if "not found" in str(exc).lower() or "does not exist" in str(exc).lower():
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not item:
        raise HTTPException(status_code=404, detail=f"Inspection '{inspection_id}' not found.")

    background_tasks.add_task(
        webhooks.dispatch_event,
        "inspection.completed",
        {
            "inspection_id": item["id"],
            "tenant_id": item["tenant_id"],
            "unit_id": item["unit_id"],
            "inspection_type": item["inspection_type"],
            "completed_date": item["completed_date"],
            "overall_condition": item["overall_condition"],
            "deposit_deduction_total": item["deposit_deduction_total"],
            "deposit_refund_amount": item["deposit_refund_amount"],
            "key_return_status": item["key_return_status"],
        },
    )

    if item.get("deposit_deduction_total", 0.0) > 0:
        background_tasks.add_task(
            webhooks.dispatch_event,
            "inspection.deposit_deductions_assessed",
            {
                "inspection_id": item["id"],
                "tenant_id": item["tenant_id"],
                "unit_id": item["unit_id"],
                "deposit_deduction_total": item["deposit_deduction_total"],
                "deposit_refund_amount": item["deposit_refund_amount"],
            },
        )

    if item.get("key_return_status") == "returned":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "inspection.keys_returned",
            {
                "inspection_id": item["id"],
                "tenant_id": item["tenant_id"],
                "unit_id": item["unit_id"],
                "key_return_status": "returned",
            },
        )

    return InspectionResponse(inspection=InspectionRecord(**item))


@app.post("/inspections/{inspection_id}/convert-to-work-order")
def convert_inspection_item_to_work_order_route(
    inspection_id: str,
    request: InspectionWorkOrderConversionRequest,
    background_tasks: BackgroundTasks,
):
    """Convert an inspection deficiency item directly into a maintenance work order."""
    try:
        wo = db_utils.convert_inspection_item_to_work_order(
            insp_id=inspection_id,
            item_id=request.item_id,
            title=request.title,
            category=request.category,
            priority=request.priority,
            assigned_to=request.assigned_to or "",
            scheduled_date=request.scheduled_date or "",
        )
    except ValueError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "work_order.created",
        {
            "work_order_id": wo["id"],
            "unit_id": wo["unit_id"],
            "tenant_id": wo["tenant_id"],
            "title": wo["title"],
            "category": wo["category"],
            "priority": wo["priority"],
            "status": wo["status"],
            "inspection_id": inspection_id,
        },
    )

    return {
        "status": "converted",
        "work_order": wo,
        "inspection_id": inspection_id,
        "item_id": request.item_id,
    }


@app.post(
    "/inspections/{inspection_id}/publish-document",
    response_model=InspectionDocumentPublishResponse,
)
def publish_inspection_document_route(
    inspection_id: str,
    request: InspectionDocumentPublishRequest,
):
    """Synthesize Markdown condition report and deposit settlement into RAG vector store."""
    try:
        result = inspections.publish_inspection_document(
            inspection_id=inspection_id,
            collection=request.collection,
            chunking_strategy=request.chunking_strategy,
            chunk_size=request.chunk_size,
            chunk_overlap=request.chunk_overlap,
        )
    except ValueError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return InspectionDocumentPublishResponse(**result)


@app.post(
    "/sessions/{session_id}/create-inspection",
    response_model=InspectionResponse,
    status_code=201,
)
def create_session_inspection_route(
    session_id: str,
    request: SessionInspectionCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Schedule a 1-click inspection from active support session for linked resident."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' has no linked tenant to schedule inspection for.",
        )
    tenant = context["tenant"]
    resolved_tenant_id = tenant["id"]
    resolved_unit_id = tenant.get("unit_id")

    try:
        item = db_utils.create_inspection(
            tenant_id=resolved_tenant_id,
            unit_id=resolved_unit_id,
            inspection_type=request.inspection_type,
            scheduled_date=request.scheduled_date,
            inspector_name=request.inspector_name,
            overall_condition=request.overall_condition,
            notes=request.notes,
            session_id=session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "inspection.scheduled",
        {
            "inspection_id": item["id"],
            "tenant_id": item["tenant_id"],
            "unit_id": item["unit_id"],
            "session_id": session_id,
            "inspection_type": item["inspection_type"],
            "scheduled_date": item["scheduled_date"],
            "status": item["status"],
            "inspector_name": item["inspector_name"],
        },
    )

    return InspectionResponse(inspection=InspectionRecord(**item))


@app.get("/tenants/{tenant_id}/inspections", response_model=InspectionListResponse)
def get_tenant_inspections_route(tenant_id: str):
    """Retrieve all inspections associated with a specific resident."""
    tenant = db_utils.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(
            status_code=404,
            detail=f"Tenant '{tenant_id}' not found.",
        )
    items, total = db_utils.list_inspections(tenant_id=tenant_id, limit=100)
    return InspectionListResponse(
        items=[InspectionRecord(**r) for r in items],
        total=total,
        limit=100,
        offset=0,
    )


@app.get("/units/{unit_id}/inspections", response_model=InspectionListResponse)
def get_unit_inspections_route(unit_id: str):
    """Retrieve all inspections associated with a specific property unit."""
    unit = db_utils.get_unit(unit_id)
    if not unit:
        raise HTTPException(
            status_code=404,
            detail=f"Unit '{unit_id}' not found.",
        )
    items, total = db_utils.list_inspections(unit_id=unit_id, limit=100)
    return InspectionListResponse(
        items=[InspectionRecord(**r) for r in items],
        total=total,
        limit=100,
        offset=0,
    )


# --- Maintenance Vendor Directory & Dispatch Endpoints ---


@app.post("/vendors", response_model=VendorResponse, status_code=201)
def create_vendor_route(request: VendorCreateRequest):
    """Register a maintenance vendor in the directory."""
    try:
        created = vendors.create_vendor(
            name=request.name,
            trade=request.trade,
            contact_name=request.contact_name,
            email=request.email,
            phone=request.phone,
            hourly_rate=request.hourly_rate,
            status=request.status,
            notes=request.notes,
            vendor_id=request.id,
        )
    except ValueError as exc:
        status_code = 409 if "already exists" in str(exc).lower() else 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return VendorResponse(vendor=VendorItem(**created))


@app.get("/vendors/metrics", response_model=VendorMetricsResponse)
def get_vendor_metrics_route():
    """Retrieve vendor directory, dispatch, rating and spend metrics."""
    return VendorMetricsResponse(**vendors.get_vendor_summary_metrics())


@app.get("/vendors", response_model=VendorListResponse)
def list_vendors_route(
    trade: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List vendors with optional trade, status and search filters."""
    items, total = vendors.list_vendors(
        trade=trade, status=status, search=search, limit=limit, offset=offset
    )
    return VendorListResponse(
        items=[VendorItem(**item) for item in items], total=total, limit=limit, offset=offset
    )


@app.get("/vendors/{vendor_id}", response_model=VendorResponse)
def get_vendor_route(vendor_id: str):
    """Retrieve a specific vendor."""
    item = vendors.get_vendor(vendor_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Vendor '{vendor_id}' not found.")
    return VendorResponse(vendor=VendorItem(**item))


@app.patch("/vendors/{vendor_id}", response_model=VendorResponse)
def update_vendor_route(vendor_id: str, request: VendorUpdateRequest):
    """Update fields on an existing vendor."""
    try:
        updated = vendors.update_vendor(vendor_id, **request.model_dump(exclude_none=True))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Vendor '{vendor_id}' not found.")
    return VendorResponse(vendor=VendorItem(**updated))


@app.delete("/vendors/{vendor_id}")
def delete_vendor_route(vendor_id: str):
    """Delete a vendor and its dispatch history."""
    if not vendors.delete_vendor(vendor_id):
        raise HTTPException(status_code=404, detail=f"Vendor '{vendor_id}' not found.")
    return {"status": "deleted", "vendor_id": vendor_id}


def _dispatch_error_status(exc: ValueError) -> int:
    message = str(exc).lower()
    if "not found" in message:
        return 404
    if "already has an active dispatch" in message or "cannot be" in message:
        return 409
    return 422


@app.post(
    "/work-orders/{work_order_id}/dispatch-vendor",
    response_model=VendorDispatchResponse,
    status_code=201,
)
def dispatch_vendor_route(
    work_order_id: str,
    request: VendorDispatchRequest,
    background_tasks: BackgroundTasks,
):
    """Dispatch an open maintenance work order to an active vendor."""
    try:
        created = vendors.dispatch_vendor(
            work_order_id,
            request.vendor_id,
            agreed_cost=request.agreed_cost,
            scheduled_date=request.scheduled_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=_dispatch_error_status(exc), detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "vendor.dispatched",
        {
            "dispatch_id": created["id"],
            "vendor_id": created["vendor_id"],
            "work_order_id": created["work_order_id"],
            "agreed_cost": created["agreed_cost"],
        },
    )
    return VendorDispatchResponse(dispatch=VendorDispatchItem(**created))


@app.post("/vendor-dispatches/{dispatch_id}/complete", response_model=VendorDispatchResponse)
def complete_vendor_dispatch_route(
    dispatch_id: str,
    request: VendorDispatchCompleteRequest,
    background_tasks: BackgroundTasks,
):
    """Complete a vendor dispatch, recording final cost and rating and closing the work order."""
    try:
        completed = vendors.complete_dispatch(
            dispatch_id,
            final_cost=request.final_cost,
            rating=request.rating,
            feedback=request.feedback,
            resolution_notes=request.resolution_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=_dispatch_error_status(exc), detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "vendor.job_completed",
        {
            "dispatch_id": completed["id"],
            "vendor_id": completed["vendor_id"],
            "work_order_id": completed["work_order_id"],
            "final_cost": completed["final_cost"],
            "rating": completed["rating"],
        },
    )
    return VendorDispatchResponse(dispatch=VendorDispatchItem(**completed))


@app.get("/vendors/{vendor_id}/dispatches", response_model=VendorDispatchListResponse)
def list_vendor_dispatches_route(
    vendor_id: str,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List the dispatch history of a vendor."""
    if not vendors.get_vendor(vendor_id):
        raise HTTPException(status_code=404, detail=f"Vendor '{vendor_id}' not found.")
    items, total = vendors.list_dispatches(
        vendor_id=vendor_id, status=status, limit=limit, offset=offset
    )
    return VendorDispatchListResponse(
        items=[VendorDispatchItem(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get(
    "/work-orders/{work_order_id}/dispatches",
    response_model=VendorDispatchListResponse,
)
def list_work_order_dispatches_route(
    work_order_id: str,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List dispatches associated with a specific work order."""
    if not db_utils.get_work_order(work_order_id):
        raise HTTPException(
            status_code=404, detail=f"Work order '{work_order_id}' not found."
        )
    items, total = vendors.list_dispatches(
        work_order_id=work_order_id, status=status, limit=limit, offset=offset
    )
    return VendorDispatchListResponse(
        items=[VendorDispatchItem(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


# ---------------------------------------------------------------------------
# Resident Packages & Parcel Delivery Lockers (v0.42.0)
# ---------------------------------------------------------------------------


@app.post("/packages", response_model=PackageResponse, status_code=201)
def create_package_route(
    request: PackageCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Log an incoming package delivery into parcel locker management."""
    if not db_utils.get_tenant(request.tenant_id):
        raise HTTPException(status_code=404, detail=f"Tenant '{request.tenant_id}' not found.")
    if not db_utils.get_unit(request.unit_id):
        raise HTTPException(status_code=404, detail=f"Unit '{request.unit_id}' not found.")

    try:
        created = packages.create_package(
            tenant_id=request.tenant_id,
            unit_id=request.unit_id,
            carrier=request.carrier,
            tracking_number=request.tracking_number,
            pickup_pin=request.pickup_pin,
            location=request.location,
            notes=request.notes,
            delivered_at=request.delivered_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "package.delivered",
        {
            "package_id": created["id"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "carrier": created["carrier"],
            "tracking_number": created["tracking_number"],
            "location": created["location"],
            "delivered_at": created["delivered_at"],
        },
    )
    return PackageResponse(package=PackageItem(**created))


@app.get("/packages/metrics", response_model=PackageMetricsResponse)
def get_package_metrics_route():
    """Retrieve parcel locker occupancy, carrier breakdown, and turnaround metrics."""
    return PackageMetricsResponse(**packages.get_package_summary_metrics())


@app.get("/packages", response_model=PackageListResponse)
def list_packages_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    carrier: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List and filter resident packages."""
    items = packages.list_packages(
        tenant_id=tenant_id,
        unit_id=unit_id,
        carrier=carrier,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )
    total = packages.count_packages(
        tenant_id=tenant_id,
        unit_id=unit_id,
        carrier=carrier,
        status=status,
        search=search,
    )
    return PackageListResponse(
        items=[PackageItem(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get("/packages/{package_id}", response_model=PackageResponse)
def get_package_route(package_id: str):
    """Retrieve details for a specific package."""
    pkg = packages.get_package(package_id)
    if not pkg:
        raise HTTPException(status_code=404, detail=f"Package '{package_id}' not found.")
    return PackageResponse(package=PackageItem(**pkg))


@app.patch("/packages/{package_id}", response_model=PackageResponse)
def update_package_route(package_id: str, request: PackageUpdateRequest):
    """Update location, notes, or status for an existing package."""
    updated = packages.update_package(
        package_id,
        location=request.location,
        notes=request.notes,
        status=request.status,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Package '{package_id}' not found.")
    return PackageResponse(package=PackageItem(**updated))


@app.delete("/packages/{package_id}")
def delete_package_route(package_id: str):
    """Delete a package record from parcel locker storage."""
    if not packages.delete_package(package_id):
        raise HTTPException(status_code=404, detail=f"Package '{package_id}' not found.")
    return {"status": "deleted", "package_id": package_id}


@app.post("/packages/{package_id}/pickup", response_model=PackageResponse)
def pickup_package_route(
    package_id: str,
    request: PackagePickupRequest,
    background_tasks: BackgroundTasks,
):
    """Verify resident pickup PIN and release package from parcel locker."""
    try:
        updated = packages.pickup_package(
            package_id,
            request.pickup_pin,
            picked_up_at=request.picked_up_at,
        )
    except ValueError as exc:
        msg = str(exc)
        if "not found" in msg.lower():
            raise HTTPException(status_code=404, detail=msg) from exc
        raise HTTPException(status_code=400, detail=msg) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "package.picked_up",
        {
            "package_id": updated["id"],
            "tenant_id": updated["tenant_id"],
            "unit_id": updated["unit_id"],
            "carrier": updated["carrier"],
            "tracking_number": updated["tracking_number"],
            "picked_up_at": updated["picked_up_at"],
        },
    )
    return PackageResponse(package=PackageItem(**updated))


@app.get("/tenants/{tenant_id}/packages", response_model=PackageListResponse)
def list_tenant_packages_route(
    tenant_id: str,
    pending_only: bool = False,
):
    """List packages for a specific resident."""
    if not db_utils.get_tenant(tenant_id):
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found.")
    items = packages.list_tenant_packages(tenant_id, pending_only=pending_only)
    return PackageListResponse(
        items=[PackageItem(**item) for item in items],
        total=len(items),
        limit=len(items),
        offset=0,
    )


@app.post("/sessions/{session_id}/intake-package", response_model=PackageResponse, status_code=201)
def session_intake_package_route(
    session_id: str,
    request: SessionIntakePackageRequest,
    background_tasks: BackgroundTasks,
):
    """Log package intake directly for the resident linked to an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' has no linked tenant to intake package for.",
        )
    tenant = context["tenant"]
    resolved_tenant_id = tenant["id"]
    resolved_unit_id = tenant.get("unit_id")
    if not resolved_unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Tenant '{resolved_tenant_id}' has no assigned unit.",
        )

    try:
        created = packages.create_package(
            tenant_id=resolved_tenant_id,
            unit_id=resolved_unit_id,
            carrier=request.carrier,
            tracking_number=request.tracking_number,
            pickup_pin=request.pickup_pin,
            location=request.location,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "package.delivered",
        {
            "package_id": created["id"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "carrier": created["carrier"],
            "tracking_number": created["tracking_number"],
            "location": created["location"],
            "delivered_at": created["delivered_at"],
        },
    )
    return PackageResponse(package=PackageItem(**created))


# ---------------------------------------------------------------------------
# Community Amenity Reservations & Common Area Bookings (v0.43.0)
# ---------------------------------------------------------------------------


@app.post("/amenities", response_model=AmenityResponse, status_code=201)
def create_amenity_route(request: AmenityCreateRequest):
    """Create a new community amenity in the catalog."""
    amenity_id = f"am_{uuid.uuid4().hex[:10]}"
    try:
        created = amenities.create_amenity(
            amenity_id=amenity_id,
            name=request.name,
            category=request.category,
            description=request.description,
            capacity=request.capacity,
            hourly_rate=request.hourly_rate,
            deposit_amount=request.deposit_amount,
            opening_hour=request.opening_hour,
            closing_hour=request.closing_hour,
            is_active=request.is_active,
            rules=request.rules,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return AmenityResponse(amenity=AmenityItem(**created))


@app.get("/amenities", response_model=AmenityListResponse)
def list_amenities_route(
    category: str | None = None,
    is_active: bool | None = None,
    limit: int = 100,
    offset: int = 0,
):
    """List community amenities with optional filters."""
    items = amenities.list_amenities(
        category=category,
        is_active=is_active,
        limit=limit,
        offset=offset,
    )
    return AmenityListResponse(
        items=[AmenityItem(**i) for i in items],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/amenities/{amenity_id}", response_model=AmenityResponse)
def get_amenity_route(amenity_id: str):
    """Retrieve details for a specific amenity."""
    am = amenities.get_amenity(amenity_id)
    if not am:
        raise HTTPException(status_code=404, detail=f"Amenity '{amenity_id}' not found.")
    return AmenityResponse(amenity=AmenityItem(**am))


@app.patch("/amenities/{amenity_id}", response_model=AmenityResponse)
def update_amenity_route(amenity_id: str, request: AmenityUpdateRequest):
    """Update fields of an existing amenity."""
    try:
        updated = amenities.update_amenity(
            amenity_id=amenity_id,
            name=request.name,
            category=request.category,
            description=request.description,
            capacity=request.capacity,
            hourly_rate=request.hourly_rate,
            deposit_amount=request.deposit_amount,
            opening_hour=request.opening_hour,
            closing_hour=request.closing_hour,
            is_active=request.is_active,
            rules=request.rules,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not updated:
        raise HTTPException(status_code=404, detail=f"Amenity '{amenity_id}' not found.")
    return AmenityResponse(amenity=AmenityItem(**updated))


@app.get("/amenity-reservations/metrics", response_model=AmenityMetricsResponse)
def get_amenity_metrics_route():
    """Retrieve summary metrics and utilization statistics for community amenities."""
    return AmenityMetricsResponse(**amenities.get_amenity_summary_metrics())


@app.post("/amenity-reservations", response_model=ReservationResponse, status_code=201)
def create_reservation_route(
    request: ReservationCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Book a community amenity reservation with conflict validation."""
    if not db_utils.get_tenant(request.tenant_id):
        raise HTTPException(status_code=404, detail=f"Tenant '{request.tenant_id}' not found.")
    if not db_utils.get_unit(request.unit_id):
        raise HTTPException(status_code=404, detail=f"Unit '{request.unit_id}' not found.")
    if not amenities.get_amenity(request.amenity_id):
        raise HTTPException(status_code=404, detail=f"Amenity '{request.amenity_id}' not found.")

    res_id = f"res_{uuid.uuid4().hex[:10]}"
    try:
        created = amenities.create_reservation(
            reservation_id=res_id,
            amenity_id=request.amenity_id,
            tenant_id=request.tenant_id,
            unit_id=request.unit_id,
            start_time=request.start_time,
            end_time=request.end_time,
            attendees_count=request.attendees_count,
            status=request.status,
            notes=request.notes,
        )
    except ValueError as exc:
        err_msg = str(exc)
        if "already reserved" in err_msg:
            raise HTTPException(status_code=409, detail=err_msg) from exc
        raise HTTPException(status_code=422, detail=err_msg) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "amenity_reservation.created",
        {
            "reservation_id": created["id"],
            "amenity_id": created["amenity_id"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "start_time": created["start_time"],
            "end_time": created["end_time"],
            "status": created["status"],
            "total_fee": created["total_fee"],
        },
    )
    return ReservationResponse(reservation=ReservationItem(**created))


@app.get("/amenity-reservations", response_model=ReservationListResponse)
def list_reservations_route(  # noqa: PLR0913, PLR0917
    amenity_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
):
    """List and filter amenity reservations."""
    items = amenities.list_reservations(
        amenity_id=amenity_id,
        tenant_id=tenant_id,
        status=status,
        limit=limit,
        offset=offset,
    )
    return ReservationListResponse(
        items=[ReservationItem(**i) for i in items],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/amenity-reservations/{reservation_id}", response_model=ReservationResponse)
def get_reservation_route(reservation_id: str):
    """Retrieve details for a specific amenity reservation."""
    res = amenities.get_reservation(reservation_id)
    if not res:
        raise HTTPException(
            status_code=404, detail=f"Reservation '{reservation_id}' not found."
        )
    return ReservationResponse(reservation=ReservationItem(**res))


@app.patch("/amenity-reservations/{reservation_id}", response_model=ReservationResponse)
def update_reservation_route(
    reservation_id: str,
    request: ReservationUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Update status or notes for an existing amenity reservation."""
    current = amenities.get_reservation(reservation_id)
    if not current:
        raise HTTPException(
            status_code=404, detail=f"Reservation '{reservation_id}' not found."
        )

    try:
        updated = amenities.update_reservation_status(
            reservation_id,
            status=request.status or current["status"],
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Reservation '{reservation_id}' not found."
        )

    if request.status and request.status != current["status"]:
        event_name = (
            "amenity_reservation.confirmed"
            if request.status == "confirmed"
            else "amenity_reservation.cancelled"
            if request.status == "cancelled"
            else None
        )
        if event_name:
            background_tasks.add_task(
                webhooks.dispatch_event,
                event_name,
                {
                    "reservation_id": updated["id"],
                    "amenity_id": updated["amenity_id"],
                    "tenant_id": updated["tenant_id"],
                    "status": updated["status"],
                },
            )

    return ReservationResponse(reservation=ReservationItem(**updated))


@app.delete("/amenity-reservations/{reservation_id}")
def delete_reservation_route(reservation_id: str):
    """Delete an amenity reservation."""
    if not amenities.delete_reservation(reservation_id):
        raise HTTPException(
            status_code=404, detail=f"Reservation '{reservation_id}' not found."
        )
    return {"status": "deleted", "reservation_id": reservation_id}


@app.get("/tenants/{tenant_id}/amenity-reservations", response_model=ReservationListResponse)
def list_tenant_reservations_route(tenant_id: str):
    """List all amenity reservations for a specific tenant."""
    if not db_utils.get_tenant(tenant_id):
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found.")
    items = amenities.list_reservations(tenant_id=tenant_id)
    return ReservationListResponse(
        items=[ReservationItem(**i) for i in items],
        total=len(items),
        limit=len(items),
        offset=0,
    )


@app.post(
    "/sessions/{session_id}/create-reservation",
    response_model=ReservationResponse,
    status_code=201,
)
def session_create_reservation_route(
    session_id: str,
    request: SessionCreateReservationRequest,
    background_tasks: BackgroundTasks,
):
    """Book an amenity reservation grounded to the active session's tenant."""
    tenant = tenant_context.get_session_tenant_context(session_id)
    if not tenant:
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified tenant profile.",
        )
    resolved_tenant_id = tenant["id"]
    resolved_unit_id = tenant.get("unit_id")
    if not resolved_unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Tenant '{resolved_tenant_id}' has no assigned unit.",
        )

    if not amenities.get_amenity(request.amenity_id):
        raise HTTPException(status_code=404, detail=f"Amenity '{request.amenity_id}' not found.")

    res_id = f"res_{uuid.uuid4().hex[:10]}"
    try:
        created = amenities.create_reservation(
            reservation_id=res_id,
            amenity_id=request.amenity_id,
            tenant_id=resolved_tenant_id,
            unit_id=resolved_unit_id,
            start_time=request.start_time,
            end_time=request.end_time,
            attendees_count=request.attendees_count,
            status=request.status,
            notes=request.notes,
        )
    except ValueError as exc:
        err_msg = str(exc)
        if "already reserved" in err_msg:
            raise HTTPException(status_code=409, detail=err_msg) from exc
        raise HTTPException(status_code=422, detail=err_msg) from exc

    background_tasks.add_task(
        webhooks.dispatch_event,
        "amenity_reservation.created",
        {
            "reservation_id": created["id"],
            "amenity_id": created["amenity_id"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "start_time": created["start_time"],
            "end_time": created["end_time"],
            "status": created["status"],
            "total_fee": created["total_fee"],
        },
    )
    return ReservationResponse(reservation=ReservationItem(**created))


# ---------------------------------------------------------------------------
# Parking Management, Permit Passes & Vehicle Directory (v0.44.0)
# ---------------------------------------------------------------------------


@app.get("/parking/metrics", response_model=ParkingMetricsResponse)
def get_parking_metrics_route():
    """Retrieve summary metrics and occupancy statistics for property parking."""
    return ParkingMetricsResponse(**parking.get_parking_summary_metrics())


@app.post("/parking/spots", response_model=ParkingSpotResponse, status_code=201)
def create_parking_spot_route(request: ParkingSpotCreateRequest):
    """Create a new parking stall."""
    try:
        created = parking.create_parking_spot(
            spot_number=request.spot_number,
            zone=request.zone,
            spot_type=request.spot_type,
            unit_id=request.unit_id,
            tenant_id=request.tenant_id,
            status=request.status,
            notes=request.notes,
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail=f"Parking spot '{request.spot_number}' already exists.",
        ) from exc
    return ParkingSpotResponse(spot=ParkingSpotItem(**created))


@app.get("/parking/spots", response_model=ParkingSpotListResponse)
def list_parking_spots_route(  # noqa: PLR0913, PLR0917
    zone: str | None = None,
    spot_type: str | None = None,
    status: str | None = None,
    unit_id: str | None = None,
    tenant_id: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List parking spots with zone, type, unit, tenant, and status filters."""
    items = parking.list_parking_spots(
        zone=zone,
        spot_type=spot_type,
        status=status,
        unit_id=unit_id,
        tenant_id=tenant_id,
        search=search,
        limit=limit,
        offset=offset,
    )
    return ParkingSpotListResponse(
        items=[ParkingSpotItem(**i) for i in items],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/parking/spots/{spot_id}", response_model=ParkingSpotResponse)
def get_parking_spot_route(spot_id: str):
    """Retrieve details for a specific parking stall."""
    spot = parking.get_parking_spot(spot_id)
    if not spot:
        raise HTTPException(status_code=404, detail=f"Parking spot '{spot_id}' not found.")
    return ParkingSpotResponse(spot=ParkingSpotItem(**spot))


@app.patch("/parking/spots/{spot_id}", response_model=ParkingSpotResponse)
def update_parking_spot_route(spot_id: str, request: ParkingSpotUpdateRequest):
    """Update details or assignment status for an existing parking stall."""
    updated = parking.update_parking_spot(
        spot_id=spot_id,
        spot_number=request.spot_number,
        zone=request.zone,
        spot_type=request.spot_type,
        unit_id=request.unit_id,
        tenant_id=request.tenant_id,
        status=request.status,
        notes=request.notes,
        clear_unit=request.clear_unit,
        clear_tenant=request.clear_tenant,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Parking spot '{spot_id}' not found.")
    return ParkingSpotResponse(spot=ParkingSpotItem(**updated))


@app.post("/parking/vehicles", response_model=VehicleResponse, status_code=201)
def register_vehicle_route(request: VehicleRegisterRequest):
    """Register a new resident vehicle."""
    if not db_utils.get_tenant(request.tenant_id):
        raise HTTPException(status_code=404, detail=f"Tenant '{request.tenant_id}' not found.")
    try:
        created = parking.register_vehicle(
            tenant_id=request.tenant_id,
            unit_id=request.unit_id,
            license_plate=request.license_plate,
            make=request.make,
            model=request.model,
            state_province=request.state_province,
            color=request.color,
            year=request.year,
            permit_number=request.permit_number,
            notes=request.notes,
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail=f"Vehicle or permit decal '{request.permit_number}' already registered.",
        ) from exc
    return VehicleResponse(vehicle=VehicleItem(**created))


@app.get("/parking/vehicles", response_model=VehicleListResponse)
def list_vehicles_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    license_plate: str | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List registered resident vehicles with filters."""
    items = parking.list_vehicles(
        tenant_id=tenant_id,
        unit_id=unit_id,
        license_plate=license_plate,
        is_active=is_active,
        search=search,
        limit=limit,
        offset=offset,
    )
    return VehicleListResponse(
        items=[VehicleItem(**i) for i in items],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/parking/vehicles/{vehicle_id}", response_model=VehicleResponse)
def get_vehicle_route(vehicle_id: str):
    """Retrieve details for a registered vehicle."""
    veh = parking.get_vehicle(vehicle_id)
    if not veh:
        raise HTTPException(status_code=404, detail=f"Vehicle '{vehicle_id}' not found.")
    return VehicleResponse(vehicle=VehicleItem(**veh))


@app.patch("/parking/vehicles/{vehicle_id}", response_model=VehicleResponse)
def update_vehicle_route(vehicle_id: str, request: VehicleUpdateRequest):
    """Update details or active status for a registered vehicle."""
    updated = parking.update_vehicle(
        vehicle_id=vehicle_id,
        make=request.make,
        model=request.model,
        color=request.color,
        year=request.year,
        permit_number=request.permit_number,
        is_active=request.is_active,
        notes=request.notes,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Vehicle '{vehicle_id}' not found.")
    return VehicleResponse(vehicle=VehicleItem(**updated))


@app.delete("/parking/vehicles/{vehicle_id}")
def delete_vehicle_route(vehicle_id: str):
    """Remove a resident vehicle registration."""
    if not parking.delete_vehicle(vehicle_id):
        raise HTTPException(status_code=404, detail=f"Vehicle '{vehicle_id}' not found.")
    return {"status": "deleted", "vehicle_id": vehicle_id}


@app.get("/tenants/{tenant_id}/vehicles", response_model=VehicleListResponse)
def list_tenant_vehicles_route(tenant_id: str):
    """List all registered vehicles for a specific tenant."""
    if not db_utils.get_tenant(tenant_id):
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found.")
    items = parking.list_vehicles(tenant_id=tenant_id)
    return VehicleListResponse(
        items=[VehicleItem(**i) for i in items],
        total=len(items),
        limit=len(items),
        offset=0,
    )


@app.post("/parking/visitor-passes", response_model=VisitorPassResponse, status_code=201)
def issue_visitor_pass_route(
    request: VisitorPassCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Issue a digital visitor parking pass."""
    if not db_utils.get_tenant(request.tenant_id):
        raise HTTPException(status_code=404, detail=f"Tenant '{request.tenant_id}' not found.")
    created = parking.issue_visitor_pass(
        unit_id=request.unit_id,
        tenant_id=request.tenant_id,
        visitor_name=request.visitor_name,
        vehicle_plate=request.vehicle_plate,
        start_time=request.start_time,
        end_time=request.end_time,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "parking_pass.issued",
        {
            "pass_id": created["id"],
            "unit_id": created["unit_id"],
            "tenant_id": created["tenant_id"],
            "visitor_name": created["visitor_name"],
            "vehicle_plate": created["vehicle_plate"],
            "pass_code": created["pass_code"],
            "start_time": created["start_time"],
            "end_time": created["end_time"],
        },
    )
    return VisitorPassResponse(pass_info=VisitorPassItem(**created))


@app.get("/parking/visitor-passes", response_model=VisitorPassListResponse)
def list_visitor_passes_route(  # noqa: PLR0913, PLR0917
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    vehicle_plate: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List visitor parking passes."""
    items = parking.list_visitor_passes(
        unit_id=unit_id,
        tenant_id=tenant_id,
        status=status,
        vehicle_plate=vehicle_plate,
        limit=limit,
        offset=offset,
    )
    return VisitorPassListResponse(
        items=[VisitorPassItem(**i) for i in items],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/parking/visitor-passes/{pass_id}", response_model=VisitorPassResponse)
def get_visitor_pass_route(pass_id: str):
    """Retrieve details for a visitor parking pass."""
    p_info = parking.get_visitor_pass(pass_id)
    if not p_info:
        raise HTTPException(status_code=404, detail=f"Visitor pass '{pass_id}' not found.")
    return VisitorPassResponse(pass_info=VisitorPassItem(**p_info))


@app.patch("/parking/visitor-passes/{pass_id}", response_model=VisitorPassResponse)
def update_visitor_pass_route(
    pass_id: str,
    request: VisitorPassUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Update status or notes for an issued visitor pass."""
    current = parking.get_visitor_pass(pass_id)
    if not current:
        raise HTTPException(status_code=404, detail=f"Visitor pass '{pass_id}' not found.")

    updated = parking.update_visitor_pass(
        pass_id=pass_id,
        status=request.status,
        notes=request.notes,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Visitor pass '{pass_id}' not found.")

    if request.status == "revoked":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "parking_permit.revoked",
            {
                "pass_id": updated["id"],
                "unit_id": updated["unit_id"],
                "pass_code": updated["pass_code"],
                "status": "revoked",
            },
        )
    return VisitorPassResponse(pass_info=VisitorPassItem(**updated))


@app.post(
    "/sessions/{session_id}/issue-visitor-pass",
    response_model=VisitorPassResponse,
    status_code=201,
)
def session_issue_visitor_pass_route(
    session_id: str,
    request: SessionIssueVisitorPassRequest,
    background_tasks: BackgroundTasks,
):
    """Issue a visitor pass grounded to the active session's tenant profile."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    resolved_tenant_id = tenant["id"]
    resolved_unit_id = tenant.get("unit_id")
    if not resolved_unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Tenant '{resolved_tenant_id}' has no assigned unit.",
        )

    created = parking.issue_visitor_pass(
        unit_id=resolved_unit_id,
        tenant_id=resolved_tenant_id,
        visitor_name=request.visitor_name,
        vehicle_plate=request.vehicle_plate,
        start_time=request.start_time,
        end_time=request.end_time,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "parking_pass.issued",
        {
            "pass_id": created["id"],
            "unit_id": created["unit_id"],
            "tenant_id": created["tenant_id"],
            "visitor_name": created["visitor_name"],
            "vehicle_plate": created["vehicle_plate"],
            "pass_code": created["pass_code"],
            "start_time": created["start_time"],
            "end_time": created["end_time"],
        },
    )
    return VisitorPassResponse(pass_info=VisitorPassItem(**created))


@app.post("/parking/violations", response_model=ParkingViolationResponse, status_code=201)
def record_parking_violation_route(
    request: ParkingViolationCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Record a parking violation notice."""
    created = parking.record_violation(
        spot_id=request.spot_id,
        license_plate=request.license_plate,
        violation_type=request.violation_type,
        fine_amount=request.fine_amount,
        status=request.status,
        vehicle_id=request.vehicle_id,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "parking_violation.logged",
        {
            "violation_id": created["id"],
            "spot_id": created["spot_id"],
            "license_plate": created["license_plate"],
            "violation_type": created["violation_type"],
            "fine_amount": created["fine_amount"],
            "status": created["status"],
        },
    )
    return ParkingViolationResponse(violation=ParkingViolationItem(**created))


@app.get("/parking/violations", response_model=ParkingViolationListResponse)
def list_parking_violations_route(  # noqa: PLR0913, PLR0917
    spot_id: str | None = None,
    license_plate: str | None = None,
    violation_type: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List recorded parking violations with filters."""
    items = parking.list_violations(
        spot_id=spot_id,
        license_plate=license_plate,
        violation_type=violation_type,
        status=status,
        limit=limit,
        offset=offset,
    )
    return ParkingViolationListResponse(
        items=[ParkingViolationItem(**i) for i in items],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/parking/violations/{violation_id}", response_model=ParkingViolationResponse)
def get_parking_violation_route(violation_id: str):
    """Retrieve details for a specific parking violation."""
    viol = parking.get_violation(violation_id)
    if not viol:
        raise HTTPException(status_code=404, detail=f"Violation '{violation_id}' not found.")
    return ParkingViolationResponse(violation=ParkingViolationItem(**viol))


@app.patch("/parking/violations/{violation_id}", response_model=ParkingViolationResponse)
def update_parking_violation_route(violation_id: str, request: ParkingViolationUpdateRequest):
    """Update status or notes for a parking violation."""
    updated = parking.update_violation(
        violation_id=violation_id,
        status=request.status,
        notes=request.notes,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Violation '{violation_id}' not found.")
    return ParkingViolationResponse(violation=ParkingViolationItem(**updated))


# ---------------------------------------------------------------------------
# Resident Pet Registry & Animal Policies Routes (v0.45.0)
# ---------------------------------------------------------------------------


@app.get("/pets/metrics", response_model=PetMetricsResponse)
def get_pet_metrics_route():
    """Retrieve summary metrics and pet demographics for the community."""
    return PetMetricsResponse(**pets.get_pet_summary_metrics())


@app.post("/pets", response_model=PetResponse, status_code=201)
def create_resident_pet_route(
    request: PetCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Register a new pet for a tenant and unit."""
    created = pets.create_resident_pet(
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        name=request.name,
        pet_type=request.pet_type,
        breed=request.breed,
        weight_lbs=request.weight_lbs,
        color=request.color,
        age_years=request.age_years,
        is_service_animal=request.is_service_animal,
        is_esa=request.is_esa,
        rabies_tag=request.rabies_tag,
        vaccination_expires=request.vaccination_expires,
        license_number=request.license_number,
        status=request.status,
        photo_url=request.photo_url,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "pet.registered",
        {
            "pet_id": created["id"],
            "name": created["name"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "pet_type": created["pet_type"],
            "breed": created.get("breed"),
            "is_service_animal": created["is_service_animal"],
            "is_esa": created["is_esa"],
            "status": created["status"],
        },
    )
    return PetResponse(pet=PetItem(**created))


@app.get("/pets", response_model=PetListResponse)
def list_resident_pets_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    pet_type: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List resident pets with tenant, unit, type, and status filters."""
    items = pets.list_resident_pets(
        tenant_id=tenant_id,
        unit_id=unit_id,
        pet_type=pet_type,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )
    return PetListResponse(
        items=[PetItem(**i) for i in items],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/pets/{pet_id}", response_model=PetResponse)
def get_resident_pet_route(pet_id: str):
    """Retrieve details for a specific resident pet."""
    pet = pets.get_resident_pet(pet_id)
    if not pet:
        raise HTTPException(status_code=404, detail=f"Pet '{pet_id}' not found.")
    return PetResponse(pet=PetItem(**pet))


@app.patch("/pets/{pet_id}", response_model=PetResponse)
def update_resident_pet_route(pet_id: str, request: PetUpdateRequest):
    """Update profile, vaccinations, or status for a resident pet."""
    updated = pets.update_resident_pet(
        pet_id=pet_id,
        name=request.name,
        pet_type=request.pet_type,
        breed=request.breed,
        weight_lbs=request.weight_lbs,
        color=request.color,
        age_years=request.age_years,
        is_service_animal=request.is_service_animal,
        is_esa=request.is_esa,
        rabies_tag=request.rabies_tag,
        vaccination_expires=request.vaccination_expires,
        license_number=request.license_number,
        status=request.status,
        photo_url=request.photo_url,
        notes=request.notes,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Pet '{pet_id}' not found.")
    return PetResponse(pet=PetItem(**updated))


@app.delete("/pets/{pet_id}")
def delete_resident_pet_route(pet_id: str):
    """Remove a resident pet registration."""
    if not pets.delete_resident_pet(pet_id):
        raise HTTPException(status_code=404, detail=f"Pet '{pet_id}' not found.")
    return {"status": "deleted", "pet_id": pet_id}


@app.get("/tenants/{tenant_id}/pets", response_model=PetListResponse)
def list_tenant_pets_route(tenant_id: str):
    """List all registered pets for a specific tenant."""
    if not db_utils.get_tenant(tenant_id):
        raise HTTPException(status_code=404, detail=f"Tenant '{tenant_id}' not found.")
    items = pets.get_tenant_pets(tenant_id)
    return PetListResponse(
        items=[PetItem(**i) for i in items],
        total=len(items),
        limit=50,
        offset=0,
    )


@app.post(
    "/sessions/{session_id}/register-pet",
    response_model=PetResponse,
    status_code=201,
)
def session_register_pet_route(
    session_id: str,
    request: SessionRegisterPetRequest,
    background_tasks: BackgroundTasks,
):
    """Register a pet grounded to the active session's tenant profile."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    resolved_tenant_id = tenant["id"]
    resolved_unit_id = tenant.get("unit_id")
    if not resolved_unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Tenant '{resolved_tenant_id}' has no assigned unit.",
        )

    created = pets.create_resident_pet(
        tenant_id=resolved_tenant_id,
        unit_id=resolved_unit_id,
        name=request.name,
        pet_type=request.pet_type,
        breed=request.breed,
        weight_lbs=request.weight_lbs,
        color=request.color,
        age_years=request.age_years,
        is_service_animal=request.is_service_animal,
        is_esa=request.is_esa,
        rabies_tag=request.rabies_tag,
        vaccination_expires=request.vaccination_expires,
        license_number=request.license_number,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "pet.registered",
        {
            "pet_id": created["id"],
            "name": created["name"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "pet_type": created["pet_type"],
            "is_service_animal": created["is_service_animal"],
            "is_esa": created["is_esa"],
        },
    )
    return PetResponse(pet=PetItem(**created))


@app.post("/pet-policies", response_model=PetPolicyResponse, status_code=201)
def create_pet_policy_route(
    request: PetPolicyCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Create community or building animal guidelines and restrictions."""
    created = pets.create_pet_policy(
        property_name=request.property_name,
        building=request.building,
        pet_type=request.pet_type,
        max_weight_lbs=request.max_weight_lbs,
        max_pets_per_unit=request.max_pets_per_unit,
        monthly_pet_rent=request.monthly_pet_rent,
        one_time_deposit=request.one_time_deposit,
        restricted_breeds=request.restricted_breeds,
        rules_and_restrictions=request.rules_and_restrictions,
        policy_id=request.id,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "pet_policy.updated",
        {
            "policy_id": created["id"],
            "property_name": created["property_name"],
            "building": created.get("building"),
            "monthly_pet_rent": created["monthly_pet_rent"],
        },
    )
    return PetPolicyResponse(policy=PetPolicyItem(**created))


@app.get("/pet-policies", response_model=PetPolicyListResponse)
def list_pet_policies_route(building: str | None = None):
    """List configured animal policies."""
    items = pets.list_pet_policies(building=building)
    return PetPolicyListResponse(
        items=[PetPolicyItem(**i) for i in items],
        total=len(items),
    )


@app.get("/pet-policies/{policy_id}", response_model=PetPolicyResponse)
def get_pet_policy_route(policy_id: str):
    """Retrieve details for a specific pet policy."""
    pol = pets.get_pet_policy(policy_id)
    if not pol:
        raise HTTPException(status_code=404, detail=f"Pet policy '{policy_id}' not found.")
    return PetPolicyResponse(policy=PetPolicyItem(**pol))


@app.patch("/pet-policies/{policy_id}", response_model=PetPolicyResponse)
def update_pet_policy_route(
    policy_id: str,
    request: PetPolicyUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Update terms, weights, fees, or breed bans for a pet policy."""
    updated = pets.update_pet_policy(
        policy_id=policy_id,
        property_name=request.property_name,
        building=request.building,
        max_weight_lbs=request.max_weight_lbs,
        max_pets_per_unit=request.max_pets_per_unit,
        monthly_pet_rent=request.monthly_pet_rent,
        one_time_deposit=request.one_time_deposit,
        restricted_breeds=request.restricted_breeds,
        rules_and_restrictions=request.rules_and_restrictions,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Pet policy '{policy_id}' not found.")
    background_tasks.add_task(
        webhooks.dispatch_event,
        "pet_policy.updated",
        {
            "policy_id": updated["id"],
            "property_name": updated["property_name"],
            "building": updated.get("building"),
            "monthly_pet_rent": updated["monthly_pet_rent"],
        },
    )
    return PetPolicyResponse(policy=PetPolicyItem(**updated))


@app.post("/pet-incidents", response_model=PetIncidentResponse, status_code=201)
def record_pet_incident_route(
    request: PetIncidentCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Record an animal complaint or rule violation notice."""
    created = pets.record_pet_incident(
        incident_type=request.incident_type,
        incident_date=request.incident_date,
        pet_id=request.pet_id,
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        fine_amount=request.fine_amount,
        status=request.status,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "pet_incident.logged",
        {
            "incident_id": created["id"],
            "pet_id": created.get("pet_id"),
            "tenant_id": created.get("tenant_id"),
            "incident_type": created["incident_type"],
            "fine_amount": created["fine_amount"],
            "status": created["status"],
        },
    )
    return PetIncidentResponse(incident=PetIncidentItem(**created))


@app.get("/pet-incidents", response_model=PetIncidentListResponse)
def list_pet_incidents_route(  # noqa: PLR0913, PLR0917
    pet_id: str | None = None,
    tenant_id: str | None = None,
    incident_type: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List recorded pet incidents and violations with filters."""
    items = pets.list_pet_incidents(
        pet_id=pet_id,
        tenant_id=tenant_id,
        incident_type=incident_type,
        status=status,
        limit=limit,
        offset=offset,
    )
    return PetIncidentListResponse(
        items=[PetIncidentItem(**i) for i in items],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/pet-incidents/{incident_id}", response_model=PetIncidentResponse)
def get_pet_incident_route(incident_id: str):
    """Retrieve details for a specific pet incident."""
    inc = pets.get_pet_incident(incident_id)
    if not inc:
        raise HTTPException(status_code=404, detail=f"Pet incident '{incident_id}' not found.")
    return PetIncidentResponse(incident=PetIncidentItem(**inc))


@app.patch("/pet-incidents/{incident_id}", response_model=PetIncidentResponse)
def update_pet_incident_route(incident_id: str, request: PetIncidentUpdateRequest):
    """Update status, fine, or notes for a pet incident."""
    updated = pets.update_pet_incident(
        incident_id=incident_id,
        status=request.status,
        fine_amount=request.fine_amount,
        notes=request.notes,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Pet incident '{incident_id}' not found.")
    return PetIncidentResponse(incident=PetIncidentItem(**updated))


# ---------------------------------------------------------------------------
# Smart Access Control, Key Fobs, Intercom & Guest Passes Routes (v0.46.0)
# ---------------------------------------------------------------------------


@app.get("/access/metrics", response_model=AccessControlMetricsResponse)
def get_access_control_metrics_route():
    """Retrieve aggregate metrics and counts for access credentials and guest passes."""
    return AccessControlMetricsResponse(**access_control.get_access_control_summary_metrics())


@app.post("/access/credentials", response_model=AccessCredentialResponse, status_code=201)
def create_access_credential_route(
    request: AccessCredentialCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Issue a new access credential (key fob, access card, mobile key, or PIN)."""
    created = access_control.create_access_credential(
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        credential_type=request.credential_type,
        credential_number=request.credential_number,
        status=request.status,
        access_level=request.access_level,
        assigned_to_name=request.assigned_to_name,
        issued_at=request.issued_at,
        expires_at=request.expires_at,
        replacement_fee=request.replacement_fee,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "access.credential_issued",
        {
            "credential_id": created["id"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "credential_type": created["credential_type"],
            "credential_number": created["credential_number"],
            "access_level": created["access_level"],
            "status": created["status"],
        },
    )
    return AccessCredentialResponse(credential=AccessCredentialItem(**created))


@app.get("/access/credentials", response_model=AccessCredentialListResponse)
def list_access_credentials_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    credential_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List access credentials with tenant, unit, status, and type filters."""
    items = access_control.list_access_credentials(
        tenant_id=tenant_id,
        unit_id=unit_id,
        status=status,
        credential_type=credential_type,
    )
    paginated = items[offset : offset + limit]
    return AccessCredentialListResponse(
        items=[AccessCredentialItem(**i) for i in paginated],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/access/credentials/{cred_id}", response_model=AccessCredentialResponse)
def get_access_credential_route(cred_id: str):
    """Retrieve details for a specific access credential."""
    cred = access_control.get_access_credential(cred_id)
    if not cred:
        raise HTTPException(
            status_code=404, detail=f"Access credential '{cred_id}' not found."
        )
    return AccessCredentialResponse(credential=AccessCredentialItem(**cred))


@app.patch("/access/credentials/{cred_id}", response_model=AccessCredentialResponse)
def update_access_credential_route(
    cred_id: str,
    request: AccessCredentialUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Update status, access level, or expiration for an access credential."""
    existing = access_control.get_access_credential(cred_id)
    if not existing:
        raise HTTPException(
            status_code=404, detail=f"Access credential '{cred_id}' not found."
        )
    updated = access_control.update_access_credential(
        cred_id=cred_id,
        status=request.status,
        access_level=request.access_level,
        assigned_to_name=request.assigned_to_name,
        expires_at=request.expires_at,
        deactivation_reason=request.deactivation_reason,
        replacement_fee=request.replacement_fee,
        notes=request.notes,
    )
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Access credential '{cred_id}' not found."
        )
    if request.status in ("lost", "revoked", "suspended"):
        background_tasks.add_task(
            webhooks.dispatch_event,
            "access.credential_deactivated",
            {
                "credential_id": cred_id,
                "status": request.status,
                "reason": request.deactivation_reason,
            },
        )
    return AccessCredentialResponse(credential=AccessCredentialItem(**updated))


@app.delete("/access/credentials/{cred_id}")
def delete_access_credential_route(cred_id: str):
    """Delete an access credential record."""
    deleted = access_control.delete_access_credential(cred_id)
    if not deleted:
        raise HTTPException(
            status_code=404, detail=f"Access credential '{cred_id}' not found."
        )
    return {"deleted": True, "id": cred_id}


@app.get(
    "/tenants/{tenant_id}/credentials", response_model=AccessCredentialListResponse
)
def list_tenant_credentials_route(tenant_id: str):
    """List all access credentials belonging to a specific resident."""
    items = access_control.list_access_credentials(tenant_id=tenant_id)
    return AccessCredentialListResponse(
        items=[AccessCredentialItem(**i) for i in items],
        total=len(items),
        limit=50,
        offset=0,
    )


@app.post("/access/guest-passes", response_model=GuestPassResponse, status_code=201)
def create_guest_pass_route(
    request: GuestPassCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Issue a temporary guest pass with 6-digit access code."""
    created = access_control.create_guest_pass(
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        guest_name=request.guest_name,
        guest_phone=request.guest_phone,
        pass_type=request.pass_type,
        access_code=request.access_code,
        valid_from=request.valid_from,
        valid_until=request.valid_until,
        max_uses=request.max_uses,
        allowed_zones=request.allowed_zones,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "access.guest_pass_generated",
        {
            "pass_id": created["id"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "guest_name": created["guest_name"],
            "pass_type": created["pass_type"],
            "access_code": created["access_code"],
            "valid_until": created["valid_until"],
        },
    )
    return GuestPassResponse(guest_pass=GuestPassItem(**created))


@app.get("/access/guest-passes", response_model=GuestPassListResponse)
def list_guest_passes_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    pass_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List guest passes with optional filters."""
    items = access_control.list_guest_passes(
        tenant_id=tenant_id,
        unit_id=unit_id,
        status=status,
        pass_type=pass_type,
    )
    paginated = items[offset : offset + limit]
    return GuestPassListResponse(
        items=[GuestPassItem(**i) for i in paginated],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@app.get("/access/guest-passes/{pass_id}", response_model=GuestPassResponse)
def get_guest_pass_route(pass_id: str):
    """Retrieve details for a specific guest pass."""
    gpass = access_control.get_guest_pass(pass_id)
    if not gpass:
        raise HTTPException(
            status_code=404, detail=f"Guest pass '{pass_id}' not found."
        )
    return GuestPassResponse(guest_pass=GuestPassItem(**gpass))


@app.patch("/access/guest-passes/{pass_id}", response_model=GuestPassResponse)
def update_guest_pass_route(pass_id: str, request: GuestPassUpdateRequest):
    """Update a guest pass or increment access check-in count."""
    updated = access_control.update_guest_pass(
        pass_id=pass_id,
        status=request.status,
        valid_until=request.valid_until,
        allowed_zones=request.allowed_zones,
        notes=request.notes,
        increment_use=request.increment_use,
    )
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Guest pass '{pass_id}' not found."
        )
    return GuestPassResponse(guest_pass=GuestPassItem(**updated))


@app.delete("/access/guest-passes/{pass_id}")
def delete_guest_pass_route(pass_id: str):
    """Revoke or delete a guest pass."""
    deleted = access_control.delete_guest_pass(pass_id)
    if not deleted:
        raise HTTPException(
            status_code=404, detail=f"Guest pass '{pass_id}' not found."
        )
    return {"deleted": True, "id": pass_id}


@app.get("/tenants/{tenant_id}/guest-passes", response_model=GuestPassListResponse)
def list_tenant_guest_passes_route(tenant_id: str):
    """List all guest passes generated by a specific resident."""
    items = access_control.list_guest_passes(tenant_id=tenant_id)
    return GuestPassListResponse(
        items=[GuestPassItem(**i) for i in items],
        total=len(items),
        limit=50,
        offset=0,
    )


@app.post(
    "/access/intercom", response_model=IntercomDirectoryResponse, status_code=201
)
def create_intercom_entry_route(request: IntercomDirectoryCreateRequest):
    """Create a callbox/intercom directory entry for a unit and resident."""
    created = access_control.create_intercom_entry(
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        display_name=request.display_name,
        directory_code=request.directory_code,
        forwarding_phone=request.forwarding_phone,
        buzzer_enabled=request.buzzer_enabled,
        allow_video=request.allow_video,
    )
    return IntercomDirectoryResponse(entry=IntercomDirectoryItem(**created))


@app.get("/access/intercom", response_model=IntercomDirectoryListResponse)
def list_intercom_entries_route(
    tenant_id: str | None = None,
    unit_id: str | None = None,
):
    """List intercom directory entries with optional tenant/unit filters."""
    items = access_control.list_intercom_entries(tenant_id=tenant_id, unit_id=unit_id)
    return IntercomDirectoryListResponse(
        items=[IntercomDirectoryItem(**i) for i in items],
        total=len(items),
        limit=50,
        offset=0,
    )


@app.get("/access/intercom/{entry_id}", response_model=IntercomDirectoryResponse)
def get_intercom_entry_route(entry_id: str):
    """Retrieve a specific intercom directory listing."""
    entry = access_control.get_intercom_entry(entry_id)
    if not entry:
        raise HTTPException(
            status_code=404, detail=f"Intercom entry '{entry_id}' not found."
        )
    return IntercomDirectoryResponse(entry=IntercomDirectoryItem(**entry))


@app.patch("/access/intercom/{entry_id}", response_model=IntercomDirectoryResponse)
def update_intercom_entry_route(
    entry_id: str, request: IntercomDirectoryUpdateRequest
):
    """Update callbox/intercom directory listing settings."""
    updated = access_control.update_intercom_entry(
        entry_id=entry_id,
        display_name=request.display_name,
        forwarding_phone=request.forwarding_phone,
        buzzer_enabled=request.buzzer_enabled,
        allow_video=request.allow_video,
    )
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Intercom entry '{entry_id}' not found."
        )
    return IntercomDirectoryResponse(entry=IntercomDirectoryItem(**updated))


@app.delete("/access/intercom/{entry_id}")
def delete_intercom_entry_route(entry_id: str):
    """Delete an intercom directory entry."""
    deleted = access_control.delete_intercom_entry(entry_id)
    if not deleted:
        raise HTTPException(
            status_code=404, detail=f"Intercom entry '{entry_id}' not found."
        )
    return {"deleted": True, "id": entry_id}


@app.post(
    "/sessions/{session_id}/generate-guest-pass",
    response_model=GuestPassResponse,
    status_code=201,
)
def session_generate_guest_pass_route(
    session_id: str,
    request: SessionGenerateGuestPassRequest,
    background_tasks: BackgroundTasks,
):
    """Generate a temporary visitor guest pass grounded to the active session resident."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    resolved_tenant_id = tenant["id"]
    resolved_unit_id = tenant.get("unit_id")
    if not resolved_unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Tenant '{resolved_tenant_id}' has no assigned unit.",
        )

    now = datetime.now(UTC)
    valid_from = now.isoformat()
    valid_until = (now + timedelta(hours=request.valid_hours)).isoformat()

    created = access_control.create_guest_pass(
        tenant_id=resolved_tenant_id,
        unit_id=resolved_unit_id,
        guest_name=request.guest_name,
        guest_phone=request.guest_phone,
        pass_type=request.pass_type,
        valid_from=valid_from,
        valid_until=valid_until,
        allowed_zones=request.allowed_zones,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "access.guest_pass_generated",
        {
            "pass_id": created["id"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "guest_name": created["guest_name"],
            "pass_type": created["pass_type"],
            "access_code": created["access_code"],
            "valid_until": created["valid_until"],
            "session_id": session_id,
        },
    )
    return GuestPassResponse(guest_pass=GuestPassItem(**created))


@app.post(
    "/sessions/{session_id}/report-lost-fob",
    response_model=AccessCredentialResponse,
)
def session_report_lost_fob_route(
    session_id: str,
    request: SessionReportLostFobRequest,
    background_tasks: BackgroundTasks,
):
    """Report a key fob as lost via resident support session, deactivating it immediately."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )

    cred = access_control.get_access_credential(request.credential_id)
    if not cred:
        raise HTTPException(
            status_code=404,
            detail=f"Access credential '{request.credential_id}' not found.",
        )

    updated = access_control.report_lost_fob(
        cred_id=request.credential_id,
        deactivation_reason=request.deactivation_reason,
        charge_replacement_fee=request.charge_replacement_fee,
    )
    if not updated:
        raise HTTPException(
            status_code=500, detail="Failed to update access credential status."
        )

    background_tasks.add_task(
        webhooks.dispatch_event,
        "access.fob_reported_lost",
        {
            "credential_id": updated["id"],
            "tenant_id": updated["tenant_id"],
            "unit_id": updated["unit_id"],
            "credential_number": updated["credential_number"],
            "replacement_fee": updated["replacement_fee"],
            "session_id": session_id,
            "reason": request.deactivation_reason,
        },
    )
    return AccessCredentialResponse(credential=AccessCredentialItem(**updated))



# ---------------------------------------------------------------------------
# Community Incidents, Violation Notices & Appeals Endpoints (v0.47.0)
# ---------------------------------------------------------------------------


@app.get("/incidents/metrics", response_model=IncidentMetricsResponse)
def get_incident_metrics_route():
    """Retrieve portfolio metrics and counts for incidents, violations, and appeals."""
    return IncidentMetricsResponse(**incidents.get_incident_metrics_summary())


@app.post("/incidents", response_model=CommunityIncidentResponse, status_code=201)
def create_incident_route(
    request: CommunityIncidentCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Log a new community incident report."""
    created = incidents.create_incident(
        incident_type=request.incident_type,
        description=request.description,
        severity=request.severity,
        status=request.status,
        unit_id=request.unit_id,
        tenant_id=request.tenant_id,
        reported_by=request.reported_by,
        reporter_name=request.reporter_name,
        location=request.location,
        incident_date=request.incident_date,
        action_taken=request.action_taken,
        resolution_notes=request.resolution_notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "incident.reported",
        {
            "incident_id": created["id"],
            "incident_number": created["incident_number"],
            "incident_type": created["incident_type"],
            "severity": created["severity"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "status": created["status"],
        },
    )
    return CommunityIncidentResponse(incident=CommunityIncidentItem(**created))


@app.get("/incidents", response_model=CommunityIncidentListResponse)
def list_incidents_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    incident_type: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List community incidents with filters and keyword search."""
    items = incidents.list_incidents(
        tenant_id=tenant_id,
        unit_id=unit_id,
        incident_type=incident_type,
        severity=severity,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )
    return CommunityIncidentListResponse(
        items=[CommunityIncidentItem(**i) for i in items["items"]],
        total=items["total"],
        limit=items["limit"],
        offset=items["offset"],
    )


@app.get("/incidents/{incident_id}", response_model=CommunityIncidentResponse)
def get_incident_route(incident_id: str):
    """Retrieve details for a specific incident."""
    inc = incidents.get_incident(incident_id)
    if not inc:
        raise HTTPException(
            status_code=404,
            detail=f"Community incident '{incident_id}' not found.",
        )
    return CommunityIncidentResponse(incident=CommunityIncidentItem(**inc))


@app.patch("/incidents/{incident_id}", response_model=CommunityIncidentResponse)
def update_incident_route(  # noqa: PLR0913, PLR0917
    incident_id: str,
    request: CommunityIncidentUpdateRequest,
):
    """Update community incident record status, severity, or resolution."""
    existing = incidents.get_incident(incident_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail=f"Community incident '{incident_id}' not found.",
        )
    updated = incidents.update_incident(
        incident_id=incident_id,
        incident_type=request.incident_type,
        severity=request.severity,
        status=request.status,
        location=request.location,
        description=request.description,
        action_taken=request.action_taken,
        resolution_notes=request.resolution_notes,
    )
    if not updated:
        raise HTTPException(status_code=500, detail="Failed to update incident record.")
    return CommunityIncidentResponse(incident=CommunityIncidentItem(**updated))


@app.delete("/incidents/{incident_id}")
def delete_incident_route(incident_id: str):
    """Permanently delete an incident record."""
    deleted = incidents.delete_incident(incident_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Community incident '{incident_id}' not found.",
        )
    return {"status": "deleted", "incident_id": incident_id}


@app.get("/tenants/{tenant_id}/incidents", response_model=CommunityIncidentListResponse)
def get_tenant_incidents_route(tenant_id: str):
    """List all incidents involving a specific tenant."""
    items = incidents.list_incidents(tenant_id=tenant_id)
    return CommunityIncidentListResponse(
        items=[CommunityIncidentItem(**i) for i in items["items"]],
        total=items["total"],
        limit=items["limit"],
        offset=items["offset"],
    )


@app.post("/violations", response_model=ViolationNoticeResponse, status_code=201)
def create_violation_notice_route(
    request: ViolationNoticeCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Issue a formal community violation notice to a resident."""
    created = incidents.create_violation_notice(
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        violation_type=request.violation_type,
        remedy_instructions=request.remedy_instructions,
        incident_id=request.incident_id,
        notice_type=request.notice_type,
        status=request.status,
        cure_days=request.cure_days,
        fine_amount=request.fine_amount,
        charge_to_ledger=request.charge_to_ledger,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "violation.notice_issued",
        {
            "notice_id": created["id"],
            "notice_number": created["notice_number"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "violation_type": created["violation_type"],
            "notice_type": created["notice_type"],
            "fine_amount": created["fine_amount"],
            "cure_deadline": created["cure_deadline"],
        },
    )
    if created["fine_amount"] > 0 and created["fine_charged_to_ledger"]:
        background_tasks.add_task(
            webhooks.dispatch_event,
            "violation.fine_assessed",
            {
                "notice_id": created["id"],
                "tenant_id": created["tenant_id"],
                "unit_id": created["unit_id"],
                "fine_amount": created["fine_amount"],
            },
        )
    return ViolationNoticeResponse(notice=ViolationNoticeItem(**created))


@app.get("/violations", response_model=ViolationNoticeListResponse)
def list_violation_notices_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    violation_type: str | None = None,
    notice_type: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List violation notices with status, type, and keyword filters."""
    items = incidents.list_violation_notices(
        tenant_id=tenant_id,
        unit_id=unit_id,
        violation_type=violation_type,
        notice_type=notice_type,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )
    return ViolationNoticeListResponse(
        items=[ViolationNoticeItem(**i) for i in items["items"]],
        total=items["total"],
        limit=items["limit"],
        offset=items["offset"],
    )


@app.get("/violations/{notice_id}", response_model=ViolationNoticeResponse)
def get_violation_notice_route(notice_id: str):
    """Retrieve details for a specific violation notice."""
    vn = incidents.get_violation_notice(notice_id)
    if not vn:
        raise HTTPException(
            status_code=404,
            detail=f"Violation notice '{notice_id}' not found.",
        )
    return ViolationNoticeResponse(notice=ViolationNoticeItem(**vn))


@app.patch("/violations/{notice_id}", response_model=ViolationNoticeResponse)
def update_violation_notice_route(
    notice_id: str,
    request: ViolationNoticeUpdateRequest,
):
    """Update violation notice status, cure deadline, or fine amount."""
    existing = incidents.get_violation_notice(notice_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail=f"Violation notice '{notice_id}' not found.",
        )
    updated = incidents.update_violation_notice(
        notice_id=notice_id,
        status=request.status,
        cure_deadline=request.cure_deadline,
        fine_amount=request.fine_amount,
        fine_charged_to_ledger=request.fine_charged_to_ledger,
        remedy_instructions=request.remedy_instructions,
        notes=request.notes,
    )
    if not updated:
        raise HTTPException(status_code=500, detail="Failed to update violation notice.")
    return ViolationNoticeResponse(notice=ViolationNoticeItem(**updated))


@app.delete("/violations/{notice_id}")
def delete_violation_notice_route(notice_id: str):
    """Delete a violation notice."""
    deleted = incidents.delete_violation_notice(notice_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Violation notice '{notice_id}' not found.",
        )
    return {"status": "deleted", "notice_id": notice_id}


@app.get("/tenants/{tenant_id}/violations", response_model=ViolationNoticeListResponse)
def get_tenant_violations_route(tenant_id: str):
    """List all violation notices issued to a specific tenant."""
    items = incidents.list_violation_notices(tenant_id=tenant_id)
    return ViolationNoticeListResponse(
        items=[ViolationNoticeItem(**i) for i in items["items"]],
        total=items["total"],
        limit=items["limit"],
        offset=items["offset"],
    )


@app.post("/appeals", response_model=ViolationAppealResponse, status_code=201)
def create_violation_appeal_route(
    request: ViolationAppealCreateRequest,
):
    """Submit a formal resident appeal against a violation notice."""
    existing_notice = incidents.get_violation_notice(request.notice_id)
    if not existing_notice:
        raise HTTPException(
            status_code=404,
            detail=f"Violation notice '{request.notice_id}' not found.",
        )
    created = incidents.create_violation_appeal(
        notice_id=request.notice_id,
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        reason=request.reason,
    )
    return ViolationAppealResponse(appeal=ViolationAppealItem(**created))


@app.get("/appeals", response_model=ViolationAppealListResponse)
def list_violation_appeals_route(
    notice_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List violation appeals with notice, tenant, and status filters."""
    items = incidents.list_violation_appeals(
        notice_id=notice_id,
        tenant_id=tenant_id,
        status=status,
        limit=limit,
        offset=offset,
    )
    return ViolationAppealListResponse(
        items=[ViolationAppealItem(**i) for i in items["items"]],
        total=items["total"],
        limit=items["limit"],
        offset=items["offset"],
    )


@app.get("/appeals/{appeal_id}", response_model=ViolationAppealResponse)
def get_violation_appeal_route(appeal_id: str):
    """Retrieve details for a specific violation appeal."""
    appeal = incidents.get_violation_appeal(appeal_id)
    if not appeal:
        raise HTTPException(
            status_code=404,
            detail=f"Violation appeal '{appeal_id}' not found.",
        )
    return ViolationAppealResponse(appeal=ViolationAppealItem(**appeal))


@app.patch("/appeals/{appeal_id}", response_model=ViolationAppealResponse)
def update_violation_appeal_route(
    appeal_id: str,
    request: ViolationAppealUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Review or decide on a violation appeal."""
    existing = incidents.get_violation_appeal(appeal_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail=f"Violation appeal '{appeal_id}' not found.",
        )
    updated = incidents.update_violation_appeal(
        appeal_id=appeal_id,
        status=request.status,
        reviewed_by=request.reviewed_by,
        decision_notes=request.decision_notes,
        adjusted_fine_amount=request.adjusted_fine_amount,
    )
    if not updated:
        raise HTTPException(status_code=500, detail="Failed to update violation appeal.")

    if request.status in ("waived", "upheld", "reduced"):
        background_tasks.add_task(
            webhooks.dispatch_event,
            "violation.appeal_resolved",
            {
                "appeal_id": updated["id"],
                "notice_id": updated["notice_id"],
                "tenant_id": updated["tenant_id"],
                "status": updated["status"],
                "adjusted_fine_amount": updated["adjusted_fine_amount"],
            },
        )
    return ViolationAppealResponse(appeal=ViolationAppealItem(**updated))


@app.delete("/appeals/{appeal_id}")
def delete_violation_appeal_route(appeal_id: str):
    """Delete a violation appeal record."""
    deleted = incidents.delete_violation_appeal(appeal_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Violation appeal '{appeal_id}' not found.",
        )
    return {"status": "deleted", "appeal_id": appeal_id}


@app.get("/tenants/{tenant_id}/appeals", response_model=ViolationAppealListResponse)
def get_tenant_appeals_route(tenant_id: str):
    """List all appeals submitted by a specific resident."""
    items = incidents.list_violation_appeals(tenant_id=tenant_id)
    return ViolationAppealListResponse(
        items=[ViolationAppealItem(**i) for i in items["items"]],
        total=items["total"],
        limit=items["limit"],
        offset=items["offset"],
    )


@app.post(
    "/sessions/{session_id}/issue-violation-notice",
    response_model=ViolationNoticeResponse,
    status_code=201,
)
def session_issue_violation_notice_route(
    session_id: str,
    request: SessionIssueViolationNoticeRequest,
    background_tasks: BackgroundTasks,
):
    """Issue a violation notice directly grounded in resident support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    created = incidents.create_violation_notice(
        tenant_id=tenant["id"],
        unit_id=tenant["unit_id"],
        violation_type=request.violation_type,
        notice_type=request.notice_type,
        remedy_instructions=request.remedy_instructions,
        cure_days=request.cure_days,
        fine_amount=request.fine_amount,
        charge_to_ledger=request.charge_to_ledger,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "violation.notice_issued",
        {
            "notice_id": created["id"],
            "notice_number": created["notice_number"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "session_id": session_id,
            "fine_amount": created["fine_amount"],
        },
    )
    return ViolationNoticeResponse(notice=ViolationNoticeItem(**created))


@app.post(
    "/sessions/{session_id}/submit-violation-appeal",
    response_model=ViolationAppealResponse,
    status_code=201,
)
def session_submit_violation_appeal_route(
    session_id: str,
    request: SessionSubmitViolationAppealRequest,
):
    """Submit a violation appeal directly grounded in resident support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    notice = incidents.get_violation_notice(request.notice_id)
    if not notice:
        raise HTTPException(
            status_code=404,
            detail=f"Violation notice '{request.notice_id}' not found.",
        )
    if notice["tenant_id"] != tenant["id"]:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Violation notice '{request.notice_id}' is not issued to "
                f"resident '{tenant['id']}'."
            ),
        )
    created = incidents.create_violation_appeal(
        notice_id=request.notice_id,
        tenant_id=tenant["id"],
        unit_id=tenant["unit_id"],
        reason=request.reason,
    )
    return ViolationAppealResponse(appeal=ViolationAppealItem(**created))



# ==============================================================================
# Community Announcements, Emergency Alerts & Concierge Endpoints (v0.48.0)
# ==============================================================================


@app.get("/announcements/metrics", response_model=AnnouncementsMetricsResponse)
def get_announcements_metrics_route():
    """Retrieve portfolio-wide metrics for announcements, emergency alerts, and concierge."""
    return AnnouncementsMetricsResponse(**announcements.get_announcements_metrics_summary())


@app.post(
    "/announcements",
    response_model=CommunityAnnouncementResponse,
    status_code=201,
)
def create_announcement_route(
    request: CommunityAnnouncementCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Publish a new community announcement or emergency building alert."""
    created = announcements.create_announcement(
        title=request.title,
        content=request.content,
        category=request.category,
        priority=request.priority,
        scope=request.scope,
        target_building=request.target_building,
        target_floor=request.target_floor,
        target_unit_id=request.target_unit_id,
        author_name=request.author_name,
        is_pinned=request.is_pinned,
        require_acknowledgment=request.require_acknowledgment,
        expires_at=request.expires_at,
    )
    is_emergency = (
        request.priority in ("urgent", "critical_emergency")
        or request.category == "emergency_alert"
    )
    event_name = "emergency_alert.broadcast" if is_emergency else "announcement.published"
    background_tasks.add_task(
        webhooks.dispatch_event,
        event_name,
        {
            "announcement_id": created["id"],
            "announcement_number": created["announcement_number"],
            "title": created["title"],
            "category": created["category"],
            "priority": created["priority"],
            "scope": created["scope"],
            "require_acknowledgment": created["require_acknowledgment"],
        },
    )
    return CommunityAnnouncementResponse(
        announcement=CommunityAnnouncementItem(**created)
    )


@app.get("/announcements", response_model=CommunityAnnouncementListResponse)
def list_announcements_route(  # noqa: PLR0913, PLR0917
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    scope: str | None = None,
    target_unit_id: str | None = None,
    pinned_first: bool = True,
    limit: int = 50,
    offset: int = 0,
):
    """List announcements matching optional filters."""
    res = announcements.list_announcements(
        status=status,
        category=category,
        priority=priority,
        scope=scope,
        target_unit_id=target_unit_id,
        pinned_first=pinned_first,
        limit=limit,
        offset=offset,
    )
    return CommunityAnnouncementListResponse(
        total=res["total"],
        items=[CommunityAnnouncementItem(**item) for item in res["items"]],
        limit=res["limit"],
        offset=res["offset"],
    )


@app.get("/announcements/{announcement_id}", response_model=CommunityAnnouncementResponse)
def get_announcement_route(announcement_id: str):
    """Retrieve details of a specific announcement."""
    ann = announcements.get_announcement(announcement_id)
    if not ann:
        raise HTTPException(
            status_code=404,
            detail=f"Announcement '{announcement_id}' not found.",
        )
    return CommunityAnnouncementResponse(announcement=CommunityAnnouncementItem(**ann))


@app.patch("/announcements/{announcement_id}", response_model=CommunityAnnouncementResponse)
def update_announcement_route(
    announcement_id: str,
    request: CommunityAnnouncementUpdateRequest,
):
    """Update fields of an announcement."""
    existing = announcements.get_announcement(announcement_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail=f"Announcement '{announcement_id}' not found.",
        )
    updated = announcements.update_announcement(
        announcement_id=announcement_id,
        title=request.title,
        content=request.content,
        category=request.category,
        priority=request.priority,
        scope=request.scope,
        status=request.status,
        is_pinned=request.is_pinned,
        expires_at=request.expires_at,
    )
    return CommunityAnnouncementResponse(
        announcement=CommunityAnnouncementItem(**(updated or existing))
    )


@app.delete("/announcements/{announcement_id}")
def delete_announcement_route(announcement_id: str):
    """Delete an announcement and its acknowledgments."""
    deleted = announcements.delete_announcement(announcement_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Announcement '{announcement_id}' not found.",
        )
    return {"status": "success", "message": f"Announcement '{announcement_id}' deleted."}


@app.get(
    "/tenants/{tenant_id}/announcements",
    response_model=CommunityAnnouncementListResponse,
)
def get_tenant_announcements_route(tenant_id: str, unit_id: str | None = None):
    """List announcements applicable to a resident with acknowledgment status."""
    res = announcements.list_tenant_announcements(tenant_id=tenant_id, unit_id=unit_id)
    return CommunityAnnouncementListResponse(
        total=res["total"],
        items=[CommunityAnnouncementItem(**item) for item in res["items"]],
    )


@app.post(
    "/announcements/{announcement_id}/acknowledge",
    response_model=AnnouncementAcknowledgmentResponse,
    status_code=201,
)
def acknowledge_announcement_route(
    announcement_id: str,
    request: AnnouncementAcknowledgeRequest,
    background_tasks: BackgroundTasks,
):
    """Record resident acknowledgment of an announcement or emergency alert."""
    ann = announcements.get_announcement(announcement_id)
    if not ann:
        raise HTTPException(
            status_code=404,
            detail=f"Announcement '{announcement_id}' not found.",
        )
    ack = announcements.acknowledge_announcement(
        announcement_id=announcement_id,
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        channel=request.channel,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "announcement.acknowledged",
        {
            "acknowledgment_id": ack["id"],
            "announcement_id": ack["announcement_id"],
            "announcement_number": ack["announcement_number"],
            "tenant_id": ack["tenant_id"],
            "unit_id": ack.get("unit_id"),
            "channel": ack["channel"],
            "acknowledged_at": ack["acknowledged_at"],
        },
    )
    return AnnouncementAcknowledgmentResponse(
        acknowledgment=AnnouncementAcknowledgmentItem(**ack)
    )


@app.get(
    "/announcements/{announcement_id}/acknowledgments",
    response_model=AnnouncementAcknowledgmentListResponse,
)
def get_announcement_acknowledgments_route(announcement_id: str):
    """List all acknowledgments recorded for an announcement."""
    ann = announcements.get_announcement(announcement_id)
    if not ann:
        raise HTTPException(
            status_code=404,
            detail=f"Announcement '{announcement_id}' not found.",
        )
    acks = announcements.get_announcement_acknowledgments(announcement_id)
    return AnnouncementAcknowledgmentListResponse(
        total=len(acks),
        items=[AnnouncementAcknowledgmentItem(**item) for item in acks],
    )


@app.post(
    "/concierge",
    response_model=ConciergeRequestResponse,
    status_code=201,
)
def create_concierge_request_route(
    request: ConciergeRequestCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Submit a new resident concierge service request."""
    created = announcements.create_concierge_request(
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        request_type=request.request_type,
        priority=request.priority,
        instructions=request.instructions,
        preferred_date=request.preferred_date,
        assigned_staff=request.assigned_staff,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "concierge.requested",
        {
            "request_id": created["id"],
            "request_number": created["request_number"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "request_type": created["request_type"],
            "priority": created["priority"],
        },
    )
    return ConciergeRequestResponse(
        concierge_request=ConciergeRequestItem(**created)
    )


@app.get("/concierge", response_model=ConciergeRequestListResponse)
def list_concierge_requests_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    request_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List concierge service requests with optional filters."""
    res = announcements.list_concierge_requests(
        tenant_id=tenant_id,
        unit_id=unit_id,
        status=status,
        request_type=request_type,
        limit=limit,
        offset=offset,
    )
    return ConciergeRequestListResponse(
        total=res["total"],
        items=[ConciergeRequestItem(**item) for item in res["items"]],
        limit=res["limit"],
        offset=res["offset"],
    )


@app.get("/concierge/{request_id}", response_model=ConciergeRequestResponse)
def get_concierge_request_route(request_id: str):
    """Retrieve details of a specific concierge request."""
    req = announcements.get_concierge_request(request_id)
    if not req:
        raise HTTPException(
            status_code=404,
            detail=f"Concierge request '{request_id}' not found.",
        )
    return ConciergeRequestResponse(concierge_request=ConciergeRequestItem(**req))


@app.patch("/concierge/{request_id}", response_model=ConciergeRequestResponse)
def update_concierge_request_route(
    request_id: str,
    request: ConciergeRequestUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Update status, staff assignment, or notes of a concierge request."""
    existing = announcements.get_concierge_request(request_id)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail=f"Concierge request '{request_id}' not found.",
        )
    updated = announcements.update_concierge_request(
        request_id=request_id,
        status=request.status,
        assigned_staff=request.assigned_staff,
        fulfillment_notes=request.fulfillment_notes,
        instructions=request.instructions,
        priority=request.priority,
    )
    if request.status == "fulfilled":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "concierge.fulfilled",
            {
                "request_id": existing["id"],
                "request_number": existing["request_number"],
                "tenant_id": existing["tenant_id"],
                "status": "fulfilled",
                "fulfillment_notes": request.fulfillment_notes,
            },
        )
    return ConciergeRequestResponse(
        concierge_request=ConciergeRequestItem(**(updated or existing))
    )


@app.delete("/concierge/{request_id}")
def delete_concierge_request_route(request_id: str):
    """Delete a concierge service request."""
    deleted = announcements.delete_concierge_request(request_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Concierge request '{request_id}' not found.",
        )
    return {"status": "success", "message": f"Concierge request '{request_id}' deleted."}


@app.get(
    "/tenants/{tenant_id}/concierge",
    response_model=ConciergeRequestListResponse,
)
def get_tenant_concierge_route(tenant_id: str):
    """List all concierge requests submitted by a specific resident."""
    res = announcements.list_tenant_concierge_requests(tenant_id=tenant_id)
    return ConciergeRequestListResponse(
        total=res["total"],
        items=[ConciergeRequestItem(**item) for item in res["items"]],
    )


@app.post(
    "/sessions/{session_id}/acknowledge-alert",
    response_model=AnnouncementAcknowledgmentResponse,
    status_code=201,
)
def session_acknowledge_alert_route(
    session_id: str,
    request: SessionAcknowledgeAlertRequest,
    background_tasks: BackgroundTasks,
):
    """Acknowledge an emergency building alert directly grounded in resident support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    ann = announcements.get_announcement(request.announcement_id)
    if not ann:
        raise HTTPException(
            status_code=404,
            detail=f"Announcement '{request.announcement_id}' not found.",
        )
    ack = announcements.acknowledge_announcement(
        announcement_id=request.announcement_id,
        tenant_id=tenant["id"],
        unit_id=tenant.get("unit_id"),
        channel="chat_session",
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "announcement.acknowledged",
        {
            "acknowledgment_id": ack["id"],
            "announcement_id": ack["announcement_id"],
            "announcement_number": ack["announcement_number"],
            "tenant_id": ack["tenant_id"],
            "unit_id": ack.get("unit_id"),
            "channel": ack["channel"],
            "acknowledged_at": ack["acknowledged_at"],
        },
    )
    return AnnouncementAcknowledgmentResponse(
        acknowledgment=AnnouncementAcknowledgmentItem(**ack)
    )


@app.post(
    "/sessions/{session_id}/request-concierge",
    response_model=ConciergeRequestResponse,
    status_code=201,
)
def session_request_concierge_route(
    session_id: str,
    request: SessionCreateConciergeRequest,
    background_tasks: BackgroundTasks,
):
    """Submit a resident concierge service request directly from active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    if not tenant.get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Resident '{tenant['id']}' has no assigned unit for concierge service.",
        )
    created = announcements.create_concierge_request(
        tenant_id=tenant["id"],
        unit_id=tenant["unit_id"],
        request_type=request.request_type,
        priority=request.priority,
        instructions=request.instructions,
        preferred_date=request.preferred_date,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "concierge.requested",
        {
            "request_id": created["id"],
            "request_number": created["request_number"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "request_type": created["request_type"],
            "priority": created["priority"],
        },
    )
    return ConciergeRequestResponse(
        concierge_request=ConciergeRequestItem(**created)
    )



# ==============================================================================
# Move-In / Move-Out Logistics & Freight Elevator Endpoints (v0.49.0)
# ==============================================================================


@app.get("/move-logistics/metrics", response_model=MoveLogisticsMetricsResponse)
def get_move_logistics_metrics_route():
    """Retrieve portfolio-wide metrics for move logistics and freight elevator bookings."""
    return MoveLogisticsMetricsResponse(**move_logistics.get_move_logistics_metrics_summary())


@app.post("/move-logistics", response_model=MoveLogisticsResponse, status_code=201)
def create_move_event_route(
    request: MoveLogisticsCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Schedule a new move-in, move-out, or internal transfer event."""
    created = move_logistics.create_move_event(
        tenant_id=request.tenant_id,
        unit_id=request.unit_id,
        move_type=request.move_type,
        scheduled_date=request.scheduled_date,
        moving_company=request.moving_company,
        mover_contact_phone=request.mover_contact_phone,
        coi_status=request.coi_status,
        coi_document_url=request.coi_document_url,
        loading_dock_required=request.loading_dock_required,
        loading_dock_assigned=request.loading_dock_assigned,
        keys_count=request.keys_count,
        fobs_count=request.fobs_count,
        forwarding_address=request.forwarding_address,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "move_logistics.scheduled",
        {
            "move_id": created["id"],
            "move_number": created["move_number"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "move_type": created["move_type"],
            "scheduled_date": created["scheduled_date"],
        },
    )
    return MoveLogisticsResponse(move_event=MoveLogisticsItem(**created))


@app.get("/move-logistics", response_model=MoveLogisticsListResponse)
def list_move_events_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    move_type: str | None = None,
    limit: int = 50,
):
    """List move logistics events with optional filters."""
    res = move_logistics.list_move_events(
        tenant_id=tenant_id,
        unit_id=unit_id,
        status=status,
        move_type=move_type,
        limit=limit,
    )
    items = [MoveLogisticsItem(**m) for m in res]
    return MoveLogisticsListResponse(items=items, total=len(items))


@app.get("/move-logistics/{move_id}", response_model=MoveLogisticsResponse)
def get_move_event_route(move_id: str):
    """Retrieve details of a specific move event."""
    m = move_logistics.get_move_event(move_id)
    if not m:
        raise HTTPException(status_code=404, detail=f"Move event '{move_id}' not found.")
    return MoveLogisticsResponse(move_event=MoveLogisticsItem(**m))


@app.patch("/move-logistics/{move_id}", response_model=MoveLogisticsResponse)
def update_move_event_route(  # noqa: PLR0913, PLR0917
    move_id: str,
    request: MoveLogisticsUpdateRequest,
    background_tasks: BackgroundTasks,
):
    """Update fields, status, or COI compliance for a move event."""
    existing = move_logistics.get_move_event(move_id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Move event '{move_id}' not found.")

    updated = move_logistics.update_move_event(
        move_id=move_id,
        status=request.status,
        scheduled_date=request.scheduled_date,
        moving_company=request.moving_company,
        mover_contact_phone=request.mover_contact_phone,
        coi_status=request.coi_status,
        coi_document_url=request.coi_document_url,
        coi_notes=request.coi_notes,
        loading_dock_assigned=request.loading_dock_assigned,
        key_handover_status=request.key_handover_status,
        forwarding_address=request.forwarding_address,
        notes=request.notes,
    )
    if request.coi_status == "verified" and existing.get("coi_status") != "verified":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "move_logistics.coi_approved",
            {"move_id": move_id, "move_number": existing["move_number"]},
        )
    if request.status == "completed" and existing.get("status") != "completed":
        background_tasks.add_task(
            webhooks.dispatch_event,
            "move_logistics.completed",
            {"move_id": move_id, "move_number": existing["move_number"]},
        )

    res = updated or existing
    return MoveLogisticsResponse(move_event=MoveLogisticsItem(**res))


@app.post("/move-logistics/{move_id}/checklist", response_model=MoveLogisticsResponse)
def toggle_move_checklist_route(move_id: str, request: MoveChecklistToggleRequest):
    """Toggle completion of an individual checklist item on a move event."""
    existing = move_logistics.get_move_event(move_id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Move event '{move_id}' not found.")
    updated = move_logistics.update_move_checklist_item(
        move_id=move_id,
        item_id=request.item_id,
        completed=request.completed,
    )
    return MoveLogisticsResponse(move_event=MoveLogisticsItem(**(updated or existing)))


@app.post(
    "/elevator-bookings",
    response_model=FreightElevatorBookingResponse,
    status_code=201,
)
def book_freight_elevator_route(
    request: FreightElevatorBookingCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Reserve a dedicated freight elevator slot."""
    try:
        created = move_logistics.book_freight_elevator(
            tenant_id=request.tenant_id,
            unit_id=request.unit_id,
            booking_date=request.booking_date,
            time_slot=request.time_slot,
            move_id=request.move_id,
            elevator_identifier=request.elevator_identifier,
            deposit_collected=request.deposit_collected,
            deposit_amount=request.deposit_amount,
            padding_installed=request.padding_installed,
            notes=request.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e

    background_tasks.add_task(
        webhooks.dispatch_event,
        "move_logistics.elevator_reserved",
        {
            "booking_id": created["id"],
            "booking_number": created["booking_number"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "booking_date": created["booking_date"],
            "time_slot": created["time_slot"],
        },
    )
    return FreightElevatorBookingResponse(
        booking=FreightElevatorBookingItem(**created)
    )


@app.get("/elevator-bookings", response_model=FreightElevatorBookingListResponse)
def list_freight_elevator_bookings_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    booking_date: str | None = None,
    status: str | None = None,
    limit: int = 50,
):
    """List freight elevator bookings with optional filtering."""
    res = move_logistics.list_freight_elevator_bookings(
        tenant_id=tenant_id,
        unit_id=unit_id,
        booking_date=booking_date,
        status=status,
        limit=limit,
    )
    items = [FreightElevatorBookingItem(**b) for b in res]
    return FreightElevatorBookingListResponse(items=items, total=len(items))


@app.get("/elevator-bookings/{booking_id}", response_model=FreightElevatorBookingResponse)
def get_freight_elevator_booking_route(booking_id: str):
    """Retrieve details of an elevator booking."""
    b = move_logistics.get_freight_elevator_booking(booking_id)
    if not b:
        raise HTTPException(status_code=404, detail=f"Elevator booking '{booking_id}' not found.")
    return FreightElevatorBookingResponse(booking=FreightElevatorBookingItem(**b))


@app.post("/elevator-bookings/{booking_id}/cancel", response_model=FreightElevatorBookingResponse)
def cancel_freight_elevator_booking_route(booking_id: str):
    """Cancel a freight elevator booking."""
    existing = move_logistics.get_freight_elevator_booking(booking_id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Elevator booking '{booking_id}' not found.")
    cancelled = move_logistics.cancel_elevator_booking(booking_id)
    return FreightElevatorBookingResponse(
        booking=FreightElevatorBookingItem(**(cancelled or existing))
    )


@app.post(
    "/sessions/{session_id}/schedule-move",
    response_model=MoveLogisticsResponse,
    status_code=201,
)
def session_schedule_move_route(
    session_id: str,
    request: SessionScheduleMoveRequest,
    background_tasks: BackgroundTasks,
):
    """Schedule a resident move event directly from active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    if not tenant.get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Resident '{tenant['id']}' has no assigned unit for move scheduling.",
        )
    created = move_logistics.create_move_event(
        tenant_id=tenant["id"],
        unit_id=tenant["unit_id"],
        move_type=request.move_type,
        scheduled_date=request.scheduled_date,
        moving_company=request.moving_company,
        mover_contact_phone=request.mover_contact_phone,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "move_logistics.scheduled",
        {
            "move_id": created["id"],
            "move_number": created["move_number"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "move_type": created["move_type"],
            "scheduled_date": created["scheduled_date"],
        },
    )
    return MoveLogisticsResponse(move_event=MoveLogisticsItem(**created))


@app.post(
    "/sessions/{session_id}/reserve-elevator",
    response_model=FreightElevatorBookingResponse,
    status_code=201,
)
def session_reserve_elevator_route(
    session_id: str,
    request: SessionReserveElevatorRequest,
    background_tasks: BackgroundTasks,
):
    """Reserve a freight elevator slot directly from active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    if not tenant.get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Resident '{tenant['id']}' has no assigned unit for elevator booking.",
        )
    try:
        created = move_logistics.book_freight_elevator(
            tenant_id=tenant["id"],
            unit_id=tenant["unit_id"],
            booking_date=request.booking_date,
            time_slot=request.time_slot,
            elevator_identifier=request.elevator_identifier,
            notes=request.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e

    background_tasks.add_task(
        webhooks.dispatch_event,
        "move_logistics.elevator_reserved",
        {
            "booking_id": created["id"],
            "booking_number": created["booking_number"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "booking_date": created["booking_date"],
            "time_slot": created["time_slot"],
        },
    )
    return FreightElevatorBookingResponse(
        booking=FreightElevatorBookingItem(**created)
    )


# ---------------------------------------------------------------------------
# Utility Submetering, Meter Readings & Billing Splits Routes
# ---------------------------------------------------------------------------


@app.get("/utilities/metrics", response_model=UtilityMetricsResponse)
def get_utility_metrics_route():
    """Retrieve aggregated utility submetering, telemetry, and billing metrics."""
    return UtilityMetricsResponse(**utilities.get_utility_metrics_summary())


@app.post("/utilities/meters", response_model=UtilityMeterResponse, status_code=201)
def create_utility_meter_route(
    request: UtilityMeterCreateRequest, background_tasks: BackgroundTasks
):
    """Register a new submeter for a property unit."""
    created = utilities.create_utility_meter(request.model_dump())
    background_tasks.add_task(
        webhooks.dispatch_event,
        "utility.meter_registered",
        {
            "meter_id": created["id"],
            "unit_id": created["unit_id"],
            "meter_type": created["meter_type"],
            "serial_number": created["serial_number"],
        },
    )
    return UtilityMeterResponse(meter=UtilityMeterItem(**created))


@app.get("/utilities/meters", response_model=UtilityMeterListResponse)
def list_utility_meters_route(
    unit_id: str | None = None,
    meter_type: str | None = None,
    status: str | None = None,
):
    """List registered submeters with optional filters."""
    items = utilities.list_utility_meters(unit_id=unit_id, meter_type=meter_type, status=status)
    return UtilityMeterListResponse(
        items=[UtilityMeterItem(**m) for m in items],
        total=len(items),
    )


@app.get("/utilities/meters/{meter_id}", response_model=UtilityMeterResponse)
def get_utility_meter_route(meter_id: str):
    """Retrieve submeter details by ID."""
    m = utilities.get_utility_meter(meter_id)
    if not m:
        raise HTTPException(status_code=404, detail=f"Meter '{meter_id}' not found.")
    return UtilityMeterResponse(meter=UtilityMeterItem(**m))


@app.patch("/utilities/meters/{meter_id}", response_model=UtilityMeterResponse)
def update_utility_meter_route(meter_id: str, request: UtilityMeterUpdateRequest):
    """Update submeter configuration, rate, or status."""
    existing = utilities.get_utility_meter(meter_id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Meter '{meter_id}' not found.")
    updated = utilities.update_utility_meter(
        meter_id, request.model_dump(exclude_unset=True)
    )
    return UtilityMeterResponse(meter=UtilityMeterItem(**updated))  # type: ignore[arg-type]


@app.post("/utilities/readings", response_model=MeterReadingResponse, status_code=201)
def record_meter_reading_route(
    request: MeterReadingCreateRequest, background_tasks: BackgroundTasks
):
    """Record a meter reading with automatic consumption and anomaly calculation."""
    try:
        created = utilities.record_meter_reading(request.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    background_tasks.add_task(
        webhooks.dispatch_event,
        "utility.reading_recorded",
        {
            "reading_id": created["id"],
            "meter_id": created["meter_id"],
            "unit_id": created["unit_id"],
            "consumption": created["consumption"],
            "is_anomaly": created["is_anomaly"],
        },
    )
    if created.get("is_anomaly"):
        background_tasks.add_task(
            webhooks.dispatch_event,
            "utility.anomaly_detected",
            {
                "reading_id": created["id"],
                "meter_id": created["meter_id"],
                "unit_id": created["unit_id"],
                "consumption": created["consumption"],
                "anomaly_notes": created["anomaly_notes"],
            },
        )
    return MeterReadingResponse(reading=MeterReadingItem(**created))


@app.get("/utilities/readings", response_model=MeterReadingListResponse)
def list_meter_readings_route(
    meter_id: str | None = None,
    unit_id: str | None = None,
    is_anomaly: bool | None = None,
    limit: int = 50,
):
    """List meter reading telemetry records."""
    items = utilities.list_meter_readings(
        meter_id=meter_id, unit_id=unit_id, is_anomaly=is_anomaly, limit=limit
    )
    return MeterReadingListResponse(
        items=[MeterReadingItem(**r) for r in items],
        total=len(items),
    )


@app.get("/utilities/readings/{reading_id}", response_model=MeterReadingResponse)
def get_meter_reading_route(reading_id: str):
    """Retrieve meter reading record by ID."""
    r = utilities.get_meter_reading(reading_id)
    if not r:
        raise HTTPException(status_code=404, detail=f"Reading '{reading_id}' not found.")
    return MeterReadingResponse(reading=MeterReadingItem(**r))


@app.post("/utilities/invoices", response_model=UtilityInvoiceResponse, status_code=201)
def create_utility_invoice_route(request: UtilityInvoiceCreateRequest):
    """Create a monthly utility statement invoice for a unit."""
    created = utilities.create_utility_invoice(request.model_dump())
    return UtilityInvoiceResponse(invoice=UtilityInvoiceItem(**created))


@app.get("/utilities/invoices", response_model=UtilityInvoiceListResponse)
def list_utility_invoices_route(
    unit_id: str | None = None,
    tenant_id: str | None = None,
    billing_month: str | None = None,
    status: str | None = None,
):
    """List utility invoices with optional filters."""
    items = utilities.list_utility_invoices(
        unit_id=unit_id, tenant_id=tenant_id, billing_month=billing_month, status=status
    )
    return UtilityInvoiceListResponse(
        items=[UtilityInvoiceItem(**inv) for inv in items],
        total=len(items),
    )


@app.get("/utilities/invoices/{invoice_id}", response_model=UtilityInvoiceResponse)
def get_utility_invoice_route(invoice_id: str):
    """Retrieve utility invoice by ID."""
    inv = utilities.get_utility_invoice(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail=f"Utility invoice '{invoice_id}' not found.")
    return UtilityInvoiceResponse(invoice=UtilityInvoiceItem(**inv))


@app.patch("/utilities/invoices/{invoice_id}", response_model=UtilityInvoiceResponse)
def update_utility_invoice_route(invoice_id: str, request: UtilityInvoiceUpdateRequest):
    """Update utility invoice status or notes."""
    existing = utilities.get_utility_invoice(invoice_id)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Utility invoice '{invoice_id}' not found.")
    updated = utilities.update_utility_invoice(
        invoice_id, request.model_dump(exclude_unset=True)
    )
    return UtilityInvoiceResponse(invoice=UtilityInvoiceItem(**updated))  # type: ignore[arg-type]


@app.post("/utilities/invoices/{invoice_id}/post-to-ledger", response_model=UtilityInvoiceResponse)
def post_utility_invoice_to_ledger_route(invoice_id: str, background_tasks: BackgroundTasks):
    """Post an unpaid utility invoice as a resident rent ledger charge."""
    try:
        updated = utilities.post_utility_invoice_to_ledger(invoice_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e

    background_tasks.add_task(
        webhooks.dispatch_event,
        "utility.invoice_posted",
        {
            "invoice_id": updated["id"],
            "invoice_number": updated["invoice_number"],
            "tenant_id": updated["tenant_id"],
            "unit_id": updated["unit_id"],
            "total_amount": updated["total_amount"],
            "ledger_transaction_id": updated["ledger_transaction_id"],
        },
    )
    return UtilityInvoiceResponse(invoice=UtilityInvoiceItem(**updated))


@app.get("/units/{unit_id}/utilities/summary", response_model=UnitUtilitiesSummaryResponse)
def get_unit_utilities_summary_route(unit_id: str):
    """Retrieve utility meters, latest readings, and anomalies for a property unit."""
    summary = utilities.get_unit_utilities_summary(unit_id)
    return UnitUtilitiesSummaryResponse(**summary)


@app.get("/tenants/{tenant_id}/utilities/summary", response_model=TenantUtilitiesSummaryResponse)
def get_tenant_utilities_summary_route(tenant_id: str):
    """Retrieve utility submetering summary for a resident."""
    summary = utilities.get_tenant_utilities_summary(tenant_id)
    return TenantUtilitiesSummaryResponse(**summary)


@app.post(
    "/sessions/{session_id}/record-meter-reading",
    response_model=MeterReadingResponse,
    status_code=201,
)
def session_record_meter_reading_route(
    session_id: str,
    request: SessionRecordMeterReadingRequest,
    background_tasks: BackgroundTasks,
):
    """Record a resident self-reported or concierge meter reading directly within chat session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    try:
        created = utilities.record_meter_reading(
            {
                "meter_id": request.meter_id,
                "reading_value": request.reading_value,
                "reading_date": request.reading_date,
                "source": request.source,
                "anomaly_notes": request.notes or "",
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    background_tasks.add_task(
        webhooks.dispatch_event,
        "utility.reading_recorded",
        {
            "session_id": session_id,
            "reading_id": created["id"],
            "meter_id": created["meter_id"],
            "consumption": created["consumption"],
        },
    )
    return MeterReadingResponse(reading=MeterReadingItem(**created))


@app.post("/sessions/{session_id}/report-utility-leak", status_code=201)
def session_report_utility_leak_route(
    session_id: str,
    request: SessionReportUtilityLeakRequest,
    background_tasks: BackgroundTasks,
):
    """Triage resident utility leak alert, create emergency work order, and dispatch webhooks."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    unit_id = tenant.get("unit_id")
    if not unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Resident '{tenant['id']}' has no assigned unit for leak reporting.",
        )

    # Automatically create emergency maintenance work order
    wo_id = f"wo_leak_{uuid.uuid4().hex[:8]}"
    wo_title = f"EMERGENCY {request.utility_type.upper()} LEAK - {request.location_description}"
    wo_desc = (
        f"Resident reported {request.utility_type} leak. "
        f"Location: {request.location_description}. "
        f"Severity: {request.severity}. "
        f"Duration: {request.estimated_duration or 'Unknown'}."
    )
    wo = db_utils.create_work_order(
        wo_id,
        unit_id=unit_id,
        title=wo_title,
        description=wo_desc,
        category="plumbing" if request.utility_type in ("water", "sewer") else "general",
        priority="emergency" if request.severity == "urgent" else "high",
        tenant_id=tenant["id"],
    )

    background_tasks.add_task(
        webhooks.dispatch_event,
        "utility.anomaly_detected",
        {
            "session_id": session_id,
            "tenant_id": tenant["id"],
            "unit_id": unit_id,
            "utility_type": request.utility_type,
            "work_order_id": wo["id"],
            "location": request.location_description,
        },
    )
    return {
        "status": "reported",
        "work_order": wo,
        "message": f"Emergency work order #{wo['id']} created and maintenance dispatched.",
    }


# ---------------------------------------------------------------------------
# Renters Insurance Compliance & Claims Endpoints
# ---------------------------------------------------------------------------


@app.get("/insurance/metrics", response_model=InsuranceMetricsResponse)
def get_insurance_metrics_route():
    """Retrieve portfolio renters insurance compliance and claim KPIs."""
    metrics = insurance.get_insurance_metrics_summary()
    return InsuranceMetricsResponse(**metrics)


@app.post("/insurance/policies", response_model=InsurancePolicyResponse, status_code=201)
def create_insurance_policy_route(
    request: InsurancePolicyCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Register a new renters insurance policy submitted by a resident or property team."""
    try:
        created = insurance.create_insurance_policy(request.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    background_tasks.add_task(
        webhooks.dispatch_event,
        "insurance.policy_submitted",
        {"policy_id": created["id"], "policy": created},
    )
    return InsurancePolicyResponse(policy=InsurancePolicyItem(**created))


@app.get("/insurance/policies", response_model=InsurancePolicyListResponse)
def list_insurance_policies_route(
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
):
    """List renters insurance policies with optional filters."""
    items = insurance.list_insurance_policies(
        tenant_id=tenant_id, unit_id=unit_id, status=status, limit=limit
    )
    return InsurancePolicyListResponse(
        items=[InsurancePolicyItem(**p) for p in items], total=len(items)
    )


@app.get("/insurance/policies/{policy_id}", response_model=InsurancePolicyResponse)
def get_insurance_policy_route(policy_id: str):
    """Retrieve details of a renters insurance policy by ID."""
    policy = insurance.get_insurance_policy(policy_id)
    if not policy:
        raise HTTPException(
            status_code=404, detail=f"Insurance policy '{policy_id}' not found."
        )
    return InsurancePolicyResponse(policy=InsurancePolicyItem(**policy))


@app.post("/insurance/policies/{policy_id}/verify", response_model=InsurancePolicyResponse)
def verify_insurance_policy_route(
    policy_id: str,
    request: InsurancePolicyVerifyRequest,
    background_tasks: BackgroundTasks,
):
    """Approve or reject a submitted renters insurance policy."""
    verified = insurance.verify_insurance_policy(
        policy_id,
        is_approved=request.is_approved,
        verified_by=request.verified_by,
        notes=request.verification_notes,
    )
    if not verified:
        raise HTTPException(
            status_code=404, detail=f"Insurance policy '{policy_id}' not found."
        )

    event = "insurance.policy_verified" if request.is_approved else "insurance.policy_rejected"
    background_tasks.add_task(
        webhooks.dispatch_event,
        event,
        {"policy_id": policy_id, "policy": verified, "verified_by": request.verified_by},
    )
    return InsurancePolicyResponse(policy=InsurancePolicyItem(**verified))


@app.post("/insurance/policies/{policy_id}/assess-fee", status_code=200)
def assess_insurance_fee_route(
    policy_id: str,
    request: InsurancePolicyFeeRequest,
    background_tasks: BackgroundTasks,
):
    """Assess non-compliance force-placed coverage fee directly to tenant ledger."""
    res = insurance.assess_insurance_non_compliance_fee(
        policy_id, fee_amount=request.fee_amount
    )
    if not res:
        raise HTTPException(
            status_code=404, detail=f"Insurance policy '{policy_id}' not found."
        )

    background_tasks.add_task(
        webhooks.dispatch_event,
        "insurance.fee_assessed",
        {
            "policy_id": policy_id,
            "tenant_id": res["policy"]["tenant_id"],
            "fee_amount": res["fee_amount"],
            "transaction_id": res["transaction_id"],
        },
    )
    return res


@app.post("/insurance/claims", response_model=InsuranceClaimResponse, status_code=201)
def create_insurance_claim_route(
    request: InsuranceClaimCreateRequest,
    background_tasks: BackgroundTasks,
):
    """File a resident insurance claim."""
    try:
        created = insurance.create_insurance_claim(request.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    background_tasks.add_task(
        webhooks.dispatch_event,
        "insurance.claim_filed",
        {"claim_id": created["id"], "claim": created},
    )
    return InsuranceClaimResponse(claim=InsuranceClaimItem(**created))


@app.get("/insurance/claims", response_model=InsuranceClaimListResponse)
def list_insurance_claims_route(
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    claim_type: str | None = None,
    limit: int = 50,
):
    """List insurance claims with optional filtering."""
    items = insurance.list_insurance_claims(
        tenant_id=tenant_id,
        unit_id=unit_id,
        status=status,
        claim_type=claim_type,
        limit=limit,
    )
    return InsuranceClaimListResponse(
        items=[InsuranceClaimItem(**c) for c in items], total=len(items)
    )


@app.get("/insurance/claims/{claim_id}", response_model=InsuranceClaimResponse)
def get_insurance_claim_route(claim_id: str):
    """Retrieve details of an insurance claim by ID."""
    claim = insurance.get_insurance_claim(claim_id)
    if not claim:
        raise HTTPException(
            status_code=404, detail=f"Insurance claim '{claim_id}' not found."
        )
    return InsuranceClaimResponse(claim=InsuranceClaimItem(**claim))


@app.patch("/insurance/claims/{claim_id}", response_model=InsuranceClaimResponse)
def update_insurance_claim_route(
    claim_id: str,
    request: InsuranceClaimUpdateRequest,
):
    """Update claim status, estimated loss, or adjuster info."""
    updated = insurance.update_insurance_claim(claim_id, request.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Insurance claim '{claim_id}' not found."
        )
    return InsuranceClaimResponse(claim=InsuranceClaimItem(**updated))


@app.get("/units/{unit_id}/insurance/summary", response_model=UnitInsuranceSummaryResponse)
def get_unit_insurance_summary_route(unit_id: str):
    """Retrieve insurance compliance and claim history for a unit."""
    summary = insurance.get_unit_insurance_summary(unit_id)
    return UnitInsuranceSummaryResponse(
        unit_id=unit_id,
        policies_count=summary["policies_count"],
        is_compliant=summary["is_compliant"],
        primary_policy=(
            InsurancePolicyItem(**summary["primary_policy"])
            if summary.get("primary_policy")
            else None
        ),
        claims_count=summary["claims_count"],
        recent_claims=[InsuranceClaimItem(**c) for c in summary.get("recent_claims", [])],
    )


@app.get("/tenants/{tenant_id}/insurance/summary", response_model=TenantInsuranceSummaryResponse)
def get_tenant_insurance_summary_route(tenant_id: str):
    """Retrieve insurance compliance and claim history for a tenant."""
    summary = insurance.get_tenant_insurance_summary(tenant_id)
    return TenantInsuranceSummaryResponse(
        tenant_id=tenant_id,
        unit_id=summary.get("unit_id"),
        policies_count=summary["policies_count"],
        is_compliant=summary["is_compliant"],
        primary_policy=(
            InsurancePolicyItem(**summary["primary_policy"])
            if summary.get("primary_policy")
            else None
        ),
        claims_count=summary["claims_count"],
        recent_claims=[InsuranceClaimItem(**c) for c in summary.get("recent_claims", [])],
    )


@app.post("/sessions/{session_id}/submit-insurance", status_code=201)
def session_submit_insurance_route(
    session_id: str,
    request: SessionSubmitInsuranceRequest,
    background_tasks: BackgroundTasks,
):
    """Submit proof of renters insurance directly from active resident support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    unit_id = tenant.get("unit_id")
    if not unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Resident '{tenant['id']}' has no assigned unit for insurance registration.",
        )

    policy_payload = {
        "tenant_id": tenant["id"],
        "unit_id": unit_id,
        "carrier_name": request.carrier_name,
        "policy_number": request.policy_number,
        "liability_coverage_amount": request.liability_coverage_amount,
        "expiration_date": request.expiration_date,
        "document_url": request.document_url,
    }
    created = insurance.create_insurance_policy(policy_payload)
    background_tasks.add_task(
        webhooks.dispatch_event,
        "insurance.policy_submitted",
        {"session_id": session_id, "policy_id": created["id"], "tenant_id": tenant["id"]},
    )
    return {
        "status": "submitted",
        "policy": created,
        "message": f"Insurance policy {request.policy_number} submitted for verification.",
    }


@app.post("/sessions/{session_id}/file-insurance-claim", status_code=201)
def session_file_insurance_claim_route(
    session_id: str,
    request: SessionFileInsuranceClaimRequest,
    background_tasks: BackgroundTasks,
):
    """File a resident insurance claim directly from active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    unit_id = tenant.get("unit_id")
    if not unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Resident '{tenant['id']}' has no assigned unit for claim filing.",
        )

    # Lookup primary active policy if available
    policies = insurance.list_insurance_policies(tenant_id=tenant["id"])
    active_policy = next(
        (p for p in policies if p.get("status") in ("active", "expiring_soon")),
        None,
    )
    policy_id = active_policy["id"] if active_policy else (policies[0]["id"] if policies else None)

    claim_payload = {
        "tenant_id": tenant["id"],
        "unit_id": unit_id,
        "policy_id": policy_id,
        "claim_type": request.claim_type,
        "incident_date": request.incident_date,
        "description": request.description,
        "estimated_loss": request.estimated_loss,
    }
    created = insurance.create_insurance_claim(claim_payload)
    background_tasks.add_task(
        webhooks.dispatch_event,
        "insurance.claim_filed",
        {
            "session_id": session_id,
            "claim_id": created["id"],
            "claim_number": created["claim_number"],
            "tenant_id": tenant["id"],
        },
    )
    return {
        "status": "filed",
        "claim": created,
        "message": f"Claim #{created['claim_number']} filed successfully.",
    }


# ---------------------------------------------------------------------------
# Resident Subletting, Lease Assignment & Guest Room Occupancy Endpoints
# ---------------------------------------------------------------------------


@app.get("/sublets/metrics", response_model=SubletMetricsResponse)
def get_sublet_metrics_route():
    """Retrieve portfolio resident subletting, occupant, and rental alert KPIs."""
    metrics = sublets.get_sublet_metrics_summary()
    return SubletMetricsResponse(**metrics)


# Occupants & Occupancy Endpoints
@app.post("/sublets/occupants", response_model=OccupantResponse, status_code=201)
def register_occupant_route(request: OccupantCreateRequest):
    """Register an authorized occupant, subtenant, or temporary guest."""
    created = sublets.register_occupant(
        unit_id=request.unit_id,
        tenant_id=request.tenant_id,
        full_name=request.full_name,
        check_in_date=request.check_in_date,
        sublet_id=request.sublet_id,
        email=request.email,
        phone=request.phone,
        occupant_type=request.occupant_type,
        relationship_to_tenant=request.relationship_to_tenant,
        id_verified=request.id_verified,
        background_cleared=request.background_cleared,
        expected_check_out_date=request.expected_check_out_date,
        emergency_contact=request.emergency_contact,
        notes=request.notes,
    )
    return OccupantResponse(
        occupant=OccupantItem(**created),
        message="Occupant registered successfully.",
    )


@app.get("/sublets/occupants", response_model=OccupantListResponse)
def list_occupants_route(  # noqa: PLR0913, PLR0917
    unit_id: str | None = None,
    tenant_id: str | None = None,
    sublet_id: str | None = None,
    status: str | None = None,
    occupant_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List registered occupants and guests."""
    results = sublets.list_occupants(
        unit_id=unit_id,
        tenant_id=tenant_id,
        sublet_id=sublet_id,
        status=status,
        occupant_type=occupant_type,
        limit=limit,
        offset=offset,
    )
    return OccupantListResponse(
        occupants=[OccupantItem(**r) for r in results],
        count=len(results),
    )


@app.get("/sublets/occupants/{occupant_id}", response_model=OccupantResponse)
def get_occupant_route(occupant_id: str):
    """Retrieve details of a registered occupant."""
    occ = sublets.get_occupant(occupant_id)
    if not occ:
        raise HTTPException(status_code=404, detail=f"Occupant '{occupant_id}' not found.")
    return OccupantResponse(occupant=OccupantItem(**occ))


@app.patch("/sublets/occupants/{occupant_id}", response_model=OccupantResponse)
def update_occupant_route(occupant_id: str, request: OccupantUpdateRequest):
    """Update fields on a registered occupant."""
    updates = request.model_dump(exclude_unset=True)
    updated = sublets.update_occupant(occupant_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Occupant '{occupant_id}' not found.")
    return OccupantResponse(
        occupant=OccupantItem(**updated),
        message="Occupant updated successfully.",
    )


# Unauthorized Rental Alerts Endpoints
@app.post(
    "/sublets/unauthorized-alerts",
    response_model=UnauthorizedRentalResponse,
    status_code=201,
)
def report_unauthorized_rental_route(
    request: UnauthorizedRentalReportRequest,
    background_tasks: BackgroundTasks,
):
    """Report suspected unauthorized short-term rental activity."""
    created = sublets.report_unauthorized_rental(
        unit_id=request.unit_id,
        tenant_id=request.tenant_id,
        evidence_summary=request.evidence_summary,
        platform=request.platform,
        listing_url=request.listing_url,
        reported_by=request.reported_by,
        status=request.status,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "sublet.violation_detected",
        {
            "alert_id": created["id"],
            "unit_id": created["unit_id"],
            "tenant_id": created["tenant_id"],
            "platform": created["platform"],
        },
    )
    return UnauthorizedRentalResponse(
        alert=UnauthorizedRentalItem(**created),
        message="Unauthorized rental alert logged successfully.",
    )


@app.get("/sublets/unauthorized-alerts", response_model=UnauthorizedRentalListResponse)
def list_unauthorized_rental_alerts_route(
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List unauthorized short-term rental alerts."""
    results = sublets.list_unauthorized_rental_alerts(
        unit_id=unit_id,
        tenant_id=tenant_id,
        status=status,
        limit=limit,
        offset=offset,
    )
    return UnauthorizedRentalListResponse(
        alerts=[UnauthorizedRentalItem(**r) for r in results],
        count=len(results),
    )


@app.get(
    "/sublets/unauthorized-alerts/{alert_id}",
    response_model=UnauthorizedRentalResponse,
)
def get_unauthorized_rental_alert_route(alert_id: str):
    """Retrieve details of an unauthorized rental alert."""
    alert = sublets.get_unauthorized_rental_alert(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found.")
    return UnauthorizedRentalResponse(alert=UnauthorizedRentalItem(**alert))


@app.patch(
    "/sublets/unauthorized-alerts/{alert_id}",
    response_model=UnauthorizedRentalResponse,
)
def update_unauthorized_rental_alert_route(
    alert_id: str,
    request: UnauthorizedRentalUpdateRequest,
):
    """Update status, resolution notes, or fine on an alert."""
    updates = request.model_dump(exclude_unset=True)
    updated = sublets.update_unauthorized_rental_alert(alert_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found.")
    return UnauthorizedRentalResponse(
        alert=UnauthorizedRentalItem(**updated),
        message="Alert updated successfully.",
    )


@app.post("/sublets/unauthorized-alerts/{alert_id}/assess-fine", status_code=200)
def assess_unauthorized_rental_fine_route(
    alert_id: str,
    request: UnauthorizedRentalFineRequest,
    background_tasks: BackgroundTasks,
):
    """Assess and post a violation penalty fine directly to resident rent ledger."""
    res = sublets.assess_unauthorized_rental_fine(alert_id, fine_amount=request.fine_amount)
    if not res:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found.")
    background_tasks.add_task(
        webhooks.dispatch_event,
        "sublet.fee_assessed",
        res,
    )
    return res


# Sublet Requests Endpoints
@app.post("/sublets", response_model=SubletResponse, status_code=201)
def create_sublet_request_route(
    request: SubletCreateRequest,
    background_tasks: BackgroundTasks,
):
    """Submit a new sublet authorization request."""
    unit_id = request.unit_id
    if not unit_id:
        tenant_sum = db_utils.get_tenant(request.tenant_id)
        if tenant_sum and tenant_sum.get("unit_id"):
            unit_id = tenant_sum["unit_id"]
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Tenant '{request.tenant_id}' has no assigned unit.",
            )

    created = sublets.create_sublet_request(
        tenant_id=request.tenant_id,
        unit_id=unit_id,
        subtenant_name=request.subtenant_name,
        subtenant_email=request.subtenant_email,
        subtenant_phone=request.subtenant_phone,
        start_date=request.start_date,
        end_date=request.end_date,
        sublet_type=request.sublet_type,
        monthly_rent=request.monthly_rent,
        administrative_fee=request.administrative_fee,
        reason=request.reason,
        notes=request.notes,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "sublet.requested",
        {
            "sublet_id": created["id"],
            "tenant_id": created["tenant_id"],
            "unit_id": created["unit_id"],
            "subtenant_name": created["subtenant_name"],
            "sublet_type": created["sublet_type"],
            "start_date": created["start_date"],
            "end_date": created["end_date"],
        },
    )
    return SubletResponse(
        sublet=SubletItem(**created),
        message="Sublet request submitted successfully.",
    )


@app.get("/sublets", response_model=SubletListResponse)
def list_sublets_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    sublet_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List sublet requests with optional filtering."""
    results = sublets.list_sublet_requests(
        tenant_id=tenant_id,
        unit_id=unit_id,
        status=status,
        sublet_type=sublet_type,
        limit=limit,
        offset=offset,
    )
    return SubletListResponse(
        sublets=[SubletItem(**r) for r in results],
        count=len(results),
    )


@app.get("/sublets/{sublet_id}", response_model=SubletResponse)
def get_sublet_request_route(sublet_id: str):
    """Retrieve details of a single sublet request."""
    sub = sublets.get_sublet_request(sublet_id)
    if not sub:
        raise HTTPException(status_code=404, detail=f"Sublet request '{sublet_id}' not found.")
    return SubletResponse(sublet=SubletItem(**sub))


@app.patch("/sublets/{sublet_id}", response_model=SubletResponse)
def update_sublet_request_route(
    sublet_id: str,
    request: SubletUpdateRequest,
):
    """Update fields on an existing sublet request."""
    updates = request.model_dump(exclude_unset=True)
    updated = sublets.update_sublet_request(sublet_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Sublet request '{sublet_id}' not found.")
    return SubletResponse(
        sublet=SubletItem(**updated),
        message="Sublet request updated successfully.",
    )


@app.post("/sublets/{sublet_id}/approve", response_model=SubletResponse)
def approve_sublet_request_route(
    sublet_id: str,
    request: SubletApproveRequest,
    background_tasks: BackgroundTasks,
):
    """Approve a sublet request, post review fee to ledger, and auto-register occupant."""
    approved = sublets.approve_sublet_request(
        sublet_id=sublet_id,
        reviewed_by=request.reviewed_by,
        assess_fee=request.assess_fee,
        fee_amount=request.fee_amount,
        notes=request.notes,
        auto_register_occupant=request.auto_register_occupant,
    )
    if not approved:
        raise HTTPException(status_code=404, detail=f"Sublet request '{sublet_id}' not found.")
    background_tasks.add_task(
        webhooks.dispatch_event,
        "sublet.approved",
        {
            "sublet_id": sublet_id,
            "tenant_id": approved["tenant_id"],
            "unit_id": approved["unit_id"],
            "reviewed_by": request.reviewed_by,
            "fee_assessed": request.assess_fee,
        },
    )
    return SubletResponse(
        sublet=SubletItem(**approved),
        message="Sublet request approved successfully.",
    )


@app.post("/sublets/{sublet_id}/reject", response_model=SubletResponse)
def reject_sublet_request_route(
    sublet_id: str,
    request: SubletRejectRequest,
    background_tasks: BackgroundTasks,
):
    """Reject a sublet request with recorded reason."""
    rejected = sublets.reject_sublet_request(
        sublet_id=sublet_id,
        reason=request.reason,
        reviewed_by=request.reviewed_by,
    )
    if not rejected:
        raise HTTPException(status_code=404, detail=f"Sublet request '{sublet_id}' not found.")
    background_tasks.add_task(
        webhooks.dispatch_event,
        "sublet.rejected",
        {
            "sublet_id": sublet_id,
            "tenant_id": rejected["tenant_id"],
            "unit_id": rejected["unit_id"],
            "reason": request.reason,
            "reviewed_by": request.reviewed_by,
        },
    )
    return SubletResponse(
        sublet=SubletItem(**rejected),
        message="Sublet request rejected.",
    )


@app.post("/sublets/{sublet_id}/assess-fee", status_code=200)
def assess_sublet_fee_route(
    sublet_id: str,
    request: SubletFeeRequest,
    background_tasks: BackgroundTasks,
):
    """Assess and post administrative sublet review fee directly to rent ledger."""
    res = sublets.assess_sublet_fee(sublet_id, fee_amount=request.fee_amount)
    if not res:
        raise HTTPException(status_code=404, detail=f"Sublet request '{sublet_id}' not found.")
    background_tasks.add_task(
        webhooks.dispatch_event,
        "sublet.fee_assessed",
        res,
    )
    return res


# Unit & Tenant Sublet Summaries & Occupancy
@app.get("/units/{unit_id}/occupancy", response_model=UnitOccupancyResponse)
def get_unit_occupancy_route(unit_id: str):
    """Calculate unit maximum occupancy limits and current registered load."""
    calc = sublets.calculate_unit_occupancy(unit_id)
    return UnitOccupancyResponse(**calc)


@app.get("/units/{unit_id}/sublet/summary", response_model=UnitSubletSummaryResponse)
def get_unit_sublet_summary_route(unit_id: str):
    """Retrieve comprehensive subletting, occupancy, and alert summary for a unit."""
    summary = sublets.get_unit_sublet_summary(unit_id)
    active_sub = SubletItem(**summary["active_sublet"]) if summary.get("active_sublet") else None
    return UnitSubletSummaryResponse(
        unit_id=unit_id,
        occupancy=UnitOccupancyResponse(**summary["occupancy"]),
        active_sublet=active_sub,
        total_sublet_requests=summary["total_sublet_requests"],
        sublets=[SubletItem(**s) for s in summary.get("sublets", [])],
        registered_occupants=[OccupantItem(**o) for o in summary.get("registered_occupants", [])],
        rental_alerts=[UnauthorizedRentalItem(**a) for a in summary.get("rental_alerts", [])],
    )


@app.get("/tenants/{tenant_id}/sublet/summary", response_model=TenantSubletSummaryResponse)
def get_tenant_sublet_summary_route(tenant_id: str):
    """Retrieve comprehensive subletting, occupant, and alert summary for a resident."""
    summary = sublets.get_tenant_sublet_summary(tenant_id)
    active_sub = SubletItem(**summary["active_sublet"]) if summary.get("active_sublet") else None
    return TenantSubletSummaryResponse(
        tenant_id=tenant_id,
        active_sublet=active_sub,
        total_sublet_requests=summary["total_sublet_requests"],
        sublets=[SubletItem(**s) for s in summary.get("sublets", [])],
        registered_occupants=[OccupantItem(**o) for o in summary.get("registered_occupants", [])],
        rental_alerts=[UnauthorizedRentalItem(**a) for a in summary.get("rental_alerts", [])],
    )


# 1-Click Session Actions
@app.post("/sessions/{session_id}/submit-sublet-request", status_code=201)
def session_submit_sublet_request_route(
    session_id: str,
    request: SessionSubmitSubletRequest,
    background_tasks: BackgroundTasks,
):
    """Submit a sublet request directly from active resident support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    unit_id = tenant.get("unit_id")
    if not unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Resident '{tenant['id']}' has no assigned unit for subletting.",
        )

    created = sublets.create_sublet_request(
        tenant_id=tenant["id"],
        unit_id=unit_id,
        subtenant_name=request.subtenant_name,
        subtenant_email=request.subtenant_email,
        subtenant_phone=request.subtenant_phone,
        start_date=request.start_date,
        end_date=request.end_date,
        sublet_type=request.sublet_type,
        monthly_rent=request.monthly_rent,
        reason=request.reason,
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "sublet.requested",
        {
            "session_id": session_id,
            "sublet_id": created["id"],
            "tenant_id": tenant["id"],
            "unit_id": unit_id,
            "subtenant_name": request.subtenant_name,
        },
    )
    return {
        "status": "submitted",
        "sublet": created,
        "message": f"Sublet request for {request.subtenant_name} submitted successfully.",
    }


@app.post("/sessions/{session_id}/report-unauthorized-rental", status_code=201)
def session_report_unauthorized_rental_route(
    session_id: str,
    request: SessionReportRentalRequest,
    background_tasks: BackgroundTasks,
):
    """Report an unauthorized short-term rental listing from active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    unit_id = tenant.get("unit_id")
    if not unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Resident '{tenant['id']}' has no assigned unit for rental reporting.",
        )

    created = sublets.report_unauthorized_rental(
        unit_id=unit_id,
        tenant_id=tenant["id"],
        evidence_summary=request.evidence_summary,
        platform=request.platform,
        listing_url=request.listing_url,
        reported_by=f"Resident Session {session_id}",
    )
    background_tasks.add_task(
        webhooks.dispatch_event,
        "sublet.violation_detected",
        {
            "session_id": session_id,
            "alert_id": created["id"],
            "tenant_id": tenant["id"],
            "unit_id": unit_id,
            "platform": request.platform,
        },
    )
    return {
        "status": "reported",
        "alert": created,
        "message": "Unauthorized rental report logged for management review.",
    }



# --- Preventative Maintenance & Compliance Routes (v0.53.0) ---


@app.get("/pm/metrics", response_model=PMMetricsResponse)
def get_pm_metrics_route():
    """Retrieve portfolio preventative maintenance & safety compliance KPIs."""
    metrics = preventative_maintenance.get_pm_metrics_summary()
    return PMMetricsResponse(**metrics)


@app.post("/pm/schedules", response_model=PMScheduleResponse, status_code=201)
def create_pm_schedule_route(request: PMScheduleCreateRequest):
    """Create a recurring preventative maintenance schedule."""
    created = preventative_maintenance.create_pm_schedule(
        title=request.title,
        category=request.category,
        frequency=request.frequency,
        next_run_date=request.next_run_date,
        building_name=request.building_name,
        description=request.description,
        assigned_vendor=request.assigned_vendor,
        estimated_duration_minutes=request.estimated_duration_minutes,
        notice_hours_required=request.notice_hours_required,
        is_active=request.is_active,
    )
    return PMScheduleResponse(schedule=PMScheduleItem(**created))


@app.get("/pm/schedules", response_model=PMScheduleListResponse)
def list_pm_schedules_route(
    category: str | None = None,
    frequency: str | None = None,
    is_active: bool | None = None,
):
    """List preventative maintenance schedules with optional filtering."""
    results = preventative_maintenance.list_pm_schedules(
        category=category,
        frequency=frequency,
        is_active=is_active,
    )
    return PMScheduleListResponse(
        schedules=[PMScheduleItem(**s) for s in results],
        total=len(results),
    )


@app.get("/pm/schedules/{schedule_id}", response_model=PMScheduleResponse)
def get_pm_schedule_route(schedule_id: str):
    """Retrieve a preventative maintenance schedule by ID."""
    sched = preventative_maintenance.get_pm_schedule(schedule_id)
    if not sched:
        raise HTTPException(status_code=404, detail=f"PM schedule not found: {schedule_id}")
    return PMScheduleResponse(schedule=PMScheduleItem(**sched))


@app.patch("/pm/schedules/{schedule_id}", response_model=PMScheduleResponse)
def update_pm_schedule_route(schedule_id: str, request: PMScheduleUpdateRequest):
    """Update fields on an existing preventative maintenance schedule."""
    updates = request.model_dump(exclude_unset=True)
    updated = preventative_maintenance.update_pm_schedule(schedule_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail=f"PM schedule not found: {schedule_id}")
    return PMScheduleResponse(schedule=PMScheduleItem(**updated))


@app.post("/pm/tasks", response_model=PMTaskResponse, status_code=201)
def create_pm_task_route(request: PMTaskCreateRequest):
    """Schedule a preventative maintenance task for a unit."""
    try:
        created = preventative_maintenance.create_pm_task(
            schedule_id=request.schedule_id,
            unit_id=request.unit_id,
            scheduled_date=request.scheduled_date,
            tenant_id=request.tenant_id,
            category=request.category,
            assigned_technician=request.assigned_technician,
            inspection_notes=request.inspection_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return PMTaskResponse(task=PMTaskItem(**created))


@app.get("/pm/tasks", response_model=PMTaskListResponse)
def list_pm_tasks_route(  # noqa: PLR0913, PLR0917
    unit_id: str | None = None,
    tenant_id: str | None = None,
    schedule_id: str | None = None,
    status: str | None = None,
    category: str | None = None,
):
    """List preventative maintenance tasks with optional filters."""
    results = preventative_maintenance.list_pm_tasks(
        unit_id=unit_id,
        tenant_id=tenant_id,
        schedule_id=schedule_id,
        status=status,
        category=category,
    )
    return PMTaskListResponse(
        tasks=[PMTaskItem(**t) for t in results],
        total=len(results),
    )


@app.get("/pm/tasks/{task_id}", response_model=PMTaskResponse)
def get_pm_task_route(task_id: str):
    """Retrieve a preventative maintenance task by ID."""
    task = preventative_maintenance.get_pm_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"PM task not found: {task_id}")
    return PMTaskResponse(task=PMTaskItem(**task))


@app.patch("/pm/tasks/{task_id}", response_model=PMTaskResponse)
def update_pm_task_route(task_id: str, request: PMTaskUpdateRequest):
    """Update fields on an existing preventative maintenance task."""
    updates = request.model_dump(exclude_unset=True)
    updated = preventative_maintenance.update_pm_task(task_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail=f"PM task not found: {task_id}")
    return PMTaskResponse(task=PMTaskItem(**updated))


@app.post("/pm/tasks/{task_id}/entry-notice", response_model=PMTaskResponse)
def send_pm_entry_notice_route(task_id: str, request: PMEntryNoticeRequest):
    """Issue a formal Notice of Entry for a preventative maintenance task."""
    updated = preventative_maintenance.send_pm_entry_notice(
        task_id=task_id,
        notice_notes=request.notice_notes,
        consent_status=request.consent_status,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"PM task not found: {task_id}")
    return PMTaskResponse(task=PMTaskItem(**updated))


@app.post("/pm/tasks/{task_id}/complete", response_model=PMTaskResponse)
def complete_pm_task_route(task_id: str, request: PMTaskCompleteRequest):
    """Complete a preventative maintenance task as passed or failed."""
    updated = preventative_maintenance.complete_pm_task(
        task_id=task_id,
        passed=request.passed,
        inspection_notes=request.inspection_notes,
        auto_create_work_order=request.auto_create_work_order,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"PM task not found: {task_id}")
    return PMTaskResponse(task=PMTaskItem(**updated))


@app.get("/units/{unit_id}/pm/summary", response_model=PMComplianceSummaryResponse)
def get_unit_pm_summary_route(unit_id: str):
    """Retrieve preventative maintenance compliance summary for a unit."""
    summary = preventative_maintenance.get_unit_pm_summary(unit_id)
    next_task = (
        PMTaskItem(**summary["next_scheduled_task"])
        if summary.get("next_scheduled_task")
        else None
    )
    return PMComplianceSummaryResponse(
        unit_id=unit_id,
        compliance_status=summary["compliance_status"],
        total_tasks=summary["total_tasks"],
        overdue_count=summary["overdue_count"],
        passed_count=summary["passed_count"],
        failed_count=summary["failed_count"],
        next_scheduled_task=next_task,
        tasks=[PMTaskItem(**t) for t in summary.get("tasks", [])],
    )


@app.get("/tenants/{tenant_id}/pm/summary", response_model=PMComplianceSummaryResponse)
def get_tenant_pm_summary_route(tenant_id: str):
    """Retrieve preventative maintenance compliance summary for a resident."""
    summary = preventative_maintenance.get_tenant_pm_summary(tenant_id)
    next_task = (
        PMTaskItem(**summary["next_scheduled_task"])
        if summary.get("next_scheduled_task")
        else None
    )
    return PMComplianceSummaryResponse(
        tenant_id=tenant_id,
        compliance_status=summary["compliance_status"],
        total_tasks=summary["total_tasks"],
        overdue_count=summary["overdue_count"],
        passed_count=summary["passed_count"],
        failed_count=summary["failed_count"],
        next_scheduled_task=next_task,
        tasks=[PMTaskItem(**t) for t in summary.get("tasks", [])],
    )


@app.post("/sessions/{session_id}/send-pm-entry-notice", response_model=PMTaskResponse)
def session_send_pm_entry_notice_route(
    session_id: str,
    request: SessionSendPMEntryNoticeRequest,
):
    """1-click Notice of Entry dispatch directly from an active resident support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )

    updated = preventative_maintenance.send_pm_entry_notice(
        task_id=request.task_id,
        notice_notes=request.notice_notes,
        consent_status=request.consent_status,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"PM task not found: {request.task_id}")
    return PMTaskResponse(task=PMTaskItem(**updated))


@app.post("/sessions/{session_id}/schedule-pm-task", response_model=PMTaskResponse, status_code=201)
def session_schedule_pm_task_route(
    session_id: str,
    request: SessionSchedulePMTaskRequest,
):
    """1-click preventative maintenance task scheduling directly from a support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    unit_id = tenant.get("unit_id")
    if not unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Resident '{tenant['id']}' has no assigned unit for PM scheduling.",
        )

    try:
        created = preventative_maintenance.create_pm_task(
            schedule_id=request.schedule_id,
            unit_id=unit_id,
            tenant_id=tenant["id"],
            scheduled_date=request.scheduled_date,
            assigned_technician=request.assigned_technician,
            inspection_notes=request.inspection_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return PMTaskResponse(task=PMTaskItem(**created))


# --- Security Deposit Escrow, Deductions & Dispute Routes (v0.54.0) ---


@app.get("/deposits/metrics", response_model=DepositMetricsResponse)
def get_deposit_metrics_route():
    """Portfolio-wide security deposit escrow and statutory compliance metrics."""
    metrics = security_deposits.get_deposit_metrics_summary()
    return DepositMetricsResponse(**metrics)


@app.get("/deposits/disputes", response_model=DepositDisputeListResponse)
def list_deposit_disputes_route(
    deposit_id: str | None = None,
    status: str | None = None,
):
    """List security deposit disputes with optional filters."""
    results = security_deposits.list_disputes(deposit_id=deposit_id, status=status)
    return DepositDisputeListResponse(
        disputes=[DepositDisputeItem(**d) for d in results],
        total=len(results),
    )


@app.post("/deposits", response_model=SecurityDepositItem, status_code=201)
def create_deposit_route(request: SecurityDepositCreateRequest):
    """Create a new security deposit escrow record."""
    try:
        created = security_deposits.create_deposit(
            unit_id=request.unit_id,
            principal_amount=request.principal_amount,
            tenant_id=request.tenant_id,
            deposit_type=request.deposit_type,
            accrued_interest=request.accrued_interest,
            escrow_account_ref=request.escrow_account_ref,
            received_date=request.received_date,
            move_out_date=request.move_out_date,
            statutory_deadline_date=request.statutory_deadline_date,
            forwarding_address=request.forwarding_address,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return SecurityDepositItem(**created)


@app.get("/deposits", response_model=SecurityDepositListResponse)
def list_deposits_route(
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    deposit_type: str | None = None,
):
    """List security deposits with optional unit, tenant, status, or type filters."""
    results = security_deposits.list_deposits(
        unit_id=unit_id,
        tenant_id=tenant_id,
        status=status,
        deposit_type=deposit_type,
    )
    return SecurityDepositListResponse(
        deposits=[SecurityDepositItem(**d) for d in results],
        total=len(results),
    )


@app.get("/deposits/{deposit_id}", response_model=SecurityDepositItem)
def get_deposit_route(deposit_id: str):
    """Retrieve a single security deposit with deductions and disputes."""
    dep = security_deposits.get_deposit(deposit_id)
    if not dep:
        raise HTTPException(status_code=404, detail=f"Security deposit not found: {deposit_id}")
    return SecurityDepositItem(**dep)


@app.patch("/deposits/{deposit_id}", response_model=SecurityDepositItem)
def update_deposit_route(deposit_id: str, request: SecurityDepositUpdateRequest):
    """Update mutable metadata on a security deposit."""
    updates = request.model_dump(exclude_none=True)
    try:
        updated = security_deposits.update_deposit(deposit_id, updates)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Security deposit not found: {deposit_id}")
    return SecurityDepositItem(**updated)


@app.post(
    "/deposits/{deposit_id}/deductions",
    response_model=DepositDeductionItem,
    status_code=201,
)
def add_deposit_deduction_route(deposit_id: str, request: DepositDeductionCreateRequest):
    """Add an itemized move-out deduction to a security deposit."""
    try:
        ded = security_deposits.add_deduction(
            deposit_id=deposit_id,
            category=request.category,
            description=request.description,
            amount=request.amount,
            evidence_ref=request.evidence_ref,
            approved=request.approved,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return DepositDeductionItem(**ded)


@app.get("/deposits/{deposit_id}/deductions", response_model=DepositDeductionListResponse)
def list_deposit_deductions_route(deposit_id: str):
    """List all itemized deductions for a security deposit."""
    dep = security_deposits.get_deposit(deposit_id)
    if not dep:
        raise HTTPException(status_code=404, detail=f"Security deposit not found: {deposit_id}")
    deds = security_deposits.list_deductions(deposit_id)
    return DepositDeductionListResponse(
        deductions=[DepositDeductionItem(**d) for d in deds],
        total=len(deds),
    )


@app.delete("/deposits/deductions/{deduction_id}")
def delete_deposit_deduction_route(deduction_id: str):
    """Remove an itemized deduction by ID."""
    deleted = security_deposits.delete_deduction(deduction_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Deduction not found: {deduction_id}")
    return {"deleted": True, "deduction_id": deduction_id}


@app.post("/deposits/{deposit_id}/statement", response_model=SecurityDepositStatementResponse)
def issue_deposit_statement_route(deposit_id: str, request: DepositStatementRequest):
    """Issue a statutory itemized disposition statement for a security deposit."""
    result = security_deposits.issue_disposition_statement(
        deposit_id=deposit_id,
        move_out_date=request.move_out_date,
        forwarding_address=request.forwarding_address,
        notes=request.notes,
    )
    if not result:
        raise HTTPException(status_code=404, detail=f"Security deposit not found: {deposit_id}")
    return SecurityDepositStatementResponse(**result)


@app.post("/deposits/{deposit_id}/refund", response_model=SecurityDepositItem)
def issue_deposit_refund_route(deposit_id: str, request: DepositRefundRequest):
    """Record security deposit refund disbursement."""
    try:
        updated = security_deposits.issue_refund(
            deposit_id=deposit_id,
            refund_method=request.refund_method,
            forwarding_address=request.forwarding_address,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Security deposit not found: {deposit_id}")
    return SecurityDepositItem(**updated)


@app.post("/deposits/{deposit_id}/disputes", response_model=DepositDisputeItem, status_code=201)
def open_deposit_dispute_route(deposit_id: str, request: DepositDisputeCreateRequest):
    """Open a resident dispute against security deposit deductions."""
    try:
        dispute = security_deposits.open_dispute(
            deposit_id=deposit_id,
            disputed_amount=request.disputed_amount,
            reason=request.reason,
            tenant_id=request.tenant_id,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return DepositDisputeItem(**dispute)




@app.post("/deposits/disputes/{dispute_id}/resolve", response_model=DepositDisputeItem)
def resolve_deposit_dispute_route(dispute_id: str, request: DepositDisputeResolveRequest):
    """Resolve an open security deposit dispute."""
    try:
        resolved = security_deposits.resolve_dispute(
            dispute_id=dispute_id,
            status=request.status,
            resolution_notes=request.resolution_notes,
            adjusted_refund_amount=request.adjusted_refund_amount,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not resolved:
        raise HTTPException(status_code=404, detail=f"Deposit dispute not found: {dispute_id}")
    return DepositDisputeItem(**resolved)


@app.get("/units/{unit_id}/deposits/summary", response_model=DepositEntitySummaryResponse)
def get_unit_deposit_summary_route(unit_id: str):
    """Retrieve security deposit escrow summary for a unit."""
    summary = security_deposits.get_unit_deposit_summary(unit_id)
    return DepositEntitySummaryResponse(**summary)


@app.get("/tenants/{tenant_id}/deposits/summary", response_model=DepositEntitySummaryResponse)
def get_tenant_deposit_summary_route(tenant_id: str):
    """Retrieve security deposit escrow summary for a resident."""
    summary = security_deposits.get_tenant_deposit_summary(tenant_id)
    return DepositEntitySummaryResponse(**summary)


@app.post(
    "/sessions/{session_id}/deposits/add-deduction",
    response_model=DepositDeductionItem,
    status_code=201,
)
def session_add_deposit_deduction_route(
    session_id: str,
    request: SessionAddDepositDeductionRequest,
):
    """1-click itemized deposit deduction directly from an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    try:
        ded = security_deposits.add_deduction(
            deposit_id=request.deposit_id,
            category=request.category,
            description=request.description,
            amount=request.amount,
            evidence_ref=request.evidence_ref,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return DepositDeductionItem(**ded)


@app.post(
    "/sessions/{session_id}/deposits/open-dispute",
    response_model=DepositDisputeItem,
    status_code=201,
)
def session_open_deposit_dispute_route(
    session_id: str,
    request: SessionOpenDepositDisputeRequest,
):
    """1-click resident deposit dispute filing directly from an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to any verified resident profile.",
        )
    tenant = context["tenant"]
    try:
        dispute = security_deposits.open_dispute(
            deposit_id=request.deposit_id,
            disputed_amount=request.disputed_amount,
            reason=request.reason,
            tenant_id=tenant["id"],
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return DepositDisputeItem(**dispute)


# --- Prospective Leasing CRM, Tours & Rental Applications Routes (v0.55.0) ---


@app.get("/leasing/metrics", response_model=LeasingMetricsResponse)
def get_leasing_metrics_route():
    """Portfolio-wide leasing funnel and applicant screening KPIs."""
    return LeasingMetricsResponse(**leasing_crm.get_leasing_metrics_summary())


@app.post("/leasing/prospects", response_model=LeasingProspectItem, status_code=201)
def create_leasing_prospect_route(request: LeasingProspectCreateRequest):
    """Create a new prospective renter lead."""
    try:
        created = leasing_crm.create_prospect(
            full_name=request.full_name,
            email=request.email,
            phone=request.phone,
            lead_source=request.lead_source,
            desired_unit_id=request.desired_unit_id,
            desired_bedrooms=request.desired_bedrooms,
            max_budget=request.max_budget,
            target_move_in_date=request.target_move_in_date,
            assigned_agent=request.assigned_agent,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return LeasingProspectItem(**created)


@app.get("/leasing/prospects", response_model=LeasingProspectListResponse)
def list_leasing_prospects_route(
    stage: str | None = None,
    lead_source: str | None = None,
    desired_unit_id: str | None = None,
):
    """List leasing prospects with optional stage, source, or unit filters."""
    rows = leasing_crm.list_prospects(
        stage=stage, lead_source=lead_source, desired_unit_id=desired_unit_id
    )
    return LeasingProspectListResponse(
        prospects=[LeasingProspectItem(**r) for r in rows], total=len(rows)
    )


@app.get("/leasing/prospects/{prospect_id}", response_model=LeasingProspectItem)
def get_leasing_prospect_route(prospect_id: str):
    """Retrieve a single leasing prospect by ID."""
    row = leasing_crm.get_prospect(prospect_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Prospect not found: {prospect_id}")
    return LeasingProspectItem(**row)


@app.patch("/leasing/prospects/{prospect_id}", response_model=LeasingProspectItem)
def update_leasing_prospect_route(prospect_id: str, request: LeasingProspectUpdateRequest):
    """Update mutable fields on a leasing prospect."""
    try:
        updated = leasing_crm.update_prospect(prospect_id, request.model_dump(exclude_none=True))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Prospect not found: {prospect_id}")
    return LeasingProspectItem(**updated)


@app.post("/leasing/tours", response_model=PropertyTourItem, status_code=201)
def schedule_leasing_tour_route(request: PropertyTourCreateRequest):
    """Schedule a unit tour for a prospective renter."""
    try:
        tour = leasing_crm.schedule_tour(
            prospect_id=request.prospect_id,
            unit_id=request.unit_id,
            scheduled_date=request.scheduled_date,
            scheduled_time=request.scheduled_time,
            tour_type=request.tour_type,
            leasing_agent=request.leasing_agent,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return PropertyTourItem(**tour)


@app.get("/leasing/tours", response_model=PropertyTourListResponse)
def list_leasing_tours_route(
    prospect_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
):
    """List scheduled and completed property tours."""
    rows = leasing_crm.list_tours(prospect_id=prospect_id, unit_id=unit_id, status=status)
    return PropertyTourListResponse(tours=[PropertyTourItem(**r) for r in rows], total=len(rows))


@app.post("/leasing/tours/{tour_id}/complete", response_model=PropertyTourItem)
def complete_leasing_tour_route(tour_id: str, request: PropertyTourCompleteRequest):
    """Mark a property tour completed or no-show with optional feedback."""
    try:
        updated = leasing_crm.complete_tour(
            tour_id,
            feedback_rating=request.feedback_rating,
            feedback_notes=request.feedback_notes,
            no_show=request.no_show,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Tour not found: {tour_id}")
    return PropertyTourItem(**updated)


@app.post("/leasing/tours/{tour_id}/cancel", response_model=PropertyTourItem)
def cancel_leasing_tour_route(tour_id: str):
    """Cancel a scheduled property tour."""
    updated = leasing_crm.cancel_tour(tour_id)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Tour not found: {tour_id}")
    return PropertyTourItem(**updated)


@app.post("/leasing/applications", response_model=RentalApplicationItem, status_code=201)
def submit_rental_application_route(request: RentalApplicationCreateRequest):
    """Submit a formal rental application for a prospect and unit."""
    try:
        created = leasing_crm.submit_application(
            prospect_id=request.prospect_id,
            unit_id=request.unit_id,
            monthly_income=request.monthly_income,
            target_rent=request.target_rent,
            credit_score=request.credit_score,
            desired_move_in_date=request.desired_move_in_date,
            lease_term_months=request.lease_term_months,
            application_fee=request.application_fee,
            fee_paid=request.fee_paid,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return RentalApplicationItem(**created)


@app.get("/leasing/applications", response_model=RentalApplicationListResponse)
def list_rental_applications_route(
    prospect_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
):
    """List rental applications with optional prospect, unit, or status filters."""
    rows = leasing_crm.list_applications(prospect_id=prospect_id, unit_id=unit_id, status=status)
    return RentalApplicationListResponse(
        applications=[RentalApplicationItem(**r) for r in rows], total=len(rows)
    )


@app.get("/leasing/applications/{application_id}", response_model=RentalApplicationItem)
def get_rental_application_route(application_id: str):
    """Retrieve a single rental application by ID."""
    row = leasing_crm.get_application(application_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Application not found: {application_id}")
    return RentalApplicationItem(**row)


@app.post("/leasing/applications/{application_id}/screen", response_model=RentalApplicationItem)
def screen_rental_application_route(
    application_id: str, request: RentalApplicationScreenRequest
):
    """Record credit/background screening and compute automated recommendation."""
    try:
        updated = leasing_crm.screen_application(
            application_id,
            credit_score=request.credit_score,
            background_status=request.background_status,
            eviction_history_clear=request.eviction_history_clear,
            decision_notes=request.decision_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Application not found: {application_id}")
    return RentalApplicationItem(**updated)


@app.post("/leasing/applications/{application_id}/decision", response_model=RentalApplicationItem)
def decide_rental_application_route(
    application_id: str, request: RentalApplicationDecisionRequest
):
    """Approve, conditionally approve, deny, or withdraw a rental application."""
    try:
        updated = leasing_crm.decide_application(
            application_id,
            request.decision,
            decision_notes=request.decision_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Application not found: {application_id}")
    return RentalApplicationItem(**updated)


@app.get("/units/{unit_id}/leasing/summary", response_model=UnitLeasingSummaryResponse)
def get_unit_leasing_summary_route(unit_id: str):
    """Retrieve leasing demand, tours, and applications summary for a unit."""
    return UnitLeasingSummaryResponse(**leasing_crm.get_unit_leasing_summary(unit_id))


@app.post(
    "/sessions/{session_id}/leasing/schedule-tour",
    response_model=PropertyTourItem,
    status_code=201,
)
def session_schedule_tour_route(session_id: str, request: SessionScheduleTourRequest):
    """1-click unit tour scheduling directly from an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant") or not context["tenant"].get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to a resident with an assigned unit.",
        )
    unit_id = str(context["tenant"]["unit_id"])
    try:
        tour = leasing_crm.schedule_tour(
            prospect_id=request.prospect_id,
            unit_id=unit_id,
            scheduled_date=request.scheduled_date,
            scheduled_time=request.scheduled_time,
            tour_type=request.tour_type,
            leasing_agent=request.leasing_agent,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return PropertyTourItem(**tour)


@app.post(
    "/sessions/{session_id}/leasing/submit-application",
    response_model=RentalApplicationItem,
    status_code=201,
)
def session_submit_application_route(session_id: str, request: SessionSubmitApplicationRequest):
    """1-click rental application submission directly from an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant") or not context["tenant"].get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to a resident with an assigned unit.",
        )
    unit_id = str(context["tenant"]["unit_id"])
    try:
        created = leasing_crm.submit_application(
            prospect_id=request.prospect_id,
            unit_id=unit_id,
            monthly_income=request.monthly_income,
            credit_score=request.credit_score,
            desired_move_in_date=request.desired_move_in_date,
            lease_term_months=request.lease_term_months,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return RentalApplicationItem(**created)


# --- Property Owner Portals, Statements & CapEx Approvals Routes (v0.56.0) ---


@app.get("/owners/metrics", response_model=OwnerPortalMetricsResponse)
def get_owner_portal_metrics_route():
    """Portfolio-wide owner reserves, disbursements, and CapEx approval KPIs."""
    return OwnerPortalMetricsResponse(**owner_portal.get_owner_portal_metrics_summary())


@app.get("/owners/statements", response_model=OwnerStatementListResponse)
def list_owner_statements_route(owner_id: str | None = None, status: str | None = None):
    """List owner monthly disbursement statements with optional filters."""
    rows = owner_portal.list_owner_statements(owner_id=owner_id, status=status)
    return OwnerStatementListResponse(
        statements=[OwnerStatementItem(**r) for r in rows], total=len(rows)
    )


@app.get("/owners/statements/{statement_id}", response_model=OwnerStatementDetailResponse)
def get_owner_statement_route(statement_id: str):
    """Retrieve a single owner financial statement with rendered Markdown."""
    stmt = owner_portal.get_owner_statement(statement_id)
    if not stmt:
        raise HTTPException(status_code=404, detail=f"Owner statement not found: {statement_id}")
    return OwnerStatementDetailResponse(**stmt)


@app.post("/owners/statements/{statement_id}/disburse", response_model=OwnerStatementItem)
def disburse_owner_statement_route(statement_id: str, request: OwnerStatementDisburseRequest):
    """Mark an owner statement disbursed and credit reserve contribution."""
    updated = owner_portal.disburse_owner_statement(statement_id, notes=request.notes)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Owner statement not found: {statement_id}")
    return OwnerStatementItem(**updated)


@app.get("/owners/approvals", response_model=OwnerApprovalListResponse)
def list_owner_approvals_route(
    owner_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
):
    """List CapEx and major repair owner approval requests."""
    rows = owner_portal.list_approval_requests(owner_id=owner_id, unit_id=unit_id, status=status)
    return OwnerApprovalListResponse(
        approvals=[OwnerApprovalItem(**r) for r in rows], total=len(rows)
    )


@app.post("/owners/approvals/{approval_id}/decision", response_model=OwnerApprovalItem)
def decide_owner_approval_route(approval_id: str, request: OwnerApprovalDecisionRequest):
    """Approve, reject, or request more info on a CapEx owner approval request."""
    try:
        updated = owner_portal.decide_approval_request(
            approval_id,
            request.decision,
            owner_decision_notes=request.owner_decision_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Approval request not found: {approval_id}")
    return OwnerApprovalItem(**updated)


@app.post("/owners", response_model=PropertyOwnerItem, status_code=201)
def create_property_owner_route(request: PropertyOwnerCreateRequest):
    """Create a new property owner / holding entity profile."""
    try:
        created = owner_portal.create_owner(
            full_name=request.full_name,
            email=request.email,
            phone=request.phone,
            entity_name=request.entity_name,
            management_fee_pct=request.management_fee_pct,
            reserve_balance=request.reserve_balance,
            reserve_target=request.reserve_target,
            disbursement_method=request.disbursement_method,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return PropertyOwnerItem(**created)


@app.get("/owners", response_model=PropertyOwnerListResponse)
def list_property_owners_route(status: str | None = None):
    """List property owners with optional status filter."""
    rows = owner_portal.list_owners(status=status)
    return PropertyOwnerListResponse(
        owners=[PropertyOwnerItem(**r) for r in rows], total=len(rows)
    )


@app.get("/owners/{owner_id}", response_model=PropertyOwnerItem)
def get_property_owner_route(owner_id: str):
    """Retrieve a single property owner profile."""
    row = owner_portal.get_owner(owner_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Owner not found: {owner_id}")
    return PropertyOwnerItem(**row)


@app.patch("/owners/{owner_id}", response_model=PropertyOwnerItem)
def update_property_owner_route(owner_id: str, request: PropertyOwnerUpdateRequest):
    """Update mutable metadata on a property owner profile."""
    try:
        updated = owner_portal.update_owner(owner_id, request.model_dump(exclude_none=True))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Owner not found: {owner_id}")
    return PropertyOwnerItem(**updated)


@app.get("/owners/{owner_id}/summary", response_model=OwnerPortfolioSummaryResponse)
def get_owner_portfolio_summary_route(owner_id: str):
    """Retrieve statements, reserves, and pending CapEx summary for an owner."""
    summary = owner_portal.get_owner_summary(owner_id)
    if not summary:
        raise HTTPException(status_code=404, detail=f"Owner not found: {owner_id}")
    return OwnerPortfolioSummaryResponse(**summary)


@app.post(
    "/owners/{owner_id}/statements",
    response_model=OwnerStatementDetailResponse,
    status_code=201,
)
def generate_owner_statement_route(owner_id: str, request: OwnerStatementCreateRequest):
    """Generate a monthly financial disbursement statement for an owner."""
    try:
        created = owner_portal.generate_owner_statement(
            owner_id=owner_id,
            period_month=request.period_month,
            gross_rent_collected=request.gross_rent_collected,
            other_income=request.other_income,
            operating_expenses=request.operating_expenses,
            reserve_contribution=request.reserve_contribution,
            notes=request.notes,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return OwnerStatementDetailResponse(**created)


@app.post("/owners/{owner_id}/approvals", response_model=OwnerApprovalItem, status_code=201)
def create_owner_approval_route(owner_id: str, request: OwnerApprovalCreateRequest):
    """Submit a CapEx or major repair approval request to an owner."""
    try:
        created = owner_portal.create_approval_request(
            owner_id=owner_id,
            title=request.title,
            estimated_cost=request.estimated_cost,
            unit_id=request.unit_id,
            category=request.category,
            description=request.description,
            vendor_name=request.vendor_name,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return OwnerApprovalItem(**created)


@app.get(
    "/units/{unit_id}/owner-approvals/summary",
    response_model=UnitOwnerApprovalsSummaryResponse,
)
def get_unit_owner_approvals_summary_route(unit_id: str):
    """Retrieve unit-level owner CapEx/major repair approval summary."""
    return UnitOwnerApprovalsSummaryResponse(
        **owner_portal.get_unit_owner_approvals_summary(unit_id)
    )


@app.post(
    "/sessions/{session_id}/owners/request-approval",
    response_model=OwnerApprovalItem,
    status_code=201,
)
def session_request_owner_approval_route(
    session_id: str, request: SessionRequestOwnerApprovalRequest
):
    """1-click CapEx / major repair owner approval escalation from an active session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant") or not context["tenant"].get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to a resident with an assigned unit.",
        )
    unit_id = str(context["tenant"]["unit_id"])
    try:
        created = owner_portal.create_approval_request(
            owner_id=request.owner_id,
            title=request.title,
            estimated_cost=request.estimated_cost,
            unit_id=unit_id,
            category=request.category,
            description=request.description,
            vendor_name=request.vendor_name,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return OwnerApprovalItem(**created)


# --- Eviction Compliance, Legal Notices & Payment Plan Routes (v0.57.0) ---


@app.get("/evictions/metrics", response_model=EvictionMetricsResponse)
def get_eviction_metrics_route():
    """Portfolio-wide eviction compliance and payment plan workout KPIs."""
    return EvictionMetricsResponse(**evictions.get_eviction_metrics_summary())


@app.post("/evictions/cases", response_model=EvictionCaseItem, status_code=201)
def create_eviction_case_route(request: EvictionCaseCreateRequest):
    """Serve a statutory legal notice and open an eviction compliance case."""
    try:
        created = evictions.create_eviction_case(
            unit_id=request.unit_id,
            tenant_id=request.tenant_id,
            reason=request.reason,
            notice_type=request.notice_type,
            delivery_method=request.delivery_method,
            arrears_amount=request.arrears_amount,
            notice_served_date=request.notice_served_date,
            cure_deadline_date=request.cure_deadline_date,
            cure_days=request.cure_days,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return EvictionCaseItem(**created)


@app.get("/evictions/cases", response_model=EvictionCaseListResponse)
def list_eviction_cases_route(
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    notice_type: str | None = None,
):
    """List eviction compliance cases with optional filters."""
    rows = evictions.list_eviction_cases(
        tenant_id=tenant_id, unit_id=unit_id, status=status, notice_type=notice_type
    )
    return EvictionCaseListResponse(cases=[EvictionCaseItem(**r) for r in rows], total=len(rows))


@app.get("/evictions/cases/{case_id}", response_model=EvictionCaseItem)
def get_eviction_case_route(case_id: str):
    """Retrieve a single eviction compliance case."""
    row = evictions.get_eviction_case(case_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Eviction case not found: {case_id}")
    return EvictionCaseItem(**row)


@app.patch("/evictions/cases/{case_id}", response_model=EvictionCaseItem)
def update_eviction_case_route(case_id: str, request: EvictionCaseUpdateRequest):
    """Update mutable metadata on an eviction compliance case."""
    try:
        updated = evictions.update_eviction_case(case_id, request.model_dump(exclude_none=True))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Eviction case not found: {case_id}")
    return EvictionCaseItem(**updated)


@app.post("/evictions/cases/{case_id}/file-court", response_model=EvictionCaseItem)
def record_court_filing_route(case_id: str, request: CourtFilingRequest):
    """Record court filing number, hearing date, and attorney details."""
    try:
        updated = evictions.record_court_filing(
            case_id,
            court_case_number=request.court_case_number,
            court_name=request.court_name,
            filing_date=request.filing_date,
            hearing_date=request.hearing_date,
            attorney_name=request.attorney_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Eviction case not found: {case_id}")
    return EvictionCaseItem(**updated)


@app.post("/evictions/cases/{case_id}/close", response_model=EvictionCaseItem)
def close_eviction_case_route(case_id: str, request: EvictionCaseCloseRequest):
    """Close an eviction compliance case as cured/dismissed or evicted/closed."""
    try:
        updated = evictions.close_eviction_case(
            case_id, status=request.status, resolution_notes=request.resolution_notes
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Eviction case not found: {case_id}")
    return EvictionCaseItem(**updated)


@app.post("/evictions/payment-plans", response_model=PaymentPlanItem, status_code=201)
def create_payment_plan_route(request: PaymentPlanCreateRequest):
    """Create a structured resident repayment plan workout."""
    try:
        created = evictions.create_payment_plan(
            tenant_id=request.tenant_id,
            unit_id=request.unit_id,
            total_arrears=request.total_arrears,
            installment_count=request.installment_count,
            next_due_date=request.next_due_date,
            case_id=request.case_id,
            notes=request.notes,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return PaymentPlanItem(**created)


@app.get("/evictions/payment-plans", response_model=PaymentPlanListResponse)
def list_payment_plans_route(
    tenant_id: str | None = None,
    unit_id: str | None = None,
    case_id: str | None = None,
    status: str | None = None,
):
    """List resident payment plan workouts with optional filters."""
    rows = evictions.list_payment_plans(
        tenant_id=tenant_id, unit_id=unit_id, case_id=case_id, status=status
    )
    return PaymentPlanListResponse(
        payment_plans=[PaymentPlanItem(**r) for r in rows], total=len(rows)
    )


@app.post(
    "/evictions/payment-plans/{plan_id}/installment",
    response_model=PaymentPlanItem,
)
def record_payment_plan_installment_route(
    plan_id: str, request: PaymentPlanInstallmentRequest
):
    """Record a payment plan installment (auto-cures linked case when paid in full)."""
    try:
        updated = evictions.record_plan_installment(
            plan_id,
            amount=request.amount,
            next_due_date=request.next_due_date,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Payment plan not found: {plan_id}")
    return PaymentPlanItem(**updated)


@app.post(
    "/evictions/payment-plans/{plan_id}/default",
    response_model=PaymentPlanItem,
)
def default_payment_plan_route(plan_id: str, request: PaymentPlanDefaultRequest):
    """Mark an active payment plan defaulted and reopen cure window on linked case."""
    updated = evictions.default_payment_plan(plan_id, notes=request.notes)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Payment plan not found: {plan_id}")
    return PaymentPlanItem(**updated)


@app.get("/tenants/{tenant_id}/evictions/summary", response_model=EvictionEntitySummaryResponse)
def get_tenant_eviction_summary_route(tenant_id: str):
    """Retrieve eviction cases and payment plan workout summary for a resident."""
    return EvictionEntitySummaryResponse(**evictions.get_tenant_eviction_summary(tenant_id))


@app.get("/units/{unit_id}/evictions/summary", response_model=EvictionEntitySummaryResponse)
def get_unit_eviction_summary_route(unit_id: str):
    """Retrieve eviction cases and payment plan workout summary for a unit."""
    return EvictionEntitySummaryResponse(**evictions.get_unit_eviction_summary(unit_id))


@app.post(
    "/sessions/{session_id}/evictions/serve-notice",
    response_model=EvictionCaseItem,
    status_code=201,
)
def session_serve_notice_route(session_id: str, request: SessionServeNoticeRequest):
    """1-click statutory notice issuance directly from an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant") or not context["tenant"].get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to a resident with an assigned unit.",
        )
    tenant = context["tenant"]
    try:
        created = evictions.create_eviction_case(
            unit_id=str(tenant["unit_id"]),
            tenant_id=str(tenant["id"]),
            reason=request.reason,
            notice_type=request.notice_type,
            delivery_method=request.delivery_method,
            arrears_amount=request.arrears_amount,
            cure_days=request.cure_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return EvictionCaseItem(**created)


@app.post(
    "/sessions/{session_id}/evictions/create-payment-plan",
    response_model=PaymentPlanItem,
    status_code=201,
)
def session_create_payment_plan_route(
    session_id: str, request: SessionCreatePaymentPlanRequest
):
    """1-click resident payment plan workout creation from an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant") or not context["tenant"].get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to a resident with an assigned unit.",
        )
    tenant = context["tenant"]
    try:
        created = evictions.create_payment_plan(
            tenant_id=str(tenant["id"]),
            unit_id=str(tenant["unit_id"]),
            total_arrears=request.total_arrears,
            installment_count=request.installment_count,
            next_due_date=request.next_due_date,
            case_id=request.case_id,
            notes=request.notes,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return PaymentPlanItem(**created)


# --- Fair Housing & ADA Reasonable Accommodation / Modification Routes (v0.58.0) ---


@app.get("/accommodations/metrics", response_model=AccommodationMetricsResponse)
def get_accommodation_metrics_route():
    """Retrieve portfolio Fair Housing & ADA compliance KPIs."""
    return AccommodationMetricsResponse(**accommodations.get_accommodation_metrics_summary())


@app.post("/accommodations", response_model=AccommodationItem, status_code=201)
def create_accommodation_route(request: AccommodationCreateRequest):
    """Create a new Fair Housing / ADA reasonable accommodation or modification request."""
    try:
        created = accommodations.create_accommodation_request(
            unit_id=request.unit_id,
            tenant_id=request.tenant_id,
            title=request.title,
            request_kind=request.request_kind,
            category=request.category,
            description=request.description,
            estimated_cost=request.estimated_cost,
            cost_bearer=request.cost_bearer,
            response_due_date=request.response_due_date,
            interactive_notes=request.interactive_notes,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return AccommodationItem(**created)


@app.get("/accommodations", response_model=AccommodationListResponse)
def list_accommodations_route(  # noqa: PLR0913, PLR0917
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    request_kind: str | None = None,
    category: str | None = None,
    overdue_only: bool = False,
    limit: int = 100,
):
    """List Fair Housing / ADA accommodation requests with optional filters."""
    items = accommodations.list_accommodation_requests(
        unit_id=unit_id,
        tenant_id=tenant_id,
        status=status,
        request_kind=request_kind,
        category=category,
        overdue_only=overdue_only,
        limit=limit,
    )
    return AccommodationListResponse(
        requests=[AccommodationItem(**i) for i in items],
        total=len(items),
    )


@app.get("/accommodations/{request_id}", response_model=AccommodationItem)
def get_accommodation_route(request_id: str):
    """Retrieve a single Fair Housing / ADA accommodation request by ID."""
    item = accommodations.get_accommodation_request(request_id)
    if not item:
        raise HTTPException(
            status_code=404, detail=f"Accommodation request not found: {request_id}"
        )
    return AccommodationItem(**item)


@app.patch("/accommodations/{request_id}", response_model=AccommodationItem)
def update_accommodation_route(request_id: str, request: AccommodationUpdateRequest):
    """Update editable fields on a Fair Housing / ADA accommodation request."""
    try:
        updated = accommodations.update_accommodation_request(
            request_id,
            status=request.status,
            interactive_notes=request.interactive_notes,
            estimated_cost=request.estimated_cost,
            cost_bearer=request.cost_bearer,
            response_due_date=request.response_due_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Accommodation request not found: {request_id}"
        )
    return AccommodationItem(**updated)


@app.post("/accommodations/{request_id}/request-verification", response_model=AccommodationItem)
def request_accommodation_verification_route(
    request_id: str, request: AccommodationVerificationRequest
):
    """Request third-party disability/nexus verification (no medical diagnosis collected)."""
    updated = accommodations.request_verification(
        request_id,
        verification_provider_type=request.verification_provider_type,
        interactive_notes=request.interactive_notes,
    )
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Accommodation request not found: {request_id}"
        )
    return AccommodationItem(**updated)


@app.post("/accommodations/{request_id}/verify", response_model=AccommodationItem)
def record_accommodation_verification_route(
    request_id: str, request: AccommodationRecordVerificationRequest
):
    """Record third-party verification outcome and advance interactive process."""
    try:
        updated = accommodations.record_verification(
            request_id,
            verification_status=request.verification_status,
            verification_provider_type=request.verification_provider_type,
            interactive_notes=request.interactive_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Accommodation request not found: {request_id}"
        )
    return AccommodationItem(**updated)


@app.post("/accommodations/{request_id}/decision", response_model=AccommodationItem)
def decide_accommodation_route(request_id: str, request: AccommodationDecisionRequest):
    """Record a Fair Housing determination (approved, approved_alternative, or denied)."""
    try:
        updated = accommodations.decide_accommodation_request(
            request_id,
            decision=request.decision,
            decision_notes=request.decision_notes,
            alternative_offered=request.alternative_offered,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Accommodation request not found: {request_id}"
        )
    return AccommodationItem(**updated)


@app.post("/accommodations/{request_id}/complete", response_model=AccommodationItem)
def complete_accommodation_route(request_id: str, request: AccommodationCompleteRequest):
    """Mark an approved accommodation or modification as completed."""
    try:
        updated = accommodations.complete_accommodation_request(
            request_id,
            completion_notes=request.completion_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Accommodation request not found: {request_id}"
        )
    return AccommodationItem(**updated)


@app.get(
    "/tenants/{tenant_id}/accommodations/summary",
    response_model=AccommodationEntitySummaryResponse,
)
def get_tenant_accommodations_summary_route(tenant_id: str):
    """Retrieve Fair Housing / ADA accommodations summary for a resident."""
    return AccommodationEntitySummaryResponse(
        **accommodations.get_tenant_accommodations_summary(tenant_id)
    )


@app.get(
    "/units/{unit_id}/accommodations/summary",
    response_model=AccommodationEntitySummaryResponse,
)
def get_unit_accommodations_summary_route(unit_id: str):
    """Retrieve Fair Housing / ADA accommodations summary for a unit."""
    return AccommodationEntitySummaryResponse(
        **accommodations.get_unit_accommodations_summary(unit_id)
    )


@app.post(
    "/sessions/{session_id}/accommodations/submit",
    response_model=AccommodationItem,
    status_code=201,
)
def session_submit_accommodation_route(
    session_id: str, request: SessionSubmitAccommodationRequest
):
    """1-click Fair Housing / ADA request submission directly from an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant") or not context["tenant"].get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to a resident with an assigned unit.",
        )
    tenant = context["tenant"]
    try:
        created = accommodations.create_accommodation_request(
            unit_id=str(tenant["unit_id"]),
            tenant_id=str(tenant["id"]),
            title=request.title,
            request_kind=request.request_kind,
            category=request.category,
            description=request.description,
            estimated_cost=request.estimated_cost,
            cost_bearer=request.cost_bearer,
            interactive_notes=request.interactive_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AccommodationItem(**created)


# --- Resident Unit Transfers & Internal Waitlist Routes (v0.59.0) ---


@app.get("/transfers/metrics", response_model=TransferMetricsResponse)
def get_transfer_metrics_route():
    """Retrieve portfolio-wide resident unit transfer and retention KPIs."""
    return TransferMetricsResponse(**unit_transfers.get_transfer_metrics_summary())


@app.post("/transfers", response_model=TransferItem, status_code=201)
def create_transfer_route(request: TransferCreateRequest):
    """Create a new resident unit transfer or internal waitlist request."""
    try:
        created = unit_transfers.create_transfer_request(
            tenant_id=request.tenant_id,
            current_unit_id=request.current_unit_id,
            target_unit_id=request.target_unit_id,
            desired_bedrooms=request.desired_bedrooms,
            transfer_reason=request.transfer_reason,
            preferred_move_date=request.preferred_move_date,
            waitlist_priority=request.waitlist_priority,
            transfer_fee=request.transfer_fee,
            fee_waived=request.fee_waived,
            current_rent=request.current_rent,
            target_rent=request.target_rent,
            notes=request.notes,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return TransferItem(**created)


@app.get("/transfers", response_model=TransferListResponse)
def list_transfers_route(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    current_unit_id: str | None = None,
    target_unit_id: str | None = None,
    status: str | None = None,
    waitlist_priority: str | None = None,
    limit: int = 100,
):
    """List resident unit transfer requests with optional filters."""
    items = unit_transfers.list_transfer_requests(
        tenant_id=tenant_id,
        current_unit_id=current_unit_id,
        target_unit_id=target_unit_id,
        status=status,
        waitlist_priority=waitlist_priority,
        limit=limit,
    )
    return TransferListResponse(
        requests=[TransferItem(**i) for i in items],
        total=len(items),
    )


@app.get("/transfers/{request_id}", response_model=TransferItem)
def get_transfer_route(request_id: str):
    """Retrieve a single unit transfer request by ID."""
    item = unit_transfers.get_transfer_request(request_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Transfer request not found: {request_id}")
    return TransferItem(**item)


@app.patch("/transfers/{request_id}", response_model=TransferItem)
def update_transfer_route(request_id: str, request: TransferUpdateRequest):
    """Update editable fields on a unit transfer request."""
    try:
        updated = unit_transfers.update_transfer_request(
            request_id,
            status=request.status,
            waitlist_priority=request.waitlist_priority,
            preferred_move_date=request.preferred_move_date,
            transfer_fee=request.transfer_fee,
            fee_waived=request.fee_waived,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Transfer request not found: {request_id}")
    return TransferItem(**updated)


@app.post("/transfers/{request_id}/offer-unit", response_model=TransferItem)
def offer_transfer_unit_route(request_id: str, request: TransferOfferUnitRequest):
    """Offer an available target unit to a waitlisted or requested transfer resident."""
    try:
        updated = unit_transfers.offer_transfer_unit(
            request_id,
            target_unit_id=request.target_unit_id,
            target_rent=request.target_rent,
            notes=request.notes,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Transfer request not found: {request_id}")
    return TransferItem(**updated)


@app.post("/transfers/{request_id}/respond-offer", response_model=TransferItem)
def respond_transfer_offer_route(request_id: str, request: TransferOfferResponseRequest):
    """Record resident acceptance or decline of an offered transfer unit."""
    try:
        updated = unit_transfers.respond_transfer_offer(
            request_id,
            accepted=request.accepted,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Transfer request not found: {request_id}")
    return TransferItem(**updated)


@app.post("/transfers/{request_id}/inspection", response_model=TransferItem)
def record_transfer_inspection_route(request_id: str, request: TransferInspectionRequest):
    """Record pre-transfer unit inspection outcome (passed auto-approves accepted offers)."""
    try:
        updated = unit_transfers.record_transfer_inspection(
            request_id,
            inspection_status=request.inspection_status,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Transfer request not found: {request_id}")
    return TransferItem(**updated)


@app.post("/transfers/{request_id}/complete", response_model=TransferItem)
def complete_transfer_route(request_id: str, request: TransferCompleteRequest):
    """Complete an approved or offer-accepted resident unit transfer."""
    try:
        updated = unit_transfers.complete_transfer_request(
            request_id,
            waive_fee=request.waive_fee,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Transfer request not found: {request_id}")
    return TransferItem(**updated)


@app.get("/tenants/{tenant_id}/transfers/summary", response_model=TransferEntitySummaryResponse)
def get_tenant_transfers_summary_route(tenant_id: str):
    """Retrieve resident unit transfer and waitlist summary."""
    return TransferEntitySummaryResponse(
        **unit_transfers.get_tenant_transfers_summary(tenant_id)
    )


@app.get("/units/{unit_id}/transfers/summary", response_model=TransferEntitySummaryResponse)
def get_unit_transfers_summary_route(unit_id: str):
    """Retrieve unit-scoped transfer summary (inbound or outbound)."""
    return TransferEntitySummaryResponse(**unit_transfers.get_unit_transfers_summary(unit_id))


@app.post(
    "/sessions/{session_id}/transfers/submit",
    response_model=TransferItem,
    status_code=201,
)
def session_submit_transfer_route(session_id: str, request: SessionSubmitTransferRequest):
    """1-click unit transfer or waitlist submission directly from an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant") or not context["tenant"].get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to a resident with an assigned unit.",
        )
    tenant = context["tenant"]
    try:
        created = unit_transfers.create_transfer_request(
            tenant_id=str(tenant["id"]),
            current_unit_id=str(tenant["unit_id"]),
            target_unit_id=request.target_unit_id,
            desired_bedrooms=request.desired_bedrooms,
            transfer_reason=request.transfer_reason,
            preferred_move_date=request.preferred_move_date,
            waitlist_priority=request.waitlist_priority,
            notes=request.notes,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return TransferItem(**created)


# --- Unit Turnovers, Make-Ready Checklists & Vacancy Readiness (v0.60.0) ---


@app.get("/turnovers/metrics", response_model=TurnoverMetricsResponse)
def get_turnover_metrics_route():
    """Retrieve portfolio-wide unit turnover and make-ready readiness KPIs."""
    return TurnoverMetricsResponse(**turnovers.get_turnover_metrics())


@app.post("/turnovers", response_model=TurnoverItem, status_code=201)
def create_turnover_route(request: TurnoverCreateRequest):
    """Create a unit turnover with optional default make-ready checklist tasks."""
    try:
        created = turnovers.create_turnover(
            request.unit_id,
            turnover_reason=request.turnover_reason,
            move_out_date=request.move_out_date,
            target_ready_date=request.target_ready_date,
            projected_move_in_date=request.projected_move_in_date,
            outgoing_tenant_id=request.outgoing_tenant_id,
            incoming_tenant_id=request.incoming_tenant_id,
            notes=request.notes,
            auto_populate_tasks=request.auto_populate_tasks,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return TurnoverItem(**created)


@app.get("/turnovers", response_model=TurnoverListResponse)
def list_turnovers_route(
    unit_id: str | None = None,
    status: str | None = None,
    overdue_only: bool = False,
):
    """List unit turnovers with optional unit, status, and overdue filters."""
    try:
        items = turnovers.list_turnovers(
            unit_id=unit_id,
            status=status,
            overdue_only=overdue_only,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return TurnoverListResponse(turnovers=[TurnoverItem(**i) for i in items], total=len(items))


@app.get("/turnovers/{turnover_id}", response_model=TurnoverItem)
def get_turnover_route(turnover_id: str):
    """Retrieve a single unit turnover and its make-ready checklist tasks."""
    item = turnovers.get_turnover(turnover_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Turnover not found: {turnover_id}")
    return TurnoverItem(**item)


@app.patch("/turnovers/{turnover_id}", response_model=TurnoverItem)
def update_turnover_route(turnover_id: str, request: TurnoverUpdateRequest):
    """Update turnover status, target dates, incoming resident, or notes."""
    try:
        updated = turnovers.update_turnover(
            turnover_id,
            status=request.status,
            target_ready_date=request.target_ready_date,
            projected_move_in_date=request.projected_move_in_date,
            incoming_tenant_id=request.incoming_tenant_id,
            notes=request.notes,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Turnover not found: {turnover_id}")
    return TurnoverItem(**updated)


@app.delete("/turnovers/{turnover_id}")
def delete_turnover_route(turnover_id: str):
    """Delete a unit turnover and cascade-remove its make-ready tasks."""
    if not turnovers.delete_turnover(turnover_id):
        raise HTTPException(status_code=404, detail=f"Turnover not found: {turnover_id}")
    return {"message": f"Turnover {turnover_id} deleted successfully", "id": turnover_id}


@app.post("/turnovers/{turnover_id}/tasks", response_model=TurnoverTaskItem, status_code=201)
def add_turnover_task_route(turnover_id: str, request: TurnoverTaskCreateRequest):
    """Add a make-ready checklist task to a unit turnover."""
    try:
        task = turnovers.add_turnover_task(
            turnover_id,
            request.title,
            trade=request.trade,
            assigned_vendor=request.assigned_vendor,
            estimated_cost=request.estimated_cost,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not task:
        raise HTTPException(status_code=404, detail=f"Turnover not found: {turnover_id}")
    return TurnoverTaskItem(**task)


@app.patch("/turnovers/{turnover_id}/tasks/{task_id}", response_model=TurnoverTaskItem)
def update_turnover_task_route(
    turnover_id: str,
    task_id: str,
    request: TurnoverTaskUpdateRequest,
):
    """Update a make-ready task status, vendor, costs, or notes."""
    try:
        task = turnovers.update_turnover_task(
            turnover_id,
            task_id,
            status=request.status,
            assigned_vendor=request.assigned_vendor,
            estimated_cost=request.estimated_cost,
            actual_cost=request.actual_cost,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not task:
        raise HTTPException(
            status_code=404,
            detail=f"Turnover task not found: {task_id} for {turnover_id}",
        )
    return TurnoverTaskItem(**task)


@app.post("/turnovers/{turnover_id}/qc", response_model=TurnoverItem)
def record_turnover_qc_route(turnover_id: str, request: TurnoverQCRecordRequest):
    """Record rent-ready QC inspection outcome on a unit turnover."""
    try:
        updated = turnovers.record_qc_inspection(
            turnover_id,
            request.qc_status,
            qc_inspector=request.qc_inspector,
            qc_notes=request.qc_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Turnover not found: {turnover_id}")
    return TurnoverItem(**updated)


@app.post("/turnovers/{turnover_id}/mark-occupied", response_model=TurnoverItem)
def mark_turnover_occupied_route(turnover_id: str, request: TurnoverMarkOccupiedRequest):
    """Mark a rent-ready turnover as occupied by an incoming resident."""
    try:
        updated = turnovers.mark_turnover_occupied(
            turnover_id,
            incoming_tenant_id=request.incoming_tenant_id,
            notes=request.notes,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Turnover not found: {turnover_id}")
    return TurnoverItem(**updated)


@app.get("/units/{unit_id}/turnovers/summary", response_model=UnitTurnoverSummaryResponse)
def get_unit_turnovers_summary_route(unit_id: str):
    """Retrieve unit-scoped turnover readiness summary."""
    return UnitTurnoverSummaryResponse(**turnovers.get_unit_turnover_summary(unit_id))


@app.post(
    "/sessions/{session_id}/turnovers/submit",
    response_model=TurnoverItem,
    status_code=201,
)
def session_submit_turnover_route(session_id: str, request: SessionSubmitTurnoverRequest):
    """1-click unit turnover initiation directly from an active support session."""
    context = db_utils.get_session_tenant_context(session_id)
    if not context or not context.get("tenant") or not context["tenant"].get("unit_id"):
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to a resident with an assigned unit.",
        )
    tenant = context["tenant"]
    try:
        created = turnovers.create_turnover(
            str(tenant["unit_id"]),
            turnover_reason=request.turnover_reason,
            move_out_date=request.move_out_date,
            target_ready_date=request.target_ready_date,
            outgoing_tenant_id=str(tenant["id"]),
            notes=request.notes,
            auto_populate_tasks=request.auto_populate_tasks,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    return TurnoverItem(**created)


# --- Appliance & Asset Warranty Registry (v0.61.0) ---


@app.get("/assets/metrics", response_model=AssetMetricsResponse)
def get_asset_metrics_route():
    """Retrieve portfolio-wide appliance & asset warranty KPIs."""
    return AssetMetricsResponse(**assets.get_asset_metrics())


@app.post("/assets", response_model=AssetItem, status_code=201)
def create_asset_route(request: AssetCreateRequest):
    """Register a new appliance or capital asset for a unit."""
    try:
        created = assets.create_asset(
            unit_id=request.unit_id,
            name=request.name,
            category=request.category,
            manufacturer=request.manufacturer,
            model_number=request.model_number,
            serial_number=request.serial_number,
            install_date=request.install_date,
            purchase_price=request.purchase_price,
            expected_lifespan_years=request.expected_lifespan_years,
            warranty_provider=request.warranty_provider,
            warranty_expires_at=request.warranty_expires_at,
            condition=request.condition,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AssetItem(**created)


@app.get("/assets", response_model=AssetListResponse)
def list_assets_route(
    unit_id: str | None = None,
    category: str | None = None,
    condition: str | None = None,
    warranty_status: str | None = None,
    recommend_replace: bool | None = None,
):
    """List unit assets with optional filters."""
    try:
        items = assets.list_assets(
            unit_id=unit_id,
            category=category,
            condition=condition,
            warranty_status=warranty_status,
            recommend_replace=recommend_replace,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AssetListResponse(assets=[AssetItem(**i) for i in items], total=len(items))


@app.get("/assets/{asset_id}", response_model=AssetItem)
def get_asset_route(asset_id: str):
    """Retrieve a single asset with its service history logs."""
    item = assets.get_asset(asset_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Asset not found: {asset_id}")
    return AssetItem(**item)


@app.patch("/assets/{asset_id}", response_model=AssetItem)
def update_asset_route(asset_id: str, request: AssetUpdateRequest):
    """Partially update an asset record."""
    try:
        updated = assets.update_asset(asset_id, **request.model_dump(exclude_none=True))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Asset not found: {asset_id}")
    return AssetItem(**updated)


@app.delete("/assets/{asset_id}")
def delete_asset_route(asset_id: str):
    """Delete an asset and its cascaded service logs."""
    if not assets.delete_asset(asset_id):
        raise HTTPException(status_code=404, detail=f"Asset not found: {asset_id}")
    return {"deleted": True, "id": asset_id}


@app.get("/units/{unit_id}/assets/summary", response_model=UnitAssetsSummaryResponse)
def get_unit_assets_summary_route(unit_id: str):
    """Retrieve unit-scoped appliance & warranty readiness summary."""
    return UnitAssetsSummaryResponse(**assets.get_unit_assets_summary(unit_id))


@app.post("/assets/{asset_id}/service-logs", response_model=AssetItem, status_code=201)
def log_asset_service_route(asset_id: str, request: AssetServiceLogCreateRequest):
    """Record a repair or maintenance service log on an asset."""
    try:
        updated = assets.log_asset_service(
            asset_id,
            service_date=request.service_date,
            service_type=request.service_type,
            vendor_name=request.vendor_name,
            cost=request.cost,
            description=request.description,
            performed_by=request.performed_by,
            new_condition=request.new_condition,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Asset not found: {asset_id}")
    return AssetItem(**updated)


@app.post("/assets/{asset_id}/decommission", response_model=AssetItem)
def decommission_asset_route(asset_id: str, request: AssetDecommissionRequest):
    """Mark an asset as decommissioned."""
    updated = assets.decommission_asset(asset_id, reason=request.reason)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Asset not found: {asset_id}")
    return AssetItem(**updated)


@app.post("/sessions/{session_id}/assets/submit", response_model=AssetItem, status_code=201)
def session_submit_asset_route(session_id: str, request: SessionAssetSubmitRequest):
    """1-click appliance/asset registration directly from an active support session."""
    unit_id = request.unit_id
    if not unit_id:
        context = db_utils.get_session_tenant_context(session_id)
        if context and context.get("tenant") and context["tenant"].get("unit_id"):
            unit_id = str(context["tenant"]["unit_id"])
    if not unit_id:
        raise HTTPException(
            status_code=400,
            detail=f"Session '{session_id}' is not linked to a resident with an assigned unit.",
        )
    try:
        created = assets.create_asset(
            unit_id=unit_id,
            name=request.name,
            category=request.category,
            manufacturer=request.manufacturer,
            model_number=request.model_number,
            serial_number=request.serial_number,
            purchase_price=request.purchase_price,
            warranty_expires_at=request.warranty_expires_at,
            condition=request.condition,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AssetItem(**created)


# --- Pest Control & Extermination Compliance (v0.62.0) ---


@app.get("/pest-control/metrics", response_model=PestMetricsResponse)
def get_pest_metrics_route():
    """Retrieve portfolio-wide pest control and compliance KPIs."""
    return PestMetricsResponse(**pest_control.get_pest_metrics())


@app.post("/pest-control", response_model=PestReportItem, status_code=201)
def create_pest_report_route(request: PestReportCreateRequest):
    """Create a new pest control report."""
    try:
        created = pest_control.create_pest_report(
            unit_id=request.unit_id,
            pest_type=request.pest_type,
            severity=request.severity,
            description=request.description,
            reported_by=request.reported_by,
            inspection_date=request.inspection_date,
            treatment_date=request.treatment_date,
            follow_up_required=request.follow_up_required,
            follow_up_date=request.follow_up_date,
            entry_notice_sent=request.entry_notice_sent,
            resident_prep_confirmed=request.resident_prep_confirmed,
            vendor_name=request.vendor_name,
            session_id=request.session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return PestReportItem(**created)


@app.get("/pest-control", response_model=PestReportListResponse)
def list_pest_reports_route(
    unit_id: str | None = None,
    status: str | None = None,
    severity: str | None = None,
    pest_type: str | None = None,
    overdue_only: bool = False,
):
    """List pest control reports with optional filters."""
    try:
        items = pest_control.list_pest_reports(
            unit_id=unit_id,
            status=status,
            severity=severity,
            pest_type=pest_type,
            overdue_only=overdue_only,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return PestReportListResponse(
        reports=[PestReportItem(**i) for i in items], total=len(items)
    )


@app.get("/pest-control/{report_id}", response_model=PestReportItem)
def get_pest_report_route(report_id: str):
    """Retrieve a single pest control report with treatment logs."""
    item = pest_control.get_pest_report(report_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Pest report not found: {report_id}")
    return PestReportItem(**item)


@app.patch("/pest-control/{report_id}", response_model=PestReportItem)
def update_pest_report_route(report_id: str, request: PestReportUpdateRequest):
    """Update mutable fields on a pest control report."""
    try:
        updated = pest_control.update_pest_report(
            report_id, **request.model_dump(exclude_none=True)
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Pest report not found: {report_id}")
    return PestReportItem(**updated)


@app.delete("/pest-control/{report_id}", response_model=PestDeleteResponse)
def delete_pest_report_route(report_id: str):
    """Delete a pest control report."""
    deleted = pest_control.delete_pest_report(report_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Pest report not found: {report_id}")
    return PestDeleteResponse(deleted=True, id=report_id)


@app.get("/units/{unit_id}/pest-control/summary", response_model=UnitPestSummaryResponse)
def get_unit_pest_summary_route(unit_id: str):
    """Retrieve pest control summary for a single unit."""
    return UnitPestSummaryResponse(**pest_control.get_unit_pest_summary(unit_id))


@app.post("/pest-control/{report_id}/treatments", response_model=PestReportItem)
def log_pest_treatment_route(report_id: str, request: PestTreatmentCreateRequest):
    """Log an extermination treatment against a pest control report."""
    try:
        updated = pest_control.log_pest_treatment(
            report_id=report_id,
            treatment_date=request.treatment_date,
            method=request.method,
            product_used=request.product_used,
            area_treated=request.area_treated,
            applied_by=request.applied_by,
            re_entry_hours=request.re_entry_hours,
            cost=request.cost,
            follow_up_required=request.follow_up_required,
            follow_up_date=request.follow_up_date,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Pest report not found: {report_id}")
    return PestReportItem(**updated)


@app.post("/pest-control/{report_id}/resolve", response_model=PestReportItem)
def resolve_pest_report_route(report_id: str, request: PestResolveRequest):
    """Mark a pest control report as resolved."""
    updated = pest_control.resolve_pest_report(
        report_id, resolution_notes=request.resolution_notes
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Pest report not found: {report_id}")
    return PestReportItem(**updated)


@app.post("/pest-control/{report_id}/cancel", response_model=PestReportItem)
def cancel_pest_report_route(report_id: str, request: PestCancelRequest):
    """Cancel a pest control report."""
    updated = pest_control.cancel_pest_report(report_id, reason=request.reason)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Pest report not found: {report_id}")
    return PestReportItem(**updated)


@app.post(
    "/sessions/{session_id}/pest-control/submit",
    response_model=PestReportItem,
    status_code=201,
)
def session_submit_pest_report_route(session_id: str, request: SessionPestSubmitRequest):
    """1-click pest control report submission from an active support session."""
    try:
        created = pest_control.create_pest_report(
            unit_id=request.unit_id,
            pest_type=request.pest_type,
            severity=request.severity,
            description=request.description,
            reported_by=request.reported_by,
            session_id=session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return PestReportItem(**created)


# --- Key & Lockbox Inventory (v0.63.0) ---


@app.get("/keys/metrics", response_model=KeyMetricsResponse)
def get_key_metrics_route():
    """Retrieve portfolio-wide physical key and rekey compliance KPIs."""
    return KeyMetricsResponse(**keys.get_key_metrics())


@app.post("/keys", response_model=KeyItem, status_code=201)
def create_key_route(request: KeyCreateRequest):
    """Register a new physical key or lockbox."""
    try:
        created = keys.create_key(
            unit_id=request.unit_id,
            key_tag=request.key_tag,
            key_type=request.key_type,
            serial_ref=request.serial_ref,
            lockbox_location=request.lockbox_location,
            notes=request.notes,
            session_id=request.session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return KeyItem(**created)


@app.get("/keys", response_model=KeyListResponse)
def list_keys_route(
    unit_id: str | None = None,
    key_type: str | None = None,
    status: str | None = None,
    overdue_only: bool = False,
):
    """List physical keys and lockboxes with optional filters."""
    try:
        items = keys.list_keys(
            unit_id=unit_id,
            key_type=key_type,
            status=status,
            overdue_only=overdue_only,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return KeyListResponse(keys=[KeyItem(**i) for i in items], total=len(items))


@app.get("/keys/{key_id}", response_model=KeyItem)
def get_key_route(key_id: str):
    """Retrieve a single key record with checkout history."""
    item = keys.get_key(key_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Key not found: {key_id}")
    return KeyItem(**item)


@app.patch("/keys/{key_id}", response_model=KeyItem)
def update_key_route(key_id: str, request: KeyUpdateRequest):
    """Update mutable fields on a key inventory record."""
    try:
        updated = keys.update_key(key_id, **request.model_dump(exclude_none=True))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Key not found: {key_id}")
    return KeyItem(**updated)


@app.delete("/keys/{key_id}", response_model=KeyDeleteResponse)
def delete_key_route(key_id: str):
    """Delete a key inventory record."""
    deleted = keys.delete_key(key_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Key not found: {key_id}")
    return KeyDeleteResponse(deleted=True, id=key_id)


@app.get("/units/{unit_id}/keys/summary", response_model=UnitKeysSummaryResponse)
def get_unit_keys_summary_route(unit_id: str):
    """Retrieve physical key and lockbox summary for a single unit."""
    return UnitKeysSummaryResponse(**keys.get_unit_keys_summary(unit_id))


@app.post("/keys/{key_id}/checkout", response_model=KeyItem)
def checkout_key_route(key_id: str, request: KeyCheckoutRequest):
    """Check out a physical key with chain-of-custody tracking."""
    try:
        updated = keys.checkout_key(
            key_id=key_id,
            borrower_name=request.borrower_name,
            borrower_role=request.borrower_role,
            purpose=request.purpose,
            due_date=request.due_date,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Key not found: {key_id}")
    return KeyItem(**updated)


@app.post("/keys/{key_id}/return", response_model=KeyItem)
def return_key_route(key_id: str, request: KeyReturnRequest):
    """Return a checked-out key."""
    updated = keys.return_key(key_id, notes=request.notes)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Key not found: {key_id}")
    return KeyItem(**updated)


@app.post("/keys/{key_id}/report-lost", response_model=KeyItem)
def report_key_lost_route(key_id: str, request: KeyLostRequest):
    """Report a key as lost and flag rekey requirement if rekeyable."""
    updated = keys.report_key_lost(key_id, notes=request.notes)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Key not found: {key_id}")
    return KeyItem(**updated)


@app.post("/keys/{key_id}/rekey", response_model=KeyItem)
def complete_rekey_route(key_id: str, request: KeyRekeyRequest):
    """Complete a pending rekeying operation and record cost."""
    try:
        updated = keys.complete_rekey(
            key_id=key_id,
            rekey_cost=request.rekey_cost,
            new_serial_ref=request.new_serial_ref,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Key not found: {key_id}")
    return KeyItem(**updated)


@app.post("/sessions/{session_id}/keys/report-lost", response_model=KeyItem, status_code=201)
def session_report_lost_key_route(session_id: str, request: SessionKeyLostRequest):
    """1-click lost key report from an active resident support session."""
    try:
        created = keys.create_key(
            unit_id=request.unit_id,
            key_tag=request.key_tag,
            key_type=request.key_type,
            notes=request.notes,
            session_id=session_id,
        )
        lost = keys.report_key_lost(created["id"], notes=request.notes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    assert lost is not None
    return KeyItem(**lost)


# --- Trash, Recycling & Bulk Pickup Compliance (v0.64.0) ---


@app.get("/waste/metrics", response_model=WasteMetricsResponse)
def get_waste_metrics_route():
    """Retrieve portfolio-wide waste, recycling, and bulk pickup KPIs."""
    return WasteMetricsResponse(**waste_compliance.get_waste_metrics())


@app.post("/waste", response_model=WasteRequestItem, status_code=201)
def create_waste_request_route(request: WasteRequestCreateRequest):
    """Create a waste/recycling request or violation."""
    try:
        created = waste_compliance.create_waste_request(
            unit_id=request.unit_id,
            category=request.category,
            severity=request.severity,
            description=request.description,
            reported_by=request.reported_by,
            scheduled_date=request.scheduled_date,
            hauler_name=request.hauler_name,
            session_id=request.session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return WasteRequestItem(**created)


@app.get("/waste", response_model=WasteRequestListResponse)
def list_waste_requests_route(
    unit_id: str | None = None,
    category: str | None = None,
    status: str | None = None,
    violations_only: bool = False,
    overdue_only: bool = False,
):
    """List waste & recycling requests with optional filters."""
    try:
        items = waste_compliance.list_waste_requests(
            unit_id=unit_id,
            category=category,
            status=status,
            violations_only=violations_only,
            overdue_only=overdue_only,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return WasteRequestListResponse(
        requests=[WasteRequestItem(**i) for i in items], total=len(items)
    )


@app.get("/waste/{request_id}", response_model=WasteRequestItem)
def get_waste_request_route(request_id: str):
    """Retrieve a single waste request with itemized action/fee logs."""
    item = waste_compliance.get_waste_request(request_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Waste request not found: {request_id}")
    return WasteRequestItem(**item)


@app.patch("/waste/{request_id}", response_model=WasteRequestItem)
def update_waste_request_route(request_id: str, request: WasteRequestUpdateRequest):
    """Update mutable fields on a waste request."""
    try:
        updated = waste_compliance.update_waste_request(
            request_id, **request.model_dump(exclude_none=True)
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Waste request not found: {request_id}")
    return WasteRequestItem(**updated)


@app.delete("/waste/{request_id}", response_model=WasteDeleteResponse)
def delete_waste_request_route(request_id: str):
    """Delete a waste request."""
    deleted = waste_compliance.delete_waste_request(request_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Waste request not found: {request_id}")
    return WasteDeleteResponse(deleted=True, id=request_id)


@app.get("/units/{unit_id}/waste/summary", response_model=UnitWasteSummaryResponse)
def get_unit_waste_summary_route(unit_id: str):
    """Retrieve waste & recycling compliance summary for a single unit."""
    return UnitWasteSummaryResponse(**waste_compliance.get_unit_waste_summary(unit_id))


@app.post("/waste/{request_id}/logs", response_model=WasteRequestItem)
def log_waste_action_route(request_id: str, request: WasteLogCreateRequest):
    """Record an itemized hauler/disposal log and roll up fees."""
    try:
        updated = waste_compliance.log_waste_action(
            request_id=request_id,
            action_date=request.action_date,
            action_type=request.action_type,
            vendor_name=request.vendor_name,
            volume_desc=request.volume_desc,
            fee=request.fee,
            notes=request.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Waste request not found: {request_id}")
    return WasteRequestItem(**updated)


@app.post("/waste/{request_id}/fine", response_model=WasteRequestItem)
def assess_waste_fine_route(request_id: str, request: WasteFineRequest):
    """Assess a compliance fine on a waste/recycling request."""
    try:
        updated = waste_compliance.assess_waste_fine(
            request_id=request_id, fine_amount=request.fine_amount, notes=request.notes
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail=f"Waste request not found: {request_id}")
    return WasteRequestItem(**updated)


@app.post("/waste/{request_id}/complete", response_model=WasteRequestItem)
def complete_waste_request_route(request_id: str, request: WasteCompleteRequest):
    """Mark a waste/recycling request as completed."""
    updated = waste_compliance.complete_waste_request(
        request_id, resolution_notes=request.resolution_notes
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Waste request not found: {request_id}")
    return WasteRequestItem(**updated)


@app.post("/waste/{request_id}/cancel", response_model=WasteRequestItem)
def cancel_waste_request_route(request_id: str, request: WasteCancelRequest):
    """Cancel a waste/recycling request."""
    updated = waste_compliance.cancel_waste_request(request_id, reason=request.reason)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Waste request not found: {request_id}")
    return WasteRequestItem(**updated)


@app.post("/sessions/{session_id}/waste/submit", response_model=WasteRequestItem, status_code=201)
def session_submit_waste_route(session_id: str, request: SessionWasteSubmitRequest):
    """1-click waste/recycling request submission from an active support session."""
    try:
        created = waste_compliance.create_waste_request(
            unit_id=request.unit_id,
            category=request.category,
            severity=request.severity,
            description=request.description,
            reported_by=request.reported_by,
            session_id=session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return WasteRequestItem(**created)
