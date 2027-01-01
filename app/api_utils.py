from typing import Any, cast

import requests
import streamlit as st
from api.settings import settings

API_BASE_URL = settings.api_base_url

HTTP_OK = 200
HTTP_CREATED = 201


def _request_headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Headers shared by every API call; forwards the API key when configured."""
    headers = {"accept": "application/json", "Content-Type": "application/json"}
    if settings.api_key:
        headers["X-API-Key"] = settings.api_key
    if extra:
        headers.update(extra)
    return headers


def _upload_headers() -> dict[str, str]:
    """Headers for multipart uploads; do NOT pin Content-Type.

    requests sets the multipart boundary itself; forcing "application/json"
    leaves the request with a JSON content type and no boundary, so the API
    cannot parse the multipart body and rejects it with HTTP 422.
    """
    headers = {"accept": "application/json"}
    if settings.api_key:
        headers["X-API-Key"] = settings.api_key
    return headers


def extract_error_detail(response):
    try:
        payload = response.json()
    except ValueError:
        return response.text

    if not isinstance(payload, dict):
        return response.text

    detail = payload.get("detail")
    if isinstance(detail, list):
        return "; ".join(
            item.get("msg", str(item)) if isinstance(item, dict) else str(item) for item in detail
        )
    if detail:
        return str(detail)
    return response.text


def show_api_error(action, response):
    st.error(f"{action}. Status {response.status_code}: {extract_error_detail(response)}")


def get_api_response(  # noqa: PLR0913, PLR0917 - explicit request options
    question,
    session_id,
    model,
    collections=None,
    expand_query=None,
    rerank=None,
    file_ids=None,
    use_hybrid=None,
    use_cross_encoder_rerank=None,
    cross_encoder_model=None,
):
    data = {"question": question, "model": model}
    if session_id:
        data["session_id"] = session_id
    if collections:
        data["collections"] = collections
    if file_ids:
        data["file_ids"] = file_ids
    if use_hybrid is not None:
        data["use_hybrid"] = use_hybrid
    if expand_query is not None:
        data["expand_query"] = expand_query
    if rerank is not None:
        data["rerank"] = rerank
    if use_cross_encoder_rerank is not None:
        data["use_cross_encoder_rerank"] = use_cross_encoder_rerank
    if cross_encoder_model is not None:
        data["cross_encoder_model"] = cross_encoder_model

    try:
        response = requests.post(
            f"{API_BASE_URL}/chat", headers=_request_headers(), json=data, timeout=60
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("API request failed", response)
            return None
    except Exception as e:
        st.error(f"An error occurred: {str(e)}")
        return None


def get_api_stream_response(  # noqa: PLR0913, PLR0917 - explicit request options
    question,
    session_id,
    model,
    collections=None,
    expand_query=None,
    rerank=None,
    file_ids=None,
    use_hybrid=None,
    use_cross_encoder_rerank=None,
    cross_encoder_model=None,
):
    """Get streaming response from the API."""
    data = {"question": question, "model": model}
    if session_id:
        data["session_id"] = session_id
    if collections:
        data["collections"] = collections
    if file_ids:
        data["file_ids"] = file_ids
    if use_hybrid is not None:
        data["use_hybrid"] = use_hybrid
    if expand_query is not None:
        data["expand_query"] = expand_query
    if rerank is not None:
        data["rerank"] = rerank
    if use_cross_encoder_rerank is not None:
        data["use_cross_encoder_rerank"] = use_cross_encoder_rerank
    if cross_encoder_model is not None:
        data["cross_encoder_model"] = cross_encoder_model

    try:
        response = requests.post(
            f"{API_BASE_URL}/chat/stream",
            headers=_request_headers({"accept": "text/event-stream"}),
            json=data,
            timeout=120,
            stream=True,
        )
        if response.status_code == HTTP_OK:
            return response.iter_lines(decode_unicode=True)
        else:
            show_api_error("API stream request failed", response)
            return None
    except Exception as e:
        st.error(f"An error occurred: {str(e)}")
        return None


def parse_sse_line(line):
    """Parse one Server-Sent Events line into (event_type, data).

    The API emits answer chunks as ``data: <text>`` and metadata frames as
    an ``event: <name>`` line immediately followed by a ``data: <json>``
    line. An ``event`` line yields (event_type, None) so callers can pair
    it with the next ``data`` line.
    """
    if not line:
        return None, None
    if line.startswith("event: "):
        return line[7:].strip(), None
    if line.startswith("data: "):
        return "message", line[6:]
    return None, None


def upload_documents(files, collection="default"):
    try:
        multipart = [("files", (file.name, file, file.type)) for file in files]
        response = requests.post(
            f"{API_BASE_URL}/upload-docs",
            params={"collection": collection},
            files=multipart,
            headers=_upload_headers(),
            timeout=300,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to upload files", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while uploading the files: {str(e)}")
        return None


def upload_document(file, collection="default"):
    try:
        files = {"file": (file.name, file, file.type)}
        response = requests.post(
            f"{API_BASE_URL}/upload-doc",
            params={"collection": collection},
            files=files,
            headers=_upload_headers(),
            timeout=120,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to upload file", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while uploading the file: {str(e)}")
        return None


def list_collections():
    try:
        response = requests.get(
            f"{API_BASE_URL}/collections", headers=_request_headers(), timeout=30
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch collection list", response)
            return []
    except Exception as e:
        st.error(f"An error occurred while fetching the collection list: {str(e)}")
        return []


def get_collections_details():
    try:
        response = requests.get(
            f"{API_BASE_URL}/collections/details",
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch collections details", response)
            return []
    except Exception as e:
        st.error(f"An error occurred while fetching collections details: {str(e)}")
        return []


def rename_collection(collection, new_name):
    try:
        response = requests.patch(
            f"{API_BASE_URL}/collections/{collection}",
            json={"collection": new_name},
            headers=_request_headers(),
            timeout=60,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to rename collection", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while renaming the collection: {str(e)}")
        return None


def delete_collection(collection):
    try:
        response = requests.delete(
            f"{API_BASE_URL}/collections/{collection}", headers=_request_headers(), timeout=60
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to delete collection", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while deleting the collection: {str(e)}")
        return None


def list_documents(collection=None):
    try:
        params = {"collection": collection} if collection else None
        response = requests.get(
            f"{API_BASE_URL}/list-docs",
            params=params,
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch document list", response)
            return []
    except Exception as e:
        st.error(f"An error occurred while fetching the document list: {str(e)}")
        return []


def list_sessions(status=None, tag=None, agent=None, tier=None):
    try:
        params = {}
        if status:
            params["status"] = status
        if tag:
            params["tag"] = tag
        if agent:
            params["agent"] = agent
        if tier:
            params["tier"] = tier
        response = requests.get(
            f"{API_BASE_URL}/sessions",
            params=params or None,
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch session list", response)
            return []
    except Exception as e:
        st.error(f"An error occurred while fetching the session list: {str(e)}")
        return []


def search_sessions(query, limit=20):
    try:
        response = requests.get(
            f"{API_BASE_URL}/sessions/search",
            params={"q": query, "limit": limit},
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json().get("results", [])
        else:
            show_api_error("Failed to search sessions", response)
            return []
    except Exception as e:
        st.error(f"An error occurred while searching sessions: {str(e)}")
        return []


def delete_session(session_id):
    try:
        response = requests.delete(
            f"{API_BASE_URL}/sessions/{session_id}", headers=_request_headers(), timeout=30
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to delete session", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while deleting the session: {str(e)}")
        return None


def update_session(  # noqa: PLR0913, PLR0917
    session_id,
    label=None,
    status=None,
    priority=None,
    tags=None,
    summary=None,
    resolution_notes=None,
    assigned_agent=None,
    escalation_tier=None,
):
    payload = {}
    if label is not None:
        payload["label"] = label
    if status is not None:
        payload["status"] = status
    if priority is not None:
        payload["priority"] = priority
    if tags is not None:
        payload["tags"] = tags
    if summary is not None:
        payload["summary"] = summary
    if resolution_notes is not None:
        payload["resolution_notes"] = resolution_notes
    if assigned_agent is not None:
        payload["assigned_agent"] = assigned_agent
    if escalation_tier is not None:
        payload["escalation_tier"] = escalation_tier
    try:
        response = requests.patch(
            f"{API_BASE_URL}/sessions/{session_id}",
            json=payload,
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to update session", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while updating the session: {str(e)}")
        return None


def rename_session(session_id, label):
    return update_session(session_id, label=label)


def summarize_session(session_id, model=None, save_summary=True):
    payload = {"save_summary": save_summary}
    if model:
        payload["model"] = model
    try:
        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/summarize",
            json=payload,
            headers=_request_headers(),
            timeout=60,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to summarize session", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while summarizing the session: {str(e)}")
        return None


def export_session(session_id, format="markdown"):
    try:
        response = requests.get(
            f"{API_BASE_URL}/sessions/{session_id}/export",
            params={"format": format},
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.text
        else:
            show_api_error("Failed to export session", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while exporting the session: {str(e)}")
        return None



def submit_feedback(session_id, rating, comment=None):
    payload = {"session_id": session_id, "rating": rating}
    if comment:
        payload["comment"] = comment
    try:
        response = requests.post(
            f"{API_BASE_URL}/feedback",
            json=payload,
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to submit feedback", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while submitting feedback: {str(e)}")
        return None


def list_feedback(rating=None, session_id=None, limit=50, offset=0):
    params = {"limit": limit, "offset": offset}
    if rating is not None:
        params["rating"] = rating
    if session_id is not None:
        params["session_id"] = session_id
    try:
        response = requests.get(
            f"{API_BASE_URL}/feedback",
            params=params,
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch feedback", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while fetching feedback: {str(e)}")
        return None


def get_session_feedback(session_id):
    try:
        response = requests.get(
            f"{API_BASE_URL}/sessions/{session_id}/feedback",
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch session feedback", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while fetching session feedback: {str(e)}")
        return None


def get_feedback_analytics(recent_comments_limit=5):
    try:
        response = requests.get(
            f"{API_BASE_URL}/feedback/analytics",
            params={"recent_comments_limit": recent_comments_limit},
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch feedback analytics", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while fetching feedback analytics: {str(e)}")
        return None


def submit_csat_feedback(  # noqa: PLR0913, PLR0917
    session_id,
    score,
    resolution_satisfaction=None,
    agent_helpfulness=None,
    response_speed=None,
    comment=None,
    assigned_agent=None,
    escalation_tier=None,
):
    payload: dict[str, Any] = {"session_id": session_id, "score": score}
    if resolution_satisfaction is not None:
        payload["resolution_satisfaction"] = resolution_satisfaction
    if agent_helpfulness is not None:
        payload["agent_helpfulness"] = agent_helpfulness
    if response_speed is not None:
        payload["response_speed"] = response_speed
    if comment:
        payload["comment"] = comment
    if assigned_agent:
        payload["assigned_agent"] = assigned_agent
    if escalation_tier:
        payload["escalation_tier"] = escalation_tier

    try:
        response = requests.post(
            f"{API_BASE_URL}/feedback/csat",
            json=payload,
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_CREATED:
            return response.json()
        else:
            show_api_error("Failed to submit CSAT feedback", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while submitting CSAT feedback: {str(e)}")
        return None


def list_feedback_review_queue(  # noqa: PLR0913, PLR0917
    review_status=None,
    assigned_agent=None,
    escalation_tier=None,
    min_score=None,
    max_score=None,
    limit=50,
    offset=0,
):
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if review_status:
        params["review_status"] = review_status
    if assigned_agent:
        params["assigned_agent"] = assigned_agent
    if escalation_tier:
        params["escalation_tier"] = escalation_tier
    if min_score is not None:
        params["min_score"] = min_score
    if max_score is not None:
        params["max_score"] = max_score

    try:
        response = requests.get(
            f"{API_BASE_URL}/feedback/queue",
            params=params,
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch feedback review queue", response)
            return {"items": [], "total": 0, "limit": limit, "offset": offset}
    except Exception as e:
        st.error(f"An error occurred while fetching feedback review queue: {str(e)}")
        return {"items": [], "total": 0, "limit": limit, "offset": offset}


def update_feedback_review(feedback_id, review_status, reviewer_notes=None, reviewed_by=None):
    payload: dict[str, Any] = {"review_status": review_status}
    if reviewer_notes is not None:
        payload["reviewer_notes"] = reviewer_notes
    if reviewed_by is not None:
        payload["reviewed_by"] = reviewed_by

    try:
        response = requests.patch(
            f"{API_BASE_URL}/feedback/{feedback_id}/review",
            json=payload,
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to update feedback review", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while updating feedback review: {str(e)}")
        return None


def get_csat_summary(limit=1000):
    try:
        response = requests.get(
            f"{API_BASE_URL}/feedback/csat-summary",
            params={"limit": limit},
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch CSAT summary", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while fetching CSAT summary: {str(e)}")
        return None


def get_agent_scorecards():
    try:
        response = requests.get(
            f"{API_BASE_URL}/feedback/agent-scorecards",
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch agent performance scorecards", response)
            return {"scorecards": [], "total_agents": 0}
    except Exception as e:
        st.error(f"An error occurred while fetching agent performance scorecards: {str(e)}")
        return {"scorecards": [], "total_agents": 0}


def get_support_triage_analytics():
    try:
        response = requests.get(
            f"{API_BASE_URL}/sessions/triage-analytics",
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch support triage analytics", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while fetching support triage analytics: {str(e)}")
        return None



def get_session_history(session_id):
    try:
        response = requests.get(
            f"{API_BASE_URL}/sessions/{session_id}/history",
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch session history", response)
            return []
    except Exception as e:
        st.error(f"An error occurred while fetching the session history: {str(e)}")
        return []


def delete_document(file_id):
    data = {"file_id": file_id}

    try:
        response = requests.post(
            f"{API_BASE_URL}/delete-doc",
            headers=_request_headers(),
            json=data,
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to delete document", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while deleting the document: {str(e)}")
        return None


def get_document_details(file_id):
    try:
        response = requests.get(
            f"{API_BASE_URL}/docs/{file_id}",
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to fetch document details", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while fetching document details: {str(e)}")
        return None


def rechunk_document(
    file_id, chunking_strategy="recursive", chunk_size=1000, chunk_overlap=200
):
    try:
        response = requests.post(
            f"{API_BASE_URL}/docs/{file_id}/rechunk",
            headers=_request_headers(),
            json={
                "chunking_strategy": chunking_strategy,
                "chunk_size": chunk_size,
                "chunk_overlap": chunk_overlap,
            },
            timeout=60,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to re-chunk document", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while re-chunking document: {str(e)}")
        return None


def rechunk_collection(
    collection,
    chunking_strategy="recursive",
    chunk_size=1000,
    chunk_overlap=200,
):
    try:
        response = requests.post(
            f"{API_BASE_URL}/collections/{collection}/rechunk",
            headers=_request_headers(),
            json={
                "chunking_strategy": chunking_strategy,
                "chunk_size": chunk_size,
                "chunk_overlap": chunk_overlap,
            },
            timeout=120,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to re-chunk collection", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while re-chunking collection: {str(e)}")
        return None


def get_collection_analytics(collection):
    try:
        response = requests.get(
            f"{API_BASE_URL}/collections/{collection}/analytics",
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to load collection analytics", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while loading collection analytics: {str(e)}")
        return None


def delete_documents(file_ids):
    try:
        response = requests.post(
            f"{API_BASE_URL}/delete-docs",
            headers=_request_headers(),
            json={"file_ids": file_ids},
            timeout=60,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to delete documents", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while deleting documents: {str(e)}")
        return None


def delete_sessions(session_ids):
    try:
        response = requests.post(
            f"{API_BASE_URL}/delete-sessions",
            headers=_request_headers(),
            json={"session_ids": session_ids},
            timeout=60,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        else:
            show_api_error("Failed to delete sessions", response)
            return None
    except Exception as e:
        st.error(f"An error occurred while deleting sessions: {str(e)}")
        return None



def get_health():
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == HTTP_OK:
            return response.json()
    except Exception:
        return None
    return None


def get_stats():
    try:
        response = requests.get(
            f"{API_BASE_URL}/stats", headers=_request_headers(), timeout=5
        )
        if response.status_code == HTTP_OK:
            return response.json()
    except Exception:
        return None
    return None


def get_metrics():
    try:
        response = requests.get(f"{API_BASE_URL}/metrics.json", timeout=5)
        if response.status_code == HTTP_OK:
            return response.json()
    except Exception:
        return None
    return None


def get_quota():
    try:
        response = requests.get(
            f"{API_BASE_URL}/quota", headers=_request_headers(), timeout=5
        )
        if response.status_code == HTTP_OK:
            return response.json()
    except Exception:
        return None
    return None


def get_config():
    try:
        response = requests.get(
            f"{API_BASE_URL}/config", headers=_request_headers(), timeout=5
        )
        if response.status_code == HTTP_OK:
            return response.json()
    except Exception:
        return None
    return None


def list_webhooks(active_only: bool = False, event: str | None = None):
    params: dict[str, str | bool] = {}
    if active_only:
        params["active_only"] = True
    if event:
        params["event"] = event
    try:
        response = requests.get(
            f"{API_BASE_URL}/webhooks",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        show_api_error("Failed to list webhooks", response)
        return []
    except Exception as e:
        st.error(f"An error occurred while listing webhooks: {str(e)}")
        return []


def create_webhook(
    url: str,
    events: str | list[str] | None = "*",
    secret: str | None = None,
    is_active: bool = True,
):
    payload = {
        "url": url,
        "events": events or "*",
        "secret": secret or "",
        "is_active": is_active,
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/webhooks",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code in (HTTP_OK, HTTP_CREATED):
            return response.json()
        show_api_error("Failed to register webhook", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while registering webhook: {str(e)}")
        return None


def update_webhook(  # noqa: PLR0913, PLR0917
    webhook_id: int,
    url: str | None = None,
    events: str | None = None,
    secret: str | None = None,
    is_active: bool | None = None,
    reset_failures: bool = False,
):
    payload: dict[str, Any] = {"reset_failures": reset_failures}
    if url is not None:
        payload["url"] = url
    if events is not None:
        payload["events"] = events
    if secret is not None:
        payload["secret"] = secret
    if is_active is not None:
        payload["is_active"] = is_active

    try:
        response = requests.patch(
            f"{API_BASE_URL}/webhooks/{webhook_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        show_api_error(f"Failed to update webhook {webhook_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating webhook: {str(e)}")
        return None


def delete_webhook(webhook_id: int) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/webhooks/{webhook_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete webhook {webhook_id}", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting webhook: {str(e)}")
        return False


def ping_webhook(webhook_id: int):
    try:
        response = requests.post(
            f"{API_BASE_URL}/webhooks/{webhook_id}/ping",
            headers=_request_headers(),
            timeout=15,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        show_api_error(f"Failed to ping webhook {webhook_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while pinging webhook: {str(e)}")
        return None


def list_webhook_deliveries(webhook_id: int | None = None, limit: int = 50, offset: int = 0):
    params: dict[str, int] = {"limit": limit, "offset": offset}
    if webhook_id is not None:
        params["webhook_id"] = webhook_id

    try:
        response = requests.get(
            f"{API_BASE_URL}/webhooks/deliveries",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        show_api_error("Failed to fetch webhook deliveries", response)
        return {"items": [], "total": 0}
    except Exception as e:
        st.error(f"An error occurred while fetching webhook deliveries: {str(e)}")
        return {"items": [], "total": 0}


def create_macro(  # noqa: PLR0913, PLR0917
    title: str,
    shortcut: str,
    category: str,
    content: str,
    tags: list[str] | None = None,
    status_action: str | None = None,
):
    payload: dict[str, Any] = {
        "title": title,
        "shortcut": shortcut,
        "category": category,
        "content": content,
        "tags": tags or [],
        "status_action": status_action,
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/macros",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return response.json()
        show_api_error("Failed to create macro", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating macro: {str(e)}")
        return None


def list_macros(
    category: str | None = None,
    tag: str | None = None,
    search: str | None = None,
):
    params: dict[str, str] = {}
    if category:
        params["category"] = category
    if tag:
        params["tag"] = tag
    if search:
        params["search"] = search

    try:
        response = requests.get(
            f"{API_BASE_URL}/macros",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            if isinstance(data, list):
                return data
            return []
        show_api_error("Failed to fetch macros", response)
        return []
    except Exception as e:
        st.error(f"An error occurred while fetching macros: {str(e)}")
        return []


def list_macro_categories() -> list[str]:
    try:
        response = requests.get(
            f"{API_BASE_URL}/macros/categories",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            if isinstance(data, dict):
                cats = data.get("categories", [])
                return list(cats) if isinstance(cats, list) else []
            return []
        show_api_error("Failed to fetch macro categories", response)
        return []
    except Exception as e:
        st.error(f"An error occurred while fetching macro categories: {str(e)}")
        return []


def get_macro(macro_id: int):
    try:
        response = requests.get(
            f"{API_BASE_URL}/macros/{macro_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        show_api_error(f"Failed to fetch macro {macro_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching macro {macro_id}: {str(e)}")
        return None


def update_macro(  # noqa: PLR0913, PLR0917
    macro_id: int,
    title: str | None = None,
    shortcut: str | None = None,
    category: str | None = None,
    content: str | None = None,
    tags: list[str] | None = None,
    status_action: str | None = None,
):
    payload: dict[str, Any] = {}
    if title is not None:
        payload["title"] = title
    if shortcut is not None:
        payload["shortcut"] = shortcut
    if category is not None:
        payload["category"] = category
    if content is not None:
        payload["content"] = content
    if tags is not None:
        payload["tags"] = tags
    if status_action is not None:
        payload["status_action"] = status_action

    try:
        response = requests.patch(
            f"{API_BASE_URL}/macros/{macro_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        show_api_error(f"Failed to update macro {macro_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating macro: {str(e)}")
        return None


def delete_macro(macro_id: int) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/macros/{macro_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete macro {macro_id}", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting macro: {str(e)}")
        return False


def render_macro(
    macro_id: int,
    variables: dict[str, str] | None = None,
    fallback_defaults: bool = True,
):
    payload: dict[str, Any] = {
        "variables": variables or {},
        "fallback_defaults": fallback_defaults,
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/macros/{macro_id}/render",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        show_api_error(f"Failed to render macro {macro_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while rendering macro: {str(e)}")
        return None


def apply_macro_to_session(  # noqa: PLR0913, PLR0917
    session_id: str,
    macro_id: int | None = None,
    shortcut: str | None = None,
    variables: dict[str, str] | None = None,
    update_status: bool = True,
    append_tags: bool = True,
    model: str | None = None,
    fallback_defaults: bool = True,
):
    payload: dict[str, Any] = {
        "macro_id": macro_id,
        "shortcut": shortcut,
        "variables": variables or {},
        "update_status": update_status,
        "append_tags": append_tags,
        "model": model,
        "fallback_defaults": fallback_defaults,
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/apply-macro",
            json=payload,
            headers=_request_headers(),
            timeout=15,
        )
        if response.status_code == HTTP_OK:
            return response.json()
        show_api_error(f"Failed to apply macro to session {session_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while applying macro: {str(e)}")
        return None


def suggest_macros(  # noqa: PLR0913, PLR0917
    query: str,
    session_id: str | None = None,
    category: str | None = None,
    top_k: int = 3,
    min_score: float = 0.3,
) -> dict[str, Any] | None:
    payload: dict[str, Any] = {
        "query": query,
        "session_id": session_id,
        "category": category,
        "top_k": top_k,
        "min_score": min_score,
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/macros/suggest",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch macro suggestions", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching macro suggestions: {str(e)}")
        return None


def get_session_macro_suggestions(
    session_id: str,
    top_k: int = 3,
    min_score: float = 0.3,
    category: str | None = None,
) -> dict[str, Any] | None:
    params: dict[str, Any] = {
        "top_k": top_k,
        "min_score": min_score,
    }
    if category:
        params["category"] = category
    try:
        response = requests.get(
            f"{API_BASE_URL}/sessions/{session_id}/macro-suggestions",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch macro suggestions for session {session_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching session macro suggestions: {str(e)}")
        return None


# ============================================================================
# SLA Policies & Escalation Alerts API Helpers
# ============================================================================


def list_sla_policies(
    priority: str | None = None,
    category: str | None = None,
    active_only: bool = False,
) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"active_only": active_only}
    if priority:
        params["priority"] = priority
    if category:
        params["category"] = category
    try:
        response = requests.get(
            f"{API_BASE_URL}/sla/policies",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            return cast(list[dict[str, Any]], data.get("items", []))
        show_api_error("Failed to list SLA policies", response)
        return []
    except Exception as e:
        st.error(f"An error occurred while listing SLA policies: {str(e)}")
        return []


def create_sla_policy(  # noqa: PLR0913, PLR0917
    name: str,
    priority: str,
    category: str = "general",
    response_time_minutes: int = 60,
    resolution_time_minutes: int = 480,
    is_active: bool = True,
) -> dict[str, Any] | None:
    payload: dict[str, Any] = {
        "name": name,
        "priority": priority,
        "category": category,
        "response_time_minutes": response_time_minutes,
        "resolution_time_minutes": resolution_time_minutes,
        "is_active": is_active,
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/sla/policies",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to create SLA policy", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating SLA policy: {str(e)}")
        return None


def get_sla_policy(policy_id: int) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/sla/policies/{policy_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch SLA policy {policy_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching SLA policy: {str(e)}")
        return None


def update_sla_policy(  # noqa: PLR0913, PLR0917
    policy_id: int,
    name: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    response_time_minutes: int | None = None,
    resolution_time_minutes: int | None = None,
    is_active: bool | None = None,
) -> dict[str, Any] | None:
    payload: dict[str, Any] = {}
    if name is not None:
        payload["name"] = name
    if priority is not None:
        payload["priority"] = priority
    if category is not None:
        payload["category"] = category
    if response_time_minutes is not None:
        payload["response_time_minutes"] = response_time_minutes
    if resolution_time_minutes is not None:
        payload["resolution_time_minutes"] = resolution_time_minutes
    if is_active is not None:
        payload["is_active"] = is_active
    try:
        response = requests.patch(
            f"{API_BASE_URL}/sla/policies/{policy_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update SLA policy {policy_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating SLA policy: {str(e)}")
        return None


def delete_sla_policy(policy_id: int) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/sla/policies/{policy_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete SLA policy {policy_id}", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting SLA policy: {str(e)}")
        return False


def get_session_sla_status(session_id: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/sessions/{session_id}/sla",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching SLA status: {str(e)}")
        return None


def evaluate_sla_alerts(
    approaching_threshold_minutes: int = 30,
) -> dict[str, Any] | None:
    payload: dict[str, Any] = {"approaching_threshold_minutes": approaching_threshold_minutes}
    try:
        response = requests.post(
            f"{API_BASE_URL}/sla/evaluate-alerts",
            json=payload,
            headers=_request_headers(),
            timeout=15,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to evaluate SLA alerts", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while evaluating SLA alerts: {str(e)}")
        return None


def get_sla_compliance_analytics() -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/sla/analytics",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch SLA analytics", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching SLA analytics: {str(e)}")
        return None


# =====================================================================
# Support Agents, Session Assignment & Business Hours Client Helpers
# =====================================================================


def list_support_agents(
    tier: str | None = None,
    department: str | None = None,
    active_only: bool = False,
) -> list[dict[str, Any]]:
    params: dict[str, Any] = {}
    if tier:
        params["tier"] = tier
    if department:
        params["department"] = department
    if active_only:
        params["active_only"] = "true"

    try:
        response = requests.get(
            f"{API_BASE_URL}/agents",
            params=params or None,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(list[dict[str, Any]], response.json().get("items", []))
        show_api_error("Failed to list support agents", response)
        return []
    except Exception as e:
        st.error(f"An error occurred while fetching support agents: {str(e)}")
        return []


def create_support_agent(  # noqa: PLR0913, PLR0917
    agent_id: str,
    name: str,
    email: str,
    tier: str = "tier_1",
    department: str = "general_leasing",
    is_active: bool = True,
) -> dict[str, Any] | None:
    payload: dict[str, Any] = {
        "id": agent_id,
        "name": name,
        "email": email,
        "tier": tier,
        "department": department,
        "is_active": is_active,
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/agents",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to create support agent", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating support agent: {str(e)}")
        return None


def get_support_agent(agent_id: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/agents/{agent_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch support agent {agent_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching support agent: {str(e)}")
        return None


def update_support_agent(  # noqa: PLR0913, PLR0917
    agent_id: str,
    name: str | None = None,
    email: str | None = None,
    tier: str | None = None,
    department: str | None = None,
    is_active: bool | None = None,
) -> dict[str, Any] | None:
    payload: dict[str, Any] = {}
    if name is not None:
        payload["name"] = name
    if email is not None:
        payload["email"] = email
    if tier is not None:
        payload["tier"] = tier
    if department is not None:
        payload["department"] = department
    if is_active is not None:
        payload["is_active"] = is_active

    try:
        response = requests.patch(
            f"{API_BASE_URL}/agents/{agent_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update support agent {agent_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating support agent: {str(e)}")
        return None


def delete_support_agent(agent_id: str) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/agents/{agent_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete support agent {agent_id}", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting support agent: {str(e)}")
        return False


def get_agent_workload_analytics() -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/agents/workload",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch agent workload", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching agent workload: {str(e)}")
        return None


def assign_session(
    session_id: str,
    agent_id: str | None = None,
    tier: str | None = None,
    assigned_by: str = "dispatcher",
    reason: str = "",
) -> dict[str, Any] | None:
    payload = {
        "agent_id": agent_id,
        "tier": tier,
        "assigned_by": assigned_by,
        "reason": reason,
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/assign",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to assign session {session_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while assigning session: {str(e)}")
        return None


def auto_assign_session(
    session_id: str,
    strategy: str = "least_busy",
    target_tier: str | None = None,
    department: str | None = None,
    assigned_by: str = "auto_dispatcher",
) -> dict[str, Any] | None:
    payload = {
        "strategy": strategy,
        "target_tier": target_tier,
        "department": department,
        "assigned_by": assigned_by,
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/auto-assign",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to auto-assign session {session_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while auto-assigning session: {str(e)}")
        return None


def get_session_assignment_history(
    session_id: str, limit: int = 50
) -> list[dict[str, Any]]:
    try:
        response = requests.get(
            f"{API_BASE_URL}/sessions/{session_id}/assignment-history",
            params={"limit": limit},
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(list[dict[str, Any]], response.json().get("items", []))
        show_api_error(f"Failed to fetch assignment history for {session_id}", response)
        return []
    except Exception as e:
        st.error(f"An error occurred while fetching assignment history: {str(e)}")
        return []


def get_business_hours_status() -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/business-hours/status",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch business hours status", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching business hours status: {str(e)}")
        return None


# ============================================================================
# Knowledge Base Gap Detection, Article Studio & Deflection Client Helpers
# ============================================================================


def record_knowledge_gap(  # noqa: PLR0913, PLR0917
    query: str,
    category: str = "general",
    source_type: str = "manual",
    session_id: str | None = None,
    priority: str = "medium",
    notes: str = "",
) -> dict[str, Any] | None:
    try:
        payload = {
            "query": query,
            "category": category,
            "source_type": source_type,
            "session_id": session_id,
            "priority": priority,
            "notes": notes,
        }
        response = requests.post(
            f"{API_BASE_URL}/knowledge/gaps",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to record knowledge gap", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while recording knowledge gap: {str(e)}")
        return None


def list_knowledge_gaps(  # noqa: PLR0913, PLR0917
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    source_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    try:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status
        if category:
            params["category"] = category
        if priority:
            params["priority"] = priority
        if source_type:
            params["source_type"] = source_type

        response = requests.get(
            f"{API_BASE_URL}/knowledge/gaps",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            return cast(list[dict[str, Any]], data.get("items", [])), int(data.get("total", 0))
        show_api_error("Failed to fetch knowledge gaps", response)
        return [], 0
    except Exception as e:
        st.error(f"An error occurred while fetching knowledge gaps: {str(e)}")
        return [], 0


def scan_knowledge_gaps(limit: int = 100) -> dict[str, Any] | None:
    try:
        response = requests.post(
            f"{API_BASE_URL}/knowledge/gaps/scan",
            params={"limit": limit},
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to scan knowledge gaps", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while scanning knowledge gaps: {str(e)}")
        return None


def update_knowledge_gap(  # noqa: PLR0913, PLR0917
    gap_id: int,
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    linked_article_id: int | None = None,
    notes: str | None = None,
) -> dict[str, Any] | None:
    try:
        payload: dict[str, Any] = {}
        if status is not None:
            payload["status"] = status
        if priority is not None:
            payload["priority"] = priority
        if category is not None:
            payload["category"] = category
        if linked_article_id is not None:
            payload["linked_article_id"] = linked_article_id
        if notes is not None:
            payload["notes"] = notes

        response = requests.patch(
            f"{API_BASE_URL}/knowledge/gaps/{gap_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update knowledge gap #{gap_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating knowledge gap: {str(e)}")
        return None


def delete_knowledge_gap(gap_id: int) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/knowledge/gaps/{gap_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete knowledge gap #{gap_id}", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting knowledge gap: {str(e)}")
        return False


def create_knowledge_article(  # noqa: PLR0913, PLR0917
    title: str,
    content_markdown: str,
    category: str = "general",
    question_pattern: str = "",
    tags: list[str] | None = None,
    source_session_id: str | None = None,
    source_gap_id: int | None = None,
    author: str = "support_agent",
) -> dict[str, Any] | None:
    try:
        payload = {
            "title": title,
            "content_markdown": content_markdown,
            "category": category,
            "question_pattern": question_pattern,
            "tags": tags or [],
            "source_session_id": source_session_id,
            "source_gap_id": source_gap_id,
            "author": author,
        }
        response = requests.post(
            f"{API_BASE_URL}/knowledge/articles",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to create knowledge article", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating knowledge article: {str(e)}")
        return None


def draft_article_from_session(
    session_id: str,
    author: str = "support_agent",
    category: str | None = None,
    link_gap_id: int | None = None,
) -> dict[str, Any] | None:
    try:
        payload: dict[str, Any] = {"author": author}
        if category:
            payload["category"] = category
        if link_gap_id is not None:
            payload["link_gap_id"] = link_gap_id

        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/draft-article",
            json=payload,
            headers=_request_headers(),
            timeout=20,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to draft article from session {session_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while drafting article: {str(e)}")
        return None


def list_knowledge_articles(
    status: str | None = None,
    category: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    try:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status
        if category:
            params["category"] = category
        if search:
            params["search"] = search

        response = requests.get(
            f"{API_BASE_URL}/knowledge/articles",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            data = response.json()
            return cast(list[dict[str, Any]], data.get("items", [])), int(data.get("total", 0))
        show_api_error("Failed to fetch knowledge articles", response)
        return [], 0
    except Exception as e:
        st.error(f"An error occurred while fetching knowledge articles: {str(e)}")
        return [], 0


def get_knowledge_article(article_id: int) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/knowledge/articles/{article_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch knowledge article #{article_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching knowledge article: {str(e)}")
        return None


def update_knowledge_article(  # noqa: PLR0913, PLR0917
    article_id: int,
    title: str | None = None,
    content_markdown: str | None = None,
    category: str | None = None,
    question_pattern: str | None = None,
    tags: list[str] | None = None,
    status: str | None = None,
) -> dict[str, Any] | None:
    try:
        payload: dict[str, Any] = {}
        if title is not None:
            payload["title"] = title
        if content_markdown is not None:
            payload["content_markdown"] = content_markdown
        if category is not None:
            payload["category"] = category
        if question_pattern is not None:
            payload["question_pattern"] = question_pattern
        if tags is not None:
            payload["tags"] = tags
        if status is not None:
            payload["status"] = status

        response = requests.patch(
            f"{API_BASE_URL}/knowledge/articles/{article_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update knowledge article #{article_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating knowledge article: {str(e)}")
        return None


def delete_knowledge_article(article_id: int) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/knowledge/articles/{article_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete knowledge article #{article_id}", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting knowledge article: {str(e)}")
        return False


def publish_knowledge_article(
    article_id: int,
    collection: str = "default",
    chunking_strategy: str = "markdown",
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> dict[str, Any] | None:
    try:
        payload: dict[str, Any] = {
            "collection": collection,
            "chunking_strategy": chunking_strategy,
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
        }
        response = requests.post(
            f"{API_BASE_URL}/knowledge/articles/{article_id}/publish",
            json=payload,
            headers=_request_headers(),
            timeout=30,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to publish knowledge article #{article_id}", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while publishing knowledge article: {str(e)}")
        return None


def get_knowledge_analytics() -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/knowledge/analytics",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch knowledge analytics", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching knowledge analytics: {str(e)}")
        return None


# --- Property Units Client Helpers ---


def list_units(
    property_name: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    try:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if property_name and property_name.strip():
            params["property_name"] = property_name.strip()
        if search and search.strip():
            params["search"] = search.strip()
        response = requests.get(
            f"{API_BASE_URL}/units",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to list property units", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while listing units: {str(e)}")
        return None


def get_unit(unit_id: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/units/{unit_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch unit '{unit_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching unit: {str(e)}")
        return None


def create_unit(payload: dict[str, Any]) -> dict[str, Any] | None:
    try:
        response = requests.post(
            f"{API_BASE_URL}/units",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to create property unit", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating unit: {str(e)}")
        return None


def update_unit(unit_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    try:
        response = requests.patch(
            f"{API_BASE_URL}/units/{unit_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update unit '{unit_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating unit: {str(e)}")
        return None


def delete_unit(unit_id: str) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/units/{unit_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete unit '{unit_id}'", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting unit: {str(e)}")
        return False


# --- Tenants Client Helpers ---


def list_tenants(
    unit_id: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    try:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if unit_id and unit_id.strip():
            params["unit_id"] = unit_id.strip()
        if status and status.strip():
            params["status"] = status.strip()
        if search and search.strip():
            params["search"] = search.strip()
        response = requests.get(
            f"{API_BASE_URL}/tenants",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to list tenants", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while listing tenants: {str(e)}")
        return None


def get_tenant(tenant_id: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/tenants/{tenant_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch tenant '{tenant_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching tenant: {str(e)}")
        return None


def create_tenant(payload: dict[str, Any]) -> dict[str, Any] | None:
    try:
        response = requests.post(
            f"{API_BASE_URL}/tenants",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to create tenant", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating tenant: {str(e)}")
        return None


def update_tenant(tenant_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    try:
        response = requests.patch(
            f"{API_BASE_URL}/tenants/{tenant_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update tenant '{tenant_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating tenant: {str(e)}")
        return None


def delete_tenant(tenant_id: str) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/tenants/{tenant_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete tenant '{tenant_id}'", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting tenant: {str(e)}")
        return False


# --- Session Tenant Linking & Context Client Helpers ---


def link_session_tenant(
    session_id: str,
    tenant_id: str | None = None,
    unit_id: str | None = None,
) -> dict[str, Any] | None:
    try:
        payload: dict[str, Any] = {"tenant_id": tenant_id, "unit_id": unit_id}
        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/link-tenant",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to link tenant to session '{session_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while linking tenant to session: {str(e)}")
        return None


def get_session_tenant_context(session_id: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/sessions/{session_id}/tenant-context",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch tenant context for session '{session_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching tenant context: {str(e)}")
        return None


def get_tenant_support_history(tenant_id: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/tenants/{tenant_id}/support-history",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch support history for tenant '{tenant_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching tenant support history: {str(e)}")
        return None


# --- Maintenance Work Orders & Dispatch Client Helpers ---


def list_work_orders(  # noqa: PLR0913, PLR0917
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    try:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if unit_id and unit_id.strip():
            params["unit_id"] = unit_id.strip()
        if tenant_id and tenant_id.strip():
            params["tenant_id"] = tenant_id.strip()
        if status and status.strip():
            params["status"] = status.strip()
        if priority and priority.strip():
            params["priority"] = priority.strip()
        if category and category.strip():
            params["category"] = category.strip()
        if search and search.strip():
            params["search"] = search.strip()
        response = requests.get(
            f"{API_BASE_URL}/work-orders",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to list work orders", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while listing work orders: {str(e)}")
        return None


def get_work_order(work_order_id: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/work-orders/{work_order_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch work order '{work_order_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching work order: {str(e)}")
        return None


def get_work_order_metrics() -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/work-orders/metrics",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch work order metrics", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching work order metrics: {str(e)}")
        return None


def create_work_order(payload: dict[str, Any]) -> dict[str, Any] | None:
    try:
        response = requests.post(
            f"{API_BASE_URL}/work-orders",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to create work order", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating work order: {str(e)}")
        return None


def update_work_order(
    work_order_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    try:
        response = requests.patch(
            f"{API_BASE_URL}/work-orders/{work_order_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update work order '{work_order_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating work order: {str(e)}")
        return None


def delete_work_order(work_order_id: str) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/work-orders/{work_order_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete work order '{work_order_id}'", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting work order: {str(e)}")
        return False


def create_work_order_from_session(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    try:
        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/create-work-order",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error(
            f"Failed to create work order from session '{session_id}'", response
        )
        return None
    except Exception as e:
        st.error(f"An error occurred while creating work order from session: {str(e)}")
        return None


def get_unit_work_orders(
    unit_id: str, open_only: bool = False
) -> dict[str, Any] | None:
    try:
        params = {"open_only": str(open_only).lower()}
        response = requests.get(
            f"{API_BASE_URL}/units/{unit_id}/work-orders",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch work orders for unit '{unit_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching unit work orders: {str(e)}")
        return None


def get_tenant_work_orders(
    tenant_id: str, open_only: bool = False
) -> dict[str, Any] | None:
    try:
        params = {"open_only": str(open_only).lower()}
        response = requests.get(
            f"{API_BASE_URL}/tenants/{tenant_id}/work-orders",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(
            f"Failed to fetch work orders for tenant '{tenant_id}'", response
        )
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching tenant work orders: {str(e)}")
        return None


def create_billing_transaction(
    payload: dict[str, Any]
) -> dict[str, Any] | None:
    try:
        response = requests.post(
            f"{API_BASE_URL}/billing/transactions",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to create billing transaction", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating billing transaction: {str(e)}")
        return None


def list_billing_transactions(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    transaction_type: str | None = None,
    status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    try:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if tenant_id:
            params["tenant_id"] = tenant_id
        if unit_id:
            params["unit_id"] = unit_id
        if transaction_type:
            params["transaction_type"] = transaction_type
        if status:
            params["status"] = status
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date
        if search:
            params["search"] = search

        response = requests.get(
            f"{API_BASE_URL}/billing/transactions",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch billing transactions", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching billing transactions: {str(e)}")
        return None


def get_billing_metrics() -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/billing/metrics",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch billing metrics", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching billing metrics: {str(e)}")
        return None


def get_billing_transaction(transaction_id: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/billing/transactions/{transaction_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch transaction '{transaction_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching billing transaction: {str(e)}")
        return None


def update_billing_transaction(
    transaction_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    try:
        response = requests.patch(
            f"{API_BASE_URL}/billing/transactions/{transaction_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update transaction '{transaction_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating billing transaction: {str(e)}")
        return None


def delete_billing_transaction(transaction_id: str) -> bool:
    try:
        response = requests.delete(
            f"{API_BASE_URL}/billing/transactions/{transaction_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete transaction '{transaction_id}'", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting billing transaction: {str(e)}")
        return False


def record_tenant_payment(
    tenant_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    try:
        response = requests.post(
            f"{API_BASE_URL}/tenants/{tenant_id}/payments",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to record payment for tenant '{tenant_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while recording payment: {str(e)}")
        return None


def get_tenant_ledger(tenant_id: str) -> dict[str, Any] | None:
    try:
        response = requests.get(
            f"{API_BASE_URL}/tenants/{tenant_id}/ledger",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch ledger for tenant '{tenant_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching tenant ledger: {str(e)}")
        return None


def record_session_payment(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    try:
        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/record-payment",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error(
            f"Failed to record payment from session '{session_id}'", response
        )
        return None
    except Exception as e:
        st.error(f"An error occurred while recording session payment: {str(e)}")
        return None


# ---------------------------------------------------------------------------
# Lease Renewals & Documents Client Helpers (v0.38.0)
# ---------------------------------------------------------------------------


def list_lease_renewals(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """Retrieve paginated list of lease renewal offers and agreements."""
    try:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if tenant_id:
            params["tenant_id"] = tenant_id
        if unit_id:
            params["unit_id"] = unit_id
        if status:
            params["status"] = status
        if search:
            params["search"] = search

        response = requests.get(
            f"{API_BASE_URL}/lease-renewals",
            params=params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch lease renewals", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching lease renewals: {str(e)}")
        return None


def get_lease_renewal(renewal_id: str) -> dict[str, Any] | None:
    """Retrieve single lease renewal offer details by ID."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/lease-renewals/{renewal_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch lease renewal '{renewal_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching lease renewal: {str(e)}")
        return None


def get_lease_renewal_metrics() -> dict[str, Any] | None:
    """Retrieve portfolio-level lease renewal analytics and conversion metrics."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/lease-renewals/metrics",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch lease renewal metrics", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching renewal metrics: {str(e)}")
        return None


def create_lease_renewal(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new lease renewal offer for a resident."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/lease-renewals",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to create lease renewal offer", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating lease renewal offer: {str(e)}")
        return None


def update_lease_renewal(
    renewal_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update renewal offer terms, concessions, or status."""
    try:
        response = requests.patch(
            f"{API_BASE_URL}/lease-renewals/{renewal_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update lease renewal '{renewal_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating lease renewal: {str(e)}")
        return None


def delete_lease_renewal(renewal_id: str) -> bool:
    """Delete a lease renewal record."""
    try:
        response = requests.delete(
            f"{API_BASE_URL}/lease-renewals/{renewal_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete lease renewal '{renewal_id}'", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting lease renewal: {str(e)}")
        return False


def sign_lease_renewal(
    renewal_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record digital e-signature and execute lease renewal."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/lease-renewals/{renewal_id}/sign",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to digitally sign renewal '{renewal_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while signing lease renewal: {str(e)}")
        return None


def publish_lease_renewal_document(
    renewal_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Synthesize Markdown agreement and publish to vector knowledge base."""
    try:
        body = payload or {
            "collection": "default",
            "chunking_strategy": "markdown",
            "chunk_size": 1000,
            "chunk_overlap": 200,
        }
        response = requests.post(
            f"{API_BASE_URL}/lease-renewals/{renewal_id}/publish-document",
            json=body,
            headers=_request_headers(),
            timeout=15,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to publish agreement for renewal '{renewal_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while publishing renewal agreement: {str(e)}")
        return None


def create_session_lease_renewal(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Generate 1-click renewal offer directly from active session card."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/create-lease-renewal",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error(
            f"Failed to create renewal offer from session '{session_id}'", response
        )
        return None
    except Exception as e:
        st.error(f"An error occurred while creating session renewal offer: {str(e)}")
        return None


def get_tenant_lease_renewals(tenant_id: str) -> dict[str, Any] | None:
    """Retrieve all lease renewal records for a resident."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/tenants/{tenant_id}/lease-renewals",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch renewals for tenant '{tenant_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching tenant renewals: {str(e)}")
        return None


# ---------------------------------------------------------------------------
# Resident Move-In/Move-Out Inspection & Turnover Helpers (v0.39.0)
# ---------------------------------------------------------------------------


def create_inspection(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Schedule and create a resident inspection."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/inspections",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to create inspection", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while creating inspection: {str(e)}")
        return None


def list_inspections(params: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """List inspection records with optional status/type/tenant filters."""
    try:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None and v != ""}
        response = requests.get(
            f"{API_BASE_URL}/inspections",
            params=clean_params,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch inspections", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching inspections: {str(e)}")
        return None


def get_inspection(insp_id: str) -> dict[str, Any] | None:
    """Fetch inspection details by ID."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/inspections/{insp_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch inspection '{insp_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching inspection: {str(e)}")
        return None


def update_inspection(insp_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update inspection details, status, or checklist items."""
    try:
        response = requests.patch(
            f"{API_BASE_URL}/inspections/{insp_id}",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to update inspection '{insp_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while updating inspection: {str(e)}")
        return None


def delete_inspection(insp_id: str) -> bool:
    """Delete or cancel an inspection record."""
    try:
        response = requests.delete(
            f"{API_BASE_URL}/inspections/{insp_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete inspection '{insp_id}'", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting inspection: {str(e)}")
        return False


def complete_inspection(
    insp_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Finalize an inspection and calculate deposit settlement."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/inspections/{insp_id}/complete",
            json=payload or {},
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to complete inspection '{insp_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while completing inspection: {str(e)}")
        return None


def convert_inspection_item_to_work_order(
    insp_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Convert an inspection deficiency item to a maintenance work order."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/inspections/{insp_id}/convert-to-work-order",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to convert punchlist item for inspection '{insp_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while converting inspection punchlist item: {str(e)}")
        return None


def publish_inspection_document(
    insp_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Synthesize inspection Markdown statement and index into vector knowledge base."""
    try:
        body = payload or {
            "collection": "default",
            "chunking_strategy": "markdown",
            "chunk_size": 1000,
            "chunk_overlap": 200,
        }
        response = requests.post(
            f"{API_BASE_URL}/inspections/{insp_id}/publish-document",
            json=body,
            headers=_request_headers(),
            timeout=15,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to publish report for inspection '{insp_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while publishing inspection report: {str(e)}")
        return None


def create_session_inspection(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Schedule inspection directly from resident support chat session card."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/sessions/{session_id}/create-inspection",
            json=payload,
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_CREATED:
            return cast(dict[str, Any], response.json())
        show_api_error(
            f"Failed to schedule inspection from session '{session_id}'", response
        )
        return None
    except Exception as e:
        st.error(f"An error occurred while creating session inspection: {str(e)}")
        return None


def get_tenant_inspections(tenant_id: str) -> dict[str, Any] | None:
    """Retrieve all inspection records for a resident."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/tenants/{tenant_id}/inspections",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch inspections for tenant '{tenant_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching tenant inspections: {str(e)}")
        return None


def get_unit_inspections(unit_id: str) -> dict[str, Any] | None:
    """Retrieve all inspection records for a unit."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/units/{unit_id}/inspections",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error(f"Failed to fetch inspections for unit '{unit_id}'", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching unit inspections: {str(e)}")
        return None


def get_inspection_metrics() -> dict[str, Any] | None:
    """Retrieve portfolio turnover & inspection KPI metrics."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/inspections/metrics",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return cast(dict[str, Any], response.json())
        show_api_error("Failed to fetch inspection metrics", response)
        return None
    except Exception as e:
        st.error(f"An error occurred while fetching inspection metrics: {str(e)}")
        return None











# --- Maintenance Vendor Directory & Dispatch Client Helpers ---


def _vendor_call(  # noqa: PLR0913
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Issue an authenticated vendor API request; show an error and return None on failure."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def list_vendors(  # noqa: PLR0913
    trade: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    for key, value in (("trade", trade), ("status", status), ("search", search)):
        if value and value.strip():
            params[key] = value.strip()
    return _vendor_call(
        "get", "/vendors", HTTP_OK, "Failed to list vendors", "listing vendors", params=params
    )


def get_vendor(vendor_id: str) -> dict[str, Any] | None:
    return _vendor_call(
        "get",
        f"/vendors/{vendor_id}",
        HTTP_OK,
        f"Failed to fetch vendor '{vendor_id}'",
        "fetching vendor",
    )


def get_vendor_metrics() -> dict[str, Any] | None:
    return _vendor_call(
        "get",
        "/vendors/metrics",
        HTTP_OK,
        "Failed to fetch vendor metrics",
        "fetching vendor metrics",
    )


def create_vendor(payload: dict[str, Any]) -> dict[str, Any] | None:
    return _vendor_call(
        "post",
        "/vendors",
        HTTP_CREATED,
        "Failed to create vendor",
        "creating vendor",
        json=payload,
    )


def update_vendor(vendor_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    return _vendor_call(
        "patch",
        f"/vendors/{vendor_id}",
        HTTP_OK,
        f"Failed to update vendor '{vendor_id}'",
        "updating vendor",
        json=payload,
    )


def delete_vendor(vendor_id: str) -> bool:
    result = _vendor_call(
        "delete",
        f"/vendors/{vendor_id}",
        HTTP_OK,
        f"Failed to delete vendor '{vendor_id}'",
        "deleting vendor",
    )
    return result is not None


def dispatch_vendor_to_work_order(
    work_order_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    return _vendor_call(
        "post",
        f"/work-orders/{work_order_id}/dispatch-vendor",
        HTTP_CREATED,
        f"Failed to dispatch a vendor to work order '{work_order_id}'",
        "dispatching vendor",
        json=payload,
    )


def complete_vendor_dispatch(dispatch_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    return _vendor_call(
        "post",
        f"/vendor-dispatches/{dispatch_id}/complete",
        HTTP_OK,
        f"Failed to complete vendor dispatch '{dispatch_id}'",
        "completing vendor dispatch",
        json=payload,
    )


def list_vendor_dispatches(
    vendor_id: str,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if status and status.strip():
        params["status"] = status.strip()
    return _vendor_call(
        "get",
        f"/vendors/{vendor_id}/dispatches",
        HTTP_OK,
        f"Failed to list dispatches for vendor '{vendor_id}'",
        "listing vendor dispatches",
        params=params,
    )


def list_work_order_dispatches(
    work_order_id: str,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if status and status.strip():
        params["status"] = status.strip()
    return _vendor_call(
        "get",
        f"/work-orders/{work_order_id}/dispatches",
        HTTP_OK,
        f"Failed to list dispatches for work order '{work_order_id}'",
        "listing work order dispatches",
        params=params,
    )


# --- Resident Packages & Parcel Delivery Lockers (v0.42.0) ---


def _package_call(  # noqa: PLR0913
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Issue an authenticated package/parcel API request.

    Shows an error and returns None on failure.
    """
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def create_package_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Intake an incoming parcel delivery into parcel locker management."""
    return _package_call(
        "post",
        "/packages",
        HTTP_CREATED,
        "Failed to intake package",
        "intaking package",
        json=payload,
    )


def list_packages_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    carrier: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List and filter resident packages and locker deliveries."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    for key, val in (
        ("tenant_id", tenant_id),
        ("unit_id", unit_id),
        ("carrier", carrier),
        ("status", status),
        ("search", search),
    ):
        if val and val.strip():
            params[key] = val.strip()
    return _package_call(
        "get",
        "/packages",
        HTTP_OK,
        "Failed to list packages",
        "listing packages",
        params=params,
    )


def get_package_api(package_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific parcel."""
    return _package_call(
        "get",
        f"/packages/{package_id}",
        HTTP_OK,
        f"Failed to fetch package '{package_id}'",
        "fetching package",
    )


def update_package_api(package_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update location, notes, or status for an existing parcel."""
    return _package_call(
        "patch",
        f"/packages/{package_id}",
        HTTP_OK,
        f"Failed to update package '{package_id}'",
        "updating package",
        json=payload,
    )


def delete_package_api(package_id: str) -> bool:
    """Delete a parcel from parcel locker storage."""
    res = _package_call(
        "delete",
        f"/packages/{package_id}",
        HTTP_OK,
        f"Failed to delete package '{package_id}'",
        "deleting package",
    )
    return res is not None


def pickup_package_api(
    package_id: str, pickup_pin: str, picked_up_at: str | None = None
) -> dict[str, Any] | None:
    """Verify resident pickup PIN and release parcel."""
    payload: dict[str, Any] = {"pickup_pin": pickup_pin}
    if picked_up_at:
        payload["picked_up_at"] = picked_up_at
    return _package_call(
        "post",
        f"/packages/{package_id}/pickup",
        HTTP_OK,
        f"Failed to pickup package '{package_id}'",
        "picking up package",
        json=payload,
    )


def get_package_metrics_api() -> dict[str, Any] | None:
    """Retrieve parcel locker occupancy, carrier breakdown, and turnaround metrics."""
    return _package_call(
        "get",
        "/packages/metrics",
        HTTP_OK,
        "Failed to fetch package metrics",
        "fetching package metrics",
    )


def list_tenant_packages_api(
    tenant_id: str, pending_only: bool = False
) -> dict[str, Any] | None:
    """Retrieve packages for a resident."""
    params: dict[str, Any] = {}
    if pending_only:
        params["pending_only"] = True
    return _package_call(
        "get",
        f"/tenants/{tenant_id}/packages",
        HTTP_OK,
        f"Failed to fetch packages for tenant '{tenant_id}'",
        "fetching resident packages",
        params=params,
    )


def session_intake_package_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Intake an incoming parcel directly for the resident linked to active support session."""
    return _package_call(
        "post",
        f"/sessions/{session_id}/intake-package",
        HTTP_CREATED,
        "Failed to intake package for session",
        "intaking session package",
        json=payload,
    )





# --- Community Amenity Reservations & Common Area Bookings (v0.43.0) ---


def _amenity_call(  # noqa: PLR0913
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Issue an authenticated amenity reservation API request.

    Shows an error and returns None on failure.
    """
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def create_amenity_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new community amenity in the catalog."""
    return _amenity_call(
        "post",
        "/amenities",
        HTTP_CREATED,
        "Failed to create amenity",
        "creating amenity",
        json=payload,
    )


def list_amenities_api(
    category: str | None = None,
    is_active: bool | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List community amenities."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if category and category.strip():
        params["category"] = category.strip()
    if is_active is not None:
        params["is_active"] = is_active
    return _amenity_call(
        "get",
        "/amenities",
        HTTP_OK,
        "Failed to list amenities",
        "listing amenities",
        params=params,
    )


def get_amenity_api(amenity_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific amenity."""
    return _amenity_call(
        "get",
        f"/amenities/{amenity_id}",
        HTTP_OK,
        f"Failed to fetch amenity '{amenity_id}'",
        "fetching amenity",
    )


def update_amenity_api(amenity_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update fields of an existing amenity."""
    return _amenity_call(
        "patch",
        f"/amenities/{amenity_id}",
        HTTP_OK,
        f"Failed to update amenity '{amenity_id}'",
        "updating amenity",
        json=payload,
    )


def create_reservation_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Book an amenity reservation."""
    return _amenity_call(
        "post",
        "/amenity-reservations",
        HTTP_CREATED,
        "Failed to book amenity reservation",
        "booking amenity",
        json=payload,
    )


def list_reservations_api(  # noqa: PLR0913, PLR0917
    amenity_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List and filter amenity reservations."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    for key, val in (
        ("amenity_id", amenity_id),
        ("tenant_id", tenant_id),
        ("status", status),
    ):
        if val and val.strip():
            params[key] = val.strip()
    return _amenity_call(
        "get",
        "/amenity-reservations",
        HTTP_OK,
        "Failed to list reservations",
        "listing reservations",
        params=params,
    )


def get_reservation_api(reservation_id: str) -> dict[str, Any] | None:
    """Retrieve details for an amenity reservation."""
    return _amenity_call(
        "get",
        f"/amenity-reservations/{reservation_id}",
        HTTP_OK,
        f"Failed to fetch reservation '{reservation_id}'",
        "fetching reservation",
    )


def update_reservation_api(reservation_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update reservation status or notes."""
    return _amenity_call(
        "patch",
        f"/amenity-reservations/{reservation_id}",
        HTTP_OK,
        f"Failed to update reservation '{reservation_id}'",
        "updating reservation",
        json=payload,
    )


def delete_reservation_api(reservation_id: str) -> bool:
    """Delete an amenity reservation."""
    res = _amenity_call(
        "delete",
        f"/amenity-reservations/{reservation_id}",
        HTTP_OK,
        f"Failed to delete reservation '{reservation_id}'",
        "deleting reservation",
    )
    return res is not None


def get_amenity_metrics_api() -> dict[str, Any] | None:
    """Retrieve amenity utilization metrics and summary statistics."""
    return _amenity_call(
        "get",
        "/amenity-reservations/metrics",
        HTTP_OK,
        "Failed to fetch amenity metrics",
        "fetching amenity metrics",
    )


def list_tenant_reservations_api(tenant_id: str) -> dict[str, Any] | None:
    """Retrieve reservations for a specific resident."""
    return _amenity_call(
        "get",
        f"/tenants/{tenant_id}/amenity-reservations",
        HTTP_OK,
        f"Failed to fetch reservations for tenant '{tenant_id}'",
        "fetching tenant reservations",
    )


def session_create_reservation_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Book an amenity reservation grounded to the active support session resident."""
    return _amenity_call(
        "post",
        f"/sessions/{session_id}/create-reservation",
        HTTP_CREATED,
        "Failed to book amenity reservation for session",
        "booking session amenity",
        json=payload,
    )


def _parking_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute parking management API calls with consistent error handling."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


# ---------------------------------------------------------------------------
# Parking Management: Spots API
# ---------------------------------------------------------------------------


def create_parking_spot_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new parking stall."""
    return _parking_call(
        "post",
        "/parking/spots",
        HTTP_CREATED,
        "Failed to create parking spot",
        "creating parking spot",
        json=payload,
    )


def list_parking_spots_api(  # noqa: PLR0913, PLR0917
    zone: str | None = None,
    spot_type: str | None = None,
    status: str | None = None,
    unit_id: str | None = None,
    tenant_id: str | None = None,
    search: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List parking spots with optional filters."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    for key, val in (
        ("zone", zone),
        ("spot_type", spot_type),
        ("status", status),
        ("unit_id", unit_id),
        ("tenant_id", tenant_id),
        ("search", search),
    ):
        if val and val.strip():
            params[key] = val.strip()
    return _parking_call(
        "get",
        "/parking/spots",
        HTTP_OK,
        "Failed to list parking spots",
        "listing parking spots",
        params=params,
    )


def get_parking_spot_api(spot_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific parking stall."""
    return _parking_call(
        "get",
        f"/parking/spots/{spot_id}",
        HTTP_OK,
        f"Failed to fetch parking spot '{spot_id}'",
        "fetching parking spot",
    )


def update_parking_spot_api(spot_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update parking stall configuration or assignment."""
    return _parking_call(
        "patch",
        f"/parking/spots/{spot_id}",
        HTTP_OK,
        f"Failed to update parking spot '{spot_id}'",
        "updating parking spot",
        json=payload,
    )


# ---------------------------------------------------------------------------
# Parking Management: Vehicles API
# ---------------------------------------------------------------------------


def register_vehicle_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Register a resident vehicle with a permit decal."""
    return _parking_call(
        "post",
        "/parking/vehicles",
        HTTP_CREATED,
        "Failed to register vehicle",
        "registering vehicle",
        json=payload,
    )


def list_vehicles_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List registered resident vehicles."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if tenant_id and tenant_id.strip():
        params["tenant_id"] = tenant_id.strip()
    if unit_id and unit_id.strip():
        params["unit_id"] = unit_id.strip()
    if is_active is not None:
        params["is_active"] = is_active
    if search and search.strip():
        params["search"] = search.strip()
    return _parking_call(
        "get",
        "/parking/vehicles",
        HTTP_OK,
        "Failed to list vehicles",
        "listing vehicles",
        params=params,
    )


def get_vehicle_api(vehicle_id: str) -> dict[str, Any] | None:
    """Retrieve details for a registered vehicle."""
    return _parking_call(
        "get",
        f"/parking/vehicles/{vehicle_id}",
        HTTP_OK,
        f"Failed to fetch vehicle '{vehicle_id}'",
        "fetching vehicle",
    )


def update_vehicle_api(vehicle_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update vehicle registration, permit decal, or status."""
    return _parking_call(
        "patch",
        f"/parking/vehicles/{vehicle_id}",
        HTTP_OK,
        f"Failed to update vehicle '{vehicle_id}'",
        "updating vehicle",
        json=payload,
    )


def delete_vehicle_api(vehicle_id: str) -> bool:
    """Deactivate or remove a resident vehicle."""
    res = _parking_call(
        "delete",
        f"/parking/vehicles/{vehicle_id}",
        HTTP_OK,
        f"Failed to delete vehicle '{vehicle_id}'",
        "deleting vehicle",
    )
    return res is not None


def list_tenant_vehicles_api(tenant_id: str) -> dict[str, Any] | None:
    """List registered vehicles for a specific resident."""
    return _parking_call(
        "get",
        f"/tenants/{tenant_id}/vehicles",
        HTTP_OK,
        f"Failed to fetch vehicles for tenant '{tenant_id}'",
        "fetching tenant vehicles",
    )


# ---------------------------------------------------------------------------
# Parking Management: Visitor Passes API
# ---------------------------------------------------------------------------


def issue_visitor_pass_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Issue a temporary visitor parking permit pass."""
    return _parking_call(
        "post",
        "/parking/visitor-passes",
        HTTP_CREATED,
        "Failed to issue visitor pass",
        "issuing visitor pass",
        json=payload,
    )


def list_visitor_passes_api(
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List visitor parking passes."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    for key, val in (("unit_id", unit_id), ("tenant_id", tenant_id), ("status", status)):
        if val and val.strip():
            params[key] = val.strip()
    return _parking_call(
        "get",
        "/parking/visitor-passes",
        HTTP_OK,
        "Failed to list visitor passes",
        "listing visitor passes",
        params=params,
    )


def get_visitor_pass_api(pass_id: str) -> dict[str, Any] | None:
    """Retrieve details for a visitor parking pass."""
    return _parking_call(
        "get",
        f"/parking/visitor-passes/{pass_id}",
        HTTP_OK,
        f"Failed to fetch visitor pass '{pass_id}'",
        "fetching visitor pass",
    )


def update_visitor_pass_api(pass_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update visitor pass status or expiration notes."""
    return _parking_call(
        "patch",
        f"/parking/visitor-passes/{pass_id}",
        HTTP_OK,
        f"Failed to update visitor pass '{pass_id}'",
        "updating visitor pass",
        json=payload,
    )


def session_issue_visitor_pass_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Issue a visitor pass grounded to the active support session resident."""
    return _parking_call(
        "post",
        f"/sessions/{session_id}/issue-visitor-pass",
        HTTP_CREATED,
        "Failed to issue visitor pass for session",
        "issuing session visitor pass",
        json=payload,
    )


# ---------------------------------------------------------------------------
# Parking Management: Violations & Metrics API
# ---------------------------------------------------------------------------


def record_parking_violation_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Log an unauthorized parking infraction or towing notice."""
    return _parking_call(
        "post",
        "/parking/violations",
        HTTP_CREATED,
        "Failed to log parking violation",
        "logging parking violation",
        json=payload,
    )


def list_parking_violations_api(  # noqa: PLR0913, PLR0917
    spot_id: str | None = None,
    status: str | None = None,
    violation_type: str | None = None,
    search: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List logged parking violations."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    for key, val in (
        ("spot_id", spot_id),
        ("status", status),
        ("violation_type", violation_type),
        ("search", search),
    ):
        if val and val.strip():
            params[key] = val.strip()
    return _parking_call(
        "get",
        "/parking/violations",
        HTTP_OK,
        "Failed to list parking violations",
        "listing parking violations",
        params=params,
    )


def get_parking_violation_api(violation_id: str) -> dict[str, Any] | None:
    """Retrieve details for a parking infraction."""
    return _parking_call(
        "get",
        f"/parking/violations/{violation_id}",
        HTTP_OK,
        f"Failed to fetch parking violation '{violation_id}'",
        "fetching parking violation",
    )


def update_parking_violation_api(
    violation_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update violation status or notes."""
    return _parking_call(
        "patch",
        f"/parking/violations/{violation_id}",
        HTTP_OK,
        f"Failed to update parking violation '{violation_id}'",
        "updating parking violation",
        json=payload,
    )


def get_parking_metrics_api() -> dict[str, Any] | None:
    """Retrieve parking stall utilization, active permits, and violation KPIs."""
    return _parking_call(
        "get",
        "/parking/metrics",
        HTTP_OK,
        "Failed to fetch parking metrics",
        "fetching parking metrics",
    )


# ---------------------------------------------------------------------------
# Pet Registry & Animal Policies API Client Helpers (v0.45.0)
# ---------------------------------------------------------------------------


def _pet_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute pet registry API calls with consistent error handling."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def create_pet_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Register a new pet for a tenant and unit."""
    return _pet_call(
        "post",
        "/pets",
        HTTP_CREATED,
        "Failed to register pet",
        "registering pet",
        json=payload,
    )


def list_pets_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    pet_type: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List resident pets with optional filtering."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if pet_type:
        params["pet_type"] = pet_type
    if status:
        params["status"] = status
    if search:
        params["search"] = search

    return _pet_call(
        "get",
        "/pets",
        HTTP_OK,
        "Failed to fetch resident pets",
        "fetching resident pets",
        params=params,
    )


def get_pet_api(pet_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific registered pet."""
    return _pet_call(
        "get",
        f"/pets/{pet_id}",
        HTTP_OK,
        f"Failed to fetch pet '{pet_id}'",
        "fetching pet details",
    )


def update_pet_api(pet_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update profile, vaccinations, or status for a pet."""
    return _pet_call(
        "patch",
        f"/pets/{pet_id}",
        HTTP_OK,
        f"Failed to update pet '{pet_id}'",
        "updating pet",
        json=payload,
    )


def delete_pet_api(pet_id: str) -> bool:
    """Remove a resident pet registration."""
    res = _pet_call(
        "delete",
        f"/pets/{pet_id}",
        HTTP_OK,
        f"Failed to delete pet '{pet_id}'",
        "deleting pet",
    )
    return res is not None


def list_tenant_pets_api(tenant_id: str) -> dict[str, Any] | None:
    """List registered pets for a specific verified resident."""
    return _pet_call(
        "get",
        f"/tenants/{tenant_id}/pets",
        HTTP_OK,
        f"Failed to fetch pets for tenant '{tenant_id}'",
        "fetching tenant pets",
    )


def session_register_pet_api(session_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Register a pet grounded to the active support session profile."""
    return _pet_call(
        "post",
        f"/sessions/{session_id}/register-pet",
        HTTP_CREATED,
        "Failed to register pet for session",
        "registering session pet",
        json=payload,
    )


def create_pet_policy_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create community or building animal guidelines and restrictions."""
    return _pet_call(
        "post",
        "/pet-policies",
        HTTP_CREATED,
        "Failed to create pet policy",
        "creating pet policy",
        json=payload,
    )


def list_pet_policies_api(building: str | None = None) -> dict[str, Any] | None:
    """List configured animal policies."""
    params: dict[str, Any] = {}
    if building:
        params["building"] = building
    return _pet_call(
        "get",
        "/pet-policies",
        HTTP_OK,
        "Failed to fetch pet policies",
        "fetching pet policies",
        params=params,
    )


def get_pet_policy_api(policy_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific pet policy."""
    return _pet_call(
        "get",
        f"/pet-policies/{policy_id}",
        HTTP_OK,
        f"Failed to fetch pet policy '{policy_id}'",
        "fetching pet policy",
    )


def update_pet_policy_api(policy_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update terms, weights, fees, or breed bans for a pet policy."""
    return _pet_call(
        "patch",
        f"/pet-policies/{policy_id}",
        HTTP_OK,
        f"Failed to update pet policy '{policy_id}'",
        "updating pet policy",
        json=payload,
    )


def record_pet_incident_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Record an animal complaint or rule violation notice."""
    return _pet_call(
        "post",
        "/pet-incidents",
        HTTP_CREATED,
        "Failed to record pet incident",
        "recording pet incident",
        json=payload,
    )


def list_pet_incidents_api(  # noqa: PLR0913, PLR0917
    pet_id: str | None = None,
    tenant_id: str | None = None,
    incident_type: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List recorded pet incidents and violations with filters."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if pet_id:
        params["pet_id"] = pet_id
    if tenant_id:
        params["tenant_id"] = tenant_id
    if incident_type:
        params["incident_type"] = incident_type
    if status:
        params["status"] = status
    return _pet_call(
        "get",
        "/pet-incidents",
        HTTP_OK,
        "Failed to fetch pet incidents",
        "fetching pet incidents",
        params=params,
    )


def get_pet_incident_api(incident_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific pet incident."""
    return _pet_call(
        "get",
        f"/pet-incidents/{incident_id}",
        HTTP_OK,
        f"Failed to fetch pet incident '{incident_id}'",
        "fetching pet incident",
    )


def update_pet_incident_api(incident_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update status, fine, or notes for a pet incident."""
    return _pet_call(
        "patch",
        f"/pet-incidents/{incident_id}",
        HTTP_OK,
        f"Failed to update pet incident '{incident_id}'",
        "updating pet incident",
        json=payload,
    )


def get_pet_metrics_api() -> dict[str, Any] | None:
    """Retrieve summary metrics and pet demographics for the community."""
    return _pet_call(
        "get",
        "/pets/metrics",
        HTTP_OK,
        "Failed to fetch pet metrics",
        "fetching pet metrics",
    )


# ---------------------------------------------------------------------------
# Smart Access Control, Key Fobs & Guest Passes API Client Helpers (v0.46.0)
# ---------------------------------------------------------------------------


def _access_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute access control API calls with consistent error handling."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def create_access_credential_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Issue a new access credential (key fob, access card, mobile key, or PIN)."""
    return _access_call(
        "post",
        "/access/credentials",
        HTTP_CREATED,
        "Failed to issue access credential",
        "issuing access credential",
        json=payload,
    )


def list_access_credentials_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    credential_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List access credentials with tenant, unit, status, and type filters."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    if credential_type:
        params["credential_type"] = credential_type
    return _access_call(
        "get",
        "/access/credentials",
        HTTP_OK,
        "Failed to fetch access credentials",
        "fetching access credentials",
        params=params,
    )


def get_access_credential_api(cred_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific access credential."""
    return _access_call(
        "get",
        f"/access/credentials/{cred_id}",
        HTTP_OK,
        f"Failed to fetch access credential '{cred_id}'",
        "fetching access credential",
    )


def update_access_credential_api(
    cred_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update status, access level, or expiration for an access credential."""
    return _access_call(
        "patch",
        f"/access/credentials/{cred_id}",
        HTTP_OK,
        f"Failed to update access credential '{cred_id}'",
        "updating access credential",
        json=payload,
    )


def delete_access_credential_api(cred_id: str) -> bool:
    """Delete an access credential record."""
    res = _access_call(
        "delete",
        f"/access/credentials/{cred_id}",
        HTTP_OK,
        f"Failed to delete access credential '{cred_id}'",
        "deleting access credential",
    )
    return bool(res and res.get("deleted"))


def list_tenant_credentials_api(tenant_id: str) -> dict[str, Any] | None:
    """List all access credentials belonging to a specific resident."""
    return _access_call(
        "get",
        f"/tenants/{tenant_id}/credentials",
        HTTP_OK,
        f"Failed to fetch credentials for tenant '{tenant_id}'",
        "fetching tenant credentials",
    )


def create_guest_pass_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Issue a temporary visitor guest pass."""
    return _access_call(
        "post",
        "/access/guest-passes",
        HTTP_CREATED,
        "Failed to generate guest pass",
        "generating guest pass",
        json=payload,
    )


def list_guest_passes_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    pass_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List guest passes with optional filters."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    if pass_type:
        params["pass_type"] = pass_type
    return _access_call(
        "get",
        "/access/guest-passes",
        HTTP_OK,
        "Failed to fetch guest passes",
        "fetching guest passes",
        params=params,
    )


def get_guest_pass_api(pass_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific guest pass."""
    return _access_call(
        "get",
        f"/access/guest-passes/{pass_id}",
        HTTP_OK,
        f"Failed to fetch guest pass '{pass_id}'",
        "fetching guest pass",
    )


def update_guest_pass_api(
    pass_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update a guest pass or increment check-in count."""
    return _access_call(
        "patch",
        f"/access/guest-passes/{pass_id}",
        HTTP_OK,
        f"Failed to update guest pass '{pass_id}'",
        "updating guest pass",
        json=payload,
    )


def delete_guest_pass_api(pass_id: str) -> bool:
    """Revoke or delete a guest pass."""
    res = _access_call(
        "delete",
        f"/access/guest-passes/{pass_id}",
        HTTP_OK,
        f"Failed to delete guest pass '{pass_id}'",
        "deleting guest pass",
    )
    return bool(res and res.get("deleted"))


def list_tenant_guest_passes_api(tenant_id: str) -> dict[str, Any] | None:
    """List all guest passes generated by a specific resident."""
    return _access_call(
        "get",
        f"/tenants/{tenant_id}/guest-passes",
        HTTP_OK,
        f"Failed to fetch guest passes for tenant '{tenant_id}'",
        "fetching tenant guest passes",
    )


def create_intercom_entry_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a callbox/intercom directory entry."""
    return _access_call(
        "post",
        "/access/intercom",
        HTTP_CREATED,
        "Failed to create intercom entry",
        "creating intercom entry",
        json=payload,
    )


def list_intercom_entries_api(
    tenant_id: str | None = None,
    unit_id: str | None = None,
) -> dict[str, Any] | None:
    """List intercom directory entries with optional tenant/unit filters."""
    params: dict[str, Any] = {}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    return _access_call(
        "get",
        "/access/intercom",
        HTTP_OK,
        "Failed to fetch intercom directory",
        "fetching intercom directory",
        params=params,
    )


def get_intercom_entry_api(entry_id: str) -> dict[str, Any] | None:
    """Retrieve a specific intercom directory listing."""
    return _access_call(
        "get",
        f"/access/intercom/{entry_id}",
        HTTP_OK,
        f"Failed to fetch intercom entry '{entry_id}'",
        "fetching intercom entry",
    )


def update_intercom_entry_api(
    entry_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update callbox/intercom directory listing settings."""
    return _access_call(
        "patch",
        f"/access/intercom/{entry_id}",
        HTTP_OK,
        f"Failed to update intercom entry '{entry_id}'",
        "updating intercom entry",
        json=payload,
    )


def delete_intercom_entry_api(entry_id: str) -> bool:
    """Delete an intercom directory entry."""
    res = _access_call(
        "delete",
        f"/access/intercom/{entry_id}",
        HTTP_OK,
        f"Failed to delete intercom entry '{entry_id}'",
        "deleting intercom entry",
    )
    return bool(res and res.get("deleted"))


def session_generate_guest_pass_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Generate a temporary visitor guest pass grounded to the active resident session."""
    return _access_call(
        "post",
        f"/sessions/{session_id}/generate-guest-pass",
        HTTP_CREATED,
        f"Failed to generate guest pass for session '{session_id}'",
        "generating session guest pass",
        json=payload,
    )


def session_report_lost_fob_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Report a key fob as lost via resident support session, deactivating it immediately."""
    return _access_call(
        "post",
        f"/sessions/{session_id}/report-lost-fob",
        HTTP_OK,
        f"Failed to report lost fob for session '{session_id}'",
        "reporting lost fob",
        json=payload,
    )


def get_access_control_metrics_api() -> dict[str, Any] | None:
    """Retrieve summary metrics and counts for access credentials and guest passes."""
    return _access_call(
        "get",
        "/access/metrics",
        HTTP_OK,
        "Failed to fetch access control metrics",
        "fetching access control metrics",
    )



def _incident_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute incident and violation API calls with consistent error handling."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def create_incident_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Log a new community incident report via the API."""
    return _incident_call(
        "post",
        "/incidents",
        HTTP_CREATED,
        "Failed to create incident report",
        "creating incident report",
        json=payload,
    )


def list_incidents_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    incident_type: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List community incidents with filters."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if incident_type:
        params["incident_type"] = incident_type
    if severity:
        params["severity"] = severity
    if status:
        params["status"] = status
    if search:
        params["search"] = search
    return _incident_call(
        "get",
        "/incidents",
        HTTP_OK,
        "Failed to fetch incidents",
        "fetching incidents",
        params=params,
    )


def get_incident_api(incident_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific incident report."""
    return _incident_call(
        "get",
        f"/incidents/{incident_id}",
        HTTP_OK,
        f"Failed to fetch incident '{incident_id}'",
        f"fetching incident '{incident_id}'",
    )


def update_incident_api(incident_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update community incident record status, severity, or resolution."""
    return _incident_call(
        "patch",
        f"/incidents/{incident_id}",
        HTTP_OK,
        f"Failed to update incident '{incident_id}'",
        f"updating incident '{incident_id}'",
        json=payload,
    )


def delete_incident_api(incident_id: str) -> bool:
    """Permanently delete an incident record."""
    res = _incident_call(
        "delete",
        f"/incidents/{incident_id}",
        HTTP_OK,
        f"Failed to delete incident '{incident_id}'",
        f"deleting incident '{incident_id}'",
    )
    return bool(res and res.get("status") == "deleted")


def list_tenant_incidents_api(tenant_id: str) -> dict[str, Any] | None:
    """List all incidents involving a specific tenant."""
    return _incident_call(
        "get",
        f"/tenants/{tenant_id}/incidents",
        HTTP_OK,
        f"Failed to fetch incidents for tenant '{tenant_id}'",
        f"fetching incidents for tenant '{tenant_id}'",
    )


def create_violation_notice_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Issue a formal community violation notice to a resident."""
    return _incident_call(
        "post",
        "/violations",
        HTTP_CREATED,
        "Failed to issue violation notice",
        "issuing violation notice",
        json=payload,
    )


def list_violation_notices_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    violation_type: str | None = None,
    notice_type: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List violation notices with filters."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if violation_type:
        params["violation_type"] = violation_type
    if notice_type:
        params["notice_type"] = notice_type
    if status:
        params["status"] = status
    if search:
        params["search"] = search
    return _incident_call(
        "get",
        "/violations",
        HTTP_OK,
        "Failed to fetch violation notices",
        "fetching violation notices",
        params=params,
    )


def get_violation_notice_api(notice_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific violation notice."""
    return _incident_call(
        "get",
        f"/violations/{notice_id}",
        HTTP_OK,
        f"Failed to fetch violation notice '{notice_id}'",
        f"fetching violation notice '{notice_id}'",
    )


def update_violation_notice_api(notice_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update violation notice status, cure deadline, or fine amount."""
    return _incident_call(
        "patch",
        f"/violations/{notice_id}",
        HTTP_OK,
        f"Failed to update violation notice '{notice_id}'",
        f"updating violation notice '{notice_id}'",
        json=payload,
    )


def delete_violation_notice_api(notice_id: str) -> bool:
    """Delete a violation notice."""
    res = _incident_call(
        "delete",
        f"/violations/{notice_id}",
        HTTP_OK,
        f"Failed to delete violation notice '{notice_id}'",
        f"deleting violation notice '{notice_id}'",
    )
    return bool(res and res.get("status") == "deleted")


def list_tenant_violation_notices_api(tenant_id: str) -> dict[str, Any] | None:
    """List all violation notices issued to a specific tenant."""
    return _incident_call(
        "get",
        f"/tenants/{tenant_id}/violations",
        HTTP_OK,
        f"Failed to fetch violations for tenant '{tenant_id}'",
        f"fetching violations for tenant '{tenant_id}'",
    )


def create_violation_appeal_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Submit a formal resident appeal against a violation notice."""
    return _incident_call(
        "post",
        "/appeals",
        HTTP_CREATED,
        "Failed to submit violation appeal",
        "submitting violation appeal",
        json=payload,
    )


def list_violation_appeals_api(
    notice_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List violation appeals with filters."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if notice_id:
        params["notice_id"] = notice_id
    if tenant_id:
        params["tenant_id"] = tenant_id
    if status:
        params["status"] = status
    return _incident_call(
        "get",
        "/appeals",
        HTTP_OK,
        "Failed to fetch violation appeals",
        "fetching violation appeals",
        params=params,
    )


def get_violation_appeal_api(appeal_id: str) -> dict[str, Any] | None:
    """Retrieve details for a specific violation appeal."""
    return _incident_call(
        "get",
        f"/appeals/{appeal_id}",
        HTTP_OK,
        f"Failed to fetch appeal '{appeal_id}'",
        f"fetching appeal '{appeal_id}'",
    )


def update_violation_appeal_api(appeal_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Review or decide on a violation appeal."""
    return _incident_call(
        "patch",
        f"/appeals/{appeal_id}",
        HTTP_OK,
        f"Failed to update appeal '{appeal_id}'",
        f"updating appeal '{appeal_id}'",
        json=payload,
    )


def delete_violation_appeal_api(appeal_id: str) -> bool:
    """Delete a violation appeal record."""
    res = _incident_call(
        "delete",
        f"/appeals/{appeal_id}",
        HTTP_OK,
        f"Failed to delete appeal '{appeal_id}'",
        f"deleting appeal '{appeal_id}'",
    )
    return bool(res and res.get("status") == "deleted")


def list_tenant_violation_appeals_api(tenant_id: str) -> dict[str, Any] | None:
    """List all appeals submitted by a specific resident."""
    return _incident_call(
        "get",
        f"/tenants/{tenant_id}/appeals",
        HTTP_OK,
        f"Failed to fetch appeals for tenant '{tenant_id}'",
        f"fetching appeals for tenant '{tenant_id}'",
    )


def session_issue_violation_notice_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Issue a violation notice directly grounded in resident support session."""
    return _incident_call(
        "post",
        f"/sessions/{session_id}/issue-violation-notice",
        HTTP_CREATED,
        f"Failed to issue violation notice for session '{session_id}'",
        "issuing session violation notice",
        json=payload,
    )


def session_submit_violation_appeal_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Submit a violation appeal directly grounded in resident support session."""
    return _incident_call(
        "post",
        f"/sessions/{session_id}/submit-violation-appeal",
        HTTP_CREATED,
        f"Failed to submit appeal for session '{session_id}'",
        "submitting session violation appeal",
        json=payload,
    )


def get_incident_metrics_api() -> dict[str, Any] | None:
    """Retrieve portfolio incident and violation summary metrics."""
    return _incident_call(
        "get",
        "/incidents/metrics",
        HTTP_OK,
        "Failed to fetch incident metrics",
        "fetching incident metrics",
    )



# ==============================================================================
# Community Announcements, Emergency Alerts & Concierge API Helpers (v0.48.0)
# ==============================================================================


def _announcement_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute announcement and concierge API calls with consistent error handling."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def create_announcement_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Publish a community announcement or emergency alert."""
    return _announcement_call(
        "post",
        "/announcements",
        HTTP_CREATED,
        "Failed to publish announcement",
        "publishing community announcement",
        json=payload,
    )


def list_announcements_api(  # noqa: PLR0913, PLR0917
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    scope: str | None = None,
    target_unit_id: str | None = None,
    pinned_first: bool = True,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List announcements with optional filters."""
    params: dict[str, Any] = {
        "pinned_first": pinned_first,
        "limit": limit,
        "offset": offset,
    }
    if status:
        params["status"] = status
    if category:
        params["category"] = category
    if priority:
        params["priority"] = priority
    if scope:
        params["scope"] = scope
    if target_unit_id:
        params["target_unit_id"] = target_unit_id

    return _announcement_call(
        "get",
        "/announcements",
        HTTP_OK,
        "Failed to fetch announcements",
        "fetching community announcements",
        params=params,
    )


def get_announcement_api(announcement_id: str) -> dict[str, Any] | None:
    """Retrieve details of an announcement."""
    return _announcement_call(
        "get",
        f"/announcements/{announcement_id}",
        HTTP_OK,
        f"Failed to fetch announcement '{announcement_id}'",
        f"fetching announcement '{announcement_id}'",
    )


def update_announcement_api(
    announcement_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update announcement fields."""
    return _announcement_call(
        "patch",
        f"/announcements/{announcement_id}",
        HTTP_OK,
        f"Failed to update announcement '{announcement_id}'",
        f"updating announcement '{announcement_id}'",
        json=payload,
    )


def delete_announcement_api(announcement_id: str) -> bool:
    """Delete an announcement."""
    try:
        response = requests.delete(
            f"{API_BASE_URL}/announcements/{announcement_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete announcement '{announcement_id}'", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting announcement: {str(e)}")
        return False


def list_tenant_announcements_api(
    tenant_id: str, unit_id: str | None = None
) -> dict[str, Any] | None:
    """List announcements applicable to a resident."""
    params = {"unit_id": unit_id} if unit_id else None
    return _announcement_call(
        "get",
        f"/tenants/{tenant_id}/announcements",
        HTTP_OK,
        f"Failed to fetch announcements for resident '{tenant_id}'",
        f"fetching announcements for resident '{tenant_id}'",
        params=params,
    )


def acknowledge_announcement_api(
    announcement_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record resident acknowledgment of an announcement."""
    return _announcement_call(
        "post",
        f"/announcements/{announcement_id}/acknowledge",
        HTTP_CREATED,
        f"Failed to acknowledge announcement '{announcement_id}'",
        f"acknowledging announcement '{announcement_id}'",
        json=payload,
    )


def list_announcement_acknowledgments_api(
    announcement_id: str,
) -> dict[str, Any] | None:
    """List resident acknowledgments for an announcement."""
    return _announcement_call(
        "get",
        f"/announcements/{announcement_id}/acknowledgments",
        HTTP_OK,
        f"Failed to fetch acknowledgments for '{announcement_id}'",
        f"fetching acknowledgments for '{announcement_id}'",
    )


def create_concierge_request_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Submit a concierge service request."""
    return _announcement_call(
        "post",
        "/concierge",
        HTTP_CREATED,
        "Failed to submit concierge request",
        "submitting concierge request",
        json=payload,
    )


def list_concierge_requests_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    request_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """List concierge requests matching filters."""
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    if request_type:
        params["request_type"] = request_type

    return _announcement_call(
        "get",
        "/concierge",
        HTTP_OK,
        "Failed to fetch concierge requests",
        "fetching concierge requests",
        params=params,
    )


def get_concierge_request_api(request_id: str) -> dict[str, Any] | None:
    """Retrieve details of a concierge request."""
    return _announcement_call(
        "get",
        f"/concierge/{request_id}",
        HTTP_OK,
        f"Failed to fetch concierge request '{request_id}'",
        f"fetching concierge request '{request_id}'",
    )


def update_concierge_request_api(
    request_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update concierge request status or notes."""
    return _announcement_call(
        "patch",
        f"/concierge/{request_id}",
        HTTP_OK,
        f"Failed to update concierge request '{request_id}'",
        f"updating concierge request '{request_id}'",
        json=payload,
    )


def delete_concierge_request_api(request_id: str) -> bool:
    """Delete a concierge request."""
    try:
        response = requests.delete(
            f"{API_BASE_URL}/concierge/{request_id}",
            headers=_request_headers(),
            timeout=10,
        )
        if response.status_code == HTTP_OK:
            return True
        show_api_error(f"Failed to delete concierge request '{request_id}'", response)
        return False
    except Exception as e:
        st.error(f"An error occurred while deleting concierge request: {str(e)}")
        return False


def list_tenant_concierge_requests_api(
    tenant_id: str,
) -> dict[str, Any] | None:
    """List all concierge requests submitted by a specific resident."""
    return _announcement_call(
        "get",
        f"/tenants/{tenant_id}/concierge",
        HTTP_OK,
        f"Failed to fetch concierge requests for resident '{tenant_id}'",
        f"fetching concierge requests for resident '{tenant_id}'",
    )


def session_acknowledge_alert_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Acknowledge an emergency alert directly grounded in resident support session."""
    return _announcement_call(
        "post",
        f"/sessions/{session_id}/acknowledge-alert",
        HTTP_CREATED,
        f"Failed to acknowledge alert for session '{session_id}'",
        "acknowledging session building alert",
        json=payload,
    )


def session_request_concierge_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Submit a concierge request directly grounded in resident support session."""
    return _announcement_call(
        "post",
        f"/sessions/{session_id}/request-concierge",
        HTTP_CREATED,
        f"Failed to submit concierge request for session '{session_id}'",
        "submitting session concierge request",
        json=payload,
    )


def get_announcements_metrics_api() -> dict[str, Any] | None:
    """Retrieve portfolio announcement, alert, and concierge summary metrics."""
    return _announcement_call(
        "get",
        "/announcements/metrics",
        HTTP_OK,
        "Failed to fetch announcement metrics",
        "fetching announcement metrics",
    )



# ==============================================================================
# Move Logistics & Freight Elevator Bookings Client Helpers (v0.49.0)
# ==============================================================================


def _move_logistics_call(
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute move logistics API calls with consistent error handling."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def create_move_event_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Schedule a new move event."""
    return _move_logistics_call(
        "post",
        "/move-logistics",
        HTTP_CREATED,
        "Failed to schedule move event",
        "scheduling move event",
        json=payload,
    )


def list_move_events_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    move_type: str | None = None,
    limit: int = 50,
) -> dict[str, Any] | None:
    """List move logistics events."""
    params: dict[str, Any] = {"limit": limit}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    if move_type:
        params["move_type"] = move_type
    return _move_logistics_call(
        "get",
        "/move-logistics",
        HTTP_OK,
        "Failed to fetch move events",
        "fetching move logistics events",
        params=params,
    )


def get_move_event_api(move_id: str) -> dict[str, Any] | None:
    """Retrieve details of a move logistics event."""
    return _move_logistics_call(
        "get",
        f"/move-logistics/{move_id}",
        HTTP_OK,
        f"Failed to fetch move event '{move_id}'",
        f"fetching move event '{move_id}'",
    )


def update_move_event_api(move_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update fields or status of a move logistics event."""
    return _move_logistics_call(
        "patch",
        f"/move-logistics/{move_id}",
        HTTP_OK,
        f"Failed to update move event '{move_id}'",
        f"updating move event '{move_id}'",
        json=payload,
    )


def toggle_move_checklist_api(move_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Toggle a checklist item on a move event."""
    return _move_logistics_call(
        "post",
        f"/move-logistics/{move_id}/checklist",
        HTTP_OK,
        f"Failed to update checklist for move '{move_id}'",
        f"updating move checklist '{move_id}'",
        json=payload,
    )


def book_freight_elevator_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Book a freight elevator slot."""
    return _move_logistics_call(
        "post",
        "/elevator-bookings",
        HTTP_CREATED,
        "Failed to book freight elevator",
        "reserving freight elevator",
        json=payload,
    )


def list_freight_elevator_bookings_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    unit_id: str | None = None,
    booking_date: str | None = None,
    status: str | None = None,
    limit: int = 50,
) -> dict[str, Any] | None:
    """List freight elevator bookings."""
    params: dict[str, Any] = {"limit": limit}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if booking_date:
        params["booking_date"] = booking_date
    if status:
        params["status"] = status
    return _move_logistics_call(
        "get",
        "/elevator-bookings",
        HTTP_OK,
        "Failed to fetch elevator bookings",
        "fetching freight elevator bookings",
        params=params,
    )


def get_freight_elevator_booking_api(booking_id: str) -> dict[str, Any] | None:
    """Retrieve details of an elevator booking."""
    return _move_logistics_call(
        "get",
        f"/elevator-bookings/{booking_id}",
        HTTP_OK,
        f"Failed to fetch elevator booking '{booking_id}'",
        f"fetching elevator booking '{booking_id}'",
    )


def cancel_freight_elevator_booking_api(booking_id: str) -> dict[str, Any] | None:
    """Cancel a freight elevator booking."""
    return _move_logistics_call(
        "post",
        f"/elevator-bookings/{booking_id}/cancel",
        HTTP_OK,
        f"Failed to cancel elevator booking '{booking_id}'",
        f"cancelling elevator booking '{booking_id}'",
    )


def session_schedule_move_api(session_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Schedule move directly from support session."""
    return _move_logistics_call(
        "post",
        f"/sessions/{session_id}/schedule-move",
        HTTP_CREATED,
        f"Failed to schedule move for session '{session_id}'",
        "scheduling move from support session",
        json=payload,
    )


def session_reserve_elevator_api(session_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Reserve elevator directly from support session."""
    return _move_logistics_call(
        "post",
        f"/sessions/{session_id}/reserve-elevator",
        HTTP_CREATED,
        f"Failed to reserve elevator for session '{session_id}'",
        "reserving elevator from support session",
        json=payload,
    )


def get_move_logistics_metrics_api() -> dict[str, Any] | None:
    """Retrieve portfolio move logistics summary metrics."""
    return _move_logistics_call(
        "get",
        "/move-logistics/metrics",
        HTTP_OK,
        "Failed to fetch move logistics metrics",
        "fetching move logistics metrics",
    )


# ---------------------------------------------------------------------------
# Utility Submetering & RUBS Billing API Wrappers
# ---------------------------------------------------------------------------


def _utility_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute utility submetering API calls with consistent error handling."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_utility_metrics_api() -> dict[str, Any] | None:
    """Retrieve portfolio utility submetering and conservation metrics."""
    return _utility_call(
        "get",
        "/utilities/metrics",
        HTTP_OK,
        "Failed to fetch utility metrics",
        "fetching utility metrics",
    )


def create_utility_meter_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Provision a new submeter."""
    return _utility_call(
        "post",
        "/utilities/meters",
        HTTP_CREATED,
        "Failed to provision utility meter",
        "provisioning utility meter",
        json=payload,
    )


def list_utility_meters_api(
    unit_id: str | None = None,
    meter_type: str | None = None,
    status: str | None = None,
) -> dict[str, Any] | None:
    """List utility submeters."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if meter_type:
        params["meter_type"] = meter_type
    if status:
        params["status"] = status
    return _utility_call(
        "get",
        "/utilities/meters",
        HTTP_OK,
        "Failed to fetch utility meters",
        "fetching utility meters",
        params=params,
    )


def get_utility_meter_api(meter_id: str) -> dict[str, Any] | None:
    """Get details of a utility submeter."""
    return _utility_call(
        "get",
        f"/utilities/meters/{meter_id}",
        HTTP_OK,
        f"Failed to fetch utility meter '{meter_id}'",
        f"fetching utility meter '{meter_id}'",
    )


def update_utility_meter_api(meter_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update fields or status of a utility submeter."""
    return _utility_call(
        "patch",
        f"/utilities/meters/{meter_id}",
        HTTP_OK,
        f"Failed to update utility meter '{meter_id}'",
        f"updating utility meter '{meter_id}'",
        json=payload,
    )


def record_meter_reading_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Record a utility meter reading."""
    return _utility_call(
        "post",
        "/utilities/readings",
        HTTP_CREATED,
        "Failed to record meter reading",
        "recording meter reading",
        json=payload,
    )


def list_meter_readings_api(  # noqa: PLR0913, PLR0917
    meter_id: str | None = None,
    unit_id: str | None = None,
    meter_type: str | None = None,
    anomalies_only: bool = False,
    limit: int = 50,
) -> dict[str, Any] | None:
    """List utility meter readings."""
    params: dict[str, Any] = {"limit": limit}
    if meter_id:
        params["meter_id"] = meter_id
    if unit_id:
        params["unit_id"] = unit_id
    if meter_type:
        params["meter_type"] = meter_type
    if anomalies_only:
        params["anomalies_only"] = anomalies_only
    return _utility_call(
        "get",
        "/utilities/readings",
        HTTP_OK,
        "Failed to fetch meter readings",
        "fetching meter readings",
        params=params,
    )


def get_meter_reading_api(reading_id: str) -> dict[str, Any] | None:
    """Get details of a specific meter reading."""
    return _utility_call(
        "get",
        f"/utilities/readings/{reading_id}",
        HTTP_OK,
        f"Failed to fetch meter reading '{reading_id}'",
        f"fetching meter reading '{reading_id}'",
    )


def create_utility_invoice_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Generate a utility invoice."""
    return _utility_call(
        "post",
        "/utilities/invoices",
        HTTP_CREATED,
        "Failed to generate utility invoice",
        "generating utility invoice",
        json=payload,
    )


def list_utility_invoices_api(
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
) -> dict[str, Any] | None:
    """List utility invoices."""
    params: dict[str, Any] = {"limit": limit}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    return _utility_call(
        "get",
        "/utilities/invoices",
        HTTP_OK,
        "Failed to fetch utility invoices",
        "fetching utility invoices",
        params=params,
    )


def get_utility_invoice_api(invoice_id: str) -> dict[str, Any] | None:
    """Get details of a utility invoice."""
    return _utility_call(
        "get",
        f"/utilities/invoices/{invoice_id}",
        HTTP_OK,
        f"Failed to fetch utility invoice '{invoice_id}'",
        f"fetching utility invoice '{invoice_id}'",
    )


def post_utility_invoice_to_ledger_api(invoice_id: str) -> dict[str, Any] | None:
    """Post utility invoice charge to general ledger."""
    return _utility_call(
        "post",
        f"/utilities/invoices/{invoice_id}/post-to-ledger",
        HTTP_OK,
        f"Failed to post invoice '{invoice_id}' to ledger",
        f"posting utility invoice '{invoice_id}' to ledger",
    )


def get_unit_utilities_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Get utility meters and consumption summary for a unit."""
    return _utility_call(
        "get",
        f"/units/{unit_id}/utilities/summary",
        HTTP_OK,
        f"Failed to fetch utility summary for unit '{unit_id}'",
        f"fetching utility summary for unit '{unit_id}'",
    )


def get_tenant_utilities_summary_api(tenant_id: str) -> dict[str, Any] | None:
    """Get utility telemetry and invoices for a tenant."""
    return _utility_call(
        "get",
        f"/tenants/{tenant_id}/utilities/summary",
        HTTP_OK,
        f"Failed to fetch utility summary for tenant '{tenant_id}'",
        f"fetching utility summary for tenant '{tenant_id}'",
    )


def session_record_meter_reading_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record a meter reading directly from support session."""
    return _utility_call(
        "post",
        f"/sessions/{session_id}/record-meter-reading",
        HTTP_CREATED,
        f"Failed to record meter reading for session '{session_id}'",
        "recording meter reading from support session",
        json=payload,
    )


def session_report_utility_leak_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Report an emergency utility leak from support session."""
    return _utility_call(
        "post",
        f"/sessions/{session_id}/report-utility-leak",
        HTTP_CREATED,
        f"Failed to report utility leak for session '{session_id}'",
        "reporting utility leak from support session",
        json=payload,
    )


# ---------------------------------------------------------------------------
# Renters Insurance Compliance & Claims Client Helpers
# ---------------------------------------------------------------------------


def _insurance_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute insurance compliance API calls with consistent error handling."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_insurance_metrics_api() -> dict[str, Any] | None:
    """Retrieve portfolio renters insurance compliance and claim KPIs."""
    return _insurance_call(
        "get",
        "/insurance/metrics",
        HTTP_OK,
        "Failed to fetch insurance metrics",
        "fetching insurance metrics",
    )


def create_insurance_policy_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Register a new renters insurance policy."""
    return _insurance_call(
        "post",
        "/insurance/policies",
        HTTP_CREATED,
        "Failed to create insurance policy",
        "creating insurance policy",
        json=payload,
    )


def list_insurance_policies_api(
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
) -> dict[str, Any] | None:
    """List renters insurance policies with optional filters."""
    params: dict[str, Any] = {"limit": limit}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    return _insurance_call(
        "get",
        "/insurance/policies",
        HTTP_OK,
        "Failed to list insurance policies",
        "listing insurance policies",
        params=params,
    )


def get_insurance_policy_api(policy_id: str) -> dict[str, Any] | None:
    """Retrieve details of an insurance policy by ID."""
    return _insurance_call(
        "get",
        f"/insurance/policies/{policy_id}",
        HTTP_OK,
        f"Failed to fetch insurance policy '{policy_id}'",
        f"fetching insurance policy '{policy_id}'",
    )


def verify_insurance_policy_api(
    policy_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Verify (approve/reject) an insurance policy."""
    return _insurance_call(
        "post",
        f"/insurance/policies/{policy_id}/verify",
        HTTP_OK,
        f"Failed to verify insurance policy '{policy_id}'",
        f"verifying insurance policy '{policy_id}'",
        json=payload,
    )


def assess_insurance_fee_api(
    policy_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Assess force-placed non-compliance fee directly to tenant ledger."""
    return _insurance_call(
        "post",
        f"/insurance/policies/{policy_id}/assess-fee",
        HTTP_OK,
        f"Failed to assess insurance fee for policy '{policy_id}'",
        f"assessing insurance fee for policy '{policy_id}'",
        json=payload or {"fee_amount": 25.0},
    )


def create_insurance_claim_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """File a resident property loss or damage claim."""
    return _insurance_call(
        "post",
        "/insurance/claims",
        HTTP_CREATED,
        "Failed to create insurance claim",
        "filing insurance claim",
        json=payload,
    )


def list_insurance_claims_api(
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
) -> dict[str, Any] | None:
    """List resident insurance claims with optional filters."""
    params: dict[str, Any] = {"limit": limit}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    return _insurance_call(
        "get",
        "/insurance/claims",
        HTTP_OK,
        "Failed to list insurance claims",
        "listing insurance claims",
        params=params,
    )


def get_insurance_claim_api(claim_id: str) -> dict[str, Any] | None:
    """Retrieve details of an insurance claim by ID."""
    return _insurance_call(
        "get",
        f"/insurance/claims/{claim_id}",
        HTTP_OK,
        f"Failed to fetch insurance claim '{claim_id}'",
        f"fetching insurance claim '{claim_id}'",
    )


def update_insurance_claim_api(
    claim_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update claim status, adjuster notes, or settlement payout."""
    return _insurance_call(
        "patch",
        f"/insurance/claims/{claim_id}",
        HTTP_OK,
        f"Failed to update insurance claim '{claim_id}'",
        f"updating insurance claim '{claim_id}'",
        json=payload,
    )


def get_unit_insurance_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Get insurance compliance and claims summary for a unit."""
    return _insurance_call(
        "get",
        f"/units/{unit_id}/insurance/summary",
        HTTP_OK,
        f"Failed to fetch insurance summary for unit '{unit_id}'",
        f"fetching insurance summary for unit '{unit_id}'",
    )


def get_tenant_insurance_summary_api(tenant_id: str) -> dict[str, Any] | None:
    """Get insurance compliance and claims summary for a resident."""
    return _insurance_call(
        "get",
        f"/tenants/{tenant_id}/insurance/summary",
        HTTP_OK,
        f"Failed to fetch insurance summary for resident '{tenant_id}'",
        f"fetching insurance summary for resident '{tenant_id}'",
    )


def session_submit_insurance_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Submit proof of insurance directly from active resident session."""
    return _insurance_call(
        "post",
        f"/sessions/{session_id}/submit-insurance",
        HTTP_CREATED,
        f"Failed to submit insurance for session '{session_id}'",
        "submitting insurance from support session",
        json=payload,
    )


def session_file_insurance_claim_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """File an insurance claim directly from active resident session."""
    return _insurance_call(
        "post",
        f"/sessions/{session_id}/file-insurance-claim",
        HTTP_CREATED,
        f"Failed to file insurance claim for session '{session_id}'",
        "filing insurance claim from support session",
        json=payload,
    )


# ---------------------------------------------------------------------------
# Resident Subletting, Lease Assignment & Guest Room Occupancy Client Helpers
# ---------------------------------------------------------------------------


def _sublet_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute sublet and occupancy API calls with consistent error handling."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_sublet_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio subletting, occupant, and rental alert KPIs."""
    return _sublet_call(
        "get",
        "/sublets/metrics",
        HTTP_OK,
        "Failed to fetch subletting metrics",
        "fetching subletting metrics",
    )


def create_sublet_request_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Submit a new sublet authorization request."""
    return _sublet_call(
        "post",
        "/sublets",
        HTTP_CREATED,
        "Failed to submit sublet request",
        "submitting sublet request",
        json=payload,
    )


def list_sublet_requests_api(
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
    sublet_type: str | None = None,
) -> list[dict[str, Any]]:
    """List sublet requests matching filters."""
    params: dict[str, Any] = {}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    if sublet_type:
        params["sublet_type"] = sublet_type

    res = _sublet_call(
        "get",
        "/sublets",
        HTTP_OK,
        "Failed to list sublet requests",
        "fetching sublet requests",
        params=params,
    )
    return res.get("sublets", []) if res else []


def get_sublet_request_api(sublet_id: str) -> dict[str, Any] | None:
    """Retrieve details of a single sublet request."""
    return _sublet_call(
        "get",
        f"/sublets/{sublet_id}",
        HTTP_OK,
        f"Failed to fetch sublet request '{sublet_id}'",
        f"fetching sublet request '{sublet_id}'",
    )


def update_sublet_request_api(
    sublet_id: str, updates: dict[str, Any]
) -> dict[str, Any] | None:
    """Update fields on a sublet request."""
    return _sublet_call(
        "patch",
        f"/sublets/{sublet_id}",
        HTTP_OK,
        f"Failed to update sublet request '{sublet_id}'",
        f"updating sublet request '{sublet_id}'",
        json=updates,
    )


def approve_sublet_request_api(  # noqa: PLR0913, PLR0917
    sublet_id: str,
    reviewed_by: str,
    assess_fee: bool = True,
    fee_amount: float = 150.0,
    notes: str = "",
    auto_register_occupant: bool = True,
) -> dict[str, Any] | None:
    """Approve a sublet request, post review fee to ledger, and auto-register occupant."""
    payload = {
        "reviewed_by": reviewed_by,
        "assess_fee": assess_fee,
        "fee_amount": fee_amount,
        "notes": notes,
        "auto_register_occupant": auto_register_occupant,
    }
    return _sublet_call(
        "post",
        f"/sublets/{sublet_id}/approve",
        HTTP_OK,
        f"Failed to approve sublet request '{sublet_id}'",
        f"approving sublet request '{sublet_id}'",
        json=payload,
    )


def reject_sublet_request_api(
    sublet_id: str, reason: str, reviewed_by: str
) -> dict[str, Any] | None:
    """Reject a sublet request with reason."""
    payload = {"reason": reason, "reviewed_by": reviewed_by}
    return _sublet_call(
        "post",
        f"/sublets/{sublet_id}/reject",
        HTTP_OK,
        f"Failed to reject sublet request '{sublet_id}'",
        f"rejecting sublet request '{sublet_id}'",
        json=payload,
    )


def assess_sublet_fee_api(
    sublet_id: str, fee_amount: float = 150.0
) -> dict[str, Any] | None:
    """Assess and post administrative review fee to resident ledger."""
    return _sublet_call(
        "post",
        f"/sublets/{sublet_id}/assess-fee",
        HTTP_OK,
        f"Failed to assess fee for sublet '{sublet_id}'",
        f"assessing sublet fee for '{sublet_id}'",
        json={"fee_amount": fee_amount},
    )


def register_occupant_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Register an authorized occupant or guest."""
    return _sublet_call(
        "post",
        "/sublets/occupants",
        HTTP_CREATED,
        "Failed to register occupant",
        "registering occupant",
        json=payload,
    )


def list_occupants_api(
    unit_id: str | None = None,
    tenant_id: str | None = None,
    sublet_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List registered occupants and guests."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if tenant_id:
        params["tenant_id"] = tenant_id
    if sublet_id:
        params["sublet_id"] = sublet_id
    if status:
        params["status"] = status

    res = _sublet_call(
        "get",
        "/sublets/occupants",
        HTTP_OK,
        "Failed to list occupants",
        "fetching occupants",
        params=params,
    )
    return res.get("occupants", []) if res else []


def get_occupant_api(occupant_id: str) -> dict[str, Any] | None:
    """Retrieve details of a registered occupant."""
    return _sublet_call(
        "get",
        f"/sublets/occupants/{occupant_id}",
        HTTP_OK,
        f"Failed to fetch occupant '{occupant_id}'",
        f"fetching occupant '{occupant_id}'",
    )


def update_occupant_api(
    occupant_id: str, updates: dict[str, Any]
) -> dict[str, Any] | None:
    """Update details of a registered occupant."""
    return _sublet_call(
        "patch",
        f"/sublets/occupants/{occupant_id}",
        HTTP_OK,
        f"Failed to update occupant '{occupant_id}'",
        f"updating occupant '{occupant_id}'",
        json=updates,
    )


def get_unit_occupancy_api(unit_id: str) -> dict[str, Any] | None:
    """Retrieve unit occupancy calculation and limit status."""
    return _sublet_call(
        "get",
        f"/units/{unit_id}/occupancy",
        HTTP_OK,
        f"Failed to calculate occupancy for unit '{unit_id}'",
        f"fetching occupancy for unit '{unit_id}'",
    )


def report_unauthorized_rental_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Report an unauthorized short-term rental activity."""
    return _sublet_call(
        "post",
        "/sublets/unauthorized-alerts",
        HTTP_CREATED,
        "Failed to report unauthorized rental",
        "logging unauthorized rental report",
        json=payload,
    )


def list_unauthorized_rental_alerts_api(
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List unauthorized short-term rental alerts."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if tenant_id:
        params["tenant_id"] = tenant_id
    if status:
        params["status"] = status

    res = _sublet_call(
        "get",
        "/sublets/unauthorized-alerts",
        HTTP_OK,
        "Failed to list rental alerts",
        "fetching rental alerts",
        params=params,
    )
    return res.get("alerts", []) if res else []


def get_unauthorized_rental_alert_api(alert_id: str) -> dict[str, Any] | None:
    """Retrieve details of an unauthorized rental alert."""
    return _sublet_call(
        "get",
        f"/sublets/unauthorized-alerts/{alert_id}",
        HTTP_OK,
        f"Failed to fetch rental alert '{alert_id}'",
        f"fetching rental alert '{alert_id}'",
    )


def update_unauthorized_rental_alert_api(
    alert_id: str, updates: dict[str, Any]
) -> dict[str, Any] | None:
    """Update status, resolution notes, or fine on an alert."""
    return _sublet_call(
        "patch",
        f"/sublets/unauthorized-alerts/{alert_id}",
        HTTP_OK,
        f"Failed to update rental alert '{alert_id}'",
        f"updating rental alert '{alert_id}'",
        json=updates,
    )


def assess_unauthorized_rental_fine_api(
    alert_id: str, fine_amount: float = 250.0
) -> dict[str, Any] | None:
    """Assess and post a fine for an unauthorized rental violation."""
    return _sublet_call(
        "post",
        f"/sublets/unauthorized-alerts/{alert_id}/assess-fine",
        HTTP_OK,
        f"Failed to assess fine for alert '{alert_id}'",
        f"assessing fine for alert '{alert_id}'",
        json={"fine_amount": fine_amount},
    )


def get_unit_sublet_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Fetch comprehensive subletting, occupancy, and alert summary for a unit."""
    return _sublet_call(
        "get",
        f"/units/{unit_id}/sublet/summary",
        HTTP_OK,
        f"Failed to fetch sublet summary for unit '{unit_id}'",
        f"fetching sublet summary for unit '{unit_id}'",
    )


def get_tenant_sublet_summary_api(tenant_id: str) -> dict[str, Any] | None:
    """Fetch comprehensive subletting, occupant, and alert summary for a resident."""
    return _sublet_call(
        "get",
        f"/tenants/{tenant_id}/sublet/summary",
        HTTP_OK,
        f"Failed to fetch sublet summary for resident '{tenant_id}'",
        f"fetching sublet summary for resident '{tenant_id}'",
    )


def session_submit_sublet_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Submit a sublet request directly from active resident session."""
    return _sublet_call(
        "post",
        f"/sessions/{session_id}/submit-sublet-request",
        HTTP_CREATED,
        f"Failed to submit sublet request for session '{session_id}'",
        "submitting sublet request from support session",
        json=payload,
    )


def session_report_unauthorized_rental_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Report an unauthorized rental directly from active resident session."""
    return _sublet_call(
        "post",
        f"/sessions/{session_id}/report-unauthorized-rental",
        HTTP_CREATED,
        f"Failed to report rental for session '{session_id}'",
        "reporting unauthorized rental from support session",
        json=payload,
    )


# --- Preventative Maintenance & Compliance API Helpers (v0.53.0) ---


def _pm_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    ok_status: int | tuple[int, ...],
    err_prefix: str,
    exc_action: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Shared request helper for preventative maintenance endpoints."""
    try:
        resp = getattr(requests, method)(
            f"{API_BASE_URL}{path}", headers=_request_headers(), timeout=15, **kwargs
        )
        valid = ok_status if isinstance(ok_status, tuple) else (ok_status,)
        if resp.status_code in valid:
            return cast(dict[str, Any], resp.json())
        show_api_error(err_prefix, resp)
        return None
    except Exception as exc:
        st.error(f"Error {exc_action}: {exc}")
        return None


def get_pm_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio preventative maintenance & compliance KPIs."""
    return _pm_call(
        "get",
        "/pm/metrics",
        HTTP_OK,
        "Failed to load PM metrics",
        "loading PM metrics",
    )


def create_pm_schedule_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a recurring preventative maintenance schedule."""
    data = _pm_call(
        "post",
        "/pm/schedules",
        HTTP_CREATED,
        "Failed to create PM schedule",
        "creating PM schedule",
        json=payload,
    )
    return data.get("schedule") if data else None


def list_pm_schedules_api(
    category: str | None = None,
    frequency: str | None = None,
    is_active: bool | None = None,
) -> list[dict[str, Any]]:
    """List preventative maintenance schedules with optional filters."""
    params: dict[str, Any] = {}
    if category:
        params["category"] = category
    if frequency:
        params["frequency"] = frequency
    if is_active is not None:
        params["is_active"] = is_active
    data = _pm_call(
        "get",
        "/pm/schedules",
        HTTP_OK,
        "Failed to list PM schedules",
        "listing PM schedules",
        params=params,
    )
    return data.get("schedules", []) if data else []


def update_pm_schedule_api(schedule_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update a preventative maintenance schedule."""
    data = _pm_call(
        "patch",
        f"/pm/schedules/{schedule_id}",
        HTTP_OK,
        f"Failed to update PM schedule '{schedule_id}'",
        "updating PM schedule",
        json=payload,
    )
    return data.get("schedule") if data else None


def create_pm_task_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Schedule a preventative maintenance task."""
    data = _pm_call(
        "post",
        "/pm/tasks",
        HTTP_CREATED,
        "Failed to schedule PM task",
        "scheduling PM task",
        json=payload,
    )
    return data.get("task") if data else None



def list_pm_tasks_api(
    unit_id: str | None = None,
    tenant_id: str | None = None,
    schedule_id: str | None = None,
    status: str | None = None,
    category: str | None = None,
) -> list[dict[str, Any]]:
    """List preventative maintenance tasks with optional filters."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if tenant_id:
        params["tenant_id"] = tenant_id
    if schedule_id:
        params["schedule_id"] = schedule_id
    if status:
        params["status"] = status
    if category:
        params["category"] = category
    data = _pm_call(
        "get",
        "/pm/tasks",
        HTTP_OK,
        "Failed to list PM tasks",
        "listing PM tasks",
        params=params,
    )
    return data.get("tasks", []) if data else []


def send_pm_entry_notice_api(
    task_id: str,
    notice_notes: str = "",
    consent_status: str = "pending",
) -> dict[str, Any] | None:
    """Issue a formal Notice of Entry for a PM task."""
    data = _pm_call(
        "post",
        f"/pm/tasks/{task_id}/entry-notice",
        HTTP_OK,
        f"Failed to send entry notice for '{task_id}'",
        "sending PM entry notice",
        json={"notice_notes": notice_notes, "consent_status": consent_status},
    )
    return data.get("task") if data else None



def complete_pm_task_api(
    task_id: str,
    passed: bool,
    inspection_notes: str = "",
    auto_create_work_order: bool = True,
) -> dict[str, Any] | None:
    """Mark a preventative maintenance task passed or failed."""
    data = _pm_call(
        "post",
        f"/pm/tasks/{task_id}/complete",
        HTTP_OK,
        f"Failed to complete PM task '{task_id}'",
        "completing PM task",
        json={
            "passed": passed,
            "inspection_notes": inspection_notes,
            "auto_create_work_order": auto_create_work_order,
        },
    )
    return data.get("task") if data else None



def get_unit_pm_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Fetch preventative maintenance compliance summary for a unit."""
    return _pm_call(
        "get",
        f"/units/{unit_id}/pm/summary",
        HTTP_OK,
        f"Failed to fetch PM summary for unit '{unit_id}'",
        "fetching unit PM summary",
    )


def get_tenant_pm_summary_api(tenant_id: str) -> dict[str, Any] | None:
    """Fetch preventative maintenance compliance summary for a resident."""
    return _pm_call(
        "get",
        f"/tenants/{tenant_id}/pm/summary",
        HTTP_OK,
        f"Failed to fetch PM summary for resident '{tenant_id}'",
        "fetching resident PM summary",
    )


def session_send_pm_entry_notice_api(
    session_id: str,
    payload: dict[str, Any],
) -> dict[str, Any] | None:
    """1-click Notice of Entry dispatch directly from an active session."""
    data = _pm_call(
        "post",
        f"/sessions/{session_id}/send-pm-entry-notice",
        HTTP_OK,
        f"Failed to send PM entry notice for session '{session_id}'",
        "sending PM entry notice from session",
        json=payload,
    )
    return data.get("task") if data else None



def session_schedule_pm_task_api(
    session_id: str,
    payload: dict[str, Any],
) -> dict[str, Any] | None:
    """1-click PM task scheduling directly from an active session."""
    data = _pm_call(
        "post",
        f"/sessions/{session_id}/schedule-pm-task",
        HTTP_CREATED,
        f"Failed to schedule PM task for session '{session_id}'",
        "scheduling PM task from session",
        json=payload,
    )
    return data.get("task") if data else None


# --- Security Deposit Escrow, Deductions & Dispute API Client (v0.54.0) ---


def _deposit_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_deposit_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide security deposit escrow and statutory compliance KPIs."""
    return _deposit_call(
        "get",
        "/deposits/metrics",
        HTTP_OK,
        "Failed to fetch security deposit metrics",
        "fetching security deposit metrics",
    )


def create_deposit_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new security deposit escrow record."""
    return _deposit_call(
        "post",
        "/deposits",
        HTTP_CREATED,
        "Failed to create security deposit",
        "creating security deposit",
        json=payload,
    )


def list_deposits_api(
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    deposit_type: str | None = None,
) -> list[dict[str, Any]]:
    """List security deposits with optional filters."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if tenant_id:
        params["tenant_id"] = tenant_id
    if status:
        params["status"] = status
    if deposit_type:
        params["deposit_type"] = deposit_type
    data = _deposit_call(
        "get",
        "/deposits",
        HTTP_OK,
        "Failed to list security deposits",
        "listing security deposits",
        params=params,
    )
    return list(data.get("deposits", [])) if data else []


def get_deposit_api(deposit_id: str) -> dict[str, Any] | None:
    """Fetch details for a specific security deposit."""
    return _deposit_call(
        "get",
        f"/deposits/{deposit_id}",
        HTTP_OK,
        f"Failed to fetch security deposit '{deposit_id}'",
        "fetching security deposit",
    )


def add_deposit_deduction_api(
    deposit_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Add an itemized move-out deduction to a security deposit."""
    return _deposit_call(
        "post",
        f"/deposits/{deposit_id}/deductions",
        HTTP_CREATED,
        f"Failed to add deduction to deposit '{deposit_id}'",
        "adding deposit deduction",
        json=payload,
    )


def delete_deposit_deduction_api(deduction_id: str) -> bool:
    """Delete an itemized deposit deduction by ID."""
    res = _deposit_call(
        "delete",
        f"/deposits/deductions/{deduction_id}",
        HTTP_OK,
        f"Failed to delete deduction '{deduction_id}'",
        "deleting deposit deduction",
    )
    return res is not None


def issue_deposit_statement_api(
    deposit_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Issue a statutory itemized disposition statement for a security deposit."""
    return _deposit_call(
        "post",
        f"/deposits/{deposit_id}/statement",
        HTTP_OK,
        f"Failed to issue disposition statement for '{deposit_id}'",
        "issuing deposit disposition statement",
        json=payload or {},
    )


def issue_deposit_refund_api(
    deposit_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record refund disbursement for a security deposit."""
    return _deposit_call(
        "post",
        f"/deposits/{deposit_id}/refund",
        HTTP_OK,
        f"Failed to issue refund for deposit '{deposit_id}'",
        "issuing deposit refund",
        json=payload,
    )


def list_deposit_disputes_api(
    deposit_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List security deposit disputes."""
    params: dict[str, Any] = {}
    if deposit_id:
        params["deposit_id"] = deposit_id
    if status:
        params["status"] = status
    data = _deposit_call(
        "get",
        "/deposits/disputes",
        HTTP_OK,
        "Failed to list deposit disputes",
        "listing deposit disputes",
        params=params,
    )
    return list(data.get("disputes", [])) if data else []


def open_deposit_dispute_api(
    deposit_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Open a resident dispute against security deposit deductions."""
    return _deposit_call(
        "post",
        f"/deposits/{deposit_id}/disputes",
        HTTP_CREATED,
        f"Failed to open dispute for deposit '{deposit_id}'",
        "opening deposit dispute",
        json=payload,
    )


def resolve_deposit_dispute_api(
    dispute_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Resolve an open security deposit dispute."""
    return _deposit_call(
        "post",
        f"/deposits/disputes/{dispute_id}/resolve",
        HTTP_OK,
        f"Failed to resolve deposit dispute '{dispute_id}'",
        "resolving deposit dispute",
        json=payload,
    )


def get_tenant_deposit_summary_api(tenant_id: str) -> dict[str, Any] | None:
    """Fetch security deposit summary for a resident."""
    return _deposit_call(
        "get",
        f"/tenants/{tenant_id}/deposits/summary",
        HTTP_OK,
        f"Failed to fetch deposit summary for resident '{tenant_id}'",
        "fetching resident deposit summary",
    )


def session_add_deposit_deduction_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click deposit deduction directly from an active session."""
    return _deposit_call(
        "post",
        f"/sessions/{session_id}/deposits/add-deduction",
        HTTP_CREATED,
        f"Failed to add deposit deduction for session '{session_id}'",
        "adding deposit deduction from session",
        json=payload,
    )


def session_open_deposit_dispute_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click deposit dispute filing directly from an active session."""
    return _deposit_call(
        "post",
        f"/sessions/{session_id}/deposits/open-dispute",
        HTTP_CREATED,
        f"Failed to open deposit dispute for session '{session_id}'",
        "opening deposit dispute from session",
        json=payload,
    )


# --- Prospective Leasing CRM, Tours & Applications API Client (v0.55.0) ---


def _leasing_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_leasing_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide leasing funnel and screening KPIs."""
    return _leasing_call(
        "get",
        "/leasing/metrics",
        HTTP_OK,
        "Failed to fetch leasing CRM metrics",
        "fetching leasing CRM metrics",
    )


def create_leasing_prospect_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new prospective renter lead."""
    return _leasing_call(
        "post",
        "/leasing/prospects",
        HTTP_CREATED,
        "Failed to create leasing prospect",
        "creating leasing prospect",
        json=payload,
    )


def list_leasing_prospects_api(
    stage: str | None = None,
    lead_source: str | None = None,
    desired_unit_id: str | None = None,
) -> list[dict[str, Any]]:
    """List leasing prospects with optional filters."""
    params: dict[str, Any] = {}
    if stage:
        params["stage"] = stage
    if lead_source:
        params["lead_source"] = lead_source
    if desired_unit_id:
        params["desired_unit_id"] = desired_unit_id
    data = _leasing_call(
        "get",
        "/leasing/prospects",
        HTTP_OK,
        "Failed to list leasing prospects",
        "listing leasing prospects",
        params=params,
    )
    return list(data.get("prospects", [])) if data else []


def schedule_leasing_tour_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Schedule a property tour for a prospect."""
    return _leasing_call(
        "post",
        "/leasing/tours",
        HTTP_CREATED,
        "Failed to schedule property tour",
        "scheduling property tour",
        json=payload,
    )


def list_leasing_tours_api(
    prospect_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List scheduled and past property tours."""
    params: dict[str, Any] = {}
    if prospect_id:
        params["prospect_id"] = prospect_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    data = _leasing_call(
        "get",
        "/leasing/tours",
        HTTP_OK,
        "Failed to list property tours",
        "listing property tours",
        params=params,
    )
    return list(data.get("tours", [])) if data else []


def complete_leasing_tour_api(
    tour_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Mark a property tour completed or no-show."""
    return _leasing_call(
        "post",
        f"/leasing/tours/{tour_id}/complete",
        HTTP_OK,
        f"Failed to complete tour '{tour_id}'",
        "completing property tour",
        json=payload or {},
    )


def cancel_leasing_tour_api(tour_id: str) -> dict[str, Any] | None:
    """Cancel a scheduled property tour."""
    return _leasing_call(
        "post",
        f"/leasing/tours/{tour_id}/cancel",
        HTTP_OK,
        f"Failed to cancel tour '{tour_id}'",
        "cancelling property tour",
    )


def submit_rental_application_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Submit a formal rental application."""
    return _leasing_call(
        "post",
        "/leasing/applications",
        HTTP_CREATED,
        "Failed to submit rental application",
        "submitting rental application",
        json=payload,
    )


def list_rental_applications_api(
    prospect_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List rental applications with optional filters."""
    params: dict[str, Any] = {}
    if prospect_id:
        params["prospect_id"] = prospect_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    data = _leasing_call(
        "get",
        "/leasing/applications",
        HTTP_OK,
        "Failed to list rental applications",
        "listing rental applications",
        params=params,
    )
    return list(data.get("applications", [])) if data else []


def screen_rental_application_api(
    application_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record credit/background screening results for a rental application."""
    return _leasing_call(
        "post",
        f"/leasing/applications/{application_id}/screen",
        HTTP_OK,
        f"Failed to screen application '{application_id}'",
        "screening rental application",
        json=payload,
    )


def decide_rental_application_api(
    application_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Approve, conditionally approve, deny, or withdraw a rental application."""
    return _leasing_call(
        "post",
        f"/leasing/applications/{application_id}/decision",
        HTTP_OK,
        f"Failed to record decision for application '{application_id}'",
        "deciding rental application",
        json=payload,
    )


def get_unit_leasing_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Fetch leasing demand summary for a unit."""
    return _leasing_call(
        "get",
        f"/units/{unit_id}/leasing/summary",
        HTTP_OK,
        f"Failed to fetch leasing summary for unit '{unit_id}'",
        "fetching unit leasing summary",
    )


def session_schedule_tour_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click tour scheduling directly from an active session."""
    return _leasing_call(
        "post",
        f"/sessions/{session_id}/leasing/schedule-tour",
        HTTP_CREATED,
        f"Failed to schedule tour for session '{session_id}'",
        "scheduling tour from session",
        json=payload,
    )


def session_submit_application_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click rental application submission directly from an active session."""
    return _leasing_call(
        "post",
        f"/sessions/{session_id}/leasing/submit-application",
        HTTP_CREATED,
        f"Failed to submit application for session '{session_id}'",
        "submitting application from session",
        json=payload,
    )


# --- Property Owner Portals, Statements & CapEx Approvals API Client (v0.56.0) ---


def _owner_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_owner_portal_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide owner reserves, disbursements, and CapEx KPIs."""
    return _owner_call(
        "get",
        "/owners/metrics",
        HTTP_OK,
        "Failed to fetch owner portal metrics",
        "fetching owner portal metrics",
    )


def create_property_owner_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new property owner / holding entity."""
    return _owner_call(
        "post",
        "/owners",
        HTTP_CREATED,
        "Failed to create property owner",
        "creating property owner",
        json=payload,
    )


def list_property_owners_api(status: str | None = None) -> list[dict[str, Any]]:
    """List property owners with optional status filter."""
    params: dict[str, Any] = {}
    if status:
        params["status"] = status
    data = _owner_call(
        "get",
        "/owners",
        HTTP_OK,
        "Failed to list property owners",
        "listing property owners",
        params=params,
    )
    return list(data.get("owners", [])) if data else []


def generate_owner_statement_api(
    owner_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Generate a monthly disbursement statement for an owner."""
    return _owner_call(
        "post",
        f"/owners/{owner_id}/statements",
        HTTP_CREATED,
        f"Failed to generate statement for owner '{owner_id}'",
        "generating owner statement",
        json=payload,
    )


def list_owner_statements_api(
    owner_id: str | None = None, status: str | None = None
) -> list[dict[str, Any]]:
    """List owner monthly financial statements."""
    params: dict[str, Any] = {}
    if owner_id:
        params["owner_id"] = owner_id
    if status:
        params["status"] = status
    data = _owner_call(
        "get",
        "/owners/statements",
        HTTP_OK,
        "Failed to list owner statements",
        "listing owner statements",
        params=params,
    )
    return list(data.get("statements", [])) if data else []


def disburse_owner_statement_api(
    statement_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Record disbursement for an owner financial statement."""
    return _owner_call(
        "post",
        f"/owners/statements/{statement_id}/disburse",
        HTTP_OK,
        f"Failed to disburse statement '{statement_id}'",
        "disbursing owner statement",
        json=payload or {},
    )


def create_owner_approval_api(
    owner_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Submit a CapEx or major repair approval request to an owner."""
    return _owner_call(
        "post",
        f"/owners/{owner_id}/approvals",
        HTTP_CREATED,
        f"Failed to create approval request for owner '{owner_id}'",
        "creating owner approval request",
        json=payload,
    )


def list_owner_approvals_api(
    owner_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List CapEx and major repair owner approval requests."""
    params: dict[str, Any] = {}
    if owner_id:
        params["owner_id"] = owner_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    data = _owner_call(
        "get",
        "/owners/approvals",
        HTTP_OK,
        "Failed to list owner approvals",
        "listing owner approvals",
        params=params,
    )
    return list(data.get("approvals", [])) if data else []


def decide_owner_approval_api(
    approval_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Approve, reject, or request more info on an owner CapEx approval."""
    return _owner_call(
        "post",
        f"/owners/approvals/{approval_id}/decision",
        HTTP_OK,
        f"Failed to record decision for approval '{approval_id}'",
        "deciding owner approval",
        json=payload,
    )


def get_unit_owner_approvals_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Fetch unit-level owner CapEx approval summary."""
    return _owner_call(
        "get",
        f"/units/{unit_id}/owner-approvals/summary",
        HTTP_OK,
        f"Failed to fetch owner approvals summary for unit '{unit_id}'",
        "fetching unit owner approvals summary",
    )


def session_request_owner_approval_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click CapEx / major repair owner approval escalation from an active session."""
    return _owner_call(
        "post",
        f"/sessions/{session_id}/owners/request-approval",
        HTTP_CREATED,
        f"Failed to escalate owner approval for session '{session_id}'",
        "requesting owner approval from session",
        json=payload,
    )


# --- Eviction Compliance, Legal Notices & Payment Plan API Client (v0.57.0) ---


def _eviction_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_eviction_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide eviction compliance and payment plan KPIs."""
    return _eviction_call(
        "get",
        "/evictions/metrics",
        HTTP_OK,
        "Failed to fetch eviction metrics",
        "fetching eviction metrics",
    )


def create_eviction_case_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Serve a statutory legal notice and open an eviction compliance case."""
    return _eviction_call(
        "post",
        "/evictions/cases",
        HTTP_CREATED,
        "Failed to create eviction case",
        "creating eviction case",
        json=payload,
    )


def list_eviction_cases_api(
    tenant_id: str | None = None,
    unit_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List eviction compliance cases with optional filters."""
    params: dict[str, Any] = {}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    data = _eviction_call(
        "get",
        "/evictions/cases",
        HTTP_OK,
        "Failed to list eviction cases",
        "listing eviction cases",
        params=params,
    )
    return list(data.get("cases", [])) if data else []


def record_court_filing_api(case_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Record court filing number and hearing details for an eviction case."""
    return _eviction_call(
        "post",
        f"/evictions/cases/{case_id}/file-court",
        HTTP_OK,
        f"Failed to record court filing for '{case_id}'",
        "recording court filing",
        json=payload,
    )


def close_eviction_case_api(case_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Close an eviction case as cured/dismissed or evicted/closed."""
    return _eviction_call(
        "post",
        f"/evictions/cases/{case_id}/close",
        HTTP_OK,
        f"Failed to close eviction case '{case_id}'",
        "closing eviction case",
        json=payload,
    )


def create_payment_plan_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a structured resident repayment plan workout."""
    return _eviction_call(
        "post",
        "/evictions/payment-plans",
        HTTP_CREATED,
        "Failed to create payment plan",
        "creating payment plan",
        json=payload,
    )


def list_payment_plans_api(
    tenant_id: str | None = None,
    case_id: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List resident payment plan workouts."""
    params: dict[str, Any] = {}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if case_id:
        params["case_id"] = case_id
    if status:
        params["status"] = status
    data = _eviction_call(
        "get",
        "/evictions/payment-plans",
        HTTP_OK,
        "Failed to list payment plans",
        "listing payment plans",
        params=params,
    )
    return list(data.get("payment_plans", [])) if data else []


def record_payment_plan_installment_api(
    plan_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record a payment plan installment payment."""
    return _eviction_call(
        "post",
        f"/evictions/payment-plans/{plan_id}/installment",
        HTTP_OK,
        f"Failed to record installment for plan '{plan_id}'",
        "recording payment plan installment",
        json=payload,
    )


def default_payment_plan_api(
    plan_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Mark an active payment plan defaulted."""
    return _eviction_call(
        "post",
        f"/evictions/payment-plans/{plan_id}/default",
        HTTP_OK,
        f"Failed to default payment plan '{plan_id}'",
        "defaulting payment plan",
        json=payload or {},
    )


def get_tenant_eviction_summary_api(tenant_id: str) -> dict[str, Any] | None:
    """Fetch eviction compliance and payment plan summary for a resident."""
    return _eviction_call(
        "get",
        f"/tenants/{tenant_id}/evictions/summary",
        HTTP_OK,
        f"Failed to fetch eviction summary for resident '{tenant_id}'",
        "fetching resident eviction summary",
    )


def session_serve_notice_api(session_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """1-click statutory notice issuance directly from an active session."""
    return _eviction_call(
        "post",
        f"/sessions/{session_id}/evictions/serve-notice",
        HTTP_CREATED,
        f"Failed to serve notice for session '{session_id}'",
        "serving notice from session",
        json=payload,
    )


def session_create_payment_plan_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click payment plan creation directly from an active session."""
    return _eviction_call(
        "post",
        f"/sessions/{session_id}/evictions/create-payment-plan",
        HTTP_CREATED,
        f"Failed to create payment plan for session '{session_id}'",
        "creating payment plan from session",
        json=payload,
    )


# ---------------------------------------------------------------------------
# Fair Housing & ADA Accommodations API Client Helpers (v0.58.0)
# ---------------------------------------------------------------------------


def _accommodation_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute Fair Housing / ADA accommodation API calls."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_accommodation_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide Fair Housing / ADA compliance KPIs."""
    return _accommodation_call(
        "get",
        "/accommodations/metrics",
        HTTP_OK,
        "Failed to fetch Fair Housing / ADA metrics",
        "fetching Fair Housing / ADA metrics",
    )


def create_accommodation_request_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Submit a new Fair Housing / ADA reasonable accommodation or modification request."""
    return _accommodation_call(
        "post",
        "/accommodations",
        HTTP_CREATED,
        "Failed to create accommodation request",
        "creating accommodation request",
        json=payload,
    )


def list_accommodation_requests_api(  # noqa: PLR0913, PLR0917
    unit_id: str | None = None,
    tenant_id: str | None = None,
    status: str | None = None,
    request_kind: str | None = None,
    category: str | None = None,
    overdue_only: bool = False,
) -> list[dict[str, Any]]:
    """List Fair Housing / ADA accommodation requests with optional filters."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if tenant_id:
        params["tenant_id"] = tenant_id
    if status:
        params["status"] = status
    if request_kind:
        params["request_kind"] = request_kind
    if category:
        params["category"] = category
    if overdue_only:
        params["overdue_only"] = "true"
    data = _accommodation_call(
        "get",
        "/accommodations",
        HTTP_OK,
        "Failed to list accommodation requests",
        "listing accommodation requests",
        params=params,
    )
    return list(data.get("requests", [])) if data else []


def request_accommodation_verification_api(
    request_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Request third-party disability/nexus verification for an accommodation request."""
    return _accommodation_call(
        "post",
        f"/accommodations/{request_id}/request-verification",
        HTTP_OK,
        f"Failed to request verification for '{request_id}'",
        "requesting accommodation verification",
        json=payload or {},
    )


def record_accommodation_verification_api(
    request_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record third-party verification outcome for an accommodation request."""
    return _accommodation_call(
        "post",
        f"/accommodations/{request_id}/verify",
        HTTP_OK,
        f"Failed to record verification for '{request_id}'",
        "recording accommodation verification",
        json=payload,
    )


def decide_accommodation_request_api(
    request_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record Fair Housing determination (approved, approved_alternative, denied)."""
    return _accommodation_call(
        "post",
        f"/accommodations/{request_id}/decision",
        HTTP_OK,
        f"Failed to decide accommodation request '{request_id}'",
        "deciding accommodation request",
        json=payload,
    )


def complete_accommodation_request_api(
    request_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Mark an approved accommodation or physical modification as completed."""
    return _accommodation_call(
        "post",
        f"/accommodations/{request_id}/complete",
        HTTP_OK,
        f"Failed to complete accommodation request '{request_id}'",
        "completing accommodation request",
        json=payload or {},
    )


def get_tenant_accommodations_summary_api(tenant_id: str) -> dict[str, Any] | None:
    """Fetch Fair Housing / ADA accommodation summary for a specific resident."""
    return _accommodation_call(
        "get",
        f"/tenants/{tenant_id}/accommodations/summary",
        HTTP_OK,
        f"Failed to fetch accommodation summary for resident '{tenant_id}'",
        "fetching resident accommodation summary",
    )


def session_submit_accommodation_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click Fair Housing / ADA request submission directly from an active session."""
    return _accommodation_call(
        "post",
        f"/sessions/{session_id}/accommodations/submit",
        HTTP_CREATED,
        f"Failed to submit accommodation request for session '{session_id}'",
        "submitting accommodation request from session",
        json=payload,
    )


# ---------------------------------------------------------------------------
# Resident Unit Transfers & Waitlist API Client Helpers (v0.59.0)
# ---------------------------------------------------------------------------


def _transfer_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute resident unit transfer API calls."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_transfer_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide resident transfer and retention KPIs."""
    return _transfer_call(
        "get",
        "/transfers/metrics",
        HTTP_OK,
        "Failed to fetch unit transfer metrics",
        "fetching unit transfer metrics",
    )


def create_transfer_request_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new resident unit transfer or internal waitlist request."""
    return _transfer_call(
        "post",
        "/transfers",
        HTTP_CREATED,
        "Failed to create unit transfer request",
        "creating unit transfer request",
        json=payload,
    )


def list_transfer_requests_api(  # noqa: PLR0913, PLR0917
    tenant_id: str | None = None,
    current_unit_id: str | None = None,
    target_unit_id: str | None = None,
    status: str | None = None,
    waitlist_priority: str | None = None,
) -> list[dict[str, Any]]:
    """List resident unit transfer requests with optional filters."""
    params: dict[str, Any] = {}
    if tenant_id:
        params["tenant_id"] = tenant_id
    if current_unit_id:
        params["current_unit_id"] = current_unit_id
    if target_unit_id:
        params["target_unit_id"] = target_unit_id
    if status:
        params["status"] = status
    if waitlist_priority:
        params["waitlist_priority"] = waitlist_priority
    data = _transfer_call(
        "get",
        "/transfers",
        HTTP_OK,
        "Failed to list unit transfer requests",
        "listing unit transfer requests",
        params=params,
    )
    return list(data.get("requests", [])) if data else []


def offer_transfer_unit_api(
    request_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Offer an available unit to a waitlisted or requested transfer resident."""
    return _transfer_call(
        "post",
        f"/transfers/{request_id}/offer-unit",
        HTTP_OK,
        f"Failed to offer unit for transfer '{request_id}'",
        "offering transfer unit",
        json=payload,
    )


def respond_transfer_offer_api(
    request_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record resident acceptance or decline of an offered transfer unit."""
    return _transfer_call(
        "post",
        f"/transfers/{request_id}/respond-offer",
        HTTP_OK,
        f"Failed to respond to offer for transfer '{request_id}'",
        "responding to transfer offer",
        json=payload,
    )


def record_transfer_inspection_api(
    request_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record pre-transfer unit inspection outcome."""
    return _transfer_call(
        "post",
        f"/transfers/{request_id}/inspection",
        HTTP_OK,
        f"Failed to record inspection for transfer '{request_id}'",
        "recording transfer inspection",
        json=payload,
    )


def complete_transfer_request_api(
    request_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Mark an approved or accepted resident unit transfer as completed."""
    return _transfer_call(
        "post",
        f"/transfers/{request_id}/complete",
        HTTP_OK,
        f"Failed to complete transfer '{request_id}'",
        "completing transfer request",
        json=payload or {},
    )


def get_tenant_transfers_summary_api(tenant_id: str) -> dict[str, Any] | None:
    """Fetch resident unit transfer and waitlist summary."""
    return _transfer_call(
        "get",
        f"/tenants/{tenant_id}/transfers/summary",
        HTTP_OK,
        f"Failed to fetch transfer summary for resident '{tenant_id}'",
        "fetching resident transfer summary",
    )


def session_submit_transfer_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click unit transfer or waitlist submission directly from an active session."""
    return _transfer_call(
        "post",
        f"/sessions/{session_id}/transfers/submit",
        HTTP_CREATED,
        f"Failed to submit unit transfer for session '{session_id}'",
        "submitting transfer request from session",
        json=payload,
    )


# --- Unit Turnovers, Make-Ready Checklists & Vacancy Readiness (v0.60.0) ---


def _turnover_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute unit turnover and make-ready API calls."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
        return None
    except Exception as e:
        st.error(f"An error occurred while {error_context}: {str(e)}")
        return None


def get_turnover_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio unit turnover and make-ready turnaround KPIs."""
    return _turnover_call(
        "get",
        "/turnovers/metrics",
        HTTP_OK,
        "Failed to fetch unit turnover metrics",
        "fetching unit turnover metrics",
    )


def list_turnovers_api(
    unit_id: str | None = None,
    status: str | None = None,
    overdue_only: bool = False,
) -> dict[str, Any] | None:
    """List unit turnovers with optional unit, status, and overdue filters."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    if overdue_only:
        params["overdue_only"] = "true"
    return _turnover_call(
        "get",
        "/turnovers",
        HTTP_OK,
        "Failed to list unit turnovers",
        "listing unit turnovers",
        params=params,
    )


def create_turnover_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new unit turnover with optional default make-ready tasks."""
    return _turnover_call(
        "post",
        "/turnovers",
        HTTP_CREATED,
        "Failed to create unit turnover",
        "creating unit turnover",
        json=payload,
    )


def update_turnover_api(
    turnover_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update status, dates, or notes on a unit turnover."""
    return _turnover_call(
        "patch",
        f"/turnovers/{turnover_id}",
        HTTP_OK,
        f"Failed to update turnover '{turnover_id}'",
        "updating unit turnover",
        json=payload,
    )


def delete_turnover_api(turnover_id: str) -> dict[str, Any] | None:
    """Delete a unit turnover and its make-ready checklist tasks."""
    return _turnover_call(
        "delete",
        f"/turnovers/{turnover_id}",
        HTTP_OK,
        f"Failed to delete turnover '{turnover_id}'",
        "deleting unit turnover",
    )


def add_turnover_task_api(
    turnover_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Add a make-ready checklist task to an active unit turnover."""
    return _turnover_call(
        "post",
        f"/turnovers/{turnover_id}/tasks",
        HTTP_CREATED,
        f"Failed to add make-ready task for turnover '{turnover_id}'",
        "adding turnover make-ready task",
        json=payload,
    )


def update_turnover_task_api(
    turnover_id: str, task_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update status, vendor, or costs on a make-ready task."""
    return _turnover_call(
        "patch",
        f"/turnovers/{turnover_id}/tasks/{task_id}",
        HTTP_OK,
        f"Failed to update task '{task_id}' for turnover '{turnover_id}'",
        "updating turnover make-ready task",
        json=payload,
    )


def record_turnover_qc_api(
    turnover_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Record rent-ready QC inspection outcome on a unit turnover."""
    return _turnover_call(
        "post",
        f"/turnovers/{turnover_id}/qc",
        HTTP_OK,
        f"Failed to record QC inspection for turnover '{turnover_id}'",
        "recording turnover QC inspection",
        json=payload,
    )


def mark_turnover_occupied_api(
    turnover_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Mark a rent-ready turnover as occupied by an incoming resident."""
    return _turnover_call(
        "post",
        f"/turnovers/{turnover_id}/mark-occupied",
        HTTP_OK,
        f"Failed to mark turnover '{turnover_id}' occupied",
        "marking unit turnover occupied",
        json=payload or {},
    )


def get_unit_turnovers_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Fetch unit-scoped turnover readiness summary."""
    return _turnover_call(
        "get",
        f"/units/{unit_id}/turnovers/summary",
        HTTP_OK,
        f"Failed to fetch turnover summary for unit '{unit_id}'",
        "fetching unit turnover summary",
    )


def session_submit_turnover_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click unit turnover initiation directly from an active session."""
    return _turnover_call(
        "post",
        f"/sessions/{session_id}/turnovers/submit",
        HTTP_CREATED,
        f"Failed to initiate unit turnover for session '{session_id}'",
        "initiating unit turnover from session",
        json=payload,
    )


# --- Appliance & Asset Warranty Registry API Helpers (v0.61.0) ---


def _asset_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute appliance and asset warranty API calls."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
    except Exception as exc:
        st.error(f"An error occurred while {error_context}: {exc}")
    return None


def get_asset_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide appliance & asset warranty KPIs."""
    return _asset_call(
        "get",
        "/assets/metrics",
        HTTP_OK,
        "Failed to fetch asset warranty metrics",
        "fetching asset warranty metrics",
    )


def list_assets_api(
    unit_id: str | None = None,
    category: str | None = None,
    condition: str | None = None,
    warranty_status: str | None = None,
    recommend_replace: bool | None = None,
) -> dict[str, Any] | None:
    """List unit assets with optional filters."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if category:
        params["category"] = category
    if condition:
        params["condition"] = condition
    if warranty_status:
        params["warranty_status"] = warranty_status
    if recommend_replace is not None:
        params["recommend_replace"] = str(recommend_replace).lower()
    return _asset_call(
        "get",
        "/assets",
        HTTP_OK,
        "Failed to list unit assets",
        "listing unit assets",
        params=params,
    )


def create_asset_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Register a new unit appliance or asset."""
    return _asset_call(
        "post",
        "/assets",
        HTTP_CREATED,
        "Failed to create unit asset",
        "creating unit asset",
        json=payload,
    )


def update_asset_api(asset_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Partially update a unit asset record."""
    return _asset_call(
        "patch",
        f"/assets/{asset_id}",
        HTTP_OK,
        f"Failed to update asset '{asset_id}'",
        "updating unit asset",
        json=payload,
    )


def delete_asset_api(asset_id: str) -> dict[str, Any] | None:
    """Delete a unit asset record."""
    return _asset_call(
        "delete",
        f"/assets/{asset_id}",
        HTTP_OK,
        f"Failed to delete asset '{asset_id}'",
        "deleting unit asset",
    )


def log_asset_service_api(asset_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Record a repair or maintenance service log on an asset."""
    return _asset_call(
        "post",
        f"/assets/{asset_id}/service-logs",
        HTTP_CREATED,
        f"Failed to log service for asset '{asset_id}'",
        "logging asset service record",
        json=payload,
    )


def decommission_asset_api(
    asset_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Mark an asset as decommissioned."""
    return _asset_call(
        "post",
        f"/assets/{asset_id}/decommission",
        HTTP_OK,
        f"Failed to decommission asset '{asset_id}'",
        "decommissioning unit asset",
        json=payload or {},
    )


def get_unit_assets_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Fetch unit-scoped appliance & warranty readiness summary."""
    return _asset_call(
        "get",
        f"/units/{unit_id}/assets/summary",
        HTTP_OK,
        f"Failed to fetch asset summary for unit '{unit_id}'",
        "fetching unit asset summary",
    )


def session_submit_asset_api(session_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """1-click appliance/asset registration directly from an active session."""
    return _asset_call(
        "post",
        f"/sessions/{session_id}/assets/submit",
        HTTP_CREATED,
        f"Failed to register asset for session '{session_id}'",
        "registering unit asset from session",
        json=payload,
    )


# --- Pest Control & Extermination Compliance API Helpers (v0.62.0) ---


def _pest_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute pest control API calls."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
    except Exception as exc:
        st.error(f"An error occurred while {error_context}: {exc}")
    return None


def get_pest_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide pest control KPIs."""
    return _pest_call(
        "get",
        "/pest-control/metrics",
        HTTP_OK,
        "Failed to fetch pest control metrics",
        "fetching pest control metrics",
    )


def list_pest_reports_api(
    unit_id: str | None = None,
    status: str | None = None,
    severity: str | None = None,
    pest_type: str | None = None,
    overdue_only: bool = False,
) -> dict[str, Any] | None:
    """List pest control reports with optional filters."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if status:
        params["status"] = status
    if severity:
        params["severity"] = severity
    if pest_type:
        params["pest_type"] = pest_type
    if overdue_only:
        params["overdue_only"] = "true"
    return _pest_call(
        "get",
        "/pest-control",
        HTTP_OK,
        "Failed to list pest control reports",
        "listing pest control reports",
        params=params,
    )


def create_pest_report_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new pest control report."""
    return _pest_call(
        "post",
        "/pest-control",
        HTTP_CREATED,
        "Failed to create pest control report",
        "creating pest control report",
        json=payload,
    )


def update_pest_report_api(report_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update mutable fields on a pest control report."""
    return _pest_call(
        "patch",
        f"/pest-control/{report_id}",
        HTTP_OK,
        f"Failed to update pest report '{report_id}'",
        "updating pest control report",
        json=payload,
    )


def delete_pest_report_api(report_id: str) -> dict[str, Any] | None:
    """Delete a pest control report."""
    return _pest_call(
        "delete",
        f"/pest-control/{report_id}",
        HTTP_OK,
        f"Failed to delete pest report '{report_id}'",
        "deleting pest control report",
    )


def log_pest_treatment_api(report_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Log an extermination treatment on a pest control report."""
    return _pest_call(
        "post",
        f"/pest-control/{report_id}/treatments",
        HTTP_OK,
        f"Failed to log treatment for report '{report_id}'",
        "logging pest treatment",
        json=payload,
    )


def resolve_pest_report_api(
    report_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Mark a pest control report as resolved."""
    return _pest_call(
        "post",
        f"/pest-control/{report_id}/resolve",
        HTTP_OK,
        f"Failed to resolve pest report '{report_id}'",
        "resolving pest control report",
        json=payload or {},
    )


def cancel_pest_report_api(
    report_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Cancel a pest control report."""
    return _pest_call(
        "post",
        f"/pest-control/{report_id}/cancel",
        HTTP_OK,
        f"Failed to cancel pest report '{report_id}'",
        "cancelling pest control report",
        json=payload or {},
    )


def get_unit_pest_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Fetch unit-scoped pest control summary."""
    return _pest_call(
        "get",
        f"/units/{unit_id}/pest-control/summary",
        HTTP_OK,
        f"Failed to fetch pest summary for unit '{unit_id}'",
        "fetching unit pest control summary",
    )


def session_submit_pest_report_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click pest control report submission from an active session."""
    return _pest_call(
        "post",
        f"/sessions/{session_id}/pest-control/submit",
        HTTP_CREATED,
        f"Failed to submit pest report for session '{session_id}'",
        "submitting pest report from session",
        json=payload,
    )


# --- Key & Lockbox Inventory API Helpers (v0.63.0) ---


def _key_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute key & lockbox inventory API calls."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
    except Exception as exc:
        st.error(f"An error occurred while {error_context}: {exc}")
    return None


def get_key_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide physical key & rekey KPIs."""
    return _key_call(
        "get",
        "/keys/metrics",
        HTTP_OK,
        "Failed to fetch key metrics",
        "fetching key metrics",
    )


def list_keys_api(
    unit_id: str | None = None,
    key_type: str | None = None,
    status: str | None = None,
    overdue_only: bool = False,
) -> dict[str, Any] | None:
    """List physical keys and lockboxes with optional filters."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if key_type:
        params["key_type"] = key_type
    if status:
        params["status"] = status
    if overdue_only:
        params["overdue_only"] = "true"
    return _key_call(
        "get",
        "/keys",
        HTTP_OK,
        "Failed to list keys",
        "listing keys",
        params=params,
    )


def create_key_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Register a new physical key or lockbox."""
    return _key_call(
        "post",
        "/keys",
        HTTP_CREATED,
        "Failed to create key",
        "creating key",
        json=payload,
    )


def update_key_api(key_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Update mutable fields on a key record."""
    return _key_call(
        "patch",
        f"/keys/{key_id}",
        HTTP_OK,
        f"Failed to update key '{key_id}'",
        "updating key",
        json=payload,
    )


def delete_key_api(key_id: str) -> dict[str, Any] | None:
    """Delete a key inventory record."""
    return _key_call(
        "delete",
        f"/keys/{key_id}",
        HTTP_OK,
        f"Failed to delete key '{key_id}'",
        "deleting key",
    )


def checkout_key_api(key_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Check out a physical key with chain-of-custody tracking."""
    return _key_call(
        "post",
        f"/keys/{key_id}/checkout",
        HTTP_OK,
        f"Failed to check out key '{key_id}'",
        "checking out key",
        json=payload,
    )


def return_key_api(
    key_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Return a checked-out key."""
    return _key_call(
        "post",
        f"/keys/{key_id}/return",
        HTTP_OK,
        f"Failed to return key '{key_id}'",
        "returning key",
        json=payload or {},
    )


def report_key_lost_api(
    key_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Report a key as lost."""
    return _key_call(
        "post",
        f"/keys/{key_id}/report-lost",
        HTTP_OK,
        f"Failed to report key '{key_id}' lost",
        "reporting lost key",
        json=payload or {},
    )


def complete_rekey_api(
    key_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Complete a pending rekeying operation."""
    return _key_call(
        "post",
        f"/keys/{key_id}/rekey",
        HTTP_OK,
        f"Failed to complete rekey for key '{key_id}'",
        "completing key rekey",
        json=payload or {},
    )


def get_unit_keys_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Fetch unit-scoped physical key summary."""
    return _key_call(
        "get",
        f"/units/{unit_id}/keys/summary",
        HTTP_OK,
        f"Failed to fetch key summary for unit '{unit_id}'",
        "fetching unit key summary",
    )


def session_report_lost_key_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click lost key report from an active support session."""
    return _key_call(
        "post",
        f"/sessions/{session_id}/keys/report-lost",
        HTTP_CREATED,
        f"Failed to report lost key for session '{session_id}'",
        "reporting lost key from session",
        json=payload,
    )


# --- Trash, Recycling & Bulk Pickup Compliance API Helpers (v0.64.0) ---


def _waste_call(  # noqa: PLR0913, PLR0917
    method: str,
    path: str,
    expected_status: int,
    failure_message: str,
    error_context: str,
    **kwargs: Any,
) -> dict[str, Any] | None:
    """Helper to execute waste & recycling compliance API calls."""
    try:
        response = getattr(requests, method)(
            f"{API_BASE_URL}{path}",
            headers=_request_headers(),
            timeout=10,
            **kwargs,
        )
        if response.status_code == expected_status:
            return cast(dict[str, Any], response.json())
        show_api_error(failure_message, response)
    except Exception as exc:
        st.error(f"An error occurred while {error_context}: {exc}")
    return None


def get_waste_metrics_api() -> dict[str, Any] | None:
    """Fetch portfolio-wide waste, recycling, and bulk pickup KPIs."""
    return _waste_call(
        "get",
        "/waste/metrics",
        HTTP_OK,
        "Failed to fetch waste compliance metrics",
        "fetching waste compliance metrics",
    )


def list_waste_requests_api(
    unit_id: str | None = None,
    category: str | None = None,
    status: str | None = None,
    violations_only: bool = False,
    overdue_only: bool = False,
) -> dict[str, Any] | None:
    """List waste & recycling requests with optional filters."""
    params: dict[str, Any] = {}
    if unit_id:
        params["unit_id"] = unit_id
    if category:
        params["category"] = category
    if status:
        params["status"] = status
    if violations_only:
        params["violations_only"] = "true"
    if overdue_only:
        params["overdue_only"] = "true"
    return _waste_call(
        "get",
        "/waste",
        HTTP_OK,
        "Failed to list waste requests",
        "listing waste requests",
        params=params,
    )


def create_waste_request_api(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Create a new waste/recycling request or violation."""
    return _waste_call(
        "post",
        "/waste",
        HTTP_CREATED,
        "Failed to create waste request",
        "creating waste request",
        json=payload,
    )


def update_waste_request_api(
    request_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Update mutable fields on a waste request."""
    return _waste_call(
        "patch",
        f"/waste/{request_id}",
        HTTP_OK,
        f"Failed to update waste request '{request_id}'",
        "updating waste request",
        json=payload,
    )


def delete_waste_request_api(request_id: str) -> dict[str, Any] | None:
    """Delete a waste request."""
    return _waste_call(
        "delete",
        f"/waste/{request_id}",
        HTTP_OK,
        f"Failed to delete waste request '{request_id}'",
        "deleting waste request",
    )


def log_waste_action_api(request_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Log a hauler/disposal fee entry on a waste request."""
    return _waste_call(
        "post",
        f"/waste/{request_id}/logs",
        HTTP_OK,
        f"Failed to log action for waste request '{request_id}'",
        "logging waste action",
        json=payload,
    )


def assess_waste_fine_api(
    request_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """Assess a compliance fine on a waste request."""
    return _waste_call(
        "post",
        f"/waste/{request_id}/fine",
        HTTP_OK,
        f"Failed to assess fine for waste request '{request_id}'",
        "assessing waste fine",
        json=payload,
    )


def complete_waste_request_api(
    request_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Mark a waste request as completed."""
    return _waste_call(
        "post",
        f"/waste/{request_id}/complete",
        HTTP_OK,
        f"Failed to complete waste request '{request_id}'",
        "completing waste request",
        json=payload or {},
    )


def cancel_waste_request_api(
    request_id: str, payload: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Cancel a waste request."""
    return _waste_call(
        "post",
        f"/waste/{request_id}/cancel",
        HTTP_OK,
        f"Failed to cancel waste request '{request_id}'",
        "cancelling waste request",
        json=payload or {},
    )


def get_unit_waste_summary_api(unit_id: str) -> dict[str, Any] | None:
    """Fetch unit-scoped waste & recycling summary."""
    return _waste_call(
        "get",
        f"/units/{unit_id}/waste/summary",
        HTTP_OK,
        f"Failed to fetch waste summary for unit '{unit_id}'",
        "fetching unit waste summary",
    )


def session_submit_waste_api(
    session_id: str, payload: dict[str, Any]
) -> dict[str, Any] | None:
    """1-click waste/recycling submission from an active support session."""
    return _waste_call(
        "post",
        f"/sessions/{session_id}/waste/submit",
        HTTP_CREATED,
        f"Failed to submit waste request for session '{session_id}'",
        "submitting waste request from session",
        json=payload,
    )
