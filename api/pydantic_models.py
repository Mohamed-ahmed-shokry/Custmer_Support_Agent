from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, PositiveInt, field_validator, model_validator

from api import db_utils, packages, vendors
from api.collections import DEFAULT_COLLECTION, normalize_collection
from api.macros import extract_template_variables
from api.settings import settings


class ChunkingStrategy(StrEnum):
    RECURSIVE = "recursive"
    MARKDOWN = "markdown"
    SEMANTIC = "semantic"


class ModelName(StrEnum):
    GPT4_O = "gpt-4o"
    GPT4_O_MINI = "gpt-4o-mini"


DEFAULT_MODEL = ModelName.GPT4_O_MINI


def model_from_value(value: str | None) -> ModelName:
    try:
        return ModelName(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return DEFAULT_MODEL


NonEmptyString = Annotated[str, Field(min_length=1)]


class QueryInput(BaseModel):
    question: NonEmptyString
    session_id: str | None = Field(default=None)
    model: ModelName = Field(default_factory=lambda: model_from_value(settings.default_model))
    file_ids: list[PositiveInt] | None = Field(default=None, max_length=50)
    source_filename: str | None = Field(default=None, max_length=255)
    use_hybrid: bool | None = Field(default=None)
    collections: list[str] | None = Field(default=None, max_length=20)
    expand_query: bool | None = Field(default=None)
    rerank: bool | None = Field(default=None)
    use_cross_encoder_rerank: bool | None = Field(default=None)
    cross_encoder_model: str | None = Field(default=None, max_length=100)

    @field_validator("collections", mode="before")
    @classmethod
    def normalize_collections(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return [normalize_collection(item) for item in v]

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, v: str) -> str:
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("source_filename", mode="before")
    @classmethod
    def strip_source_filename(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            stripped = v.strip()
            return stripped or None
        return v


class SearchInput(BaseModel):
    question: NonEmptyString
    k: int = Field(default_factory=lambda: settings.retriever_k, ge=1, le=50)
    file_ids: list[PositiveInt] | None = Field(default=None, max_length=50)
    source_filename: str | None = Field(default=None, max_length=255)
    use_hybrid: bool | None = Field(default=None)
    collections: list[str] | None = Field(default=None, max_length=20)
    expand_query: bool | None = Field(default=None)
    rerank: bool | None = Field(default=None)
    use_cross_encoder_rerank: bool | None = Field(default=None)
    cross_encoder_model: str | None = Field(default=None, max_length=100)
    score_threshold: float | None = Field(default=None, ge=0.0, le=1.0)

    @field_validator("collections", mode="before")
    @classmethod
    def normalize_collections(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return [normalize_collection(item) for item in v]

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, v: str) -> str:
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("source_filename", mode="before")
    @classmethod
    def strip_source_filename(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            stripped = v.strip()
            return stripped or None
        return v


class SearchHit(BaseModel):
    rank: int
    preview: str
    file_id: int | None = None
    filename: str | None = None
    page: int | None = None
    chunk_index: int | None = None
    collection: str | None = None
    score: float | None = None


class SearchResponse(BaseModel):
    hits: list[SearchHit] = Field(default_factory=list)


class SourceInfo(BaseModel):
    file_id: int | None = None
    filename: str | None = None
    page: int | None = None
    chunk_index: int | None = None
    preview: str
    score: float | None = None


class QueryResponse(BaseModel):
    answer: str
    session_id: str
    model: ModelName
    sources: list[SourceInfo] = Field(default_factory=list)


class DocumentInfo(BaseModel):
    id: int
    filename: str
    collection: str = DEFAULT_COLLECTION
    upload_timestamp: datetime


class DocumentChunkInfo(BaseModel):
    chunk_id: str
    chunk_index: int
    page: int | None = None
    preview: str
    content: str


class DocumentDetailResponse(BaseModel):
    id: int
    filename: str
    collection: str = DEFAULT_COLLECTION
    sha256: str | None = None
    upload_timestamp: datetime | None = None
    chunk_count: int
    chunks: list[DocumentChunkInfo] = Field(default_factory=list)
    chunking_strategy: str | None = None
    chunk_size: int | None = None
    chunk_overlap: int | None = None


class RechunkDocumentRequest(BaseModel):
    chunking_strategy: ChunkingStrategy = ChunkingStrategy.RECURSIVE
    chunk_size: int = Field(default=1000, ge=100, le=4000)
    chunk_overlap: int = Field(default=200, ge=0)

    @model_validator(mode="after")
    def validate_overlap_less_than_size(self) -> "RechunkDocumentRequest":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size.")
        return self


class CollectionDetailResponse(BaseModel):
    collection: str
    document_count: int
    chunk_count: int = 0
    file_formats: dict[str, int] = Field(default_factory=dict)
    earliest_upload: str | None = None
    latest_upload: str | None = None


class CollectionRechunkRequest(BaseModel):
    chunking_strategy: ChunkingStrategy = ChunkingStrategy.RECURSIVE
    chunk_size: int = Field(default=1000, ge=100, le=4000)
    chunk_overlap: int = Field(default=200, ge=0)

    @model_validator(mode="after")
    def validate_overlap_less_than_size(self) -> "CollectionRechunkRequest":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size.")
        return self


class DocumentRechunkItem(BaseModel):
    file_id: int
    filename: str
    status: Literal["rechunked", "skipped", "error"]
    chunk_count: int = 0
    error_message: str | None = None


class CollectionRechunkResponse(BaseModel):
    message: str
    collection: str
    strategy: str
    chunk_size: int
    chunk_overlap: int
    total_documents: int
    rechunked_documents: int
    skipped_documents: int
    failed_documents: int
    total_chunks_created: int
    items: list[DocumentRechunkItem] = Field(default_factory=list)


class CollectionAnalyticsResponse(BaseModel):
    collection: str
    total_documents: int
    total_chunks: int
    avg_chunk_length: float = 0.0
    min_chunk_length: int = 0
    max_chunk_length: int = 0
    median_chunk_length: float = 0.0
    strategy_distribution: dict[str, int] = Field(default_factory=dict)
    length_histogram: dict[str, int] = Field(default_factory=dict)


VALID_SESSION_STATUSES = {"active", "resolved", "escalated", "closed"}
VALID_SESSION_PRIORITIES = {"urgent", "high", "medium", "low"}
DEFAULT_SESSION_PRIORITY = "medium"
MAX_SESSION_LABEL_LENGTH = 80
MAX_SESSION_TAGS_LENGTH = 200
MAX_SESSION_SUMMARY_LENGTH = 2000
MAX_RESOLUTION_NOTES_LENGTH = 2000
MAX_SLA_POLICY_NAME_LENGTH = 100
MAX_SLA_CATEGORY_LENGTH = 50


MAX_AGENT_ID_LENGTH = 50
MAX_AGENT_NAME_LENGTH = 100
MAX_AGENT_EMAIL_LENGTH = 150
VALID_AGENT_TIERS = {"tier_1", "tier_2", "tier_3"}
VALID_AGENT_DEPARTMENTS = {"general_leasing", "maintenance", "billing", "management"}
DEFAULT_AGENT_TIER = "tier_1"
DEFAULT_AGENT_DEPARTMENT = "general_leasing"


class SessionInfo(BaseModel):
    session_id: str
    message_count: int
    last_active: datetime
    preview: str = ""
    label: str | None = None
    status: str = "active"
    tags: str = ""
    summary: str | None = None
    resolution_notes: str | None = None
    priority: str = DEFAULT_SESSION_PRIORITY
    assigned_agent: str | None = None
    escalation_tier: str = DEFAULT_AGENT_TIER


class SessionSearchResult(BaseModel):
    session_id: str
    label: str | None = None
    status: str = "active"
    tags: str = ""
    match_count: int
    preview: str = ""
    last_active: datetime
    matched_queries: list[str] = Field(default_factory=list)
    priority: str = DEFAULT_SESSION_PRIORITY
    assigned_agent: str | None = None
    escalation_tier: str = DEFAULT_AGENT_TIER


class SessionSearchResponse(BaseModel):
    query: str
    results: list[SessionSearchResult] = Field(default_factory=list)


class UpdateSessionRequest(BaseModel):
    label: str | None = None
    status: str | None = None
    tags: str | list[str] | None = None
    summary: str | None = None
    resolution_notes: str | None = None
    priority: str | None = None
    assigned_agent: str | None = None
    escalation_tier: str | None = None

    @field_validator("label", mode="before")
    @classmethod
    def strip_label(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            cleaned = v.strip()
            if not cleaned:
                raise ValueError("Session label must not be blank.")
            if len(cleaned) > MAX_SESSION_LABEL_LENGTH:
                raise ValueError(
                    f"Session label must be at most {MAX_SESSION_LABEL_LENGTH} characters."
                )
            return cleaned
        return v

    @field_validator("status", mode="before")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            cleaned = v.strip().lower()
            if cleaned not in VALID_SESSION_STATUSES:
                raise ValueError(
                    f"Invalid session status '{cleaned}'. "
                    f"Must be one of: {sorted(VALID_SESSION_STATUSES)}."
                )
            return cleaned
        return v

    @field_validator("summary", mode="before")
    @classmethod
    def validate_summary(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            cleaned = v.strip()
            if len(cleaned) > MAX_SESSION_SUMMARY_LENGTH:
                raise ValueError(
                    f"Session summary must be at most {MAX_SESSION_SUMMARY_LENGTH} characters."
                )
            return cleaned
        return v

    @field_validator("resolution_notes", mode="before")
    @classmethod
    def validate_resolution_notes(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            cleaned = v.strip()
            if len(cleaned) > MAX_RESOLUTION_NOTES_LENGTH:
                raise ValueError(
                    f"Resolution notes must be at most {MAX_RESOLUTION_NOTES_LENGTH} characters."
                )
            return cleaned
        return v

    @field_validator("priority", mode="before")
    @classmethod
    def validate_priority(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            cleaned = v.strip().lower()
            if cleaned not in VALID_SESSION_PRIORITIES:
                raise ValueError(
                    f"Invalid session priority '{cleaned}'. "
                    f"Must be one of: {sorted(VALID_SESSION_PRIORITIES)}."
                )
            return cleaned
        return v

    @field_validator("assigned_agent", mode="before")
    @classmethod
    def validate_assigned_agent(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            cleaned = v.strip().lower()
            return cleaned or None
        return v

    @field_validator("escalation_tier", mode="before")
    @classmethod
    def validate_escalation_tier(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            cleaned = v.strip().lower()
            if cleaned not in VALID_AGENT_TIERS:
                raise ValueError(
                    f"Invalid escalation tier '{cleaned}'. "
                    f"Must be one of: {sorted(VALID_AGENT_TIERS)}."
                )
            return cleaned
        return v

    @model_validator(mode="after")
    def check_at_least_one_field(self) -> "UpdateSessionRequest":
        if (
            self.label is None
            and self.status is None
            and self.tags is None
            and self.summary is None
            and self.resolution_notes is None
            and self.priority is None
            and self.assigned_agent is None
            and self.escalation_tier is None
        ):
            raise ValueError(
                "At least one of 'label', 'status', 'tags', 'summary', 'resolution_notes', "
                "'priority', 'assigned_agent', or 'escalation_tier' must be provided."
            )
        return self


class SessionSummaryRequest(BaseModel):
    model: str | None = None
    save_summary: bool = True


class SessionSummaryResponse(BaseModel):
    session_id: str
    summary: str
    key_points: list[str] = Field(default_factory=list)
    sentiment: Literal["positive", "neutral", "negative"] = "neutral"
    suggested_tags: list[str] = Field(default_factory=list)
    saved: bool = False


class TagCount(BaseModel):
    tag: str
    count: int


class SupportTriageAnalyticsResponse(BaseModel):
    total_sessions: int
    active_count: int
    resolved_count: int
    escalated_count: int
    closed_count: int
    resolution_rate: float
    escalation_rate: float
    avg_turns_per_session: float
    top_tags: list[TagCount] = Field(default_factory=list)
    priority_counts: dict[str, int] = Field(default_factory=dict)


class RenameSessionRequest(UpdateSessionRequest):
    label: str = Field(min_length=1, max_length=80)


class RenameCollectionRequest(BaseModel):
    collection: str = Field(min_length=1, max_length=64)

    @field_validator("collection", mode="before")
    @classmethod
    def normalize_collection_field(cls, v: str) -> str:
        return normalize_collection(v) if isinstance(v, str) else v


class RenameCollectionResponse(BaseModel):
    message: str
    collection: str
    documents: int
    chunks: int


class DeleteSessionResponse(BaseModel):
    message: str


class PruneSessionsResponse(BaseModel):
    message: str
    deleted_sessions: int


class FeedbackInput(BaseModel):
    session_id: NonEmptyString
    rating: Literal[1, -1]
    comment: str | None = None

    @field_validator("session_id", mode="before")
    @classmethod
    def strip_session_id(cls, v: str) -> str:
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("comment", mode="before")
    @classmethod
    def strip_comment(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            cleaned = v.strip()
            return cleaned if cleaned else None
        return None


class FeedbackResponse(BaseModel):
    message: str
    feedback_id: int


class FeedbackItem(BaseModel):
    id: int
    session_id: str
    rating: int
    comment: str | None = None
    created_at: str


class FeedbackListResponse(BaseModel):
    items: list[FeedbackItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class FeedbackAnalyticsResponse(BaseModel):
    total_feedback: int
    positive_feedback: int
    negative_feedback: int
    satisfaction_rate: float
    total_comments: int
    comment_rate: float
    recent_comments: list[FeedbackItem] = Field(default_factory=list)


class CSATFeedbackSubmitRequest(BaseModel):
    session_id: NonEmptyString
    score: int = Field(ge=1, le=5)
    resolution_satisfaction: int | None = Field(default=None, ge=1, le=5)
    agent_helpfulness: int | None = Field(default=None, ge=1, le=5)
    response_speed: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)
    assigned_agent: str | None = Field(default=None, max_length=50)
    escalation_tier: str | None = Field(default=None, max_length=20)

    @field_validator("session_id", mode="before")
    @classmethod
    def strip_session_id(cls, v: str) -> str:
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("comment", mode="before")
    @classmethod
    def strip_comment(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            cleaned = v.strip()
            return cleaned if cleaned else None
        return None

    @field_validator("assigned_agent", mode="before")
    @classmethod
    def strip_assigned_agent(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            cleaned = v.strip().lower()
            return cleaned if cleaned and cleaned != "unassigned" else None
        return None

    @field_validator("escalation_tier", mode="before")
    @classmethod
    def validate_tier(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            cleaned = v.strip().lower()
            return db_utils.normalize_agent_tier(cleaned)
        return None


class FeedbackReviewUpdateRequest(BaseModel):
    review_status: str = Field(min_length=1, max_length=30)
    reviewer_notes: str | None = Field(default=None, max_length=2000)
    reviewed_by: str | None = Field(default="operator", max_length=100)

    @field_validator("review_status", mode="before")
    @classmethod
    def validate_status(cls, v: str) -> str:
        return db_utils.normalize_feedback_review_status(v)

    @field_validator("reviewer_notes", mode="before")
    @classmethod
    def strip_notes(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            cleaned = v.strip()
            return cleaned if cleaned else None
        return None

    @field_validator("reviewed_by", mode="before")
    @classmethod
    def strip_reviewer(cls, v: str | None) -> str:
        if isinstance(v, str) and v.strip():
            return v.strip()[:100]
        return "operator"


class CSATSummaryResponse(BaseModel):
    total_responses: int
    avg_csat_score: float
    avg_resolution_score: float | None = None
    avg_helpfulness_score: float | None = None
    avg_speed_score: float | None = None
    satisfaction_rate: float
    dissatisfaction_rate: float
    star_distribution: dict[int, int] = Field(default_factory=dict)
    pending_review_count: int = 0
    followup_required_count: int = 0


class AgentScorecardItem(BaseModel):
    agent_id: str
    tier: str
    total_ratings: int
    avg_csat_score: float
    avg_resolution_score: float | None = None
    avg_helpfulness_score: float | None = None
    avg_speed_score: float | None = None
    positive_count: int = 0
    negative_count: int = 0
    satisfaction_rate: float = 0.0


class AgentPerformanceScorecardsResponse(BaseModel):
    scorecards: list[AgentScorecardItem] = Field(default_factory=list)
    total_agents: int = 0


class FeedbackReviewItemResponse(BaseModel):
    id: int
    session_id: str
    score: int | None = None
    rating: int
    resolution_satisfaction: int | None = None
    agent_helpfulness: int | None = None
    response_speed: int | None = None
    comment: str | None = None
    review_status: str
    assigned_agent: str | None = None
    escalation_tier: str
    reviewer_notes: str | None = None
    reviewed_at: str | None = None
    reviewed_by: str | None = None
    created_at: str


class FeedbackReviewQueueResponse(BaseModel):
    items: list[FeedbackReviewItemResponse] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class QuotaInfo(BaseModel):
    budget: int
    used: int
    remaining: int | None
    unlimited: bool


class StatsResponse(BaseModel):
    documents: int
    collections: int
    sessions: int
    messages: int
    feedback_up: int = 0
    feedback_down: int = 0


class ChatMessage(BaseModel):
    role: str
    content: str


class DeleteFileRequest(BaseModel):
    file_id: PositiveInt


class BulkDeleteFileRequest(BaseModel):
    file_ids: list[PositiveInt] = Field(min_length=1, max_length=50)


class BulkDeleteFileResult(BaseModel):
    file_id: int
    status: str
    detail: str | None = None


class BulkDeleteResponse(BaseModel):
    results: list[BulkDeleteFileResult] = Field(default_factory=list)
    deleted: int = 0
    failed: int = 0


class BulkDeleteSessionRequest(BaseModel):
    session_ids: list[NonEmptyString] = Field(min_length=1, max_length=50)

    @field_validator("session_ids")
    @classmethod
    def validate_session_ids(cls, v: list[str]) -> list[str]:
        cleaned = [s.strip() for s in v if isinstance(s, str) and s.strip()]
        if not cleaned:
            raise ValueError("session_ids must contain at least one non-empty session ID.")
        return cleaned


class BulkDeleteSessionResult(BaseModel):
    session_id: str
    status: str
    detail: str | None = None


class BulkDeleteSessionResponse(BaseModel):
    results: list[BulkDeleteSessionResult] = Field(default_factory=list)
    deleted: int = 0
    failed: int = 0


class UploadDocumentResponse(BaseModel):
    message: str
    file_id: int


class BulkUploadItem(BaseModel):
    filename: str
    status: str
    file_id: int | None = None
    detail: str | None = None


class BulkUploadResponse(BaseModel):
    results: list[BulkUploadItem] = Field(default_factory=list)
    uploaded: int = 0
    failed: int = 0


class DeleteDocumentResponse(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str


class ConfigResponse(BaseModel):
    app_name: str
    app_version: str
    default_model: str
    retriever_k: int
    max_history_turns: int
    max_upload_mb: int
    max_bulk_files: int
    use_hybrid_retriever: bool
    use_query_expansion: bool
    use_rerank: bool
    api_key_required: bool
    rate_limit_per_min: int
    token_budget_configured: bool
    supported_chunking_strategies: list[str] = Field(
        default_factory=lambda: ["recursive", "markdown"]
    )


class WebhookCreateRequest(BaseModel):
    url: str = Field(min_length=1, max_length=500)
    events: str | list[str] | None = Field(default="*")
    secret: str | None = Field(default="", max_length=256)
    is_active: bool = Field(default=True)

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        return db_utils.normalize_webhook_url(v)

    @field_validator("events")
    @classmethod
    def validate_events(cls, v: str | list[str] | None) -> str:
        return db_utils.normalize_webhook_events(v)

    @field_validator("secret", mode="before")
    @classmethod
    def validate_secret(cls, v: str | None) -> str:
        return db_utils.normalize_webhook_secret(v)


class WebhookUpdateRequest(BaseModel):
    url: str | None = Field(default=None, max_length=500)
    events: str | list[str] | None = Field(default=None)
    secret: str | None = Field(default=None, max_length=256)
    is_active: bool | None = Field(default=None)
    reset_failures: bool = Field(default=False)

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_webhook_url(v)

    @field_validator("events")
    @classmethod
    def validate_events(cls, v: str | list[str] | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_webhook_events(v)

    @field_validator("secret")
    @classmethod
    def validate_secret(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_webhook_secret(v)


class WebhookResponse(BaseModel):
    id: int
    url: str
    events: str
    secret: str = ""
    is_active: bool
    failure_count: int
    created_at: str | None = None


class WebhookDeliveryLogItem(BaseModel):
    id: int
    webhook_id: int
    event: str
    url: str
    status_code: int | None = None
    success: bool
    payload_preview: str = ""
    error_message: str | None = None
    delivered_at: str | None = None


class WebhookDeliveryLogsResponse(BaseModel):
    items: list[WebhookDeliveryLogItem] = Field(default_factory=list)
    total: int = 0


class WebhookPingResponse(BaseModel):
    webhook_id: int
    url: str
    event: str
    status_code: int | None = None
    success: bool
    error: str | None = None


class MacroCreateRequest(BaseModel):
    title: str = Field(..., max_length=100)
    shortcut: str = Field(..., max_length=50)
    category: str = Field(default="General", max_length=50)
    content: str = Field(..., max_length=4000)
    tags: list[str] = Field(default_factory=list)
    status_action: str | None = Field(default=None)

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        return db_utils.normalize_macro_title(v)

    @field_validator("shortcut")
    @classmethod
    def validate_shortcut(cls, v: str) -> str:
        return db_utils.normalize_macro_shortcut(v)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        return db_utils.normalize_macro_category(v)

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        return db_utils.normalize_macro_content(v)

    @field_validator("status_action")
    @classmethod
    def validate_status_action(cls, v: str | None) -> str | None:
        return db_utils.normalize_macro_status_action(v)


class MacroUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=100)
    shortcut: str | None = Field(default=None, max_length=50)
    category: str | None = Field(default=None, max_length=50)
    content: str | None = Field(default=None, max_length=4000)
    tags: list[str] | None = Field(default=None)
    status_action: str | None = Field(default=None)

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_macro_title(v)

    @field_validator("shortcut")
    @classmethod
    def validate_shortcut(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_macro_shortcut(v)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_macro_category(v)

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_macro_content(v)

    @field_validator("status_action")
    @classmethod
    def validate_status_action(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_macro_status_action(v)


class MacroResponse(BaseModel):
    id: int
    title: str
    shortcut: str
    category: str
    content: str
    tags: list[str] = Field(default_factory=list)
    status_action: str | None = None
    variables: list[str] = Field(default_factory=list)
    created_at: str | None = None
    updated_at: str | None = None

    @model_validator(mode="before")
    @classmethod
    def populate_variables(cls, data: Any) -> Any:
        if isinstance(data, dict):
            content = data.get("content", "")
            if "variables" not in data or not data["variables"]:
                data["variables"] = extract_template_variables(content)
        return data


class MacroRenderRequest(BaseModel):
    variables: dict[str, Any] = Field(default_factory=dict)
    fallback_defaults: bool = Field(default=True)


class MacroRenderResponse(BaseModel):
    macro_id: int
    rendered_content: str
    unresolved_variables: list[str] = Field(default_factory=list)
    status_action: str | None = None


class MacroApplyRequest(BaseModel):
    macro_id: int | None = Field(default=None)
    shortcut: str | None = Field(default=None)
    variables: dict[str, Any] = Field(default_factory=dict)
    fallback_defaults: bool = Field(default=True)
    update_status: bool = Field(default=True)
    append_tags: bool = Field(default=True)
    model: str = Field(default="macro")

    @model_validator(mode="after")
    def validate_identifier(self) -> "MacroApplyRequest":
        if self.macro_id is None and not self.shortcut:
            raise ValueError("Either macro_id or shortcut must be specified.")
        return self


class MacroApplyResponse(BaseModel):
    session_id: str
    macro_id: int
    macro_title: str
    rendered_content: str
    applied_status: str | None = None
    applied_tags: list[str] = Field(default_factory=list)
    unresolved_variables: list[str] = Field(default_factory=list)
    created_at: str | None = None


class MacroCategoriesResponse(BaseModel):
    categories: list[str] = Field(default_factory=list)


class MacroSuggestionItem(BaseModel):
    macro_id: int
    title: str
    shortcut: str
    category: str
    content: str
    score: float = Field(ge=0.0, le=1.0)
    match_reasons: list[str] = Field(default_factory=list)
    detected_intent: str = "unknown"
    status_action: str | None = None
    tags: list[str] = Field(default_factory=list)
    suggested_variables: dict[str, str] = Field(default_factory=dict)
    rendered_preview: str = ""


class MacroSuggestRequest(BaseModel):
    query: str
    session_id: str | None = None
    category: str | None = None
    top_k: int = Field(default=3, ge=1, le=10)
    min_score: float = Field(default=0.3, ge=0.0, le=1.0)

    @field_validator("query")
    @classmethod
    def validate_query(cls, v: str) -> str:
        cleaned = v.strip() if v else ""
        if not cleaned:
            raise ValueError("Query string cannot be empty.")
        return cleaned


class MacroSuggestResponse(BaseModel):
    query: str
    detected_intent: str
    intent_confidence: float
    extracted_variables: dict[str, str] = Field(default_factory=dict)
    suggestions: list[MacroSuggestionItem] = Field(default_factory=list)
    total_matches: int = 0


class SessionMacroSuggestionsResponse(BaseModel):
    session_id: str
    latest_query: str | None = None
    detected_intent: str = "unknown"
    extracted_variables: dict[str, str] = Field(default_factory=dict)
    suggestions: list[MacroSuggestionItem] = Field(default_factory=list)
    total_matches: int = 0


class SLAPolicyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=MAX_SLA_POLICY_NAME_LENGTH)
    priority: str
    category: str = Field(default="general", max_length=MAX_SLA_CATEGORY_LENGTH)
    response_time_minutes: int = Field(gt=0)
    resolution_time_minutes: int = Field(gt=0)
    is_active: bool = True
    use_business_hours: bool = False

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = v.strip() if isinstance(v, str) else ""
        if not cleaned:
            raise ValueError("SLA policy name must not be blank.")
        if len(cleaned) > MAX_SLA_POLICY_NAME_LENGTH:
            raise ValueError(f"SLA policy name exceeds max length {MAX_SLA_POLICY_NAME_LENGTH}.")
        return cleaned

    @field_validator("priority", mode="before")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        cleaned = v.strip().lower() if isinstance(v, str) else ""
        if cleaned not in VALID_SESSION_PRIORITIES:
            raise ValueError(
                f"Invalid priority '{cleaned}'. Must be one of: {sorted(VALID_SESSION_PRIORITIES)}."
            )
        return cleaned

    @field_validator("category", mode="before")
    @classmethod
    def validate_category(cls, v: str | None) -> str:
        if v is None:
            return "general"
        cleaned = v.strip().lower() if isinstance(v, str) else "general"
        return cleaned or "general"

    @model_validator(mode="after")
    def validate_targets(self) -> "SLAPolicyCreateRequest":
        if self.resolution_time_minutes < self.response_time_minutes:
            raise ValueError(
                "resolution_time_minutes must be greater than or equal to response_time_minutes."
            )
        return self


class SLAPolicyUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=MAX_SLA_POLICY_NAME_LENGTH)
    priority: str | None = None
    category: str | None = Field(default=None, max_length=MAX_SLA_CATEGORY_LENGTH)
    response_time_minutes: int | None = Field(default=None, gt=0)
    resolution_time_minutes: int | None = Field(default=None, gt=0)
    is_active: bool | None = None
    use_business_hours: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip() if isinstance(v, str) else ""
        if not cleaned:
            raise ValueError("SLA policy name must not be blank.")
        return cleaned

    @field_validator("priority", mode="before")
    @classmethod
    def validate_priority(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip().lower() if isinstance(v, str) else ""
        if cleaned not in VALID_SESSION_PRIORITIES:
            raise ValueError(
                f"Invalid priority '{cleaned}'. Must be one of: {sorted(VALID_SESSION_PRIORITIES)}."
            )
        return cleaned

    @field_validator("category", mode="before")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip().lower() if isinstance(v, str) else ""
        return cleaned or "general"

    @model_validator(mode="after")
    def validate_targets(self) -> "SLAPolicyUpdateRequest":
        if (
            self.name is None
            and self.priority is None
            and self.category is None
            and self.response_time_minutes is None
            and self.resolution_time_minutes is None
            and self.is_active is None
            and self.use_business_hours is None
        ):
            raise ValueError("At least one SLA policy field must be provided for update.")
        if (
            self.response_time_minutes is not None
            and self.resolution_time_minutes is not None
            and self.resolution_time_minutes < self.response_time_minutes
        ):
            raise ValueError(
                "resolution_time_minutes must be greater than or equal to response_time_minutes."
            )
        return self


class SLAPolicyResponse(BaseModel):
    id: int
    name: str
    priority: str
    category: str
    response_time_minutes: int
    resolution_time_minutes: int
    is_active: bool
    use_business_hours: bool = False
    created_at: str | None = None
    updated_at: str | None = None


class SLAPoliciesListResponse(BaseModel):
    items: list[SLAPolicyResponse] = Field(default_factory=list)
    total: int = 0


class SessionSLAStatusResponse(BaseModel):
    session_id: str
    priority: str
    category: str
    status: str
    policy_id: int | None = None
    policy_name: str | None = None
    use_business_hours: bool = False
    response_target_minutes: int
    resolution_target_minutes: int
    session_started_at: str | None = None
    first_response_at: str | None = None
    response_due_at: str | None = None
    resolution_due_at: str | None = None
    response_met: bool = False
    resolution_met: bool = False
    response_breached: bool = False
    resolution_breached: bool = False
    response_approaching: bool = False
    resolution_approaching: bool = False
    breach_status: Literal["met", "healthy", "approaching_breach", "breached"] = "healthy"
    minutes_to_response_deadline: float | None = None
    minutes_to_resolution_deadline: float | None = None


class SLAAlertItem(BaseModel):
    session_id: str
    priority: str
    category: str
    event: str
    breach_type: str
    deadline_due_at: str | None = None
    minutes_remaining: float | None = None
    webhooks_dispatched: int = 0


class SLAAlertEvaluateRequest(BaseModel):
    approaching_threshold_minutes: int = Field(default=30, gt=0)


class SLAAlertEvaluateResponse(BaseModel):
    total_sessions_checked: int
    alerts_triggered: int
    alerts: list[SLAAlertItem] = Field(default_factory=list)


class SLAComplianceAnalyticsResponse(BaseModel):
    total_tracked_sessions: int
    compliance_rate: float
    met_sessions: int
    healthy_sessions: int
    approaching_breach_sessions: int
    breached_sessions: int
    avg_first_response_minutes: float
    priority_breakdown: dict[str, dict[str, int]] = Field(default_factory=dict)


class SupportAgentCreateRequest(BaseModel):
    id: str = Field(min_length=1, max_length=MAX_AGENT_ID_LENGTH)
    name: str = Field(min_length=1, max_length=MAX_AGENT_NAME_LENGTH)
    email: str = Field(min_length=3, max_length=MAX_AGENT_EMAIL_LENGTH)
    tier: str = Field(default=DEFAULT_AGENT_TIER)
    department: str = Field(default=DEFAULT_AGENT_DEPARTMENT)
    is_active: bool = True

    @field_validator("id")
    @classmethod
    def validate_id(cls, v: str) -> str:
        return db_utils.normalize_agent_id(v)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        return db_utils.normalize_agent_name(v)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return db_utils.normalize_agent_email(v)

    @field_validator("tier")
    @classmethod
    def validate_tier(cls, v: str) -> str:
        return db_utils.normalize_agent_tier(v)

    @field_validator("department")
    @classmethod
    def validate_department(cls, v: str) -> str:
        return db_utils.normalize_agent_department(v)


class SupportAgentUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=MAX_AGENT_NAME_LENGTH)
    email: str | None = Field(default=None, max_length=MAX_AGENT_EMAIL_LENGTH)
    tier: str | None = None
    department: str | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_agent_name(v)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_agent_email(v)

    @field_validator("tier")
    @classmethod
    def validate_tier(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_agent_tier(v)

    @field_validator("department")
    @classmethod
    def validate_department(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_agent_department(v)

    @model_validator(mode="after")
    def check_at_least_one_field(self) -> "SupportAgentUpdateRequest":
        if (
            self.name is None
            and self.email is None
            and self.tier is None
            and self.department is None
            and self.is_active is None
        ):
            raise ValueError("At least one agent field must be provided for update.")
        return self


class SupportAgentResponse(BaseModel):
    id: str
    name: str
    email: str
    tier: str
    department: str
    is_active: bool
    created_at: str | None = None
    updated_at: str | None = None


class SupportAgentListResponse(BaseModel):
    items: list[SupportAgentResponse] = Field(default_factory=list)
    total: int = 0


class SessionAssignmentRequest(BaseModel):
    agent_id: str | None = None
    tier: str | None = None
    assigned_by: str = "system"
    reason: str = ""

    @field_validator("agent_id")
    @classmethod
    def validate_agent_id(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip().lower()
        return cleaned or None

    @field_validator("tier")
    @classmethod
    def validate_tier(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_agent_tier(v)


class AutoAssignRequest(BaseModel):
    strategy: Literal["least_busy", "round_robin"] = "least_busy"
    target_tier: str | None = None
    department: str | None = None
    assigned_by: str = "system"

    @field_validator("target_tier")
    @classmethod
    def validate_target_tier(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return db_utils.normalize_agent_tier(v)


class SessionAssignmentRecord(BaseModel):
    id: int
    session_id: str
    assigned_by: str
    previous_agent: str | None = None
    new_agent: str | None = None
    previous_tier: str
    new_tier: str
    reason: str = ""
    assigned_at: str | None = None


class SessionAssignmentHistoryResponse(BaseModel):
    session_id: str
    items: list[SessionAssignmentRecord] = Field(default_factory=list)
    total: int = 0


class AgentWorkloadItem(BaseModel):
    agent: SupportAgentResponse
    active_sessions_count: int = 0
    resolved_sessions_count: int = 0
    total_sessions_count: int = 0


class AgentWorkloadResponse(BaseModel):
    agents: list[AgentWorkloadItem] = Field(default_factory=list)
    total_active_sessions: int = 0
    unassigned_active_sessions: int = 0
    tier_distribution: dict[str, int] = Field(default_factory=dict)


class BusinessHoursStatusResponse(BaseModel):
    is_open: bool
    current_time: str
    next_open_at: str | None = None
    timezone: str = "UTC"
    schedule: dict[str, str] = Field(default_factory=dict)
    day_name: str


# ============================================================================
# Knowledge Base Gap Detection, FAQ Article Drafting & Deflection Models
# ============================================================================


class KnowledgeGapItem(BaseModel):
    id: int
    query: str
    normalized_query: str
    category: str = "general"
    source_type: str = "unanswered_query"
    session_id: str | None = None
    frequency: int = 1
    priority: str = "medium"
    status: str = "open"
    linked_article_id: int | None = None
    notes: str = ""
    created_at: str | None = None
    updated_at: str | None = None


class KnowledgeGapCreateRequest(BaseModel):
    query: NonEmptyString = Field(max_length=500)
    category: str | None = Field(default=None, max_length=50)
    source_type: str | None = Field(default="manual", max_length=50)
    session_id: str | None = Field(default=None, max_length=100)
    priority: str | None = Field(default="medium", max_length=20)
    notes: str | None = Field(default="", max_length=2000)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        if v is not None:
            return db_utils.normalize_knowledge_category(v)
        return v

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str | None) -> str | None:
        if v is not None:
            return db_utils.normalize_session_priority(v)
        return v


class KnowledgeGapUpdateRequest(BaseModel):
    status: str | None = Field(default=None, max_length=20)
    priority: str | None = Field(default=None, max_length=20)
    category: str | None = Field(default=None, max_length=50)
    linked_article_id: int | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        if v is not None:
            return db_utils.normalize_knowledge_gap_status(v)
        return v

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str | None) -> str | None:
        if v is not None:
            return db_utils.normalize_session_priority(v)
        return v

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        if v is not None:
            return db_utils.normalize_knowledge_category(v)
        return v


class KnowledgeGapListResponse(BaseModel):
    items: list[KnowledgeGapItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class KnowledgeGapScanResponse(BaseModel):
    scanned_sessions_count: int = 0
    gaps_created: int = 0
    gaps_incremented: int = 0
    total_gaps_identified: int = 0
    gaps: list[KnowledgeGapItem] = Field(default_factory=list)


class KnowledgeArticleItem(BaseModel):
    id: int
    title: str
    category: str = "general"
    question_pattern: str = ""
    content_markdown: str
    tags: list[str] = Field(default_factory=list)
    source_session_id: str | None = None
    source_gap_id: int | None = None
    status: str = "draft"
    author: str = "support_agent"
    published_file_id: int | None = None
    published_collection: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class KnowledgeArticleCreateRequest(BaseModel):
    title: NonEmptyString = Field(max_length=200)
    content_markdown: NonEmptyString = Field(max_length=15000)
    category: str | None = Field(default="general", max_length=50)
    question_pattern: str | None = Field(default="", max_length=500)
    tags: list[str] | str | None = Field(default_factory=list)
    source_session_id: str | None = Field(default=None, max_length=100)
    source_gap_id: int | None = None
    author: str | None = Field(default="support_agent", max_length=100)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str:
        return db_utils.normalize_knowledge_category(v)


class KnowledgeArticleUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    content_markdown: str | None = Field(default=None, max_length=15000)
    category: str | None = Field(default=None, max_length=50)
    question_pattern: str | None = Field(default=None, max_length=500)
    tags: list[str] | str | None = None
    status: str | None = Field(default=None, max_length=20)
    author: str | None = Field(default=None, max_length=100)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        if v is not None:
            return db_utils.normalize_knowledge_category(v)
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        if v is not None:
            return db_utils.normalize_knowledge_article_status(v)
        return v


class KnowledgeArticleListResponse(BaseModel):
    items: list[KnowledgeArticleItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class KnowledgeArticlePublishRequest(BaseModel):
    collection: str = Field(default="default", max_length=100)
    chunking_strategy: str = Field(default="markdown", max_length=50)
    chunk_size: int = Field(default=1000, ge=100, le=5000)
    chunk_overlap: int = Field(default=200, ge=0, le=1000)


class KnowledgeArticlePublishResponse(BaseModel):
    article: KnowledgeArticleItem
    file_id: int
    collection: str
    indexed_in_vectorstore: bool = False
    linked_gap_resolved: bool = False


class SessionDraftArticleRequest(BaseModel):
    author: str | None = Field(default="support_agent", max_length=100)
    category: str | None = Field(default=None, max_length=50)
    link_gap_id: int | None = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        if v is not None:
            return db_utils.normalize_knowledge_category(v)
        return v


class KnowledgeBaseAnalyticsResponse(BaseModel):
    total_gaps: int = 0
    open_gaps_count: int = 0
    drafting_gaps_count: int = 0
    resolved_gaps_count: int = 0
    dismissed_gaps_count: int = 0
    gap_resolution_rate: float = 0.0
    total_gap_queries_logged: int = 0
    recurring_queries_count: int = 0
    category_distribution: dict[str, int] = Field(default_factory=dict)
    priority_distribution: dict[str, int] = Field(default_factory=dict)
    total_articles: int = 0
    draft_articles_count: int = 0
    published_articles_count: int = 0
    archived_articles_count: int = 0
    estimated_deflected_queries: int = 0


# --- Property Units Models ---


class UnitItem(BaseModel):
    id: str
    property_name: str
    unit_number: str
    building_name: str | None = None
    floor: int | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None
    monthly_rent: float = 0.0
    parking_spot: str | None = None
    gate_code: str | None = None
    wifi_ssid: str | None = None
    trash_day: str | None = None
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class UnitCreateRequest(BaseModel):
    id: str = Field(..., max_length=db_utils.MAX_UNIT_ID_LENGTH)
    property_name: str = Field(..., max_length=db_utils.MAX_PROPERTY_NAME_LENGTH)
    unit_number: str = Field(..., max_length=db_utils.MAX_UNIT_NUMBER_LENGTH)
    building_name: str | None = Field(default=None, max_length=100)
    floor: int | None = None
    address: str | None = Field(default=None, max_length=db_utils.MAX_ADDRESS_LENGTH)
    city: str | None = Field(default=None, max_length=db_utils.MAX_CITY_LENGTH)
    state: str | None = Field(default=None, max_length=db_utils.MAX_STATE_LENGTH)
    zip_code: str | None = Field(default=None, max_length=db_utils.MAX_ZIP_CODE_LENGTH)
    monthly_rent: float = Field(default=0.0, ge=0.0)
    parking_spot: str | None = Field(default=None, max_length=50)
    gate_code: str | None = Field(default=None, max_length=50)
    wifi_ssid: str | None = Field(default=None, max_length=100)
    trash_day: str | None = Field(default=None, max_length=50)
    notes: str | None = Field(default=None, max_length=db_utils.MAX_UNIT_NOTES_LENGTH)

    @field_validator("id")
    @classmethod
    def validate_unit_id(cls, v: str) -> str:
        return db_utils.normalize_unit_id(v)

    @field_validator("property_name")
    @classmethod
    def validate_property_name(cls, v: str) -> str:
        return db_utils.normalize_property_name(v)

    @field_validator("unit_number")
    @classmethod
    def validate_unit_number(cls, v: str) -> str:
        return db_utils.normalize_unit_number(v)


class UnitUpdateRequest(BaseModel):
    property_name: str | None = Field(default=None, max_length=db_utils.MAX_PROPERTY_NAME_LENGTH)
    unit_number: str | None = Field(default=None, max_length=db_utils.MAX_UNIT_NUMBER_LENGTH)
    building_name: str | None = Field(default=None, max_length=100)
    floor: int | None = None
    address: str | None = Field(default=None, max_length=db_utils.MAX_ADDRESS_LENGTH)
    city: str | None = Field(default=None, max_length=db_utils.MAX_CITY_LENGTH)
    state: str | None = Field(default=None, max_length=db_utils.MAX_STATE_LENGTH)
    zip_code: str | None = Field(default=None, max_length=db_utils.MAX_ZIP_CODE_LENGTH)
    monthly_rent: float | None = Field(default=None, ge=0.0)
    parking_spot: str | None = Field(default=None, max_length=50)
    gate_code: str | None = Field(default=None, max_length=50)
    wifi_ssid: str | None = Field(default=None, max_length=100)
    trash_day: str | None = Field(default=None, max_length=50)
    notes: str | None = Field(default=None, max_length=db_utils.MAX_UNIT_NOTES_LENGTH)

    @field_validator("property_name")
    @classmethod
    def validate_property_name(cls, v: str | None) -> str | None:
        return db_utils.normalize_property_name(v) if v is not None else None

    @field_validator("unit_number")
    @classmethod
    def validate_unit_number(cls, v: str | None) -> str | None:
        return db_utils.normalize_unit_number(v) if v is not None else None


class UnitResponse(BaseModel):
    unit: UnitItem


class UnitListResponse(BaseModel):
    items: list[UnitItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


# --- Tenants Models ---


class TenantItem(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: str
    phone: str
    unit_id: str | None = None
    lease_start: str
    lease_end: str
    monthly_rent: float = 0.0
    balance_due: float = 0.0
    status: str = "active"
    emergency_contact_name: str = ""
    emergency_contact_phone: str = ""
    notes: str = ""
    created_at: str | None = None
    updated_at: str | None = None


class TenantCreateRequest(BaseModel):
    id: str = Field(..., max_length=db_utils.MAX_TENANT_ID_LENGTH)
    first_name: str = Field(..., max_length=db_utils.MAX_TENANT_NAME_LENGTH)
    last_name: str = Field(..., max_length=db_utils.MAX_TENANT_NAME_LENGTH)
    email: str = Field(..., max_length=db_utils.MAX_TENANT_EMAIL_LENGTH)
    phone: str = Field(..., max_length=db_utils.MAX_TENANT_PHONE_LENGTH)
    unit_id: str | None = Field(default=None, max_length=db_utils.MAX_UNIT_ID_LENGTH)
    lease_start: str = Field(...)
    lease_end: str = Field(...)
    monthly_rent: float = Field(default=0.0, ge=0.0)
    balance_due: float = Field(default=0.0)
    status: str = Field(default="active")
    emergency_contact_name: str = Field(default="", max_length=db_utils.MAX_TENANT_NAME_LENGTH)
    emergency_contact_phone: str = Field(default="", max_length=db_utils.MAX_TENANT_PHONE_LENGTH)
    notes: str = Field(default="", max_length=db_utils.MAX_TENANT_NOTES_LENGTH)

    @field_validator("id")
    @classmethod
    def validate_tenant_id(cls, v: str) -> str:
        return db_utils.normalize_tenant_id(v)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return db_utils.normalize_tenant_email(v)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        return db_utils.normalize_tenant_phone(v)

    @field_validator("lease_start")
    @classmethod
    def validate_lease_start(cls, v: str) -> str:
        return db_utils.normalize_date_str(v, field_name="Lease start")

    @field_validator("lease_end")
    @classmethod
    def validate_lease_end(cls, v: str) -> str:
        return db_utils.normalize_date_str(v, field_name="Lease end")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        return db_utils.normalize_tenant_status(v)


class TenantUpdateRequest(BaseModel):
    first_name: str | None = Field(default=None, max_length=db_utils.MAX_TENANT_NAME_LENGTH)
    last_name: str | None = Field(default=None, max_length=db_utils.MAX_TENANT_NAME_LENGTH)
    email: str | None = Field(default=None, max_length=db_utils.MAX_TENANT_EMAIL_LENGTH)
    phone: str | None = Field(default=None, max_length=db_utils.MAX_TENANT_PHONE_LENGTH)
    unit_id: str | None = Field(default=None, max_length=db_utils.MAX_UNIT_ID_LENGTH)
    lease_start: str | None = Field(default=None)
    lease_end: str | None = Field(default=None)
    monthly_rent: float | None = Field(default=None, ge=0.0)
    balance_due: float | None = Field(default=None)
    status: str | None = Field(default=None)
    emergency_contact_name: str | None = Field(
        default=None, max_length=db_utils.MAX_TENANT_NAME_LENGTH
    )
    emergency_contact_phone: str | None = Field(
        default=None, max_length=db_utils.MAX_TENANT_PHONE_LENGTH
    )
    notes: str | None = Field(default=None, max_length=db_utils.MAX_TENANT_NOTES_LENGTH)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str | None) -> str | None:
        return db_utils.normalize_tenant_email(v) if v is not None else None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str | None) -> str | None:
        return db_utils.normalize_tenant_phone(v) if v is not None else None

    @field_validator("lease_start")
    @classmethod
    def validate_lease_start(cls, v: str | None) -> str | None:
        return db_utils.normalize_date_str(v, field_name="Lease start") if v is not None else None

    @field_validator("lease_end")
    @classmethod
    def validate_lease_end(cls, v: str | None) -> str | None:
        return db_utils.normalize_date_str(v, field_name="Lease end") if v is not None else None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        return db_utils.normalize_tenant_status(v) if v is not None else None


class TenantResponse(BaseModel):
    tenant: TenantItem


class TenantListResponse(BaseModel):
    items: list[TenantItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


# --- Session Linking & Context Models ---


class SessionTenantLinkRequest(BaseModel):
    tenant_id: str | None = Field(default=None, max_length=db_utils.MAX_TENANT_ID_LENGTH)
    unit_id: str | None = Field(default=None, max_length=db_utils.MAX_UNIT_ID_LENGTH)


class SessionTenantContextResponse(BaseModel):
    session_id: str
    tenant_id: str | None = None
    unit_id: str | None = None
    tenant: TenantItem | None = None
    unit: UnitItem | None = None


class TenantSupportHistorySessionItem(BaseModel):
    session_id: str
    label: str | None = None
    status: str = "active"
    priority: str = "medium"
    assigned_agent: str | None = None
    escalation_tier: str = "tier_1"
    tags: str = ""
    summary: str = ""
    resolution_notes: str = ""
    unit_id: str | None = None
    message_count: int = 0
    preview: str = ""
    created_at: str | None = None
    last_active: str | None = None
    rating: int | None = None
    feedback_score: float | None = None
    feedback_comment: str | None = None


class TenantSupportHistoryResponse(BaseModel):
    tenant: TenantItem
    total_sessions: int = 0
    sessions: list[TenantSupportHistorySessionItem] = Field(default_factory=list)


# --- Work Orders Models ---


class WorkOrderCategory(StrEnum):
    PLUMBING = "plumbing"
    HVAC = "hvac"
    ELECTRICAL = "electrical"
    APPLIANCE = "appliance"
    PEST = "pest"
    STRUCTURAL = "structural"
    SECURITY = "security"
    GENERAL = "general"


class WorkOrderPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EMERGENCY = "emergency"


class WorkOrderStatus(StrEnum):
    SUBMITTED = "submitted"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class EntryPermission(StrEnum):
    PERMISSION_GRANTED = "permission_granted"
    CALL_FIRST = "call_first"
    APPOINTMENT_ONLY = "appointment_only"


class WorkOrderItem(BaseModel):
    id: str
    unit_id: str
    tenant_id: str | None = None
    session_id: str | None = None
    title: str
    description: str
    category: str = "general"
    priority: str = "medium"
    status: str = "submitted"
    entry_permission: str = "permission_granted"
    assigned_to: str = ""
    scheduled_date: str = ""
    completed_at: str | None = None
    resolution_notes: str = ""
    estimated_cost: float | None = None
    actual_cost: float | None = None
    created_at: str | None = None
    updated_at: str | None = None


class WorkOrderCreateRequest(BaseModel):
    id: str | None = Field(default=None, max_length=db_utils.MAX_WORK_ORDER_ID_LENGTH)
    unit_id: str = Field(min_length=1, max_length=db_utils.MAX_UNIT_ID_LENGTH)
    title: str = Field(min_length=1, max_length=db_utils.MAX_WORK_ORDER_TITLE_LENGTH)
    description: str = Field(min_length=1, max_length=db_utils.MAX_WORK_ORDER_DESC_LENGTH)
    category: str = Field(default=db_utils.DEFAULT_WORK_ORDER_CATEGORY)
    priority: str = Field(default=db_utils.DEFAULT_WORK_ORDER_PRIORITY)
    status: str = Field(default=db_utils.DEFAULT_WORK_ORDER_STATUS)
    tenant_id: str | None = Field(default=None, max_length=db_utils.MAX_TENANT_ID_LENGTH)
    session_id: str | None = Field(default=None)
    entry_permission: str = Field(default=db_utils.DEFAULT_ENTRY_PERMISSION)
    assigned_to: str = Field(default="", max_length=db_utils.MAX_WORK_ORDER_ASSIGNEE_LENGTH)
    scheduled_date: str = Field(default="")
    resolution_notes: str = Field(default="", max_length=db_utils.MAX_WORK_ORDER_NOTES_LENGTH)
    estimated_cost: float | None = Field(default=None, ge=0.0)
    actual_cost: float | None = Field(default=None, ge=0.0)

    @field_validator("id")
    @classmethod
    def validate_id(cls, v: str | None) -> str | None:
        return db_utils.normalize_work_order_id(v) if v is not None else None

    @field_validator("unit_id")
    @classmethod
    def validate_unit_id(cls, v: str) -> str:
        return db_utils.normalize_unit_id(v)

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        return db_utils.normalize_work_order_title(v)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        return db_utils.normalize_work_order_category(v)

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        return db_utils.normalize_work_order_priority(v)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        return db_utils.normalize_work_order_status(v)

    @field_validator("entry_permission")
    @classmethod
    def validate_entry_permission(cls, v: str) -> str:
        return db_utils.normalize_entry_permission(v)


class WorkOrderUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=db_utils.MAX_WORK_ORDER_TITLE_LENGTH)
    description: str | None = Field(default=None, max_length=db_utils.MAX_WORK_ORDER_DESC_LENGTH)
    category: str | None = Field(default=None)
    priority: str | None = Field(default=None)
    status: str | None = Field(default=None)
    entry_permission: str | None = Field(default=None)
    assigned_to: str | None = Field(
        default=None, max_length=db_utils.MAX_WORK_ORDER_ASSIGNEE_LENGTH
    )
    scheduled_date: str | None = Field(default=None)
    completed_at: str | None = Field(default=None)
    resolution_notes: str | None = Field(
        default=None, max_length=db_utils.MAX_WORK_ORDER_NOTES_LENGTH
    )
    estimated_cost: float | None = Field(default=None, ge=0.0)
    actual_cost: float | None = Field(default=None, ge=0.0)
    unit_id: str | None = Field(default=None, max_length=db_utils.MAX_UNIT_ID_LENGTH)
    tenant_id: str | None = Field(default=None, max_length=db_utils.MAX_TENANT_ID_LENGTH)

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str | None) -> str | None:
        return db_utils.normalize_work_order_title(v) if v is not None else None

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        return db_utils.normalize_work_order_category(v) if v is not None else None

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str | None) -> str | None:
        return db_utils.normalize_work_order_priority(v) if v is not None else None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        return db_utils.normalize_work_order_status(v) if v is not None else None

    @field_validator("entry_permission")
    @classmethod
    def validate_entry_permission(cls, v: str | None) -> str | None:
        return db_utils.normalize_entry_permission(v) if v is not None else None


class WorkOrderFromSessionRequest(BaseModel):
    title: str = Field(min_length=1, max_length=db_utils.MAX_WORK_ORDER_TITLE_LENGTH)
    description: str = Field(min_length=1, max_length=db_utils.MAX_WORK_ORDER_DESC_LENGTH)
    category: str = Field(default=db_utils.DEFAULT_WORK_ORDER_CATEGORY)
    priority: str = Field(default=db_utils.DEFAULT_WORK_ORDER_PRIORITY)
    entry_permission: str = Field(default=db_utils.DEFAULT_ENTRY_PERMISSION)
    assigned_to: str = Field(default="", max_length=db_utils.MAX_WORK_ORDER_ASSIGNEE_LENGTH)
    scheduled_date: str = Field(default="")
    estimated_cost: float | None = Field(default=None, ge=0.0)
    unit_id: str | None = Field(default=None, max_length=db_utils.MAX_UNIT_ID_LENGTH)
    tenant_id: str | None = Field(default=None, max_length=db_utils.MAX_TENANT_ID_LENGTH)


class WorkOrderResponse(BaseModel):
    work_order: WorkOrderItem


class WorkOrderListResponse(BaseModel):
    items: list[WorkOrderItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class WorkOrderMetricsResponse(BaseModel):
    total_work_orders: int = 0
    open_work_orders: int = 0
    emergency_work_orders: int = 0
    in_progress_work_orders: int = 0
    completed_work_orders: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    by_priority: dict[str, int] = Field(default_factory=dict)
    by_category: dict[str, int] = Field(default_factory=dict)
    total_estimated_cost: float = 0.0
    total_actual_cost: float = 0.0


class TransactionType(StrEnum):
    RENT = "rent"
    SECURITY_DEPOSIT = "security_deposit"
    LATE_FEE = "late_fee"
    UTILITY = "utility"
    PARKING_FEE = "parking_fee"
    PET_RENT = "pet_rent"
    MAINTENANCE_CHARGE = "maintenance_charge"
    PAYMENT = "payment"
    CREDIT_REFUND = "credit_refund"


class TransactionStatus(StrEnum):
    POSTED = "posted"
    PENDING = "pending"
    PAID = "paid"
    OVERDUE = "overdue"
    WAIVED = "waived"
    REFUNDED = "refunded"


class PaymentMethod(StrEnum):
    NONE = ""
    ACH = "ach"
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    CHECK = "check"
    MONEY_ORDER = "money_order"
    CASHIER_CHECK = "cashier_check"
    ONLINE_PORTAL = "online_portal"


class BillingTransactionItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    session_id: str | None = None
    transaction_type: str = "rent"
    amount: float
    status: str = "posted"
    due_date: str = ""
    paid_at: str | None = None
    payment_method: str = ""
    reference_number: str = ""
    description: str
    notes: str = ""
    created_at: str | None = None
    updated_at: str | None = None


class BillingTransactionCreateRequest(BaseModel):
    id: str | None = Field(default=None, max_length=db_utils.MAX_TRANSACTION_ID_LENGTH)
    tenant_id: str = Field(min_length=1, max_length=db_utils.MAX_TENANT_ID_LENGTH)
    unit_id: str = Field(min_length=1, max_length=db_utils.MAX_UNIT_ID_LENGTH)
    description: str = Field(min_length=1, max_length=db_utils.MAX_TRANSACTION_DESC_LENGTH)
    amount: float = Field(gt=0.0)
    transaction_type: str = Field(default=db_utils.DEFAULT_TRANSACTION_TYPE)
    status: str = Field(default=db_utils.DEFAULT_TRANSACTION_STATUS)
    due_date: str = Field(default="")
    paid_at: str | None = Field(default=None)
    payment_method: str = Field(default=db_utils.DEFAULT_PAYMENT_METHOD)
    reference_number: str = Field(default="", max_length=db_utils.MAX_TRANSACTION_REF_LENGTH)
    session_id: str | None = Field(default=None)
    notes: str = Field(default="", max_length=db_utils.MAX_TRANSACTION_NOTES_LENGTH)

    @field_validator("id")
    @classmethod
    def validate_id(cls, v: str | None) -> str | None:
        return db_utils.normalize_transaction_id(v) if v is not None else None

    @field_validator("tenant_id")
    @classmethod
    def validate_tenant_id(cls, v: str) -> str:
        return db_utils.normalize_tenant_id(v)

    @field_validator("unit_id")
    @classmethod
    def validate_unit_id(cls, v: str) -> str:
        return db_utils.normalize_unit_id(v)

    @field_validator("transaction_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        return db_utils.normalize_transaction_type(v)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        return db_utils.normalize_transaction_status(v)

    @field_validator("payment_method")
    @classmethod
    def validate_method(cls, v: str) -> str:
        return db_utils.normalize_payment_method(v)


class BillingTransactionUpdateRequest(BaseModel):
    status: str | None = Field(default=None)
    description: str | None = Field(default=None, max_length=db_utils.MAX_TRANSACTION_DESC_LENGTH)
    due_date: str | None = Field(default=None)
    paid_at: str | None = Field(default=None)
    payment_method: str | None = Field(default=None)
    reference_number: str | None = Field(
        default=None, max_length=db_utils.MAX_TRANSACTION_REF_LENGTH
    )
    notes: str | None = Field(default=None, max_length=db_utils.MAX_TRANSACTION_NOTES_LENGTH)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        return db_utils.normalize_transaction_status(v) if v is not None else None

    @field_validator("payment_method")
    @classmethod
    def validate_method(cls, v: str | None) -> str | None:
        return db_utils.normalize_payment_method(v) if v is not None else None


class TenantPaymentRequest(BaseModel):
    amount: float = Field(gt=0.0)
    payment_method: str = Field(default="online_portal")
    reference_number: str = Field(default="", max_length=db_utils.MAX_TRANSACTION_REF_LENGTH)
    description: str = Field(
        default="Resident Rent Payment", max_length=db_utils.MAX_TRANSACTION_DESC_LENGTH
    )
    session_id: str | None = Field(default=None)
    notes: str = Field(default="", max_length=db_utils.MAX_TRANSACTION_NOTES_LENGTH)
    transaction_id: str | None = Field(default=None, max_length=db_utils.MAX_TRANSACTION_ID_LENGTH)

    @field_validator("payment_method")
    @classmethod
    def validate_method(cls, v: str) -> str:
        return db_utils.normalize_payment_method(v)

    @field_validator("transaction_id")
    @classmethod
    def validate_tx_id(cls, v: str | None) -> str | None:
        return db_utils.normalize_transaction_id(v) if v is not None else None


class TenantPaymentResponse(BaseModel):
    transaction: BillingTransactionItem
    previous_balance: float
    new_balance: float
    amount_paid: float
    tenant_status: str


class BillingTransactionResponse(BaseModel):
    transaction: BillingTransactionItem


class BillingTransactionListResponse(BaseModel):
    items: list[BillingTransactionItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class TenantLedgerSummaryResponse(BaseModel):
    tenant_id: str
    unit_id: str
    current_balance: float
    monthly_rent: float
    total_charges: float
    total_payments: float
    overdue_amount: float
    overdue_count: int
    tenant_status: str
    last_payment: BillingTransactionItem | None = None
    recent_transactions: list[BillingTransactionItem] = Field(default_factory=list)


class BillingMetricsResponse(BaseModel):
    total_transactions: int = 0
    total_billed: float = 0.0
    total_collected: float = 0.0
    collection_rate: float = 0.0
    total_outstanding: float = 0.0
    overdue_transactions_count: int = 0
    overdue_tenants_count: int = 0
    by_type: dict[str, int] = Field(default_factory=dict)
    by_status: dict[str, int] = Field(default_factory=dict)
    by_payment_method: dict[str, int] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Lease Renewal Models (v0.38.0)
# ---------------------------------------------------------------------------


class LeaseRenewalItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    session_id: str | None = None
    current_rent: float
    proposed_rent: float
    term_months: int = 12
    start_date: str
    end_date: str
    concession_amount: float = 0.0
    concession_notes: str = ""
    security_deposit_change: float = 0.0
    status: str = "offered"
    expires_at: str
    signature_name: str = ""
    signature_ip: str = ""
    signed_at: str | None = None
    notes: str = ""
    document_file_id: int | None = None
    created_at: str
    updated_at: str


class LeaseRenewalCreateRequest(BaseModel):
    tenant_id: str
    unit_id: str | None = None
    proposed_rent: float | None = Field(default=None, gt=0.0)
    current_rent: float | None = Field(default=None, ge=0.0)
    term_months: int = Field(default=12)
    start_date: str | None = None
    end_date: str | None = None
    concession_amount: float = Field(default=0.0, ge=0.0)
    concession_notes: str = Field(default="", max_length=db_utils.MAX_CONCESSION_NOTES_LENGTH)
    security_deposit_change: float = Field(default=0.0)
    status: str = Field(default="offered")
    expires_at: str | None = None
    session_id: str | None = None
    notes: str = Field(default="", max_length=db_utils.MAX_LEASE_RENEWAL_NOTES_LENGTH)
    renewal_id: str | None = Field(default=None, max_length=db_utils.MAX_LEASE_RENEWAL_ID_LENGTH)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        return db_utils.normalize_lease_renewal_status(v)

    @field_validator("term_months")
    @classmethod
    def validate_term(cls, v: int) -> int:
        return db_utils.normalize_renewal_term_months(v)

    @field_validator("renewal_id")
    @classmethod
    def validate_id(cls, v: str | None) -> str | None:
        return db_utils.normalize_lease_renewal_id(v) if v is not None else None


class LeaseRenewalUpdateRequest(BaseModel):
    proposed_rent: float | None = Field(default=None, gt=0.0)
    term_months: int | None = Field(default=None)
    start_date: str | None = None
    end_date: str | None = None
    concession_amount: float | None = Field(default=None, ge=0.0)
    concession_notes: str | None = Field(
        default=None, max_length=db_utils.MAX_CONCESSION_NOTES_LENGTH
    )
    security_deposit_change: float | None = Field(default=None)
    status: str | None = Field(default=None)
    expires_at: str | None = None
    notes: str | None = Field(default=None, max_length=db_utils.MAX_LEASE_RENEWAL_NOTES_LENGTH)
    document_file_id: int | None = Field(default=None)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        return db_utils.normalize_lease_renewal_status(v) if v is not None else None

    @field_validator("term_months")
    @classmethod
    def validate_term(cls, v: int | None) -> int | None:
        return db_utils.normalize_renewal_term_months(v) if v is not None else None


class LeaseRenewalSignRequest(BaseModel):
    signature_name: str = Field(min_length=1, max_length=db_utils.MAX_SIGNATURE_NAME_LENGTH)
    signature_ip: str = Field(default="127.0.0.1", max_length=db_utils.MAX_SIGNATURE_IP_LENGTH)
    signed_at: str | None = None
    notes: str | None = Field(default=None, max_length=db_utils.MAX_LEASE_RENEWAL_NOTES_LENGTH)


class LeaseRenewalResponse(BaseModel):
    renewal: LeaseRenewalItem


class LeaseRenewalListResponse(BaseModel):
    items: list[LeaseRenewalItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class LeaseRenewalDocumentPublishRequest(BaseModel):
    collection: str = "default"
    chunking_strategy: str = "markdown"
    chunk_size: int = 1000
    chunk_overlap: int = 200


class LeaseRenewalDocumentPublishResponse(BaseModel):
    renewal_id: str
    file_id: int
    filename: str
    collection: str
    sha256: str
    content_length: int
    indexed_in_chroma: bool


class LeaseRenewalMetricsResponse(BaseModel):
    total_renewals: int = 0
    signed_renewals: int = 0
    pending_renewals: int = 0
    draft_renewals: int = 0
    declined_renewals: int = 0
    renewal_rate: float = 0.0
    avg_rent_increase_pct: float = 0.0
    by_status: dict[str, int] = Field(default_factory=dict)
    by_term: dict[str, int] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Resident Move-In/Move-Out Inspection & Turnover Models (v0.39.0)
# ---------------------------------------------------------------------------


class InspectionItemSchema(BaseModel):
    id: str | None = None
    room: str = Field(min_length=1, max_length=100)
    item_name: str = Field(min_length=1, max_length=120)
    condition: str = Field(default="good")
    notes: str = Field(default="", max_length=db_utils.MAX_INSPECTION_NOTES_LENGTH)
    photo_count: int = Field(default=0, ge=0)
    action_needed: str = Field(default="none")
    estimated_cost: float = Field(default=0.0, ge=0.0)

    @field_validator("condition")
    @classmethod
    def validate_item_condition(cls, v: str) -> str:
        return db_utils.normalize_inspection_condition(v)

    @field_validator("action_needed")
    @classmethod
    def validate_action(cls, v: str) -> str:
        cleaned = (v or "").strip().lower()
        if not cleaned:
            return "none"
        if cleaned not in db_utils.VALID_INSPECTION_ITEM_ACTIONS:
            valid_actions = ", ".join(sorted(db_utils.VALID_INSPECTION_ITEM_ACTIONS))
            raise ValueError(
                f"Invalid action_needed '{cleaned}'. Expected one of: {valid_actions}."
            )
        return cleaned


class InspectionRecord(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    session_id: str | None = None
    inspection_type: str = "move_out"
    scheduled_date: str
    completed_date: str | None = None
    inspector_name: str = "Property Inspector"
    status: str = "scheduled"
    overall_condition: str = "good"
    items: list[dict[str, Any]] = Field(default_factory=list)
    deposit_deduction_total: float = 0.0
    deposit_refund_amount: float = 0.0
    key_return_status: str = "pending"
    notes: str = ""
    document_file_id: int | None = None
    created_at: str
    updated_at: str


class InspectionCreateRequest(BaseModel):
    tenant_id: str = Field(min_length=1, max_length=db_utils.MAX_INSPECTION_ID_LENGTH)
    unit_id: str | None = Field(default=None, max_length=db_utils.MAX_INSPECTION_ID_LENGTH)
    inspection_type: str = Field(default="move_out")
    scheduled_date: str | None = None
    inspector_name: str = Field(
        default="Property Inspector", max_length=db_utils.MAX_INSPECTOR_NAME_LENGTH
    )
    status: str = Field(default="scheduled")
    overall_condition: str = Field(default="good")
    items: list[InspectionItemSchema] | None = None
    deposit_deduction_total: float = Field(default=0.0, ge=0.0)
    deposit_refund_amount: float = Field(default=0.0, ge=0.0)
    key_return_status: str = Field(default="pending")
    notes: str = Field(default="", max_length=db_utils.MAX_INSPECTION_NOTES_LENGTH)
    session_id: str | None = None
    insp_id: str | None = Field(default=None, max_length=db_utils.MAX_INSPECTION_ID_LENGTH)

    @field_validator("inspection_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        return db_utils.normalize_inspection_type(v)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        return db_utils.normalize_inspection_status(v)

    @field_validator("overall_condition")
    @classmethod
    def validate_condition(cls, v: str) -> str:
        return db_utils.normalize_inspection_condition(v)

    @field_validator("key_return_status")
    @classmethod
    def validate_key_return(cls, v: str) -> str:
        return db_utils.normalize_key_return_status(v)

    @field_validator("insp_id")
    @classmethod
    def validate_id(cls, v: str | None) -> str | None:
        return db_utils.normalize_inspection_id(v) if v is not None else None


class InspectionUpdateRequest(BaseModel):
    scheduled_date: str | None = None
    completed_date: str | None = None
    inspector_name: str | None = Field(default=None, max_length=db_utils.MAX_INSPECTOR_NAME_LENGTH)
    status: str | None = None
    overall_condition: str | None = None
    items: list[InspectionItemSchema] | None = None
    deposit_deduction_total: float | None = Field(default=None, ge=0.0)
    deposit_refund_amount: float | None = Field(default=None, ge=0.0)
    key_return_status: str | None = None
    notes: str | None = Field(default=None, max_length=db_utils.MAX_INSPECTION_NOTES_LENGTH)
    document_file_id: int | None = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        return db_utils.normalize_inspection_status(v) if v is not None else None

    @field_validator("overall_condition")
    @classmethod
    def validate_condition(cls, v: str | None) -> str | None:
        return db_utils.normalize_inspection_condition(v) if v is not None else None

    @field_validator("key_return_status")
    @classmethod
    def validate_key_return(cls, v: str | None) -> str | None:
        return db_utils.normalize_key_return_status(v) if v is not None else None


class InspectionCompleteRequest(BaseModel):
    deposit_held: float | None = Field(default=None, ge=0.0)
    key_return_status: str | None = None
    overall_condition: str | None = None
    notes: str | None = Field(default=None, max_length=db_utils.MAX_INSPECTION_NOTES_LENGTH)
    items: list[InspectionItemSchema] | None = None

    @field_validator("key_return_status")
    @classmethod
    def validate_key_return(cls, v: str | None) -> str | None:
        return db_utils.normalize_key_return_status(v) if v is not None else None

    @field_validator("overall_condition")
    @classmethod
    def validate_condition(cls, v: str | None) -> str | None:
        return db_utils.normalize_inspection_condition(v) if v is not None else None


class InspectionWorkOrderConversionRequest(BaseModel):
    item_id: str = Field(min_length=1, max_length=120)
    title: str | None = Field(default=None, max_length=db_utils.MAX_WORK_ORDER_TITLE_LENGTH)
    category: str = Field(default="general")
    priority: str = Field(default="medium")
    assigned_to: str | None = Field(
        default=None, max_length=db_utils.MAX_WORK_ORDER_ASSIGNEE_LENGTH
    )
    scheduled_date: str | None = None


class InspectionResponse(BaseModel):
    inspection: InspectionRecord


class InspectionListResponse(BaseModel):
    items: list[InspectionRecord] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class InspectionMetricsResponse(BaseModel):
    total_inspections: int = 0
    scheduled_count: int = 0
    in_progress_count: int = 0
    completed_count: int = 0
    cancelled_count: int = 0
    move_in_count: int = 0
    move_out_count: int = 0
    other_type_count: int = 0
    total_deposit_deductions: float = 0.0
    total_deposit_refunds: float = 0.0
    condition_counts: dict[str, int] = Field(default_factory=dict)


class SessionInspectionCreateRequest(BaseModel):
    inspection_type: str = Field(default="move_out")
    scheduled_date: str | None = None
    inspector_name: str = Field(
        default="Property Inspector", max_length=db_utils.MAX_INSPECTOR_NAME_LENGTH
    )
    overall_condition: str = Field(default="good")
    notes: str = Field(default="", max_length=db_utils.MAX_INSPECTION_NOTES_LENGTH)

    @field_validator("inspection_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        return db_utils.normalize_inspection_type(v)

    @field_validator("overall_condition")
    @classmethod
    def validate_condition(cls, v: str) -> str:
        return db_utils.normalize_inspection_condition(v)


class InspectionDocumentPublishRequest(BaseModel):
    collection: str = "default"
    chunking_strategy: str = "markdown"
    chunk_size: int = 1000
    chunk_overlap: int = 200


class InspectionDocumentPublishResponse(BaseModel):
    inspection_id: str
    file_id: int
    filename: str
    collection: str
    sha256: str
    content_length: int
    indexed_in_chroma: bool


class VendorItem(BaseModel):
    id: str
    name: str
    trade: str = "general"
    contact_name: str = ""
    email: str = ""
    phone: str = ""
    hourly_rate: float | None = None
    status: str = "active"
    notes: str = ""
    created_at: str | None = None
    updated_at: str | None = None


class VendorCreateRequest(BaseModel):
    id: str | None = Field(default=None, max_length=vendors.MAX_VENDOR_ID_LENGTH)
    name: str = Field(min_length=1, max_length=vendors.MAX_VENDOR_NAME_LENGTH)
    trade: str = Field(default=db_utils.DEFAULT_WORK_ORDER_CATEGORY)
    contact_name: str = Field(default="", max_length=vendors.MAX_VENDOR_CONTACT_LENGTH)
    email: str = Field(default="", max_length=vendors.MAX_VENDOR_CONTACT_LENGTH)
    phone: str = Field(default="", max_length=vendors.MAX_VENDOR_CONTACT_LENGTH)
    hourly_rate: float | None = Field(default=None, ge=0.0)
    status: str = Field(default=vendors.DEFAULT_VENDOR_STATUS)
    notes: str = Field(default="", max_length=vendors.MAX_VENDOR_NOTES_LENGTH)

    @field_validator("id")
    @classmethod
    def validate_id(cls, v: str | None) -> str | None:
        return vendors.normalize_vendor_id(v) if v is not None else None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        return vendors.normalize_vendor_name(v)

    @field_validator("trade")
    @classmethod
    def validate_trade(cls, v: str) -> str:
        return vendors.normalize_vendor_trade(v)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        return vendors.normalize_vendor_status(v)


class VendorUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=vendors.MAX_VENDOR_NAME_LENGTH)
    trade: str | None = Field(default=None)
    contact_name: str | None = Field(default=None, max_length=vendors.MAX_VENDOR_CONTACT_LENGTH)
    email: str | None = Field(default=None, max_length=vendors.MAX_VENDOR_CONTACT_LENGTH)
    phone: str | None = Field(default=None, max_length=vendors.MAX_VENDOR_CONTACT_LENGTH)
    hourly_rate: float | None = Field(default=None, ge=0.0)
    status: str | None = Field(default=None)
    notes: str | None = Field(default=None, max_length=vendors.MAX_VENDOR_NOTES_LENGTH)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str | None) -> str | None:
        return vendors.normalize_vendor_name(v) if v is not None else None

    @field_validator("trade")
    @classmethod
    def validate_trade(cls, v: str | None) -> str | None:
        return vendors.normalize_vendor_trade(v) if v is not None else None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        return vendors.normalize_vendor_status(v) if v is not None else None


class VendorResponse(BaseModel):
    vendor: VendorItem


class VendorListResponse(BaseModel):
    items: list[VendorItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class VendorDispatchItem(BaseModel):
    id: str
    vendor_id: str
    work_order_id: str
    status: str = "dispatched"
    agreed_cost: float | None = None
    final_cost: float | None = None
    rating: int | None = None
    feedback: str = ""
    dispatched_at: str
    completed_at: str | None = None


class VendorDispatchRequest(BaseModel):
    vendor_id: str = Field(min_length=1, max_length=vendors.MAX_VENDOR_ID_LENGTH)
    agreed_cost: float | None = Field(default=None, ge=0.0)
    scheduled_date: str | None = Field(default=None)


class VendorDispatchCompleteRequest(BaseModel):
    final_cost: float | None = Field(default=None, ge=0.0)
    rating: int | None = Field(default=None, ge=vendors.MIN_RATING, le=vendors.MAX_RATING)
    feedback: str = Field(default="", max_length=vendors.MAX_VENDOR_NOTES_LENGTH)
    resolution_notes: str = Field(default="", max_length=db_utils.MAX_WORK_ORDER_NOTES_LENGTH)


class VendorDispatchResponse(BaseModel):
    dispatch: VendorDispatchItem


class VendorDispatchListResponse(BaseModel):
    items: list[VendorDispatchItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class VendorPerformanceItem(BaseModel):
    vendor_id: str
    name: str
    trade: str = "general"
    completed_jobs: int = 0
    average_rating: float | None = None
    total_spend: float = 0.0


class VendorMetricsResponse(BaseModel):
    total_vendors: int = 0
    active_vendors: int = 0
    vendors_by_trade: dict[str, int] = Field(default_factory=dict)
    total_dispatches: int = 0
    active_dispatches: int = 0
    completed_dispatches: int = 0
    cancelled_dispatches: int = 0
    completion_rate: float = 0.0
    average_rating: float | None = None
    total_spend: float = 0.0
    vendors: list[VendorPerformanceItem] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Package & Parcel Delivery Models (v0.42.0)
# ---------------------------------------------------------------------------


class PackageCarrier(StrEnum):
    AMAZON = "Amazon"
    UPS = "UPS"
    FEDEX = "FedEx"
    USPS = "USPS"
    DHL = "DHL"
    ONTRAC = "OnTrac"
    OTHER = "Other"


class PackageStatus(StrEnum):
    DELIVERED = "delivered"
    PICKED_UP = "picked_up"
    RETURNED = "returned"
    EXPIRED = "expired"


class PackageItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    carrier: str = "Amazon"
    tracking_number: str
    pickup_pin: str
    location: str = "Locker Room"
    status: str = "delivered"
    delivered_at: str
    picked_up_at: str | None = None
    notes: str = ""
    created_at: str | None = None
    updated_at: str | None = None


class PackageCreateRequest(BaseModel):
    tenant_id: str = Field(min_length=1, max_length=db_utils.MAX_TENANT_ID_LENGTH)
    unit_id: str = Field(min_length=1, max_length=db_utils.MAX_UNIT_ID_LENGTH)
    carrier: str = Field(default="Amazon", max_length=packages.MAX_CARRIER_LENGTH)
    tracking_number: str = Field(min_length=1, max_length=packages.MAX_TRACKING_LENGTH)
    pickup_pin: str | None = Field(default=None, max_length=packages.PIN_MAX_LENGTH)
    location: str = Field(default="Locker Bay 1", max_length=packages.MAX_LOCATION_LENGTH)
    notes: str = Field(default="", max_length=packages.MAX_NOTES_LENGTH)
    delivered_at: str | None = Field(default=None)


class PackageUpdateRequest(BaseModel):
    location: str | None = Field(default=None, max_length=packages.MAX_LOCATION_LENGTH)
    notes: str | None = Field(default=None, max_length=packages.MAX_NOTES_LENGTH)
    status: str | None = Field(default=None)


class PackagePickupRequest(BaseModel):
    pickup_pin: str = Field(min_length=packages.PIN_MIN_LENGTH, max_length=packages.PIN_MAX_LENGTH)
    picked_up_at: str | None = Field(default=None)


class PackageResponse(BaseModel):
    package: PackageItem


class PackageListResponse(BaseModel):
    items: list[PackageItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class PackageMetricsResponse(BaseModel):
    total_packages: int = 0
    delivered_packages: int = 0
    picked_up_packages: int = 0
    returned_packages: int = 0
    expired_packages: int = 0
    carrier_breakdown: dict[str, int] = Field(default_factory=dict)
    average_pickup_hours: float = 0.0
    oldest_pending_hours: float = 0.0


class SessionIntakePackageRequest(BaseModel):
    carrier: str = Field(default="Amazon", max_length=packages.MAX_CARRIER_LENGTH)
    tracking_number: str = Field(min_length=1, max_length=packages.MAX_TRACKING_LENGTH)
    pickup_pin: str | None = Field(default=None, max_length=packages.PIN_MAX_LENGTH)
    location: str = Field(default="Locker Bay 1", max_length=packages.MAX_LOCATION_LENGTH)
    notes: str = Field(default="", max_length=packages.MAX_NOTES_LENGTH)


# ---------------------------------------------------------------------------
# Community Amenity Reservations & Common Area Bookings Models (v0.43.0)
# ---------------------------------------------------------------------------


class AmenityCategory(StrEnum):
    CLUBHOUSE = "clubhouse"
    ROOFTOP = "rooftop"
    BBQ_PAVILION = "bbq_pavilion"
    GUEST_SUITE = "guest_suite"
    FITNESS_STUDIO = "fitness_studio"
    POOLSIDE_CABANA = "poolside_cabana"
    CONFERENCE_ROOM = "conference_room"
    OTHER = "other"


class ReservationStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class AmenityItem(BaseModel):
    id: str
    name: str
    category: str
    description: str = ""
    capacity: int = 20
    hourly_rate: float = 0.0
    deposit_amount: float = 0.0
    opening_hour: int = 8
    closing_hour: int = 22
    is_active: bool = True
    rules: str = ""
    created_at: str | None = None
    updated_at: str | None = None


class AmenityCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(default="clubhouse")
    description: str = Field(default="", max_length=1000)
    capacity: int = Field(default=20, gt=0)
    hourly_rate: float = Field(default=0.0, ge=0.0)
    deposit_amount: float = Field(default=0.0, ge=0.0)
    opening_hour: int = Field(default=8, ge=0, le=23)
    closing_hour: int = Field(default=22, ge=0, le=23)
    is_active: bool = True
    rules: str = Field(default="", max_length=2000)


class AmenityUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    category: str | None = None
    description: str | None = Field(default=None, max_length=1000)
    capacity: int | None = Field(default=None, gt=0)
    hourly_rate: float | None = Field(default=None, ge=0.0)
    deposit_amount: float | None = Field(default=None, ge=0.0)
    opening_hour: int | None = Field(default=None, ge=0, le=23)
    closing_hour: int | None = Field(default=None, ge=0, le=23)
    is_active: bool | None = None
    rules: str | None = Field(default=None, max_length=2000)


class AmenityResponse(BaseModel):
    amenity: AmenityItem


class AmenityListResponse(BaseModel):
    items: list[AmenityItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 100
    offset: int = 0


class ReservationItem(BaseModel):
    id: str
    amenity_id: str
    tenant_id: str
    unit_id: str
    start_time: str
    end_time: str
    attendees_count: int = 1
    status: str = "confirmed"
    total_fee: float = 0.0
    deposit_paid: float = 0.0
    notes: str = ""
    created_at: str | None = None
    updated_at: str | None = None
    amenity_name: str | None = None
    amenity_category: str | None = None
    amenity_hourly_rate: float | None = None


class ReservationCreateRequest(BaseModel):
    amenity_id: str
    tenant_id: str
    unit_id: str
    start_time: str
    end_time: str
    attendees_count: int = Field(default=1, gt=0)
    status: str = Field(default="confirmed")
    notes: str = Field(default="", max_length=2000)


class ReservationUpdateRequest(BaseModel):
    status: str | None = None
    notes: str | None = Field(default=None, max_length=2000)


class ReservationResponse(BaseModel):
    reservation: ReservationItem


class ReservationListResponse(BaseModel):
    items: list[ReservationItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 100
    offset: int = 0


class AmenityMetricsResponse(BaseModel):
    active_amenities_count: int = 0
    total_reservations: int = 0
    confirmed_count: int = 0
    pending_count: int = 0
    cancelled_count: int = 0
    completed_count: int = 0
    total_revenue: float = 0.0
    total_deposits_held: float = 0.0
    amenity_usage_breakdown: dict[str, int] = Field(default_factory=dict)


class SessionCreateReservationRequest(BaseModel):
    amenity_id: str
    start_time: str
    end_time: str
    attendees_count: int = Field(default=1, gt=0)
    status: str = Field(default="confirmed")
    notes: str = Field(default="", max_length=2000)


# ---------------------------------------------------------------------------
# Parking Management & Vehicle Directory Models
# ---------------------------------------------------------------------------


class ParkingSpotItem(BaseModel):
    id: str
    spot_number: str
    zone: str
    spot_type: str
    unit_id: str | None = None
    tenant_id: str | None = None
    status: str
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class ParkingSpotCreateRequest(BaseModel):
    spot_number: str = Field(..., min_length=1, max_length=50)
    zone: str = Field(..., min_length=1, max_length=100)
    spot_type: str = Field(default="assigned_resident")
    unit_id: str | None = None
    tenant_id: str | None = None
    status: str = Field(default="vacant")
    notes: str | None = Field(default=None, max_length=2000)


class ParkingSpotUpdateRequest(BaseModel):
    spot_number: str | None = None
    zone: str | None = None
    spot_type: str | None = None
    unit_id: str | None = None
    tenant_id: str | None = None
    status: str | None = None
    notes: str | None = None
    clear_unit: bool = False
    clear_tenant: bool = False


class ParkingSpotResponse(BaseModel):
    spot: ParkingSpotItem


class ParkingSpotListResponse(BaseModel):
    items: list[ParkingSpotItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class VehicleItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    license_plate: str
    state_province: str
    make: str
    model: str
    color: str | None = None
    year: int | None = None
    permit_number: str | None = None
    is_active: bool = True
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class VehicleRegisterRequest(BaseModel):
    tenant_id: str
    unit_id: str
    license_plate: str = Field(..., min_length=2, max_length=20)
    state_province: str = Field(default="CA", max_length=10)
    make: str = Field(..., min_length=1, max_length=50)
    model: str = Field(..., min_length=1, max_length=50)
    color: str | None = Field(default=None, max_length=30)
    year: int | None = None
    permit_number: str | None = None
    notes: str | None = Field(default=None, max_length=2000)


class VehicleUpdateRequest(BaseModel):
    make: str | None = None
    model: str | None = None
    color: str | None = None
    year: int | None = None
    permit_number: str | None = None
    is_active: bool | None = None
    notes: str | None = None


class VehicleResponse(BaseModel):
    vehicle: VehicleItem


class VehicleListResponse(BaseModel):
    items: list[VehicleItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class VisitorPassItem(BaseModel):
    id: str
    unit_id: str
    tenant_id: str
    visitor_name: str
    vehicle_plate: str
    pass_code: str
    start_time: str
    end_time: str
    status: str
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class VisitorPassCreateRequest(BaseModel):
    unit_id: str
    tenant_id: str
    visitor_name: str = Field(..., min_length=1, max_length=100)
    vehicle_plate: str = Field(..., min_length=2, max_length=20)
    start_time: str
    end_time: str
    notes: str | None = Field(default=None, max_length=2000)


class VisitorPassUpdateRequest(BaseModel):
    status: str | None = None
    notes: str | None = None


class VisitorPassResponse(BaseModel):
    pass_info: VisitorPassItem


class VisitorPassListResponse(BaseModel):
    items: list[VisitorPassItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class SessionIssueVisitorPassRequest(BaseModel):
    visitor_name: str = Field(..., min_length=1, max_length=100)
    vehicle_plate: str = Field(..., min_length=2, max_length=20)
    start_time: str
    end_time: str
    notes: str | None = Field(default=None, max_length=2000)


class ParkingViolationItem(BaseModel):
    id: str
    spot_id: str | None = None
    license_plate: str
    violation_type: str
    fine_amount: float = 50.0
    status: str
    vehicle_id: str | None = None
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class ParkingViolationCreateRequest(BaseModel):
    spot_id: str | None = None
    license_plate: str = Field(..., min_length=2, max_length=20)
    violation_type: str = Field(default="unauthorized_parking")
    fine_amount: float = Field(default=50.0, ge=0.0)
    status: str = Field(default="issued")
    vehicle_id: str | None = None
    notes: str | None = Field(default=None, max_length=2000)


class ParkingViolationUpdateRequest(BaseModel):
    status: str | None = None
    notes: str | None = None


class ParkingViolationResponse(BaseModel):
    violation: ParkingViolationItem


class ParkingViolationListResponse(BaseModel):
    items: list[ParkingViolationItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class ParkingMetricsResponse(BaseModel):
    total_spots: int = 0
    assigned_spots: int = 0
    vacant_spots: int = 0
    visitor_spots: int = 0
    ev_charging_spots: int = 0
    occupancy_rate_pct: float = 0.0
    active_vehicles_count: int = 0
    active_visitor_passes: int = 0
    open_violations_count: int = 0
    total_fines_assessed: float = 0.0


# ---------------------------------------------------------------------------
# Resident Pet Registry & Animal Policies Models
# ---------------------------------------------------------------------------


class PetItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    name: str
    pet_type: str = "dog"
    breed: str | None = None
    weight_lbs: float = 0.0
    color: str | None = None
    age_years: int | None = None
    is_service_animal: bool = False
    is_esa: bool = False
    rabies_tag: str | None = None
    vaccination_expires: str | None = None
    license_number: str | None = None
    status: str = "active"
    photo_url: str | None = None
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class PetCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    unit_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=100)
    pet_type: str = Field(default="dog")
    breed: str | None = Field(default=None, max_length=100)
    weight_lbs: float = Field(default=0.0, ge=0.0)
    color: str | None = Field(default=None, max_length=100)
    age_years: int | None = Field(default=None, ge=0)
    is_service_animal: bool = False
    is_esa: bool = False
    rabies_tag: str | None = Field(default=None, max_length=100)
    vaccination_expires: str | None = None
    license_number: str | None = Field(default=None, max_length=100)
    status: str = Field(default="active")
    photo_url: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)


class PetUpdateRequest(BaseModel):
    name: str | None = None
    pet_type: str | None = None
    breed: str | None = None
    weight_lbs: float | None = None
    color: str | None = None
    age_years: int | None = None
    is_service_animal: bool | None = None
    is_esa: bool | None = None
    rabies_tag: str | None = None
    vaccination_expires: str | None = None
    license_number: str | None = None
    status: str | None = None
    photo_url: str | None = None
    notes: str | None = None


class PetResponse(BaseModel):
    pet: PetItem


class PetListResponse(BaseModel):
    items: list[PetItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class PetPolicyItem(BaseModel):
    id: str
    property_name: str
    building: str | None = None
    pet_type: str = "all"
    max_weight_lbs: float = 65.0
    max_pets_per_unit: int = 2
    monthly_pet_rent: float = 35.0
    one_time_deposit: float = 300.0
    restricted_breeds: list[str] = Field(default_factory=list)
    rules_and_restrictions: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class PetPolicyCreateRequest(BaseModel):
    id: str | None = None
    property_name: str = Field(default="Grand Community Apartments", max_length=200)
    building: str | None = Field(default=None, max_length=100)
    pet_type: str = Field(default="all")
    max_weight_lbs: float = Field(default=65.0, ge=0.0)
    max_pets_per_unit: int = Field(default=2, ge=0)
    monthly_pet_rent: float = Field(default=35.0, ge=0.0)
    one_time_deposit: float = Field(default=300.0, ge=0.0)
    restricted_breeds: list[str] = Field(default_factory=list)
    rules_and_restrictions: str | None = Field(default=None, max_length=2000)


class PetPolicyUpdateRequest(BaseModel):
    property_name: str | None = None
    building: str | None = None
    pet_type: str | None = None
    max_weight_lbs: float | None = None
    max_pets_per_unit: int | None = None
    monthly_pet_rent: float | None = None
    one_time_deposit: float | None = None
    restricted_breeds: list[str] | None = None
    rules_and_restrictions: str | None = None


class PetPolicyResponse(BaseModel):
    policy: PetPolicyItem


class PetPolicyListResponse(BaseModel):
    items: list[PetPolicyItem] = Field(default_factory=list)
    total: int = 0


class PetIncidentItem(BaseModel):
    id: str
    pet_id: str | None = None
    tenant_id: str | None = None
    unit_id: str | None = None
    incident_type: str
    incident_date: str
    fine_amount: float = 50.0
    status: str = "reported"
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class PetIncidentCreateRequest(BaseModel):
    incident_type: str = Field(...)
    incident_date: str | None = None
    pet_id: str | None = None
    tenant_id: str | None = None
    unit_id: str | None = None
    fine_amount: float = Field(default=50.0, ge=0.0)
    status: str = Field(default="reported")
    notes: str | None = Field(default=None, max_length=2000)


class PetIncidentUpdateRequest(BaseModel):
    status: str | None = None
    fine_amount: float | None = None
    notes: str | None = None


class PetIncidentResponse(BaseModel):
    incident: PetIncidentItem


class PetIncidentListResponse(BaseModel):
    items: list[PetIncidentItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class SessionRegisterPetRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    pet_type: str = Field(default="dog")
    breed: str | None = Field(default=None, max_length=100)
    weight_lbs: float = Field(default=0.0, ge=0.0)
    color: str | None = Field(default=None, max_length=100)
    age_years: int | None = Field(default=None, ge=0)
    is_service_animal: bool = False
    is_esa: bool = False
    rabies_tag: str | None = Field(default=None, max_length=100)
    vaccination_expires: str | None = None
    license_number: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)


class PetMetricsResponse(BaseModel):
    total_active_pets: int = 0
    total_dogs: int = 0
    total_cats: int = 0
    total_service_animals: int = 0
    pending_approvals: int = 0
    expiring_vaccinations: int = 0
    active_incidents: int = 0
    outstanding_fines: float = 0.0
    monthly_pet_revenue: float = 0.0



# =========================================================================
# Access Control, Key Fobs, Guest Passes & Intercom Schemas
# =========================================================================


class AccessCredentialItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    credential_type: str = "key_fob"
    credential_number: str
    status: str = "active"
    access_level: str = "standard"
    assigned_to_name: str | None = None
    issued_at: str
    expires_at: str | None = None
    deactivated_at: str | None = None
    deactivation_reason: str | None = None
    replacement_fee: float = 50.0
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class AccessCredentialCreateRequest(BaseModel):
    tenant_id: str = Field(...)
    unit_id: str = Field(...)
    credential_type: str = Field(default="key_fob")
    credential_number: str | None = Field(default=None)
    status: str = Field(default="active")
    access_level: str = Field(default="standard")
    assigned_to_name: str | None = Field(default=None, max_length=150)
    issued_at: str | None = None
    expires_at: str | None = None
    replacement_fee: float = Field(default=50.0, ge=0.0)
    notes: str | None = Field(default=None, max_length=2000)


class AccessCredentialUpdateRequest(BaseModel):
    status: str | None = None
    access_level: str | None = None
    assigned_to_name: str | None = None
    expires_at: str | None = None
    deactivation_reason: str | None = None
    replacement_fee: float | None = None
    notes: str | None = None


class AccessCredentialResponse(BaseModel):
    credential: AccessCredentialItem


class AccessCredentialListResponse(BaseModel):
    items: list[AccessCredentialItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class GuestPassItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    guest_name: str
    guest_phone: str | None = None
    pass_type: str = "visitor"
    access_code: str
    status: str = "active"
    valid_from: str
    valid_until: str
    max_uses: int | None = 1
    uses_count: int = 0
    allowed_zones: list[str] = Field(default_factory=list)
    notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class GuestPassCreateRequest(BaseModel):
    tenant_id: str = Field(...)
    unit_id: str = Field(...)
    guest_name: str = Field(..., min_length=1, max_length=150)
    guest_phone: str | None = Field(default=None, max_length=50)
    pass_type: str = Field(default="visitor")
    access_code: str | None = Field(default=None, max_length=20)
    valid_from: str | None = None
    valid_until: str | None = None
    max_uses: int = Field(default=1, ge=0)
    allowed_zones: list[str] | None = None
    notes: str | None = Field(default=None, max_length=2000)


class GuestPassUpdateRequest(BaseModel):
    status: str | None = None
    valid_until: str | None = None
    allowed_zones: list[str] | None = None
    notes: str | None = None
    increment_use: bool = False


class GuestPassResponse(BaseModel):
    guest_pass: GuestPassItem


class GuestPassListResponse(BaseModel):
    items: list[GuestPassItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class IntercomDirectoryItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    display_name: str
    directory_code: str
    forwarding_phone: str
    buzzer_enabled: bool = True
    allow_video: bool = False
    created_at: str | None = None
    updated_at: str | None = None


class IntercomDirectoryCreateRequest(BaseModel):
    tenant_id: str = Field(...)
    unit_id: str = Field(...)
    display_name: str = Field(..., min_length=1, max_length=100)
    directory_code: str = Field(..., min_length=1, max_length=20)
    forwarding_phone: str = Field(..., min_length=1, max_length=50)
    buzzer_enabled: bool = True
    allow_video: bool = False


class IntercomDirectoryUpdateRequest(BaseModel):
    display_name: str | None = None
    forwarding_phone: str | None = None
    buzzer_enabled: bool | None = None
    allow_video: bool | None = None


class IntercomDirectoryResponse(BaseModel):
    entry: IntercomDirectoryItem


class IntercomDirectoryListResponse(BaseModel):
    items: list[IntercomDirectoryItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class SessionGenerateGuestPassRequest(BaseModel):
    guest_name: str = Field(..., min_length=1, max_length=150)
    guest_phone: str | None = Field(default=None, max_length=50)
    pass_type: str = Field(default="visitor")
    valid_hours: int = Field(default=24, ge=1, le=720)
    allowed_zones: list[str] | None = None
    notes: str | None = Field(default=None, max_length=1000)


class SessionReportLostFobRequest(BaseModel):
    credential_id: str = Field(..., min_length=1)
    deactivation_reason: str = Field(
        default="Resident reported key fob lost or stolen via chat support"
    )
    charge_replacement_fee: bool = True


class AccessControlMetricsResponse(BaseModel):
    total_credentials: int = 0
    active_credentials: int = 0
    lost_credentials: int = 0
    mobile_keys_count: int = 0
    replacement_fees_assessed: float = 0.0
    total_guest_passes: int = 0
    active_guest_passes: int = 0
    total_guest_entries: int = 0
    intercom_directory_count: int = 0
    buzzer_enabled_count: int = 0



class CommunityIncidentItem(BaseModel):
    id: str
    incident_number: str
    incident_type: str
    severity: str
    status: str
    unit_id: str | None = None
    tenant_id: str | None = None
    reported_by: str = "resident"
    reporter_name: str | None = None
    incident_date: str
    location: str | None = None
    description: str
    action_taken: str | None = None
    resolution_notes: str | None = None
    resolved_at: str | None = None
    created_at: str
    updated_at: str


class CommunityIncidentCreateRequest(BaseModel):
    incident_type: str = Field(default="noise_complaint")
    description: str = Field(..., min_length=1, max_length=2000)
    severity: str = Field(default="low")
    status: str = Field(default="reported")
    unit_id: str | None = None
    tenant_id: str | None = None
    reported_by: str = Field(default="resident")
    reporter_name: str | None = Field(default=None, max_length=150)
    location: str | None = Field(default=None, max_length=200)
    incident_date: str | None = None
    action_taken: str | None = Field(default=None, max_length=1000)
    resolution_notes: str | None = Field(default=None, max_length=1000)


class CommunityIncidentUpdateRequest(BaseModel):
    incident_type: str | None = None
    severity: str | None = None
    status: str | None = None
    location: str | None = None
    description: str | None = None
    action_taken: str | None = None
    resolution_notes: str | None = None


class CommunityIncidentResponse(BaseModel):
    incident: CommunityIncidentItem


class CommunityIncidentListResponse(BaseModel):
    items: list[CommunityIncidentItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class ViolationNoticeItem(BaseModel):
    id: str
    notice_number: str
    incident_id: str | None = None
    tenant_id: str
    unit_id: str
    violation_type: str
    notice_type: str
    status: str
    issued_at: str
    cure_deadline: str | None = None
    fine_amount: float = 0.0
    fine_charged_to_ledger: bool = False
    remedy_instructions: str
    notes: str | None = None
    cured_at: str | None = None
    created_at: str
    updated_at: str


class ViolationNoticeCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    unit_id: str = Field(..., min_length=1)
    violation_type: str = Field(default="noise_complaint")
    notice_type: str = Field(default="courtesy_warning")
    remedy_instructions: str = Field(..., min_length=1, max_length=2000)
    incident_id: str | None = None
    status: str = Field(default="issued")
    cure_days: int = Field(default=7, ge=0, le=90)
    fine_amount: float = Field(default=0.0, ge=0.0)
    charge_to_ledger: bool = False
    notes: str | None = Field(default=None, max_length=1000)


class ViolationNoticeUpdateRequest(BaseModel):
    status: str | None = None
    cure_deadline: str | None = None
    fine_amount: float | None = Field(default=None, ge=0.0)
    fine_charged_to_ledger: bool | None = None
    remedy_instructions: str | None = None
    notes: str | None = None


class ViolationNoticeResponse(BaseModel):
    notice: ViolationNoticeItem


class ViolationNoticeListResponse(BaseModel):
    items: list[ViolationNoticeItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class ViolationAppealItem(BaseModel):
    id: str
    appeal_number: str
    notice_id: str
    tenant_id: str
    unit_id: str
    status: str
    reason: str
    submitted_at: str
    reviewed_by: str | None = None
    decision_notes: str | None = None
    adjusted_fine_amount: float | None = None
    decided_at: str | None = None
    created_at: str
    updated_at: str


class ViolationAppealCreateRequest(BaseModel):
    notice_id: str = Field(..., min_length=1)
    tenant_id: str = Field(..., min_length=1)
    unit_id: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1, max_length=2000)


class ViolationAppealUpdateRequest(BaseModel):
    status: str | None = None
    reviewed_by: str | None = Field(default=None, max_length=150)
    decision_notes: str | None = Field(default=None, max_length=2000)
    adjusted_fine_amount: float | None = Field(default=None, ge=0.0)


class ViolationAppealResponse(BaseModel):
    appeal: ViolationAppealItem


class ViolationAppealListResponse(BaseModel):
    items: list[ViolationAppealItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class SessionIssueViolationNoticeRequest(BaseModel):
    violation_type: str = Field(default="noise_complaint")
    notice_type: str = Field(default="courtesy_warning")
    remedy_instructions: str = Field(..., min_length=1, max_length=2000)
    cure_days: int = Field(default=7, ge=0, le=90)
    fine_amount: float = Field(default=0.0, ge=0.0)
    charge_to_ledger: bool = False
    notes: str | None = Field(default=None, max_length=1000)


class SessionSubmitViolationAppealRequest(BaseModel):
    notice_id: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1, max_length=2000)


class IncidentMetricsResponse(BaseModel):
    total_incidents: int = 0
    active_incidents: int = 0
    total_violations: int = 0
    open_violations: int = 0
    cured_violations: int = 0
    total_fines_assessed: float = 0.0
    total_appeals: int = 0
    pending_appeals: int = 0
    appeals_waived: int = 0



# ==============================================================================
# Community Announcements, Emergency Alerts & Concierge Models (v0.48.0)
# ==============================================================================


class CommunityAnnouncementItem(BaseModel):
    id: str
    announcement_number: str
    title: str
    content: str
    category: str
    priority: str
    scope: str = "portfolio_wide"
    target_building: str | None = None
    target_floor: str | None = None
    target_unit_id: str | None = None
    author_name: str = "Property Management"
    is_pinned: bool = False
    require_acknowledgment: bool = False
    status: str = "published"
    published_at: str
    expires_at: str | None = None
    created_at: str
    updated_at: str
    is_acknowledged: bool | None = None
    acknowledged_at: str | None = None


class CommunityAnnouncementCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=5000)
    category: str = Field(default="general_notice")
    priority: str = Field(default="normal")
    scope: str = Field(default="portfolio_wide")
    target_building: str | None = Field(default=None, max_length=100)
    target_floor: str | None = Field(default=None, max_length=50)
    target_unit_id: str | None = Field(default=None, max_length=64)
    author_name: str = Field(default="Property Management", max_length=100)
    is_pinned: bool = False
    require_acknowledgment: bool = False
    expires_at: str | None = None


class CommunityAnnouncementUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1, max_length=5000)
    category: str | None = None
    priority: str | None = None
    scope: str | None = None
    status: str | None = None
    is_pinned: bool | None = None
    expires_at: str | None = None


class CommunityAnnouncementResponse(BaseModel):
    announcement: CommunityAnnouncementItem


class CommunityAnnouncementListResponse(BaseModel):
    items: list[CommunityAnnouncementItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class AnnouncementAcknowledgmentItem(BaseModel):
    id: str
    announcement_id: str
    tenant_id: str
    unit_id: str | None = None
    channel: str = "chat_session"
    acknowledged_at: str
    notes: str | None = None


class AnnouncementAcknowledgeRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    unit_id: str | None = None
    channel: str = Field(default="chat_session")
    notes: str | None = Field(default=None, max_length=500)


class AnnouncementAcknowledgmentResponse(BaseModel):
    acknowledgment: AnnouncementAcknowledgmentItem


class AnnouncementAcknowledgmentListResponse(BaseModel):
    items: list[AnnouncementAcknowledgmentItem] = Field(default_factory=list)
    total: int = 0


class ConciergeRequestItem(BaseModel):
    id: str
    request_number: str
    tenant_id: str
    unit_id: str
    request_type: str
    priority: str = "normal"
    instructions: str
    preferred_date: str | None = None
    status: str = "submitted"
    assigned_staff: str | None = None
    fulfillment_notes: str | None = None
    created_at: str
    updated_at: str


class ConciergeRequestCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    unit_id: str = Field(..., min_length=1)
    request_type: str = Field(default="other")
    priority: str = Field(default="normal")
    instructions: str = Field(..., min_length=1, max_length=2000)
    preferred_date: str | None = None
    assigned_staff: str | None = Field(default=None, max_length=100)


class ConciergeRequestUpdateRequest(BaseModel):
    status: str | None = None
    assigned_staff: str | None = Field(default=None, max_length=100)
    fulfillment_notes: str | None = Field(default=None, max_length=2000)
    instructions: str | None = Field(default=None, max_length=2000)
    priority: str | None = None


class ConciergeRequestResponse(BaseModel):
    concierge_request: ConciergeRequestItem


class ConciergeRequestListResponse(BaseModel):
    items: list[ConciergeRequestItem] = Field(default_factory=list)
    total: int = 0
    limit: int = 50
    offset: int = 0


class SessionAcknowledgeAlertRequest(BaseModel):
    announcement_id: str = Field(..., min_length=1)
    notes: str | None = Field(default=None, max_length=500)


class SessionCreateConciergeRequest(BaseModel):
    request_type: str = Field(default="other")
    priority: str = Field(default="normal")
    instructions: str = Field(..., min_length=1, max_length=2000)
    preferred_date: str | None = None


class AnnouncementsMetricsResponse(BaseModel):
    total_announcements: int = 0
    published_announcements: int = 0
    active_emergency_alerts: int = 0
    total_acknowledgments: int = 0
    total_concierge_requests: int = 0
    pending_concierge_requests: int = 0
    fulfilled_concierge_requests: int = 0


# ==============================================================================
# Move Logistics, Freight Elevator Bookings & Checklist Models (v0.49.0)
# ==============================================================================


class MoveChecklistItem(BaseModel):
    id: str
    label: str
    completed: bool = False


class MoveLogisticsItem(BaseModel):
    id: str
    move_number: str
    tenant_id: str
    unit_id: str
    tenant_name: str | None = None
    tenant_email: str | None = None
    unit_number: str | None = None
    building: str | None = None
    move_type: str = "move_in"
    scheduled_date: str
    status: str = "scheduled"
    moving_company: str | None = None
    mover_contact_phone: str | None = None
    coi_status: str = "pending"
    coi_document_url: str | None = None
    coi_notes: str | None = None
    loading_dock_required: bool = True
    loading_dock_assigned: str | None = None
    key_handover_status: str = "pending"
    keys_count: int = 2
    fobs_count: int = 2
    forwarding_address: str | None = None
    security_deposit_action: str | None = "pending"
    inspection_id: str | None = None
    notes: str | None = None
    checklist_progress_pct: float = 0.0
    checklist_items: list[MoveChecklistItem] = Field(default_factory=list)
    created_at: str
    updated_at: str


class MoveLogisticsCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    unit_id: str = Field(..., min_length=1)
    move_type: str = Field(default="move_in")
    scheduled_date: str = Field(default="")
    moving_company: str | None = Field(default=None, max_length=200)
    mover_contact_phone: str | None = Field(default=None, max_length=50)
    coi_status: str = Field(default="pending")
    coi_document_url: str | None = Field(default=None, max_length=500)
    loading_dock_required: bool = True
    loading_dock_assigned: str | None = Field(default=None, max_length=100)
    keys_count: int = Field(default=2, ge=0, le=20)
    fobs_count: int = Field(default=2, ge=0, le=20)
    forwarding_address: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)


class MoveLogisticsUpdateRequest(BaseModel):
    status: str | None = None
    scheduled_date: str | None = None
    moving_company: str | None = Field(default=None, max_length=200)
    mover_contact_phone: str | None = Field(default=None, max_length=50)
    coi_status: str | None = None
    coi_document_url: str | None = Field(default=None, max_length=500)
    coi_notes: str | None = Field(default=None, max_length=1000)
    loading_dock_assigned: str | None = Field(default=None, max_length=100)
    key_handover_status: str | None = None
    forwarding_address: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)


class MoveLogisticsResponse(BaseModel):
    move_event: MoveLogisticsItem


class MoveLogisticsListResponse(BaseModel):
    items: list[MoveLogisticsItem] = Field(default_factory=list)
    total: int = 0


class MoveChecklistToggleRequest(BaseModel):
    item_id: str = Field(..., min_length=1)
    completed: bool = True


class FreightElevatorBookingItem(BaseModel):
    id: str
    booking_number: str
    move_id: str | None = None
    tenant_id: str
    unit_id: str
    tenant_name: str | None = None
    tenant_email: str | None = None
    unit_number: str | None = None
    building: str | None = None
    booking_date: str
    time_slot: str
    elevator_identifier: str = "Freight Elevator #1"
    status: str = "confirmed"
    deposit_collected: bool = False
    deposit_amount: float = 250.0
    padding_installed: bool = True
    notes: str | None = None
    created_at: str
    updated_at: str


class FreightElevatorBookingCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    unit_id: str = Field(..., min_length=1)
    booking_date: str = Field(..., min_length=1)
    time_slot: str = Field(..., min_length=1)
    move_id: str | None = None
    elevator_identifier: str = Field(default="Freight Elevator #1", max_length=100)
    deposit_collected: bool = False
    deposit_amount: float = Field(default=250.0, ge=0.0)
    padding_installed: bool = True
    notes: str | None = Field(default=None, max_length=1000)


class FreightElevatorBookingResponse(BaseModel):
    booking: FreightElevatorBookingItem


class FreightElevatorBookingListResponse(BaseModel):
    items: list[FreightElevatorBookingItem] = Field(default_factory=list)
    total: int = 0


class SessionScheduleMoveRequest(BaseModel):
    move_type: str = Field(default="move_in")
    scheduled_date: str = Field(default="")
    moving_company: str | None = Field(default=None, max_length=200)
    mover_contact_phone: str | None = Field(default=None, max_length=50)
    notes: str | None = Field(default=None, max_length=2000)


class SessionReserveElevatorRequest(BaseModel):
    booking_date: str = Field(..., min_length=1)
    time_slot: str = Field(..., min_length=1)
    elevator_identifier: str = Field(default="Freight Elevator #1")
    notes: str | None = Field(default=None, max_length=1000)


class MoveLogisticsMetricsResponse(BaseModel):
    total_moves: int = 0
    scheduled_moves: int = 0
    in_progress_moves: int = 0
    completed_moves: int = 0
    pending_cois: int = 0
    verified_cois: int = 0
    active_elevator_bookings: int = 0
    avg_checklist_progress_pct: float = 0.0


# ---------------------------------------------------------------------------
# Utility Submetering & Consumption Telemetry Models
# ---------------------------------------------------------------------------


class UtilityMeterItem(BaseModel):
    id: str
    unit_id: str
    meter_type: str = "electricity"
    serial_number: str
    unit_of_measure: str = "kWh"
    rate_per_unit: float = 0.15
    status: str = "active"
    installation_date: str
    last_reading_value: float = 0.0
    last_reading_date: str | None = None
    notes: str = ""
    created_at: str
    updated_at: str
    unit_number: str | None = None
    building_name: str | None = None


class UtilityMeterCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    meter_type: str = Field(default="electricity")
    serial_number: str | None = Field(default=None, max_length=100)
    unit_of_measure: str | None = Field(default=None, max_length=30)
    rate_per_unit: float = Field(default=0.15, ge=0.0)
    status: str = Field(default="active")
    installation_date: str | None = None
    last_reading_value: float = Field(default=0.0, ge=0.0)
    notes: str = Field(default="", max_length=1000)


class UtilityMeterUpdateRequest(BaseModel):
    status: str | None = None
    rate_per_unit: float | None = Field(default=None, ge=0.0)
    notes: str | None = Field(default=None, max_length=1000)
    last_reading_value: float | None = Field(default=None, ge=0.0)
    last_reading_date: str | None = None


class UtilityMeterResponse(BaseModel):
    meter: UtilityMeterItem


class UtilityMeterListResponse(BaseModel):
    items: list[UtilityMeterItem] = Field(default_factory=list)
    total: int = 0


class MeterReadingItem(BaseModel):
    id: str
    meter_id: str
    unit_id: str
    reading_value: float
    previous_reading_value: float = 0.0
    consumption: float = 0.0
    rate_per_unit: float = 0.15
    cost: float = 0.0
    billing_period_start: str
    billing_period_end: str
    reading_date: str
    source: str = "smart_meter_telemetry"
    is_anomaly: bool = False
    anomaly_notes: str = ""
    created_at: str
    meter_type: str | None = None
    serial_number: str | None = None
    unit_of_measure: str | None = None
    unit_number: str | None = None


class MeterReadingCreateRequest(BaseModel):
    meter_id: str = Field(..., min_length=1)
    reading_value: float = Field(..., ge=0.0)
    previous_reading_value: float | None = Field(default=None, ge=0.0)
    rate_per_unit: float | None = Field(default=None, ge=0.0)
    billing_period_start: str | None = None
    billing_period_end: str | None = None
    reading_date: str | None = None
    source: str = Field(default="smart_meter_telemetry")
    anomaly_notes: str = Field(default="", max_length=1000)


class MeterReadingResponse(BaseModel):
    reading: MeterReadingItem


class MeterReadingListResponse(BaseModel):
    items: list[MeterReadingItem] = Field(default_factory=list)
    total: int = 0


class UtilityInvoiceItem(BaseModel):
    id: str
    invoice_number: str
    unit_id: str
    tenant_id: str
    billing_month: str
    electricity_amount: float = 0.0
    water_amount: float = 0.0
    gas_amount: float = 0.0
    sewer_trash_amount: float = 0.0
    total_amount: float = 0.0
    status: str = "pending"
    ledger_transaction_id: str | None = None
    notes: str = ""
    created_at: str
    updated_at: str
    unit_number: str | None = None
    tenant_name: str | None = None


class UtilityInvoiceCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    tenant_id: str = Field(..., min_length=1)
    billing_month: str = Field(default="")
    electricity_amount: float = Field(default=0.0, ge=0.0)
    water_amount: float = Field(default=0.0, ge=0.0)
    gas_amount: float = Field(default=0.0, ge=0.0)
    sewer_trash_amount: float = Field(default=45.0, ge=0.0)
    notes: str = Field(default="", max_length=1000)


class UtilityInvoiceUpdateRequest(BaseModel):
    status: str | None = None
    notes: str | None = Field(default=None, max_length=1000)


class UtilityInvoiceResponse(BaseModel):
    invoice: UtilityInvoiceItem


class UtilityInvoiceListResponse(BaseModel):
    items: list[UtilityInvoiceItem] = Field(default_factory=list)
    total: int = 0


class UnitUtilitiesSummaryResponse(BaseModel):
    unit_id: str
    meters_count: int = 0
    meters: list[UtilityMeterItem] = Field(default_factory=list)
    has_anomaly: bool = False
    anomalies: list[MeterReadingItem] = Field(default_factory=list)
    latest_electricity_kwh: float = 0.0
    latest_water_gallons: float = 0.0
    latest_gas_therms: float = 0.0
    latest_invoice: UtilityInvoiceItem | None = None


class TenantUtilitiesSummaryResponse(BaseModel):
    tenant_id: str
    unit_id: str | None = None
    meters_count: int = 0
    meters: list[UtilityMeterItem] = Field(default_factory=list)
    has_anomaly: bool = False
    anomalies: list[MeterReadingItem] = Field(default_factory=list)
    latest_electricity_kwh: float = 0.0
    latest_water_gallons: float = 0.0
    latest_gas_therms: float = 0.0
    latest_invoice: UtilityInvoiceItem | None = None


class SessionRecordMeterReadingRequest(BaseModel):
    meter_id: str = Field(..., min_length=1)
    reading_value: float = Field(..., ge=0.0)
    reading_date: str | None = None
    source: str = Field(default="resident_self_report")
    notes: str | None = Field(default=None, max_length=500)


class SessionReportUtilityLeakRequest(BaseModel):
    utility_type: str = Field(default="water")
    severity: str = Field(default="urgent")
    location_description: str = Field(..., min_length=3, max_length=500)
    estimated_duration: str | None = Field(default=None, max_length=200)


class UtilityMetricsResponse(BaseModel):
    total_meters: int = 0
    active_meters: int = 0
    total_readings: int = 0
    total_anomalies: int = 0
    total_kwh: float = 0.0
    total_gallons: float = 0.0
    total_billed: float = 0.0
    total_posted: float = 0.0


# ---------------------------------------------------------------------------
# Renters Insurance Compliance & Claims Schemas
# ---------------------------------------------------------------------------


class InsurancePolicyCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    unit_id: str | None = None
    carrier_name: str = Field(..., min_length=2, max_length=150)
    policy_number: str = Field(..., min_length=3, max_length=100)
    liability_coverage_amount: float = Field(default=100000.0, ge=0.0)
    personal_property_coverage: float = Field(default=20000.0, ge=0.0)
    deductible_amount: float = Field(default=500.0, ge=0.0)
    effective_start_date: str | None = None
    expiration_date: str | None = None
    interested_party_listed: bool = True
    interested_party_name: str | None = Field(
        default="Metropolis Property Management LLC", max_length=200
    )
    document_url: str | None = Field(default=None, max_length=500)
    verification_notes: str | None = Field(default=None, max_length=1000)


class InsurancePolicyVerifyRequest(BaseModel):
    is_approved: bool = True
    verified_by: str = Field(default="property_management", min_length=1, max_length=100)
    verification_notes: str | None = Field(default=None, max_length=1000)


class InsurancePolicyFeeRequest(BaseModel):
    fee_amount: float = Field(default=25.0, gt=0.0)


class InsurancePolicyItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    carrier_name: str
    policy_number: str
    liability_coverage_amount: float
    personal_property_coverage: float = 20000.0
    deductible_amount: float = 500.0
    effective_start_date: str
    expiration_date: str
    status: str
    interested_party_listed: int | bool = 1
    interested_party_name: str | None = None
    document_url: str | None = None
    verification_notes: str | None = None
    verified_by: str | None = None
    verified_at: str | None = None
    non_compliance_fee_assessed: int = 0
    tenant_name: str | None = None
    unit_number: str | None = None
    building_name: str | None = None
    created_at: str
    updated_at: str


class InsurancePolicyResponse(BaseModel):
    policy: InsurancePolicyItem


class InsurancePolicyListResponse(BaseModel):
    items: list[InsurancePolicyItem] = Field(default_factory=list)
    total: int = 0


class InsuranceClaimCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    unit_id: str | None = None
    policy_id: str | None = None
    claim_type: str = Field(default="water_damage")
    incident_date: str | None = None
    description: str = Field(..., min_length=5, max_length=2000)
    estimated_loss: float = Field(default=0.0, ge=0.0)
    adjuster_name: str | None = Field(default=None, max_length=150)
    adjuster_phone: str | None = Field(default=None, max_length=50)
    adjuster_email: str | None = Field(default=None, max_length=100)
    resolution_notes: str | None = Field(default=None, max_length=1000)


class InsuranceClaimUpdateRequest(BaseModel):
    status: str | None = None
    estimated_loss: float | None = Field(default=None, ge=0.0)
    settled_amount: float | None = Field(default=None, ge=0.0)
    adjuster_name: str | None = Field(default=None, max_length=150)
    adjuster_phone: str | None = Field(default=None, max_length=50)
    adjuster_email: str | None = Field(default=None, max_length=100)
    resolution_notes: str | None = Field(default=None, max_length=1000)


class InsuranceClaimItem(BaseModel):
    id: str
    claim_number: str
    policy_id: str | None = None
    tenant_id: str
    unit_id: str
    claim_type: str
    status: str
    incident_date: str
    description: str
    estimated_loss: float = 0.0
    settled_amount: float = 0.0
    adjuster_name: str | None = None
    adjuster_phone: str | None = None
    adjuster_email: str | None = None
    resolution_notes: str | None = None
    tenant_name: str | None = None
    unit_number: str | None = None
    building_name: str | None = None
    carrier_name: str | None = None
    policy_number: str | None = None
    created_at: str
    updated_at: str


class InsuranceClaimResponse(BaseModel):
    claim: InsuranceClaimItem


class InsuranceClaimListResponse(BaseModel):
    items: list[InsuranceClaimItem] = Field(default_factory=list)
    total: int = 0


class UnitInsuranceSummaryResponse(BaseModel):
    unit_id: str
    policies_count: int = 0
    is_compliant: bool = False
    primary_policy: InsurancePolicyItem | None = None
    claims_count: int = 0
    recent_claims: list[InsuranceClaimItem] = Field(default_factory=list)


class TenantInsuranceSummaryResponse(BaseModel):
    tenant_id: str
    unit_id: str | None = None
    policies_count: int = 0
    is_compliant: bool = False
    primary_policy: InsurancePolicyItem | None = None
    claims_count: int = 0
    recent_claims: list[InsuranceClaimItem] = Field(default_factory=list)


class SessionSubmitInsuranceRequest(BaseModel):
    carrier_name: str = Field(..., min_length=2, max_length=150)
    policy_number: str = Field(..., min_length=3, max_length=100)
    liability_coverage_amount: float = Field(default=100000.0, ge=0.0)
    expiration_date: str | None = None
    document_url: str | None = Field(default=None, max_length=500)


class SessionFileInsuranceClaimRequest(BaseModel):
    claim_type: str = Field(default="water_damage")
    incident_date: str | None = None
    description: str = Field(..., min_length=5, max_length=2000)
    estimated_loss: float = Field(default=0.0, ge=0.0)


class InsuranceMetricsResponse(BaseModel):
    total_policies: int = 0
    active_policies: int = 0
    pending_verification: int = 0
    expiring_soon: int = 0
    non_compliant_policies: int = 0
    compliance_rate_pct: float = 0.0
    total_claims: int = 0
    open_claims: int = 0
    total_estimated_loss: float = 0.0




# ---------------------------------------------------------------------------
# Resident Subletting, Lease Assignment & Guest Room Occupancy Schemas
# ---------------------------------------------------------------------------


class SubletCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    unit_id: str | None = None
    subtenant_name: str = Field(..., min_length=2, max_length=150)
    subtenant_email: str = Field(..., min_length=3, max_length=150)
    subtenant_phone: str = Field(default="", max_length=50)
    start_date: str = Field(..., min_length=4, max_length=30)
    end_date: str = Field(..., min_length=4, max_length=30)
    sublet_type: str = Field(default="full_unit")
    monthly_rent: float = Field(default=0.0, ge=0.0)
    administrative_fee: float = Field(default=150.0, ge=0.0)
    reason: str = Field(default="", max_length=1000)
    notes: str = Field(default="", max_length=1000)


class SubletUpdateRequest(BaseModel):
    subtenant_name: str | None = Field(default=None, min_length=2, max_length=150)
    subtenant_email: str | None = Field(default=None, min_length=3, max_length=150)
    subtenant_phone: str | None = Field(default=None, max_length=50)
    start_date: str | None = Field(default=None, min_length=4, max_length=30)
    end_date: str | None = Field(default=None, min_length=4, max_length=30)
    sublet_type: str | None = None
    status: str | None = None
    monthly_rent: float | None = Field(default=None, ge=0.0)
    administrative_fee: float | None = Field(default=None, ge=0.0)
    reason: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=1000)


class SubletApproveRequest(BaseModel):
    reviewed_by: str = Field(..., min_length=2, max_length=100)
    assess_fee: bool = Field(default=True)
    fee_amount: float = Field(default=150.0, ge=0.0)
    notes: str = Field(default="", max_length=1000)
    auto_register_occupant: bool = Field(default=True)


class SubletRejectRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=1000)
    reviewed_by: str = Field(..., min_length=2, max_length=100)


class SubletFeeRequest(BaseModel):
    fee_amount: float = Field(default=150.0, ge=0.0)


class SubletItem(BaseModel):
    id: str
    tenant_id: str
    unit_id: str
    subtenant_name: str
    subtenant_email: str
    subtenant_phone: str = ""
    start_date: str
    end_date: str
    sublet_type: str = "full_unit"
    status: str = "pending"
    monthly_rent: float = 0.0
    administrative_fee: float = 150.0
    fee_paid: int = 0
    fee_transaction_id: str | None = None
    reason: str = ""
    notes: str = ""
    reviewed_by: str = ""
    reviewed_at: str | None = None
    created_at: str
    updated_at: str
    first_name: str | None = None
    last_name: str | None = None
    unit_number: str | None = None
    building_name: str | None = None


class SubletResponse(BaseModel):
    sublet: SubletItem
    message: str = "Success"


class SubletListResponse(BaseModel):
    sublets: list[SubletItem] = Field(default_factory=list)
    count: int = 0


class OccupantCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    tenant_id: str = Field(..., min_length=1)
    full_name: str = Field(..., min_length=2, max_length=150)
    check_in_date: str = Field(..., min_length=4, max_length=30)
    sublet_id: str | None = None
    email: str = Field(default="", max_length=150)
    phone: str = Field(default="", max_length=50)
    occupant_type: str = Field(default="subtenant")
    relationship_to_tenant: str = Field(default="subtenant", max_length=100)
    id_verified: int = Field(default=0, ge=0, le=1)
    background_cleared: int = Field(default=0, ge=0, le=1)
    expected_check_out_date: str = Field(default="", max_length=30)
    emergency_contact: str = Field(default="", max_length=150)
    notes: str = Field(default="", max_length=1000)


class OccupantUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    email: str | None = Field(default=None, max_length=150)
    phone: str | None = Field(default=None, max_length=50)
    occupant_type: str | None = None
    relationship_to_tenant: str | None = Field(default=None, max_length=100)
    id_verified: int | None = Field(default=None, ge=0, le=1)
    background_cleared: int | None = Field(default=None, ge=0, le=1)
    check_in_date: str | None = Field(default=None, min_length=4, max_length=30)
    expected_check_out_date: str | None = Field(default=None, max_length=30)
    status: str | None = None
    emergency_contact: str | None = Field(default=None, max_length=150)
    notes: str | None = Field(default=None, max_length=1000)


class OccupantItem(BaseModel):
    id: str
    sublet_id: str | None = None
    unit_id: str
    tenant_id: str
    full_name: str
    email: str = ""
    phone: str = ""
    occupant_type: str = "subtenant"
    relationship_to_tenant: str = "subtenant"
    id_verified: int = 0
    background_cleared: int = 0
    check_in_date: str
    expected_check_out_date: str = ""
    status: str = "active"
    emergency_contact: str = ""
    notes: str = ""
    created_at: str
    updated_at: str
    first_name: str | None = None
    last_name: str | None = None
    unit_number: str | None = None
    building_name: str | None = None


class OccupantResponse(BaseModel):
    occupant: OccupantItem
    message: str = "Success"


class OccupantListResponse(BaseModel):
    occupants: list[OccupantItem] = Field(default_factory=list)
    count: int = 0


class UnitOccupancyResponse(BaseModel):
    unit_id: str
    unit_number: str
    building_name: str = ""
    estimated_bedrooms: int = 1
    max_occupancy_limit: int
    active_tenant_count: int
    active_occupant_count: int
    total_current_occupancy: int
    is_over_capacity: bool
    remaining_capacity: int


class UnauthorizedRentalReportRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    tenant_id: str = Field(..., min_length=1)
    evidence_summary: str = Field(..., min_length=5, max_length=2000)
    platform: str = Field(default="airbnb", max_length=50)
    listing_url: str = Field(default="", max_length=500)
    reported_by: str = Field(default="security_patrol", max_length=100)
    status: str = Field(default="suspected")


class UnauthorizedRentalUpdateRequest(BaseModel):
    status: str | None = None
    penalty_fee: float | None = Field(default=None, ge=0.0)
    resolution_notes: str | None = Field(default=None, max_length=2000)
    investigated_by: str | None = Field(default=None, max_length=100)
    evidence_summary: str | None = Field(default=None, max_length=2000)


class UnauthorizedRentalFineRequest(BaseModel):
    fine_amount: float = Field(default=250.0, ge=0.0)


class UnauthorizedRentalItem(BaseModel):
    id: str
    unit_id: str
    tenant_id: str
    platform: str = "airbnb"
    listing_url: str = ""
    reported_by: str = "security_patrol"
    evidence_summary: str
    status: str = "suspected"
    penalty_fee: float = 0.0
    fee_transaction_id: str | None = None
    resolution_notes: str = ""
    investigated_by: str = ""
    created_at: str
    updated_at: str
    first_name: str | None = None
    last_name: str | None = None
    unit_number: str | None = None
    building_name: str | None = None


class UnauthorizedRentalResponse(BaseModel):
    alert: UnauthorizedRentalItem
    message: str = "Success"


class UnauthorizedRentalListResponse(BaseModel):
    alerts: list[UnauthorizedRentalItem] = Field(default_factory=list)
    count: int = 0


class SubletMetricsResponse(BaseModel):
    total_sublet_requests: int = 0
    pending_requests: int = 0
    approved_requests: int = 0
    active_sublets: int = 0
    completed_sublets: int = 0
    rejected_requests: int = 0
    sublets_by_status: dict[str, int] = Field(default_factory=dict)
    sublets_by_type: dict[str, int] = Field(default_factory=dict)
    total_registered_occupants: int = 0
    active_occupants: int = 0
    total_rental_alerts: int = 0
    active_investigations: int = 0
    confirmed_violations: int = 0
    rental_alerts_by_status: dict[str, int] = Field(default_factory=dict)
    total_administrative_fees_collected: float = 0.0


class UnitSubletSummaryResponse(BaseModel):
    unit_id: str
    occupancy: UnitOccupancyResponse
    active_sublet: SubletItem | None = None
    total_sublet_requests: int = 0
    sublets: list[SubletItem] = Field(default_factory=list)
    registered_occupants: list[OccupantItem] = Field(default_factory=list)
    rental_alerts: list[UnauthorizedRentalItem] = Field(default_factory=list)


class TenantSubletSummaryResponse(BaseModel):
    tenant_id: str
    active_sublet: SubletItem | None = None
    total_sublet_requests: int = 0
    sublets: list[SubletItem] = Field(default_factory=list)
    registered_occupants: list[OccupantItem] = Field(default_factory=list)
    rental_alerts: list[UnauthorizedRentalItem] = Field(default_factory=list)


class SessionSubmitSubletRequest(BaseModel):
    subtenant_name: str = Field(..., min_length=2, max_length=150)
    subtenant_email: str = Field(..., min_length=3, max_length=150)
    start_date: str = Field(..., min_length=4, max_length=30)
    end_date: str = Field(..., min_length=4, max_length=30)
    subtenant_phone: str = Field(default="", max_length=50)
    sublet_type: str = Field(default="full_unit")
    monthly_rent: float = Field(default=0.0, ge=0.0)
    reason: str = Field(default="", max_length=1000)


class SessionReportRentalRequest(BaseModel):
    platform: str = Field(default="airbnb", max_length=50)
    evidence_summary: str = Field(..., min_length=5, max_length=2000)
    listing_url: str = Field(default="", max_length=500)


# --- Preventative Maintenance & Compliance Schemas (v0.53.0) ---


class PMScheduleCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    category: str = Field(..., min_length=2, max_length=60)
    frequency: str = Field(default="quarterly", min_length=2, max_length=40)
    next_run_date: str = Field(..., min_length=4, max_length=30)
    building_name: str | None = Field(default=None, max_length=120)
    description: str = Field(default="", max_length=2000)
    assigned_vendor: str | None = Field(default=None, max_length=120)
    estimated_duration_minutes: int = Field(default=30, ge=5, le=480)
    notice_hours_required: int = Field(default=24, ge=0, le=168)
    is_active: bool = Field(default=True)


class PMScheduleUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    category: str | None = Field(default=None, min_length=2, max_length=60)
    frequency: str | None = Field(default=None, min_length=2, max_length=40)
    next_run_date: str | None = Field(default=None, min_length=4, max_length=30)
    building_name: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    assigned_vendor: str | None = Field(default=None, max_length=120)
    estimated_duration_minutes: int | None = Field(default=None, ge=5, le=480)
    notice_hours_required: int | None = Field(default=None, ge=0, le=168)
    is_active: bool | None = Field(default=None)


class PMScheduleItem(BaseModel):
    id: str
    title: str
    category: str
    frequency: str
    building_name: str | None = None
    description: str = ""
    assigned_vendor: str | None = None
    estimated_duration_minutes: int = 30
    notice_hours_required: int = 24
    is_active: bool = True
    next_run_date: str
    created_at: str
    updated_at: str


class PMScheduleResponse(BaseModel):
    schedule: PMScheduleItem


class PMScheduleListResponse(BaseModel):
    schedules: list[PMScheduleItem] = Field(default_factory=list)
    total: int = 0


class PMTaskCreateRequest(BaseModel):
    schedule_id: str = Field(..., min_length=2, max_length=80)
    unit_id: str = Field(..., min_length=1, max_length=80)
    scheduled_date: str = Field(..., min_length=4, max_length=30)
    tenant_id: str | None = Field(default=None, max_length=80)
    category: str | None = Field(default=None, max_length=60)
    assigned_technician: str | None = Field(default=None, max_length=120)
    inspection_notes: str = Field(default="", max_length=2000)


class PMTaskUpdateRequest(BaseModel):
    status: str | None = Field(default=None, max_length=40)
    scheduled_date: str | None = Field(default=None, max_length=30)
    assigned_technician: str | None = Field(default=None, max_length=120)
    resident_consent_status: str | None = Field(default=None, max_length=40)
    inspection_notes: str | None = Field(default=None, max_length=2000)


class PMEntryNoticeRequest(BaseModel):
    notice_notes: str = Field(default="", max_length=1000)
    consent_status: str = Field(default="pending", max_length=40)


class PMTaskCompleteRequest(BaseModel):
    passed: bool = Field(...)
    inspection_notes: str = Field(default="", max_length=2000)
    auto_create_work_order: bool = Field(default=True)


class PMTaskItem(BaseModel):
    id: str
    schedule_id: str
    unit_id: str
    tenant_id: str | None = None
    category: str
    status: str
    scheduled_date: str
    assigned_technician: str | None = None
    entry_notice_sent: bool = False
    entry_notice_at: str | None = None
    resident_consent_status: str = "pending"
    completed_at: str | None = None
    inspection_notes: str = ""
    checklist_passed: bool | None = None
    work_order_id: str | None = None
    created_at: str
    updated_at: str
    unit_number: str | None = None
    tenant_name: str | None = None


class PMTaskResponse(BaseModel):
    task: PMTaskItem


class PMTaskListResponse(BaseModel):
    tasks: list[PMTaskItem] = Field(default_factory=list)
    total: int = 0


class PMComplianceSummaryResponse(BaseModel):
    unit_id: str | None = None
    tenant_id: str | None = None
    compliance_status: str
    total_tasks: int = 0
    overdue_count: int = 0
    passed_count: int = 0
    failed_count: int = 0
    next_scheduled_task: PMTaskItem | None = None
    tasks: list[PMTaskItem] = Field(default_factory=list)


class PMMetricsResponse(BaseModel):
    total_schedules: int = 0
    active_schedules: int = 0
    total_tasks: int = 0
    scheduled_tasks: int = 0
    notice_sent_tasks: int = 0
    passed_tasks: int = 0
    failed_tasks: int = 0
    overdue_tasks: int = 0
    pass_rate_pct: float = 100.0


class SessionSendPMEntryNoticeRequest(BaseModel):
    task_id: str = Field(..., min_length=2, max_length=80)
    notice_notes: str = Field(
        default="Notice sent during live resident support session.", max_length=1000
    )
    consent_status: str = Field(default="granted", max_length=40)


class SessionSchedulePMTaskRequest(BaseModel):
    schedule_id: str = Field(..., min_length=2, max_length=80)
    scheduled_date: str = Field(..., min_length=4, max_length=30)
    assigned_technician: str | None = Field(default=None, max_length=120)
    inspection_notes: str = Field(default="", max_length=2000)


# --- Security Deposit Escrow, Deductions & Dispute Schemas (v0.54.0) ---


class SecurityDepositCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1, max_length=80)
    principal_amount: float = Field(..., gt=0.0)
    tenant_id: str | None = Field(default=None, max_length=80)
    deposit_type: str = Field(default="standard_security", max_length=40)
    accrued_interest: float = Field(default=0.0, ge=0.0)
    escrow_account_ref: str = Field(default="", max_length=120)
    received_date: str | None = Field(default=None, max_length=30)
    move_out_date: str | None = Field(default=None, max_length=30)
    statutory_deadline_date: str | None = Field(default=None, max_length=30)
    forwarding_address: str = Field(default="", max_length=300)
    notes: str = Field(default="", max_length=2000)


class SecurityDepositUpdateRequest(BaseModel):
    accrued_interest: float | None = Field(default=None, ge=0.0)
    escrow_account_ref: str | None = Field(default=None, max_length=120)
    status: str | None = Field(default=None, max_length=40)
    move_out_date: str | None = Field(default=None, max_length=30)
    statutory_deadline_date: str | None = Field(default=None, max_length=30)
    forwarding_address: str | None = Field(default=None, max_length=300)
    notes: str | None = Field(default=None, max_length=2000)


class DepositDeductionCreateRequest(BaseModel):
    category: str = Field(..., min_length=2, max_length=40)
    description: str = Field(..., min_length=3, max_length=1000)
    amount: float = Field(..., gt=0.0)
    evidence_ref: str = Field(default="", max_length=120)
    approved: bool = Field(default=True)


class DepositDeductionItem(BaseModel):
    id: str
    deposit_id: str
    category: str
    description: str
    amount: float
    evidence_ref: str = ""
    approved: bool = True
    created_at: str


class DepositDisputeCreateRequest(BaseModel):
    disputed_amount: float = Field(..., gt=0.0)
    reason: str = Field(..., min_length=5, max_length=2000)
    tenant_id: str | None = Field(default=None, max_length=80)


class DepositDisputeResolveRequest(BaseModel):
    status: str = Field(..., min_length=3, max_length=40)
    resolution_notes: str = Field(default="", max_length=2000)
    adjusted_refund_amount: float | None = Field(default=None, ge=0.0)


class DepositDisputeItem(BaseModel):
    id: str
    deposit_id: str
    tenant_id: str | None = None
    disputed_amount: float
    reason: str
    status: str
    resolution_notes: str = ""
    adjusted_refund_amount: float | None = None
    opened_at: str
    resolved_at: str | None = None
    updated_at: str


class DepositStatementRequest(BaseModel):
    move_out_date: str | None = Field(default=None, max_length=30)
    forwarding_address: str | None = Field(default=None, max_length=300)
    notes: str | None = Field(default=None, max_length=2000)


class DepositRefundRequest(BaseModel):
    refund_method: str = Field(default="ach", max_length=40)
    forwarding_address: str | None = Field(default=None, max_length=300)
    notes: str | None = Field(default=None, max_length=2000)


class SecurityDepositItem(BaseModel):
    id: str
    unit_id: str
    tenant_id: str | None = None
    deposit_type: str
    principal_amount: float
    accrued_interest: float = 0.0
    total_deductions: float = 0.0
    net_refundable: float = 0.0
    escrow_account_ref: str = ""
    status: str
    received_date: str
    move_out_date: str | None = None
    statutory_deadline_date: str | None = None
    is_overdue: bool = False
    statement_issued_at: str | None = None
    refund_amount: float | None = None
    refund_method: str | None = None
    refund_issued_at: str | None = None
    forwarding_address: str = ""
    notes: str = ""
    deductions: list[DepositDeductionItem] = Field(default_factory=list)
    disputes: list[DepositDisputeItem] = Field(default_factory=list)
    created_at: str
    updated_at: str


class SecurityDepositStatementResponse(SecurityDepositItem):
    statement_markdown: str = ""


class SecurityDepositListResponse(BaseModel):
    deposits: list[SecurityDepositItem] = Field(default_factory=list)
    total: int = 0


class DepositDeductionListResponse(BaseModel):
    deductions: list[DepositDeductionItem] = Field(default_factory=list)
    total: int = 0


class DepositDisputeListResponse(BaseModel):
    disputes: list[DepositDisputeItem] = Field(default_factory=list)
    total: int = 0


class DepositEntitySummaryResponse(BaseModel):
    unit_id: str | None = None
    tenant_id: str | None = None
    total_deposits: int = 0
    total_principal: float = 0.0
    total_interest: float = 0.0
    total_deductions: float = 0.0
    total_net_refundable: float = 0.0
    open_disputes_count: int = 0
    overdue_deadlines_count: int = 0
    primary_deposit: SecurityDepositItem | None = None
    deposits: list[SecurityDepositItem] = Field(default_factory=list)


class DepositMetricsResponse(BaseModel):
    total_deposits: int = 0
    held_count: int = 0
    itemized_pending_count: int = 0
    refunded_count: int = 0
    disputed_count: int = 0
    overdue_deadlines_count: int = 0
    open_disputes_count: int = 0
    total_escrow_principal: float = 0.0
    total_accrued_interest: float = 0.0
    total_deductions_assessed: float = 0.0
    total_refunded_amount: float = 0.0
    statutory_compliance_rate: float = 100.0


class SessionAddDepositDeductionRequest(BaseModel):
    deposit_id: str = Field(..., min_length=2, max_length=80)
    category: str = Field(default="cleaning", max_length=40)
    description: str = Field(..., min_length=3, max_length=1000)
    amount: float = Field(..., gt=0.0)
    evidence_ref: str = Field(default="", max_length=120)


class SessionOpenDepositDisputeRequest(BaseModel):
    deposit_id: str = Field(..., min_length=2, max_length=80)
    disputed_amount: float = Field(..., gt=0.0)
    reason: str = Field(..., min_length=5, max_length=2000)


# --- Prospective Leasing CRM, Tours & Rental Applications Schemas (v0.55.0) ---


class LeasingProspectCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=3, max_length=150)
    phone: str = Field(default="", max_length=50)
    lead_source: str = Field(default="website", max_length=40)
    desired_unit_id: str | None = Field(default=None, max_length=80)
    desired_bedrooms: int = Field(default=1, ge=0, le=10)
    max_budget: float = Field(default=2500.0, gt=0.0)
    target_move_in_date: str | None = Field(default=None, max_length=30)
    assigned_agent: str = Field(default="", max_length=120)
    notes: str = Field(default="", max_length=2000)


class LeasingProspectUpdateRequest(BaseModel):
    phone: str | None = Field(default=None, max_length=50)
    stage: str | None = Field(default=None, max_length=40)
    desired_unit_id: str | None = Field(default=None, max_length=80)
    desired_bedrooms: int | None = Field(default=None, ge=0, le=10)
    max_budget: float | None = Field(default=None, gt=0.0)
    target_move_in_date: str | None = Field(default=None, max_length=30)
    assigned_agent: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=2000)


class LeasingProspectItem(BaseModel):
    id: str
    full_name: str
    email: str
    phone: str = ""
    lead_source: str
    stage: str
    desired_unit_id: str | None = None
    desired_bedrooms: int = 1
    max_budget: float = 2500.0
    target_move_in_date: str | None = None
    assigned_agent: str = ""
    notes: str = ""
    created_at: str
    updated_at: str


class LeasingProspectListResponse(BaseModel):
    prospects: list[LeasingProspectItem] = Field(default_factory=list)
    total: int = 0


class PropertyTourCreateRequest(BaseModel):
    prospect_id: str = Field(..., min_length=2, max_length=80)
    unit_id: str = Field(..., min_length=1, max_length=80)
    scheduled_date: str = Field(..., min_length=4, max_length=30)
    scheduled_time: str = Field(default="14:00", max_length=20)
    tour_type: str = Field(default="in_person", max_length=40)
    leasing_agent: str = Field(default="", max_length=120)


class PropertyTourCompleteRequest(BaseModel):
    feedback_rating: int | None = Field(default=None, ge=1, le=5)
    feedback_notes: str = Field(default="", max_length=2000)
    no_show: bool = Field(default=False)


class PropertyTourItem(BaseModel):
    id: str
    prospect_id: str
    unit_id: str
    tour_type: str
    scheduled_date: str
    scheduled_time: str
    leasing_agent: str = ""
    status: str
    feedback_rating: int | None = None
    feedback_notes: str = ""
    completed_at: str | None = None
    created_at: str
    updated_at: str


class PropertyTourListResponse(BaseModel):
    tours: list[PropertyTourItem] = Field(default_factory=list)
    total: int = 0


class RentalApplicationCreateRequest(BaseModel):
    prospect_id: str = Field(..., min_length=2, max_length=80)
    unit_id: str = Field(..., min_length=1, max_length=80)
    monthly_income: float = Field(..., gt=0.0)
    target_rent: float | None = Field(default=None, gt=0.0)
    credit_score: int | None = Field(default=None, ge=300, le=850)
    desired_move_in_date: str | None = Field(default=None, max_length=30)
    lease_term_months: int = Field(default=12, ge=1, le=60)
    application_fee: float = Field(default=55.0, ge=0.0)
    fee_paid: bool = Field(default=True)


class RentalApplicationScreenRequest(BaseModel):
    credit_score: int = Field(..., ge=300, le=850)
    background_status: str = Field(default="passed", max_length=40)
    eviction_history_clear: bool = Field(default=True)
    decision_notes: str = Field(default="", max_length=2000)


class RentalApplicationDecisionRequest(BaseModel):
    decision: str = Field(..., min_length=3, max_length=40)
    decision_notes: str = Field(default="", max_length=2000)


class RentalApplicationItem(BaseModel):
    id: str
    prospect_id: str
    unit_id: str
    monthly_income: float
    target_rent: float
    income_to_rent_ratio: float
    credit_score: int | None = None
    background_status: str
    eviction_history_clear: bool = True
    recommended_decision: str
    status: str
    application_fee: float = 55.0
    fee_paid: bool = True
    desired_move_in_date: str | None = None
    lease_term_months: int = 12
    decision_notes: str = ""
    decided_at: str | None = None
    created_at: str
    updated_at: str


class RentalApplicationListResponse(BaseModel):
    applications: list[RentalApplicationItem] = Field(default_factory=list)
    total: int = 0


class UnitLeasingSummaryResponse(BaseModel):
    unit_id: str
    monthly_rent: float = 0.0
    min_monthly_income: float = 0.0
    demand_status: str = "available"
    prospect_count: int = 0
    scheduled_tours_count: int = 0
    active_applications_count: int = 0
    next_tour: PropertyTourItem | None = None
    prospects: list[LeasingProspectItem] = Field(default_factory=list)
    tours: list[PropertyTourItem] = Field(default_factory=list)
    applications: list[RentalApplicationItem] = Field(default_factory=list)


class LeasingMetricsResponse(BaseModel):
    total_prospects: int = 0
    total_tours: int = 0
    scheduled_tours: int = 0
    completed_tours: int = 0
    total_applications: int = 0
    pending_screening: int = 0
    approved_applications: int = 0
    denied_applications: int = 0
    approval_rate_pct: float = 100.0
    lead_to_approval_rate_pct: float = 0.0
    total_application_fees_collected: float = 0.0


class SessionScheduleTourRequest(BaseModel):
    prospect_id: str = Field(..., min_length=2, max_length=80)
    scheduled_date: str = Field(..., min_length=4, max_length=30)
    scheduled_time: str = Field(default="14:00", max_length=20)
    tour_type: str = Field(default="in_person", max_length=40)
    leasing_agent: str = Field(default="", max_length=120)


class SessionSubmitApplicationRequest(BaseModel):
    prospect_id: str = Field(..., min_length=2, max_length=80)
    monthly_income: float = Field(..., gt=0.0)
    credit_score: int | None = Field(default=None, ge=300, le=850)
    desired_move_in_date: str | None = Field(default=None, max_length=30)
    lease_term_months: int = Field(default=12, ge=1, le=60)


# --- Property Owner Portals, Statements & CapEx Approvals Schemas (v0.56.0) ---


class PropertyOwnerCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=3, max_length=150)
    phone: str = Field(default="", max_length=50)
    entity_name: str = Field(default="", max_length=150)
    management_fee_pct: float = Field(default=8.0, ge=0.0, le=50.0)
    reserve_balance: float = Field(default=0.0, ge=0.0)
    reserve_target: float = Field(default=5000.0, ge=0.0)
    disbursement_method: str = Field(default="ach", max_length=30)
    notes: str = Field(default="", max_length=2000)


class PropertyOwnerUpdateRequest(BaseModel):
    phone: str | None = Field(default=None, max_length=50)
    entity_name: str | None = Field(default=None, max_length=150)
    management_fee_pct: float | None = Field(default=None, ge=0.0, le=50.0)
    reserve_balance: float | None = Field(default=None, ge=0.0)
    reserve_target: float | None = Field(default=None, ge=0.0)
    disbursement_method: str | None = Field(default=None, max_length=30)
    status: str | None = Field(default=None, max_length=30)
    notes: str | None = Field(default=None, max_length=2000)


class PropertyOwnerItem(BaseModel):
    id: str
    full_name: str
    email: str
    phone: str = ""
    entity_name: str = ""
    management_fee_pct: float = 8.0
    reserve_balance: float = 0.0
    reserve_target: float = 5000.0
    reserve_funded_pct: float = 100.0
    disbursement_method: str = "ach"
    status: str = "active"
    notes: str = ""
    created_at: str
    updated_at: str


class PropertyOwnerListResponse(BaseModel):
    owners: list[PropertyOwnerItem] = Field(default_factory=list)
    total: int = 0


class OwnerStatementCreateRequest(BaseModel):
    period_month: str = Field(..., min_length=4, max_length=20)
    gross_rent_collected: float = Field(..., ge=0.0)
    other_income: float = Field(default=0.0, ge=0.0)
    operating_expenses: float = Field(default=0.0, ge=0.0)
    reserve_contribution: float = Field(default=0.0, ge=0.0)
    notes: str = Field(default="", max_length=2000)


class OwnerStatementDisburseRequest(BaseModel):
    notes: str | None = Field(default=None, max_length=2000)


class OwnerStatementItem(BaseModel):
    id: str
    owner_id: str
    period_month: str
    gross_rent_collected: float
    other_income: float = 0.0
    operating_expenses: float = 0.0
    management_fee_amount: float = 0.0
    reserve_contribution: float = 0.0
    net_disbursement: float = 0.0
    status: str
    disbursed_at: str | None = None
    notes: str = ""
    created_at: str
    updated_at: str


class OwnerStatementDetailResponse(OwnerStatementItem):
    statement_markdown: str = ""


class OwnerStatementListResponse(BaseModel):
    statements: list[OwnerStatementItem] = Field(default_factory=list)
    total: int = 0


class OwnerApprovalCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    estimated_cost: float = Field(..., gt=0.0)
    unit_id: str | None = Field(default=None, max_length=80)
    category: str = Field(default="capex", max_length=40)
    description: str = Field(default="", max_length=2000)
    vendor_name: str = Field(default="", max_length=150)


class OwnerApprovalDecisionRequest(BaseModel):
    decision: str = Field(..., min_length=3, max_length=40)
    owner_decision_notes: str = Field(default="", max_length=2000)


class OwnerApprovalItem(BaseModel):
    id: str
    owner_id: str
    unit_id: str | None = None
    category: str
    title: str
    description: str = ""
    estimated_cost: float
    vendor_name: str = ""
    status: str
    owner_decision_notes: str = ""
    decided_at: str | None = None
    created_at: str
    updated_at: str


class OwnerApprovalListResponse(BaseModel):
    approvals: list[OwnerApprovalItem] = Field(default_factory=list)
    total: int = 0


class OwnerPortfolioSummaryResponse(BaseModel):
    owner: PropertyOwnerItem
    total_statements: int = 0
    total_disbursed: float = 0.0
    pending_disbursements: float = 0.0
    pending_approvals_count: int = 0
    pending_capex_exposure: float = 0.0
    statements: list[OwnerStatementItem] = Field(default_factory=list)
    approvals: list[OwnerApprovalItem] = Field(default_factory=list)


class UnitOwnerApprovalsSummaryResponse(BaseModel):
    unit_id: str
    total_approvals: int = 0
    pending_count: int = 0
    pending_exposure: float = 0.0
    capex_status: str = "none"
    latest_approval: OwnerApprovalItem | None = None
    approvals: list[OwnerApprovalItem] = Field(default_factory=list)


class OwnerPortalMetricsResponse(BaseModel):
    total_owners: int = 0
    active_owners: int = 0
    total_reserve_balance: float = 0.0
    total_reserve_target: float = 0.0
    total_statements: int = 0
    pending_statements: int = 0
    total_net_disbursed: float = 0.0
    total_management_fees: float = 0.0
    pending_approvals_count: int = 0
    pending_capex_exposure: float = 0.0
    approval_rate_pct: float = 100.0


class SessionRequestOwnerApprovalRequest(BaseModel):
    owner_id: str = Field(..., min_length=2, max_length=80)
    title: str = Field(..., min_length=3, max_length=200)
    estimated_cost: float = Field(..., gt=0.0)
    category: str = Field(default="major_repair", max_length=40)
    description: str = Field(default="", max_length=2000)
    vendor_name: str = Field(default="", max_length=150)


# --- Eviction Compliance, Legal Notices & Payment Plan Schemas (v0.57.0) ---


class EvictionCaseCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1, max_length=80)
    tenant_id: str = Field(..., min_length=1, max_length=80)
    reason: str = Field(..., min_length=3, max_length=2000)
    notice_type: str = Field(default="pay_or_quit", max_length=40)
    delivery_method: str = Field(default="certified_mail", max_length=40)
    arrears_amount: float = Field(default=0.0, ge=0.0)
    notice_served_date: str | None = Field(default=None, max_length=30)
    cure_deadline_date: str | None = Field(default=None, max_length=30)
    cure_days: int = Field(default=5, ge=1, le=90)


class EvictionCaseUpdateRequest(BaseModel):
    arrears_amount: float | None = Field(default=None, ge=0.0)
    cure_deadline_date: str | None = Field(default=None, max_length=30)
    status: str | None = Field(default=None, max_length=40)
    hearing_date: str | None = Field(default=None, max_length=30)
    attorney_name: str | None = Field(default=None, max_length=150)
    resolution_notes: str | None = Field(default=None, max_length=2000)


class CourtFilingRequest(BaseModel):
    court_case_number: str = Field(..., min_length=2, max_length=100)
    court_name: str = Field(..., min_length=2, max_length=200)
    filing_date: str | None = Field(default=None, max_length=30)
    hearing_date: str | None = Field(default=None, max_length=30)
    attorney_name: str = Field(default="", max_length=150)


class EvictionCaseCloseRequest(BaseModel):
    status: str = Field(default="cured_dismissed", max_length=40)
    resolution_notes: str = Field(default="", max_length=2000)


class PaymentPlanCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1, max_length=80)
    unit_id: str = Field(..., min_length=1, max_length=80)
    total_arrears: float = Field(..., gt=0.0)
    installment_count: int = Field(..., ge=1, le=36)
    next_due_date: str = Field(..., min_length=4, max_length=30)
    case_id: str | None = Field(default=None, max_length=80)
    notes: str = Field(default="", max_length=2000)


class PaymentPlanInstallmentRequest(BaseModel):
    amount: float = Field(..., gt=0.0)
    next_due_date: str | None = Field(default=None, max_length=30)
    notes: str = Field(default="", max_length=2000)


class PaymentPlanDefaultRequest(BaseModel):
    notes: str = Field(default="Missed scheduled installment.", max_length=2000)


class PaymentPlanItem(BaseModel):
    id: str
    case_id: str | None = None
    tenant_id: str
    unit_id: str
    total_arrears: float
    installment_amount: float
    installment_count: int
    installments_paid: int = 0
    amount_paid: float = 0.0
    remaining_balance: float = 0.0
    next_due_date: str
    status: str
    notes: str = ""
    created_at: str
    updated_at: str


class PaymentPlanListResponse(BaseModel):
    payment_plans: list[PaymentPlanItem] = Field(default_factory=list)
    total: int = 0


class EvictionCaseItem(BaseModel):
    id: str
    unit_id: str
    tenant_id: str
    notice_type: str
    delivery_method: str
    reason: str
    arrears_amount: float = 0.0
    notice_served_date: str
    cure_deadline_date: str
    is_cure_expired: bool = False
    status: str
    court_case_number: str = ""
    court_name: str = ""
    filing_date: str | None = None
    hearing_date: str | None = None
    attorney_name: str = ""
    resolution_notes: str = ""
    closed_at: str | None = None
    payment_plans: list[PaymentPlanItem] = Field(default_factory=list)
    created_at: str
    updated_at: str


class EvictionCaseListResponse(BaseModel):
    cases: list[EvictionCaseItem] = Field(default_factory=list)
    total: int = 0


class EvictionEntitySummaryResponse(BaseModel):
    tenant_id: str | None = None
    unit_id: str | None = None
    total_cases: int = 0
    active_cases_count: int = 0
    active_payment_plans_count: int = 0
    total_active_arrears: float = 0.0
    primary_case: EvictionCaseItem | None = None
    primary_payment_plan: PaymentPlanItem | None = None
    cases: list[EvictionCaseItem] = Field(default_factory=list)
    payment_plans: list[PaymentPlanItem] = Field(default_factory=list)


class EvictionMetricsResponse(BaseModel):
    total_cases: int = 0
    active_cases: int = 0
    court_filed_cases: int = 0
    expired_cure_windows: int = 0
    cured_cases: int = 0
    active_payment_plans: int = 0
    completed_payment_plans: int = 0
    total_arrears_at_risk: float = 0.0
    total_recovered_via_plans: float = 0.0
    cure_rate_pct: float = 100.0


class SessionServeNoticeRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=2000)
    notice_type: str = Field(default="pay_or_quit", max_length=40)
    delivery_method: str = Field(default="certified_mail", max_length=40)
    arrears_amount: float = Field(default=0.0, ge=0.0)
    cure_days: int = Field(default=5, ge=1, le=90)


class SessionCreatePaymentPlanRequest(BaseModel):
    total_arrears: float = Field(..., gt=0.0)
    installment_count: int = Field(default=3, ge=1, le=36)
    next_due_date: str = Field(..., min_length=4, max_length=30)
    case_id: str | None = Field(default=None, max_length=80)
    notes: str = Field(default="", max_length=2000)


# ---------------------------------------------------------------------------
# Fair Housing & ADA Reasonable Accommodation / Modification Models (v0.58.0)
# ---------------------------------------------------------------------------


class AccommodationCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1, max_length=80)
    tenant_id: str = Field(..., min_length=1, max_length=80)
    title: str = Field(..., min_length=2, max_length=200)
    request_kind: str = Field(default="reasonable_accommodation", max_length=40)
    category: str = Field(default="other", max_length=50)
    description: str = Field(default="", max_length=2000)
    estimated_cost: float = Field(default=0.0, ge=0.0)
    cost_bearer: str = Field(default="na", max_length=20)
    response_due_date: str | None = Field(default=None, max_length=30)
    interactive_notes: str = Field(default="", max_length=2000)


class AccommodationUpdateRequest(BaseModel):
    status: str | None = Field(default=None, max_length=40)
    interactive_notes: str | None = Field(default=None, max_length=2000)
    estimated_cost: float | None = Field(default=None, ge=0.0)
    cost_bearer: str | None = Field(default=None, max_length=20)
    response_due_date: str | None = Field(default=None, max_length=30)


class AccommodationVerificationRequest(BaseModel):
    verification_provider_type: str = Field(default="", max_length=100)
    interactive_notes: str = Field(default="", max_length=2000)


class AccommodationRecordVerificationRequest(BaseModel):
    verification_status: str = Field(..., min_length=2, max_length=30)
    verification_provider_type: str = Field(default="", max_length=100)
    interactive_notes: str = Field(default="", max_length=2000)


class AccommodationDecisionRequest(BaseModel):
    decision: str = Field(..., min_length=3, max_length=40)
    decision_notes: str = Field(default="", max_length=2000)
    alternative_offered: str = Field(default="", max_length=1000)


class AccommodationCompleteRequest(BaseModel):
    completion_notes: str = Field(default="", max_length=2000)


class AccommodationItem(BaseModel):
    id: str
    unit_id: str
    tenant_id: str
    request_kind: str
    category: str
    title: str
    description: str = ""
    status: str
    verification_status: str
    verification_provider_type: str = ""
    interactive_notes: str = ""
    decision_notes: str = ""
    alternative_offered: str = ""
    estimated_cost: float = 0.0
    cost_bearer: str = "na"
    response_due_date: str
    is_response_overdue: bool = False
    decided_at: str | None = None
    completed_at: str | None = None
    created_at: str
    updated_at: str


class AccommodationListResponse(BaseModel):
    requests: list[AccommodationItem] = Field(default_factory=list)
    total: int = 0


class AccommodationEntitySummaryResponse(BaseModel):
    tenant_id: str | None = None
    unit_id: str | None = None
    total_requests: int = 0
    active_requests: int = 0
    overdue_requests: int = 0
    approved_or_completed: int = 0
    latest_request: AccommodationItem | None = None
    requests: list[AccommodationItem] = Field(default_factory=list)


class AccommodationMetricsResponse(BaseModel):
    total_requests: int = 0
    open_requests: int = 0
    overdue_slas: int = 0
    pending_verifications: int = 0
    approved_requests: int = 0
    denied_requests: int = 0
    completed_requests: int = 0
    approval_rate_pct: float = 0.0
    sla_compliance_rate_pct: float = 100.0
    by_category: dict[str, int] = Field(default_factory=dict)
    by_status: dict[str, int] = Field(default_factory=dict)


class SessionSubmitAccommodationRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    request_kind: str = Field(default="reasonable_accommodation", max_length=40)
    category: str = Field(default="other", max_length=50)
    description: str = Field(default="", max_length=2000)
    estimated_cost: float = Field(default=0.0, ge=0.0)
    cost_bearer: str = Field(default="na", max_length=20)
    interactive_notes: str = Field(default="", max_length=2000)


# ---------------------------------------------------------------------------
# Resident Unit Transfers & Internal Waitlist Models (v0.59.0)
# ---------------------------------------------------------------------------


class TransferCreateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1, max_length=80)
    current_unit_id: str = Field(..., min_length=1, max_length=80)
    target_unit_id: str | None = Field(default=None, max_length=80)
    desired_bedrooms: int = Field(default=2, ge=0, le=10)
    transfer_reason: str = Field(default="upgrade", max_length=40)
    preferred_move_date: str | None = Field(default=None, max_length=30)
    waitlist_priority: str = Field(default="standard", max_length=40)
    transfer_fee: float = Field(default=350.0, ge=0.0)
    fee_waived: bool = False
    current_rent: float = Field(default=0.0, ge=0.0)
    target_rent: float = Field(default=0.0, ge=0.0)
    notes: str = Field(default="", max_length=2000)


class TransferUpdateRequest(BaseModel):
    status: str | None = Field(default=None, max_length=40)
    waitlist_priority: str | None = Field(default=None, max_length=40)
    preferred_move_date: str | None = Field(default=None, max_length=30)
    transfer_fee: float | None = Field(default=None, ge=0.0)
    fee_waived: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)


class TransferOfferUnitRequest(BaseModel):
    target_unit_id: str = Field(..., min_length=1, max_length=80)
    target_rent: float | None = Field(default=None, ge=0.0)
    notes: str = Field(default="", max_length=2000)


class TransferOfferResponseRequest(BaseModel):
    accepted: bool
    notes: str = Field(default="", max_length=2000)


class TransferInspectionRequest(BaseModel):
    inspection_status: str = Field(..., min_length=3, max_length=30)
    notes: str = Field(default="", max_length=2000)


class TransferCompleteRequest(BaseModel):
    waive_fee: bool | None = None
    notes: str = Field(default="", max_length=2000)


class TransferItem(BaseModel):
    id: str
    tenant_id: str
    current_unit_id: str
    target_unit_id: str | None = None
    desired_bedrooms: int = 2
    transfer_reason: str
    preferred_move_date: str
    status: str
    waitlist_priority: str
    waitlist_position: int | None = None
    transfer_fee: float = 350.0
    fee_waived: bool = False
    pre_transfer_inspection_status: str = "not_scheduled"
    current_rent: float = 0.0
    target_rent: float = 0.0
    rent_delta: float = 0.0
    notes: str = ""
    offered_at: str | None = None
    completed_at: str | None = None
    created_at: str
    updated_at: str


class TransferListResponse(BaseModel):
    requests: list[TransferItem] = Field(default_factory=list)
    total: int = 0


class TransferEntitySummaryResponse(BaseModel):
    tenant_id: str | None = None
    unit_id: str | None = None
    total_requests: int = 0
    active_requests: int = 0
    waitlisted_requests: int = 0
    completed_requests: int = 0
    latest_request: TransferItem | None = None
    requests: list[TransferItem] = Field(default_factory=list)


class TransferMetricsResponse(BaseModel):
    total_requests: int = 0
    active_requests: int = 0
    waitlisted_requests: int = 0
    offered_requests: int = 0
    approved_requests: int = 0
    completed_requests: int = 0
    conversion_rate_pct: float = 0.0
    avg_rent_delta: float = 0.0
    total_transfer_fees_collected: float = 0.0
    by_reason: dict[str, int] = Field(default_factory=dict)
    by_status: dict[str, int] = Field(default_factory=dict)


class SessionSubmitTransferRequest(BaseModel):
    target_unit_id: str | None = Field(default=None, max_length=80)
    desired_bedrooms: int = Field(default=2, ge=0, le=10)
    transfer_reason: str = Field(default="upgrade", max_length=40)
    preferred_move_date: str | None = Field(default=None, max_length=30)
    waitlist_priority: str = Field(default="standard", max_length=40)
    notes: str = Field(default="", max_length=2000)


# --- Unit Turnovers, Make-Ready Checklists & Vacancy Readiness (v0.60.0) ---


class TurnoverCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1, max_length=80)
    turnover_reason: str = Field(default="lease_end", max_length=40)
    move_out_date: str | None = Field(default=None, max_length=30)
    target_ready_date: str | None = Field(default=None, max_length=30)
    projected_move_in_date: str | None = Field(default=None, max_length=30)
    outgoing_tenant_id: str | None = Field(default=None, max_length=80)
    incoming_tenant_id: str | None = Field(default=None, max_length=80)
    notes: str = Field(default="", max_length=2000)
    auto_populate_tasks: bool = True


class TurnoverUpdateRequest(BaseModel):
    status: str | None = Field(default=None, max_length=40)
    target_ready_date: str | None = Field(default=None, max_length=30)
    projected_move_in_date: str | None = Field(default=None, max_length=30)
    incoming_tenant_id: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=2000)


class TurnoverTaskCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    trade: str = Field(default="cleaning", max_length=40)
    assigned_vendor: str = Field(default="", max_length=120)
    estimated_cost: float = Field(default=0.0, ge=0.0)
    notes: str = Field(default="", max_length=1000)


class TurnoverTaskUpdateRequest(BaseModel):
    status: str | None = Field(default=None, max_length=40)
    assigned_vendor: str | None = Field(default=None, max_length=120)
    estimated_cost: float | None = Field(default=None, ge=0.0)
    actual_cost: float | None = Field(default=None, ge=0.0)
    notes: str | None = Field(default=None, max_length=1000)


class TurnoverQCRecordRequest(BaseModel):
    qc_status: str = Field(..., min_length=1, max_length=40)
    qc_inspector: str = Field(default="", max_length=120)
    qc_notes: str = Field(default="", max_length=2000)


class TurnoverMarkOccupiedRequest(BaseModel):
    incoming_tenant_id: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=2000)


class SessionSubmitTurnoverRequest(BaseModel):
    turnover_reason: str = Field(default="lease_end", max_length=40)
    move_out_date: str | None = Field(default=None, max_length=30)
    target_ready_date: str | None = Field(default=None, max_length=30)
    notes: str = Field(default="", max_length=2000)
    auto_populate_tasks: bool = True


class TurnoverTaskItem(BaseModel):
    id: str
    turnover_id: str
    trade: str
    title: str
    status: str
    assigned_vendor: str = ""
    estimated_cost: float = 0.0
    actual_cost: float = 0.0
    notes: str = ""
    completed_at: str | None = None
    created_at: str
    updated_at: str


class TurnoverItem(BaseModel):
    id: str
    unit_id: str
    outgoing_tenant_id: str | None = None
    incoming_tenant_id: str | None = None
    turnover_reason: str
    status: str
    move_out_date: str
    target_ready_date: str
    actual_ready_date: str | None = None
    projected_move_in_date: str | None = None
    estimated_cost: float = 0.0
    actual_cost: float = 0.0
    qc_status: str = "pending"
    qc_inspector: str = ""
    qc_notes: str = ""
    notes: str = ""
    is_overdue: bool = False
    tasks_total: int = 0
    tasks_completed: int = 0
    tasks: list[TurnoverTaskItem] = Field(default_factory=list)
    created_at: str
    updated_at: str


class TurnoverListResponse(BaseModel):
    turnovers: list[TurnoverItem] = Field(default_factory=list)
    total: int = 0


class UnitTurnoverSummaryResponse(BaseModel):
    unit_id: str
    total_turnovers: int = 0
    active_turnovers: int = 0
    overdue_turnovers: int = 0
    latest_status: str = "none"
    latest_target_ready_date: str = "N/A"
    latest_qc_status: str = "none"
    latest_tasks_completed: str = "0/0"
    turnovers: list[TurnoverItem] = Field(default_factory=list)


class TurnoverMetricsResponse(BaseModel):
    total_turnovers: int = 0
    active_turnovers: int = 0
    rent_ready_count: int = 0
    occupied_count: int = 0
    overdue_count: int = 0
    avg_turnaround_days: float = 0.0
    on_time_readiness_rate_pct: float = 100.0
    total_estimated_cost: float = 0.0
    total_actual_cost: float = 0.0
    by_status: dict[str, int] = Field(default_factory=dict)


# --- Appliance & Asset Warranty Registry (v0.61.0) ---


class AssetCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    category: str = "other"
    manufacturer: str = ""
    model_number: str = ""
    serial_number: str = ""
    install_date: str | None = None
    purchase_price: float = Field(default=0.0, ge=0.0)
    expected_lifespan_years: int = Field(default=10, gt=0)
    warranty_provider: str = ""
    warranty_expires_at: str | None = None
    condition: str = "good"
    notes: str = ""


class AssetUpdateRequest(BaseModel):
    name: str | None = None
    category: str | None = None
    manufacturer: str | None = None
    model_number: str | None = None
    serial_number: str | None = None
    install_date: str | None = None
    purchase_price: float | None = Field(default=None, ge=0.0)
    expected_lifespan_years: int | None = Field(default=None, gt=0)
    warranty_provider: str | None = None
    warranty_expires_at: str | None = None
    condition: str | None = None
    notes: str | None = None


class AssetServiceLogCreateRequest(BaseModel):
    service_date: str | None = None
    service_type: str = "repair"
    vendor_name: str = ""
    cost: float = Field(default=0.0, ge=0.0)
    description: str = ""
    performed_by: str = ""
    new_condition: str | None = None


class AssetDecommissionRequest(BaseModel):
    reason: str = ""


class SessionAssetSubmitRequest(BaseModel):
    unit_id: str | None = None
    name: str = Field(..., min_length=1)
    category: str = "other"
    manufacturer: str = ""
    model_number: str = ""
    serial_number: str = ""
    purchase_price: float = Field(default=0.0, ge=0.0)
    warranty_expires_at: str | None = None
    condition: str = "needs_repair"
    notes: str = ""


class AssetServiceLogItem(BaseModel):
    id: str
    asset_id: str
    service_date: str
    service_type: str = "repair"
    vendor_name: str = ""
    cost: float = 0.0
    description: str = ""
    performed_by: str = ""
    created_at: str


class AssetItem(BaseModel):
    id: str
    unit_id: str
    name: str
    category: str
    manufacturer: str = ""
    model_number: str = ""
    serial_number: str = ""
    install_date: str | None = None
    purchase_price: float = 0.0
    expected_lifespan_years: int = 10
    warranty_provider: str = ""
    warranty_expires_at: str | None = None
    warranty_status: str = "none"
    condition: str = "good"
    total_repair_cost: float = 0.0
    recommend_replace: bool = False
    notes: str = ""
    decommissioned_at: str | None = None
    service_logs: list[AssetServiceLogItem] = Field(default_factory=list)
    service_count: int = 0
    created_at: str
    updated_at: str


class AssetListResponse(BaseModel):
    assets: list[AssetItem] = Field(default_factory=list)
    total: int = 0


class UnitAssetsSummaryResponse(BaseModel):
    unit_id: str
    total_assets: int = 0
    active_assets: int = 0
    warranty_active_count: int = 0
    warranty_expiring_count: int = 0
    needs_attention_count: int = 0
    replacement_candidates: int = 0
    latest_warranty_expiry: str = "N/A"
    total_repair_cost: float = 0.0
    assets: list[AssetItem] = Field(default_factory=list)


class AssetMetricsResponse(BaseModel):
    total_assets: int = 0
    active_assets: int = 0
    decommissioned_count: int = 0
    warranty_active_count: int = 0
    warranty_expiring_count: int = 0
    warranty_expired_count: int = 0
    replacement_candidates: int = 0
    total_purchase_value: float = 0.0
    total_repair_cost: float = 0.0
    by_category: dict[str, int] = Field(default_factory=dict)
    by_condition: dict[str, int] = Field(default_factory=dict)


# --- Pest Control & Extermination Compliance (v0.62.0) ---


class PestReportCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    pest_type: str = "other"
    severity: str = "medium"
    description: str = ""
    reported_by: str = ""
    inspection_date: str | None = None
    treatment_date: str | None = None
    follow_up_required: bool = False
    follow_up_date: str | None = None
    entry_notice_sent: bool = False
    resident_prep_confirmed: bool = False
    vendor_name: str = ""
    session_id: str | None = None


class PestReportUpdateRequest(BaseModel):
    pest_type: str | None = None
    severity: str | None = None
    status: str | None = None
    description: str | None = None
    inspection_date: str | None = None
    treatment_date: str | None = None
    follow_up_required: bool | None = None
    follow_up_date: str | None = None
    entry_notice_sent: bool | None = None
    resident_prep_confirmed: bool | None = None
    vendor_name: str | None = None
    resolution_notes: str | None = None


class PestTreatmentCreateRequest(BaseModel):
    treatment_date: str | None = None
    method: str = "spray"
    product_used: str = ""
    area_treated: str = ""
    applied_by: str = ""
    re_entry_hours: int = Field(default=4, ge=0)
    cost: float = Field(default=0.0, ge=0.0)
    follow_up_required: bool = False
    follow_up_date: str | None = None
    notes: str = ""


class PestResolveRequest(BaseModel):
    resolution_notes: str = ""


class PestCancelRequest(BaseModel):
    reason: str = ""


class SessionPestSubmitRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    pest_type: str = "other"
    severity: str = "medium"
    description: str = ""
    reported_by: str = "Resident"


class PestTreatmentItem(BaseModel):
    id: str
    report_id: str
    treatment_date: str
    method: str = "spray"
    product_used: str = ""
    area_treated: str = ""
    applied_by: str = ""
    re_entry_hours: int = 4
    cost: float = 0.0
    notes: str = ""
    created_at: str


class PestReportItem(BaseModel):
    id: str
    unit_id: str
    pest_type: str = "other"
    severity: str = "medium"
    status: str = "reported"
    description: str = ""
    reported_by: str = ""
    reported_at: str
    inspection_date: str | None = None
    treatment_date: str | None = None
    follow_up_required: bool = False
    follow_up_date: str | None = None
    is_follow_up_overdue: bool = False
    entry_notice_sent: bool = False
    resident_prep_confirmed: bool = False
    vendor_name: str = ""
    total_treatment_cost: float = 0.0
    resolution_notes: str = ""
    resolved_at: str | None = None
    session_id: str | None = None
    treatments: list[PestTreatmentItem] = Field(default_factory=list)
    created_at: str
    updated_at: str


class PestReportListResponse(BaseModel):
    reports: list[PestReportItem] = Field(default_factory=list)
    total: int = 0


class UnitPestSummaryResponse(BaseModel):
    unit_id: str
    total_reports: int = 0
    open_reports: int = 0
    critical_count: int = 0
    follow_up_count: int = 0
    overdue_follow_ups: int = 0
    next_treatment_date: str | None = None
    last_resolved_date: str | None = None
    total_treatment_cost: float = 0.0


class PestMetricsResponse(BaseModel):
    total_reports: int = 0
    open_reports: int = 0
    resolved_reports: int = 0
    critical_open_count: int = 0
    overdue_follow_ups: int = 0
    pending_entry_notices: int = 0
    total_treatment_cost: float = 0.0
    avg_resolution_days: float = 0.0


class PestDeleteResponse(BaseModel):
    deleted: bool
    id: str


# --- Key & Lockbox Inventory (v0.63.0) ---


class KeyCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    key_tag: str = Field(..., min_length=1)
    key_type: str = "unit"
    serial_ref: str = ""
    lockbox_location: str = ""
    notes: str = ""
    session_id: str | None = None


class KeyUpdateRequest(BaseModel):
    key_tag: str | None = None
    key_type: str | None = None
    status: str | None = None
    serial_ref: str | None = None
    lockbox_location: str | None = None
    notes: str | None = None
    rekey_required: bool | None = None
    rekey_cost: float | None = Field(default=None, ge=0.0)


class KeyCheckoutRequest(BaseModel):
    borrower_name: str = Field(..., min_length=1)
    borrower_role: str = "vendor"
    purpose: str = ""
    due_date: str | None = None
    notes: str = ""


class KeyReturnRequest(BaseModel):
    notes: str = ""


class KeyLostRequest(BaseModel):
    notes: str = ""


class KeyRekeyRequest(BaseModel):
    rekey_cost: float = Field(default=0.0, ge=0.0)
    new_serial_ref: str = ""
    notes: str = ""


class SessionKeyLostRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    key_tag: str = Field(..., min_length=1)
    key_type: str = "unit"
    notes: str = ""


class KeyCheckoutItem(BaseModel):
    id: str
    key_id: str
    borrower_name: str
    borrower_role: str = "vendor"
    purpose: str = ""
    checked_out_at: str
    due_date: str | None = None
    returned_at: str | None = None
    is_overdue: bool = False
    notes: str = ""
    created_at: str


class KeyItem(BaseModel):
    id: str
    unit_id: str
    key_tag: str
    key_type: str = "unit"
    status: str = "available"
    serial_ref: str = ""
    lockbox_location: str = ""
    current_holder: str = ""
    rekey_required: bool = False
    rekey_cost: float = 0.0
    has_overdue_checkout: bool = False
    notes: str = ""
    session_id: str | None = None
    checkouts: list[KeyCheckoutItem] = Field(default_factory=list)
    created_at: str
    updated_at: str


class KeyListResponse(BaseModel):
    keys: list[KeyItem] = Field(default_factory=list)
    total: int = 0


class UnitKeysSummaryResponse(BaseModel):
    unit_id: str
    total_keys: int = 0
    available_count: int = 0
    checked_out_count: int = 0
    overdue_count: int = 0
    lost_count: int = 0
    rekey_pending_count: int = 0
    total_rekey_cost: float = 0.0


class KeyMetricsResponse(BaseModel):
    total_keys: int = 0
    master_keys_count: int = 0
    available_count: int = 0
    checked_out_count: int = 0
    overdue_checkouts: int = 0
    lost_count: int = 0
    rekey_pending_count: int = 0
    total_rekey_cost: float = 0.0


class KeyDeleteResponse(BaseModel):
    deleted: bool
    id: str


# --- Trash, Recycling & Bulk Pickup Compliance (v0.64.0) ---


class WasteRequestCreateRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    category: str = "other"
    severity: str = "medium"
    description: str = ""
    reported_by: str = ""
    scheduled_date: str | None = None
    hauler_name: str = ""
    session_id: str | None = None


class WasteRequestUpdateRequest(BaseModel):
    category: str | None = None
    severity: str | None = None
    status: str | None = None
    description: str | None = None
    scheduled_date: str | None = None
    hauler_name: str | None = None
    resolution_notes: str | None = None


class WasteLogCreateRequest(BaseModel):
    action_date: str | None = None
    action_type: str = "pickup"
    vendor_name: str = ""
    volume_desc: str = ""
    fee: float = Field(default=0.0, ge=0.0)
    notes: str = ""


class WasteFineRequest(BaseModel):
    fine_amount: float = Field(..., ge=0.0)
    notes: str = ""


class WasteCompleteRequest(BaseModel):
    resolution_notes: str = ""


class WasteCancelRequest(BaseModel):
    reason: str = ""


class SessionWasteSubmitRequest(BaseModel):
    unit_id: str = Field(..., min_length=1)
    category: str = "bulk_pickup"
    severity: str = "medium"
    description: str = ""
    reported_by: str = "Resident"


class WasteLogItem(BaseModel):
    id: str
    request_id: str
    action_date: str
    action_type: str = "pickup"
    vendor_name: str = ""
    volume_desc: str = ""
    fee: float = 0.0
    notes: str = ""
    created_at: str


class WasteRequestItem(BaseModel):
    id: str
    unit_id: str
    category: str = "other"
    severity: str = "medium"
    status: str = "open"
    description: str = ""
    reported_by: str = ""
    scheduled_date: str | None = None
    is_pickup_overdue: bool = False
    is_violation: bool = False
    hauler_name: str = ""
    total_disposal_fee: float = 0.0
    fine_amount: float = 0.0
    resolution_notes: str = ""
    completed_at: str | None = None
    session_id: str | None = None
    logs: list[WasteLogItem] = Field(default_factory=list)
    created_at: str
    updated_at: str


class WasteRequestListResponse(BaseModel):
    requests: list[WasteRequestItem] = Field(default_factory=list)
    total: int = 0


class UnitWasteSummaryResponse(BaseModel):
    unit_id: str
    total_requests: int = 0
    open_requests: int = 0
    violation_count: int = 0
    overdue_pickups: int = 0
    next_pickup_date: str | None = None
    total_disposal_fee: float = 0.0
    total_fines: float = 0.0


class WasteMetricsResponse(BaseModel):
    total_requests: int = 0
    open_requests: int = 0
    completed_requests: int = 0
    active_violations: int = 0
    overdue_pickups: int = 0
    bulk_pickups_scheduled: int = 0
    total_disposal_fees: float = 0.0
    total_fines: float = 0.0


class WasteDeleteResponse(BaseModel):
    deleted: bool
    id: str
