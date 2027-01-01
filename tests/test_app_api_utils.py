import pytest
from app import api_utils
from tests.fake_streamlit import FakeStreamlit


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text="", json_error=None, stream_lines=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text
        self._json_error = json_error
        self._stream_lines = stream_lines or []

    def json(self):
        if self._json_error:
            raise self._json_error
        return self._payload

    def iter_lines(self, decode_unicode=False):
        yield from self._stream_lines


class FakeRequests:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def _call(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return self.response

    def post(self, url, **kwargs):
        return self._call("post", url, **kwargs)

    def get(self, url, **kwargs):
        return self._call("get", url, **kwargs)

    def patch(self, url, **kwargs):
        return self._call("patch", url, **kwargs)

    def delete(self, url, **kwargs):
        return self._call("delete", url, **kwargs)


class BoomRequests:
    def _boom(self, *args, **kwargs):
        raise ConnectionError("network down")

    post = get = patch = delete = _boom


@pytest.fixture
def fake_requests(monkeypatch):
    transport = FakeRequests(FakeResponse())
    monkeypatch.setattr(api_utils, "requests", transport)
    return transport


@pytest.fixture
def fake_st(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", st)
    return st


def test_extract_error_detail_uses_fastapi_detail():
    response = FakeResponse(
        payload={"detail": "Document was not found."}, text='{"detail":"Document was not found."}'
    )

    assert api_utils.extract_error_detail(response) == "Document was not found."


def test_extract_error_detail_formats_validation_messages():
    response = FakeResponse(
        payload={"detail": [{"msg": "Input should be greater than 0"}, {"msg": "Field required"}]},
        text="validation failed",
    )

    assert api_utils.extract_error_detail(response) == (
        "Input should be greater than 0; Field required"
    )


def test_extract_error_detail_falls_back_to_response_text_for_non_json():
    response = FakeResponse(text="Gateway timeout", json_error=ValueError("not json"))

    assert api_utils.extract_error_detail(response) == "Gateway timeout"


def test_extract_error_detail_falls_back_for_non_dict_payload():
    response = FakeResponse(payload=["not", "a", "dict"], text="raw")

    assert api_utils.extract_error_detail(response) == "raw"


def test_show_api_error_records_error_with_detail(fake_st):
    response = FakeResponse(status_code=404, payload={"detail": "Unknown session"})

    api_utils.show_api_error("API request failed", response)

    assert fake_st.errors == ["API request failed. Status 404: Unknown session"]


def test_get_api_response_success(fake_requests):
    fake_requests.response = FakeResponse(payload={"answer": "hi", "session_id": "s1"})

    result = api_utils.get_api_response("question", "s1", "gpt-4o-mini")

    assert result == {"answer": "hi", "session_id": "s1"}
    method, url, kwargs = fake_requests.calls[0]
    assert method == "post"
    assert url.endswith("/chat")
    assert kwargs["json"] == {"question": "question", "model": "gpt-4o-mini", "session_id": "s1"}


def test_get_api_response_includes_optional_flags(fake_requests):
    fake_requests.response = FakeResponse(payload={"answer": "hi"})

    api_utils.get_api_response(
        "q", None, "gpt-4o-mini", collections=["rentals"], expand_query=True, rerank=False
    )

    _, _, kwargs = fake_requests.calls[0]
    assert kwargs["json"] == {
        "question": "q",
        "model": "gpt-4o-mini",
        "collections": ["rentals"],
        "expand_query": True,
        "rerank": False,
    }


def test_get_api_response_includes_file_and_hybrid_flags(fake_requests):
    fake_requests.response = FakeResponse(payload={"answer": "hi"})

    api_utils.get_api_response("q", None, "gpt-4o-mini", file_ids=[3, 7], use_hybrid=True)

    _, _, kwargs = fake_requests.calls[0]
    assert kwargs["json"]["file_ids"] == [3, 7]
    assert kwargs["json"]["use_hybrid"] is True


def test_get_api_response_error_shows_error_and_returns_none(fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "boom"})

    result = api_utils.get_api_response("q", None, "gpt-4o-mini")

    assert result is None
    assert fake_st.errors == ["API request failed. Status 500: boom"]


def test_get_api_response_network_error_returns_none(monkeypatch, fake_st):
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    result = api_utils.get_api_response("q", None, "gpt-4o-mini")

    assert result is None
    assert fake_st.errors == ["An error occurred: network down"]


def test_get_api_stream_response_success_streams_lines(fake_requests):
    fake_requests.response = FakeResponse(stream_lines=["data: a", "", "data: b"])

    lines = list(api_utils.get_api_stream_response("q", "s1", "gpt-4o-mini"))

    assert lines == ["data: a", "", "data: b"]
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/chat/stream")
    assert kwargs["stream"] is True


def test_get_api_stream_response_includes_optional_flags(fake_requests):
    fake_requests.response = FakeResponse(stream_lines=["data: a"])

    list(
        api_utils.get_api_stream_response(
            "q", None, "m", collections=["x"], expand_query=True, rerank=True
        )
    )

    _, _, kwargs = fake_requests.calls[0]
    assert kwargs["json"] == {
        "question": "q",
        "model": "m",
        "collections": ["x"],
        "expand_query": True,
        "rerank": True,
    }


def test_get_api_stream_response_includes_file_and_hybrid_flags(fake_requests):
    fake_requests.response = FakeResponse(stream_lines=["data: a"])

    list(api_utils.get_api_stream_response("q", None, "m", file_ids=[3, 7], use_hybrid=True))

    _, _, kwargs = fake_requests.calls[0]
    assert kwargs["json"]["file_ids"] == [3, 7]
    assert kwargs["json"]["use_hybrid"] is True


def test_get_api_stream_response_error_returns_none(fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=503, payload={"detail": "unavailable"})

    result = api_utils.get_api_stream_response("q", None, "gpt-4o-mini")

    assert result is None
    assert fake_st.errors == ["API stream request failed. Status 503: unavailable"]


def test_get_api_stream_response_network_error_returns_none(monkeypatch, fake_st):
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    result = api_utils.get_api_stream_response("q", None, "gpt-4o-mini")

    assert result is None
    assert "network down" in fake_st.errors[0]


def test_parse_sse_line_data_frame():
    assert api_utils.parse_sse_line("data: hello") == ("message", "hello")


def test_parse_sse_line_event_frame():
    assert api_utils.parse_sse_line("event: sources") == ("sources", None)


def test_parse_sse_line_ignores_blank_and_non_sse_lines():
    assert api_utils.parse_sse_line("") == (None, None)
    assert api_utils.parse_sse_line("random text") == (None, None)
    assert api_utils.parse_sse_line(None) == (None, None)


def test_upload_document_success(fake_requests):
    upload = type("File", (), {"name": "a.pdf", "type": "application/pdf"})()
    fake_requests.response = FakeResponse(payload={"file_id": "abc"})

    result = api_utils.upload_document(upload, "rentals")

    assert result == {"file_id": "abc"}
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/upload-doc")


def test_upload_documents_success(fake_requests):
    fake_requests.response = FakeResponse(payload={"uploaded": 2, "failed": 0})
    files = [type("File", (), {"name": f"f{i}.pdf", "type": "application/pdf"})() for i in range(2)]

    result = api_utils.upload_documents(files, "rentals")

    assert result == {"uploaded": 2, "failed": 0}
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/upload-docs")
    assert kwargs["params"] == {"collection": "rentals"}
    assert len(kwargs["files"]) == len(files)


def test_list_collections_returns_json(fake_requests):
    fake_requests.response = FakeResponse(payload=["default", "rentals"])

    assert api_utils.list_collections() == ["default", "rentals"]


def test_list_collections_error_returns_empty(fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "x"})
    assert api_utils.list_collections() == []
    assert fake_st.errors


def test_list_collections_network_error_returns_empty(monkeypatch, fake_st):
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_collections() == []


def test_get_collections_details_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_payload = [
        {
            "collection": "default",
            "document_count": 3,
            "chunk_count": 9,
            "file_formats": {"pdf": 3},
            "earliest_upload": "2026-09-01 00:00:00",
            "latest_upload": "2026-09-02 00:00:00",
        }
    ]
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.get_collections_details()
    assert result == fake_payload
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/collections/details")

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "fail"})
    assert api_utils.get_collections_details() == []

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_collections_details() == []


def test_rename_collection_success(fake_requests):
    fake_requests.response = FakeResponse(payload={"collection": "new"})

    result = api_utils.rename_collection("old", "new")

    assert result == {"collection": "new"}
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/collections/old")
    assert kwargs["json"] == {"collection": "new"}


def test_rename_collection_error_returns_none(fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "nope"})
    assert api_utils.rename_collection("old", "new") is None
    assert fake_st.errors


def test_delete_collection_success(fake_requests):
    fake_requests.response = FakeResponse(payload={"deleted": True})

    result = api_utils.delete_collection("rentals")

    assert result == {"deleted": True}
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/collections/rentals")


def test_list_documents_without_collection_param(fake_requests):
    fake_requests.response = FakeResponse(payload=[])

    api_utils.list_documents()

    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/list-docs")
    assert kwargs.get("params") is None


def test_list_documents_with_collection_param(fake_requests):
    fake_requests.response = FakeResponse(payload=[])

    api_utils.list_documents("rentals")

    _, url, kwargs = fake_requests.calls[0]
    assert kwargs["params"] == {"collection": "rentals"}


def test_list_documents_error_returns_empty(fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.list_documents() == []
    assert fake_st.errors


def test_list_sessions_success(fake_requests):
    fake_requests.response = FakeResponse(payload=[{"session_id": "s1"}])
    assert api_utils.list_sessions() == [{"session_id": "s1"}]


def test_delete_session_success(fake_requests):
    fake_requests.response = FakeResponse(payload={"deleted": True})
    result = api_utils.delete_session("s1")
    assert result == {"deleted": True}
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/sessions/s1")


def test_list_sessions_with_filters(fake_requests):
    fake_requests.response = FakeResponse(payload=[{"session_id": "s1", "status": "resolved"}])
    result = api_utils.list_sessions(status="resolved", tag="urgent")
    assert result == [{"session_id": "s1", "status": "resolved"}]
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sessions")
    assert kwargs["params"] == {"status": "resolved", "tag": "urgent"}


def test_rename_session_success(fake_requests):
    fake_requests.response = FakeResponse(payload={"label": "Jean"})
    result = api_utils.rename_session("s1", "Jean")
    assert result == {"label": "Jean"}
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sessions/s1")
    assert kwargs["json"] == {"label": "Jean"}


def test_update_session_success(fake_requests):
    fake_requests.response = FakeResponse(payload={"session_id": "s1", "status": "resolved"})
    result = api_utils.update_session("s1", status="resolved", tags=["billing", "urgent"])
    assert result == {"session_id": "s1", "status": "resolved"}
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sessions/s1")
    assert kwargs["json"] == {"status": "resolved", "tags": ["billing", "urgent"]}


def test_update_session_error(fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "failed"})
    result = api_utils.update_session("s1", status="bad")
    assert result is None
    assert fake_st.errors


def test_export_session_returns_text_not_json(fake_requests):
    fake_requests.response = FakeResponse(text="# Convo")
    result = api_utils.export_session("s1")
    assert result == "# Convo"


def test_export_session_error_returns_none(fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "no"})
    assert api_utils.export_session("s1") is None
    assert fake_st.errors


def test_export_session_passes_format(fake_requests):
    fake_requests.response = FakeResponse(text='{"session_id": "s1"}')
    result = api_utils.export_session("s1", format="json")
    assert result == '{"session_id": "s1"}'
    _, _, kwargs = fake_requests.calls[0]
    assert kwargs["params"] == {"format": "json"}


def test_submit_feedback_success(fake_requests):
    fake_requests.response = FakeResponse(payload={"feedback_id": 7})
    result = api_utils.submit_feedback("s1", 1)
    assert result == {"feedback_id": 7}
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/feedback")
    assert kwargs["json"] == {"session_id": "s1", "rating": 1}


def test_get_session_history_success(fake_requests):
    fake_requests.response = FakeResponse(payload=[{"role": "human", "content": "hi"}])
    result = api_utils.get_session_history("s1")
    assert result == [{"role": "human", "content": "hi"}]


def test_delete_document_success(fake_requests):
    fake_requests.response = FakeResponse(payload={"deleted": True})
    result = api_utils.delete_document("doc-1")
    assert result == {"deleted": True}
    method, url, kwargs = fake_requests.calls[0]
    assert method == "post"
    assert url.endswith("/delete-doc")
    assert kwargs["json"] == {"file_id": "doc-1"}


@pytest.mark.parametrize(
    "status,patch_fn",
    [
        (200, "get_health"),
        (500, "get_health"),
        (200, "get_stats"),
        (500, "get_stats"),
        (200, "get_metrics"),
        (500, "get_metrics"),
        (200, "get_quota"),
        (500, "get_quota"),
    ],
)
def test_read_only_endpoints(fake_requests, status, patch_fn):
    ok = status == api_utils.HTTP_OK
    payload = {"ok": True} if ok else None
    fake_requests.response = FakeResponse(status_code=status, payload=payload)

    result = getattr(api_utils, patch_fn)()

    expected = {"ok": True} if ok else None
    assert result == expected


def test_upload_document_error_returns_none(fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=413, payload={"detail": "too big"})
    upload = type("File", (), {"name": "a.pdf", "type": "application/pdf"})()
    assert api_utils.upload_document(upload, "rentals") is None
    assert fake_st.errors
    assert "Status 413: too big" in fake_st.errors[0]


def test_upload_documents_error_and_network_error(fake_requests, fake_st, monkeypatch):
    files = [type("File", (), {"name": "a.pdf", "type": "application/pdf"})()]
    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "boom"})
    assert api_utils.upload_documents(files, "rentals") is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.upload_documents(files, "rentals") is None


def test_upload_document_network_error_returns_none(monkeypatch, fake_st):
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    upload = type("File", (), {"name": "a.pdf", "type": "application/pdf"})()
    assert api_utils.upload_document(upload, "rentals") is None
    assert fake_st.errors


@pytest.mark.parametrize(
    "call,args",
    [
        (api_utils.rename_collection, ("old", "new")),
        (api_utils.delete_collection, ("rentals",)),
        (api_utils.rename_session, ("s1", "Jean")),
        (api_utils.submit_feedback, ("s1", 1)),
        (api_utils.delete_document, ("doc-1",)),
    ],
)
def test_mutating_endpoint_http_error(fake_requests, fake_st, call, args):
    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "boom"})

    assert call(*args) is None
    assert fake_st.errors
    assert "Status 500: boom" in fake_st.errors[0]


@pytest.mark.parametrize(
    "call,args",
    [
        (api_utils.rename_collection, ("old", "new")),
        (api_utils.delete_collection, ("rentals",)),
        (api_utils.rename_session, ("s1", "Jean")),
        (api_utils.submit_feedback, ("s1", 1)),
        (api_utils.delete_document, ("doc-1",)),
        (api_utils.delete_session, ("s1",)),
    ],
)
def test_mutating_endpoint_network_error(monkeypatch, fake_st, call, args):
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert call(*args) is None
    assert fake_st.errors
    assert "network down" in fake_st.errors[0]


def test_listing_endpoints_network_error(monkeypatch, fake_st):
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    expected_none = [
        api_utils.get_session_history("s1"),
        api_utils.list_sessions(),
        api_utils.list_documents(),
        api_utils.list_collections(),
        api_utils.export_session("s1"),
    ]
    assert expected_none == [[], [], [], [], None]
    assert api_utils.upload_document(type("F", (), {"name": "a", "type": "text"})()) is None
    assert len(fake_st.errors) == len(expected_none) + 1


def test_listing_endpoints_http_error(fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "boom"})

    assert api_utils.list_sessions() == []
    assert api_utils.get_session_history("s1") == []
    assert api_utils.delete_session("s1") is None
    assert len(fake_st.errors) == len(("list_sessions", "get_session_history", "delete_session"))


def test_read_only_endpoints_return_none_on_network_error(monkeypatch):
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    for fn in ("get_health", "get_stats", "get_metrics", "get_quota"):
        assert getattr(api_utils, fn)() is None


def test_request_headers_without_api_key(monkeypatch):
    monkeypatch.setattr(api_utils.settings, "api_key", "")
    headers = api_utils._request_headers()
    assert headers == {"accept": "application/json", "Content-Type": "application/json"}
    assert "X-API-Key" not in headers


def test_request_headers_with_api_key_and_extras(monkeypatch):
    monkeypatch.setattr(api_utils.settings, "api_key", "secret-test-key")
    headers = api_utils._request_headers({"accept": "text/markdown", "Custom": "value"})
    assert headers["X-API-Key"] == "secret-test-key"
    assert headers["accept"] == "text/markdown"
    assert headers["Content-Type"] == "application/json"
    assert headers["Custom"] == "value"


def test_api_key_forwarded_in_client_requests(monkeypatch, fake_requests):
    monkeypatch.setattr(api_utils.settings, "api_key", "forward-me")
    fake_requests.response = FakeResponse(status_code=200, payload={"status": "ok"}, text="ok")

    fake_file = type("F", (), {"name": "doc.txt", "type": "text/plain"})()

    endpoints = [
        lambda: api_utils.get_api_response("q", "s1", "gpt-4o-mini"),
        lambda: api_utils.get_api_stream_response("q", "s1", "gpt-4o-mini"),
        lambda: api_utils.upload_documents([fake_file]),
        lambda: api_utils.upload_document(fake_file),
        api_utils.list_collections,
        lambda: api_utils.rename_collection("col", "new-col"),
        lambda: api_utils.delete_collection("col"),
        api_utils.list_documents,
        api_utils.list_sessions,
        lambda: api_utils.delete_session("s1"),
        lambda: api_utils.rename_session("s1", "lbl"),
        lambda: api_utils.export_session("s1"),
        lambda: api_utils.submit_feedback("s1", 1),
        lambda: api_utils.get_session_history("s1"),
        lambda: api_utils.delete_document("doc-1"),
        lambda: api_utils.get_document_details(1),
        lambda: api_utils.rechunk_document(1),
        lambda: api_utils.rechunk_collection("legal"),
        lambda: api_utils.get_collection_analytics("legal"),
        lambda: api_utils.delete_documents([1]),
        lambda: api_utils.search_sessions("test"),
        api_utils.get_stats,
        api_utils.get_quota,
    ]

    for call_fn in endpoints:
        fake_requests.calls.clear()
        call_fn()
        assert len(fake_requests.calls) == 1
        _, _, kwargs = fake_requests.calls[0]
        assert "headers" in kwargs
        assert kwargs["headers"].get("X-API-Key") == "forward-me"


def test_get_document_details_success_and_failure(monkeypatch, fake_requests, fake_st):
    file_id = 42
    fake_payload = {"id": file_id, "filename": "lease.pdf", "chunk_count": 1, "chunks": []}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.get_document_details(file_id)
    assert result == fake_payload

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.get_document_details(file_id) is None
    assert any("not found" in err.lower() or "failed" in err.lower() for err in fake_st.errors)

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_document_details(file_id) is None


def test_rechunk_document_success_and_failure(monkeypatch, fake_requests, fake_st):
    file_id = 42
    fake_payload = {
        "id": file_id,
        "filename": "lease.pdf",
        "chunk_count": 2,
        "chunking_strategy": "semantic",
        "chunk_size": 500,
        "chunk_overlap": 50,
        "chunks": [],
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.rechunk_document(
        file_id, chunking_strategy="semantic", chunk_size=500, chunk_overlap=50
    )
    assert result == fake_payload
    assert len(fake_requests.calls) == 1
    _, _, kwargs = fake_requests.calls[0]
    assert kwargs.get("json") == {
        "chunking_strategy": "semantic",
        "chunk_size": 500,
        "chunk_overlap": 50,
    }

    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "source not found"})
    assert api_utils.rechunk_document(file_id) is None
    assert any("failed" in err.lower() or "source" in err.lower() for err in fake_st.errors)

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.rechunk_document(file_id) is None


def test_rechunk_collection_success_and_failure(monkeypatch, fake_requests, fake_st):
    collection = "legal"
    fake_payload = {
        "collection": collection,
        "strategy": "semantic",
        "chunk_size": 500,
        "chunk_overlap": 50,
        "total_documents": 2,
        "rechunked_documents": 2,
        "skipped_documents": 0,
        "failed_documents": 0,
        "total_chunks_created": 8,
        "items": [],
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.rechunk_collection(
        collection, chunking_strategy="semantic", chunk_size=500, chunk_overlap=50
    )
    assert result == fake_payload
    expected_calls = 1
    assert len(fake_requests.calls) == expected_calls
    _, _, kwargs = fake_requests.calls[0]
    assert kwargs.get("json") == {
        "chunking_strategy": "semantic",
        "chunk_size": 500,
        "chunk_overlap": 50,
    }

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.rechunk_collection(collection) is None
    assert any("failed" in err.lower() or "not found" in err.lower() for err in fake_st.errors)

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.rechunk_collection(collection) is None


def test_get_collection_analytics_success_and_failure(monkeypatch, fake_requests, fake_st):
    collection = "legal"
    fake_payload = {
        "collection": collection,
        "total_documents": 2,
        "total_chunks": 10,
        "avg_chunk_length": 450.0,
        "min_chunk_length": 100,
        "max_chunk_length": 800,
        "median_chunk_length": 420.0,
        "strategy_distribution": {"recursive": 10},
        "length_histogram": {"200-500": 10},
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.get_collection_analytics(collection)
    assert result == fake_payload

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.get_collection_analytics(collection) is None
    assert any("failed" in err.lower() or "not found" in err.lower() for err in fake_st.errors)

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_collection_analytics(collection) is None


def test_delete_documents_success_and_failure(monkeypatch, fake_requests, fake_st):
    file_ids = [42, 43]
    fake_payload = {"deleted": 2, "failed": 0, "results": []}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.delete_documents(file_ids)
    assert result == fake_payload

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "error"})
    assert api_utils.delete_documents(file_ids) is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.delete_documents(file_ids) is None


def test_search_sessions_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_results = [{"session_id": "s1", "match_count": 1}]
    fake_requests.response = FakeResponse(
        status_code=200, payload={"query": "test", "results": fake_results}
    )
    assert api_utils.search_sessions("test") == fake_results

    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "empty"})
    assert api_utils.search_sessions("test") == []

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.search_sessions("test") == []


def test_get_config_success_and_failure(monkeypatch, fake_requests):
    fake_payload = {"app_name": "Test App", "default_model": "gpt-4o-mini"}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    assert api_utils.get_config() == fake_payload

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "error"})
    assert api_utils.get_config() is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_config() is None


def test_delete_sessions_success_and_failure(monkeypatch, fake_requests, fake_st):
    session_ids = ["s1", "s2"]
    fake_payload = {"deleted": 2, "failed": 0, "results": []}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.delete_sessions(session_ids)
    assert result == fake_payload

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "error"})
    assert api_utils.delete_sessions(session_ids) is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.delete_sessions(session_ids) is None


def test_submit_feedback_with_comment_passes_payload(fake_requests):
    fake_requests.response = FakeResponse(payload={"feedback_id": 9})
    result = api_utils.submit_feedback("s1", -1, comment="Needs improvement")
    assert result == {"feedback_id": 9}
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/feedback")
    assert kwargs["json"] == {
        "session_id": "s1",
        "rating": -1,
        "comment": "Needs improvement",
    }


def test_list_feedback_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_payload = {"items": [{"id": 1}], "total": 1, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.list_feedback(rating=1, session_id="s1")
    assert result == fake_payload
    _, _, kwargs = fake_requests.calls[0]
    assert kwargs["params"] == {
        "limit": 50,
        "offset": 0,
        "rating": 1,
        "session_id": "s1",
    }

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "error"})
    assert api_utils.list_feedback() is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_feedback() is None


def test_get_session_feedback_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_payload = [{"id": 1, "session_id": "s1", "rating": 1}]
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.get_session_feedback("s1")
    assert result == fake_payload

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.get_session_feedback("s1") is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_session_feedback("s1") is None


def test_get_feedback_analytics_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_payload = {
        "total_feedback": 5,
        "positive_feedback": 4,
        "negative_feedback": 1,
        "satisfaction_rate": 80.0,
        "total_comments": 2,
        "comment_rate": 40.0,
        "recent_comments": [],
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.get_feedback_analytics(recent_comments_limit=5)
    assert result == fake_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/feedback/analytics")
    assert kwargs["params"] == {"recent_comments_limit": 5}

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "error"})
    assert api_utils.get_feedback_analytics() is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_feedback_analytics() is None


def test_update_session_with_summary_and_resolution_notes(fake_requests):
    fake_payload = {
        "session_id": "s1",
        "status": "resolved",
        "summary": "Resolved billing issue.",
        "resolution_notes": "Applied credit.",
    }
    fake_requests.response = FakeResponse(payload=fake_payload)
    result = api_utils.update_session(
        "s1",
        status="resolved",
        summary="Resolved billing issue.",
        resolution_notes="Applied credit.",
    )
    assert result == fake_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sessions/s1")
    assert kwargs["json"]["summary"] == "Resolved billing issue."
    assert kwargs["json"]["resolution_notes"] == "Applied credit."


def test_summarize_session_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_payload = {
        "session_id": "s1",
        "summary": "Summary text",
        "key_points": ["Point 1"],
        "sentiment": "positive",
        "suggested_tags": ["tag1"],
        "saved": True,
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.summarize_session("s1", model="gpt-4o-mini", save_summary=True)
    assert result == fake_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sessions/s1/summarize")
    assert kwargs["json"] == {"model": "gpt-4o-mini", "save_summary": True}

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.summarize_session("s1") is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.summarize_session("s1") is None


def test_get_support_triage_analytics_success_and_failure(monkeypatch, fake_requests, fake_st):
    expected_total = 8
    fake_payload = {
        "total_sessions": expected_total,
        "active_count": 3,
        "resolved_count": 4,
        "escalated_count": 1,
        "closed_count": 0,
        "resolution_rate": 50.0,
        "escalation_rate": 12.5,
        "avg_turns_per_session": 3.0,
        "top_tags": [{"tag": "lease", "count": 4}],
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)
    result = api_utils.get_support_triage_analytics()
    assert result == fake_payload
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/sessions/triage-analytics")

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "server error"})
    assert api_utils.get_support_triage_analytics() is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_support_triage_analytics() is None


def test_list_webhooks_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_list = [{"id": 1, "url": "https://example.com/alerts"}]
    fake_requests.response = FakeResponse(status_code=200, payload=fake_list)

    res = api_utils.list_webhooks(active_only=True, event="session.escalated")
    assert res == fake_list
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/webhooks")
    assert kwargs["params"] == {"active_only": True, "event": "session.escalated"}

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "fail"})
    assert api_utils.list_webhooks() == []
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_webhooks() == []


def test_create_webhook_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_created = {"id": 1, "url": "https://example.com/hook", "events": "*"}
    fake_requests.response = FakeResponse(status_code=201, payload=fake_created)

    res = api_utils.create_webhook(url="https://example.com/hook", secret="whsec_123")
    assert res == fake_created
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/webhooks")
    assert kwargs["json"]["url"] == "https://example.com/hook"
    assert kwargs["json"]["secret"] == "whsec_123"

    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "bad url"})
    assert api_utils.create_webhook(url="invalid") is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.create_webhook(url="https://example.com/hook") is None


def test_update_webhook_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_updated = {"id": 1, "url": "https://example.com/hook2"}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_updated)

    res = api_utils.update_webhook(
        webhook_id=1,
        url="https://example.com/hook2",
        reset_failures=True,
    )
    assert res == fake_updated
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/webhooks/1")
    assert kwargs["json"]["url"] == "https://example.com/hook2"
    assert kwargs["json"]["reset_failures"] is True

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "missing"})
    assert api_utils.update_webhook(webhook_id=999) is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.update_webhook(webhook_id=1) is None


def test_delete_webhook_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_requests.response = FakeResponse(status_code=200, payload={"message": "deleted"})
    assert api_utils.delete_webhook(1) is True
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/webhooks/1")

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "missing"})
    assert api_utils.delete_webhook(999) is False
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.delete_webhook(1) is False


def test_ping_webhook_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_ping = {"webhook_id": 1, "success": True}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_ping)

    res = api_utils.ping_webhook(1)
    assert res == fake_ping
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/webhooks/1/ping")

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "missing"})
    assert api_utils.ping_webhook(999) is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.ping_webhook(1) is None


def test_list_webhook_deliveries_success_and_failure(monkeypatch, fake_requests, fake_st):
    fake_logs = {"items": [{"id": 1, "success": True}], "total": 1}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_logs)

    res = api_utils.list_webhook_deliveries(webhook_id=1, limit=10, offset=0)
    assert res == fake_logs
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/webhooks/deliveries")
    assert kwargs["params"] == {"webhook_id": 1, "limit": 10, "offset": 0}

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "error"})
    assert api_utils.list_webhook_deliveries() == {"items": [], "total": 0}
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_webhook_deliveries() == {"items": [], "total": 0}


def test_create_macro_success_and_failure(monkeypatch, fake_requests, fake_st):
    target_id = 1
    created = {"id": target_id, "title": "Test Macro", "shortcut": "/test"}
    fake_requests.response = FakeResponse(status_code=201, payload=created)

    res = api_utils.create_macro(
        title="Test Macro",
        shortcut="/test",
        category="General",
        content="Hello {name}",
        tags=["faq"],
        status_action="resolved",
    )
    assert res == created
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/macros")
    assert kwargs["json"]["shortcut"] == "/test"

    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "Shortcut exists"})
    assert api_utils.create_macro("T", "/test", "G", "C") is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.create_macro("T", "/test", "G", "C") is None


def test_list_macros_success_and_failure(monkeypatch, fake_requests, fake_st):
    target_id = 1
    macro_list = [{"id": target_id, "title": "Test"}]
    fake_requests.response = FakeResponse(status_code=200, payload=macro_list)

    res = api_utils.list_macros(category="General", tag="faq", search="test")
    assert res == macro_list
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/macros")
    assert kwargs["params"] == {"category": "General", "tag": "faq", "search": "test"}

    # Fallback for non-list payload
    fake_requests.response = FakeResponse(status_code=200, payload={"not": "a list"})
    assert api_utils.list_macros() == []

    # API error
    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "fail"})
    assert api_utils.list_macros() == []
    assert fake_st.errors

    # Network error
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_macros() == []


def test_list_macro_categories_success_and_failure(monkeypatch, fake_requests, fake_st):
    categories = ["General", "Maintenance", "Billing"]
    fake_requests.response = FakeResponse(status_code=200, payload={"categories": categories})

    res = api_utils.list_macro_categories()
    assert res == categories
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/macros/categories")

    # Non-dict payload fallback
    fake_requests.response = FakeResponse(status_code=200, payload=["raw", "list"])
    assert api_utils.list_macro_categories() == []

    # API error
    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "fail"})
    assert api_utils.list_macro_categories() == []
    assert fake_st.errors

    # Network error
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_macro_categories() == []


def test_get_macro_success_and_failure(monkeypatch, fake_requests, fake_st):
    target_id = 1
    macro_data = {"id": target_id, "title": "Sample"}
    fake_requests.response = FakeResponse(status_code=200, payload=macro_data)

    res = api_utils.get_macro(target_id)
    assert res == macro_data
    _, url, _ = fake_requests.calls[0]
    assert url.endswith(f"/macros/{target_id}")

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.get_macro(target_id) is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_macro(target_id) is None


def test_update_macro_success_and_failure(monkeypatch, fake_requests, fake_st):
    target_id = 1
    updated = {"id": target_id, "title": "Updated Title"}
    fake_requests.response = FakeResponse(status_code=200, payload=updated)

    res = api_utils.update_macro(
        macro_id=target_id,
        title="Updated Title",
        shortcut="/updated",
        category="Ops",
        content="New content",
        tags=["new"],
        status_action="escalated",
    )
    assert res == updated
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith(f"/macros/{target_id}")
    assert kwargs["json"]["title"] == "Updated Title"

    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "bad request"})
    assert api_utils.update_macro(macro_id=target_id) is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.update_macro(macro_id=target_id) is None


def test_delete_macro_success_and_failure(monkeypatch, fake_requests, fake_st):
    target_id = 1
    fake_requests.response = FakeResponse(status_code=200, payload={"message": "deleted"})
    assert api_utils.delete_macro(target_id) is True
    _, url, _ = fake_requests.calls[0]
    assert url.endswith(f"/macros/{target_id}")

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.delete_macro(target_id) is False
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.delete_macro(target_id) is False


def test_render_macro_success_and_failure(monkeypatch, fake_requests, fake_st):
    target_id = 1
    rendered_payload = {
        "macro_id": target_id,
        "rendered_content": "Hello Alice",
        "unresolved_variables": [],
        "status_action": None,
    }
    fake_requests.response = FakeResponse(status_code=200, payload=rendered_payload)

    res = api_utils.render_macro(
        macro_id=target_id,
        variables={"name": "Alice"},
        fallback_defaults=True,
    )
    assert res == rendered_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith(f"/macros/{target_id}/render")
    assert kwargs["json"]["variables"] == {"name": "Alice"}

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.render_macro(target_id) is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.render_macro(target_id) is None


def test_apply_macro_to_session_success_and_failure(monkeypatch, fake_requests, fake_st):
    target_id = 1
    apply_payload = {
        "session_id": "sess-abc",
        "macro_id": target_id,
        "macro_title": "Resolve Ticket",
        "rendered_content": "Issue resolved.",
        "applied_status": "resolved",
        "applied_tags": ["resolved"],
        "unresolved_variables": [],
        "created_at": "2026-10-01T00:00:00Z",
    }
    fake_requests.response = FakeResponse(status_code=200, payload=apply_payload)

    res = api_utils.apply_macro_to_session(
        session_id="sess-abc",
        macro_id=target_id,
        variables={"customer_name": "Bob"},
        update_status=True,
        append_tags=True,
    )
    assert res == apply_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sessions/sess-abc/apply-macro")
    assert kwargs["json"]["macro_id"] == target_id
    assert kwargs["json"]["variables"] == {"customer_name": "Bob"}

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.apply_macro_to_session(session_id="sess-abc", macro_id=target_id) is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.apply_macro_to_session(session_id="sess-abc", macro_id=target_id) is None


def test_suggest_macros(fake_requests, fake_st, monkeypatch):
    suggest_payload = {
        "query": "leak in unit 4",
        "detected_intent": "maintenance_emergency",
        "intent_confidence": 0.9,
        "extracted_variables": {"unit_id": "Unit 4"},
        "suggestions": [],
        "total_matches": 0,
    }
    fake_requests.response = FakeResponse(status_code=200, payload=suggest_payload)

    res = api_utils.suggest_macros(
        query="leak in unit 4",
        session_id="sess-xyz",
        category="Maintenance",
        top_k=5,
        min_score=0.4,
    )
    assert res == suggest_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/macros/suggest")
    assert kwargs["json"]["query"] == "leak in unit 4"
    assert kwargs["json"]["session_id"] == "sess-xyz"
    assert kwargs["json"]["category"] == "Maintenance"

    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "bad request"})
    assert api_utils.suggest_macros("query") is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.suggest_macros("query") is None


def test_get_session_macro_suggestions(fake_requests, fake_st, monkeypatch):
    sess_payload = {
        "session_id": "sess-xyz",
        "latest_query": "water leaking",
        "detected_intent": "maintenance_emergency",
        "extracted_variables": {"session_id": "sess-xyz"},
        "suggestions": [],
        "total_matches": 0,
    }
    fake_requests.response = FakeResponse(status_code=200, payload=sess_payload)

    res = api_utils.get_session_macro_suggestions(
        session_id="sess-xyz",
        top_k=4,
        min_score=0.35,
        category="Maintenance",
    )
    assert res == sess_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sessions/sess-xyz/macro-suggestions")
    assert kwargs["params"]["category"] == "Maintenance"

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.get_session_macro_suggestions("sess-missing") is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_session_macro_suggestions("sess-missing") is None


def test_list_sla_policies(fake_requests, fake_st, monkeypatch):
    fake_items = [{"id": 1, "name": "Emergency", "priority": "urgent"}]
    fake_requests.response = FakeResponse(
        status_code=200, payload={"items": fake_items, "total": 1}
    )

    res = api_utils.list_sla_policies(priority="urgent", active_only=True)
    expected_count = 1
    assert len(res) == expected_count
    assert res[0]["name"] == "Emergency"
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sla/policies")
    assert kwargs["params"]["priority"] == "urgent"
    assert kwargs["params"]["active_only"] is True

    # 400 failure
    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "bad request"})
    assert api_utils.list_sla_policies() == []
    assert fake_st.errors

    # Network failure
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_sla_policies() == []


def test_create_sla_policy(fake_requests, fake_st, monkeypatch):
    fake_payload = {
        "id": 1,
        "name": "Emergency",
        "priority": "urgent",
        "category": "maintenance",
        "response_time_minutes": 15,
        "resolution_time_minutes": 120,
        "is_active": True,
    }
    fake_requests.response = FakeResponse(status_code=201, payload=fake_payload)

    res = api_utils.create_sla_policy(
        name="Emergency",
        priority="urgent",
        category="maintenance",
        response_time_minutes=15,
        resolution_time_minutes=120,
    )
    assert res == fake_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sla/policies")
    assert kwargs["json"]["priority"] == "urgent"

    # 422 failure
    fake_requests.response = FakeResponse(status_code=422, payload={"detail": "invalid parameters"})
    assert (
        api_utils.create_sla_policy(
            name="Emergency",
            priority="urgent",
        )
        is None
    )
    assert fake_st.errors

    # Network failure
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert (
        api_utils.create_sla_policy(
            name="Emergency",
            priority="urgent",
        )
        is None
    )


def test_get_and_delete_sla_policy(fake_requests, fake_st, monkeypatch):
    fake_payload = {"id": 1, "name": "Emergency", "priority": "urgent"}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)

    # Get
    res = api_utils.get_sla_policy(1)
    assert res == fake_payload
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/sla/policies/1")

    # Get 404
    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.get_sla_policy(999) is None
    assert fake_st.errors

    # Get Boom
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_sla_policy(1) is None

    # Reset transport for delete
    fake_requests.calls.clear()
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    fake_requests.response = FakeResponse(status_code=200, payload={"message": "deleted"})
    assert api_utils.delete_sla_policy(1) is True

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.delete_sla_policy(999) is False

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.delete_sla_policy(1) is False


def test_update_sla_policy(fake_requests, fake_st, monkeypatch):
    fake_payload = {"id": 1, "name": "Updated Emergency", "priority": "urgent"}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)

    res = api_utils.update_sla_policy(1, name="Updated Emergency", response_time_minutes=20)
    assert res == fake_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sla/policies/1")
    expected_resp = 20
    assert kwargs["json"]["response_time_minutes"] == expected_resp

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.update_sla_policy(999, name="Test") is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.update_sla_policy(1, name="Test") is None


def test_get_session_sla_status(fake_requests, fake_st, monkeypatch):
    fake_payload = {
        "session_id": "sess-1",
        "priority": "urgent",
        "breach_status": "healthy",
        "minutes_to_response_deadline": 14.5,
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)

    res = api_utils.get_session_sla_status("sess-1")
    assert res == fake_payload
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/sessions/sess-1/sla")

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.get_session_sla_status("missing") is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_session_sla_status("sess-1") is None


def test_evaluate_sla_alerts(fake_requests, fake_st, monkeypatch):
    fake_payload = {
        "total_sessions_checked": 3,
        "alerts_triggered": 1,
        "alerts": [{"session_id": "sess-1", "event": "sla.breached"}],
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)

    res = api_utils.evaluate_sla_alerts(approaching_threshold_minutes=25)
    assert res == fake_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sla/evaluate-alerts")
    expected_thresh = 25
    assert kwargs["json"]["approaching_threshold_minutes"] == expected_thresh

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "error"})
    assert api_utils.evaluate_sla_alerts() is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.evaluate_sla_alerts() is None


def test_get_sla_compliance_analytics(fake_requests, fake_st, monkeypatch):
    fake_payload = {
        "total_tracked_sessions": 5,
        "compliance_rate": 80.0,
        "breached_sessions": 1,
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)

    res = api_utils.get_sla_compliance_analytics()
    assert res == fake_payload
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/sla/analytics")

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "error"})
    assert api_utils.get_sla_compliance_analytics() is None
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_sla_compliance_analytics() is None


def test_update_session_with_priority(fake_requests):
    fake_payload = {"session_id": "s1", "priority": "urgent"}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)

    res = api_utils.update_session("s1", priority="urgent")
    assert res == fake_payload
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sessions/s1")
    assert kwargs["json"]["priority"] == "urgent"


# =====================================================================
# Support Agents, Session Assignment & Business Hours Client Tests
# =====================================================================


def test_list_support_agents_client(fake_requests, fake_st, monkeypatch):
    fake_payload = {
        "items": [
            {
                "id": "agent_sarah",
                "name": "Sarah Connor",
                "email": "sarah@example.com",
                "tier": "tier_1",
                "department": "general_leasing",
                "is_active": True,
            }
        ],
        "total": 1,
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_payload)

    agents = api_utils.list_support_agents(tier="tier_1", active_only=True)
    assert len(agents) == 1
    assert agents[0]["id"] == "agent_sarah"
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/agents")
    assert kwargs["params"]["tier"] == "tier_1"

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "fail"})
    assert api_utils.list_support_agents() == []
    assert fake_st.errors

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_support_agents() == []


def test_create_and_get_support_agent_client(fake_requests, fake_st, monkeypatch):
    fake_agent = {
        "id": "agent_david",
        "name": "David Miller",
        "email": "david@example.com",
        "tier": "tier_1",
        "department": "maintenance",
        "is_active": True,
    }
    fake_requests.response = FakeResponse(status_code=201, payload=fake_agent)

    created = api_utils.create_support_agent(
        agent_id="agent_david",
        name="David Miller",
        email="david@example.com",
        tier="tier_1",
        department="maintenance",
        is_active=True,
    )
    assert created == fake_agent
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/agents")
    assert kwargs["json"]["id"] == "agent_david"

    # Get agent
    fake_requests.response = FakeResponse(status_code=200, payload=fake_agent)
    got = api_utils.get_support_agent("agent_david")
    assert got == fake_agent

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.get_support_agent("missing") is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_support_agent("err") is None


def test_update_and_delete_support_agent_client(fake_requests, fake_st, monkeypatch):
    fake_agent = {"id": "agent_sarah", "tier": "tier_2", "is_active": False}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_agent)

    updated = api_utils.update_support_agent("agent_sarah", tier="tier_2", is_active=False)
    assert updated == fake_agent
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/agents/agent_sarah")
    assert kwargs["json"]["tier"] == "tier_2"

    # Delete agent
    fake_requests.response = FakeResponse(status_code=200, payload={"message": "deleted"})
    assert api_utils.delete_support_agent("agent_sarah") is True

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "fail"})
    assert api_utils.delete_support_agent("agent_sarah") is False

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.delete_support_agent("agent_sarah") is False


def test_get_agent_workload_analytics_client(fake_requests, fake_st, monkeypatch):
    fake_workload = {
        "agents": [],
        "total_active_sessions": 2,
        "unassigned_active_sessions": 1,
        "tier_distribution": {"tier_1": 2},
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_workload)

    res = api_utils.get_agent_workload_analytics()
    assert res == fake_workload
    _, url, _ = fake_requests.calls[0]
    assert url.endswith("/agents/workload")

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "fail"})
    assert api_utils.get_agent_workload_analytics() is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_agent_workload_analytics() is None


def test_assign_and_auto_assign_session_client(fake_requests, fake_st, monkeypatch):
    fake_session = {
        "session_id": "sess-assign",
        "assigned_agent": "agent_sarah",
        "escalation_tier": "tier_1",
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_session)

    res_manual = api_utils.assign_session("sess-assign", agent_id="agent_sarah", tier="tier_1")
    assert res_manual == fake_session
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/sessions/sess-assign/assign")
    assert kwargs["json"]["agent_id"] == "agent_sarah"

    res_auto = api_utils.auto_assign_session("sess-assign", strategy="least_busy")
    assert res_auto == fake_session

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "fail"})
    assert api_utils.assign_session("s_err") is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.auto_assign_session("s_boom") is None


def test_get_session_assignment_history_and_business_hours_client(
    fake_requests, fake_st, monkeypatch
):
    fake_hist = {
        "session_id": "sess-h",
        "items": [{"id": 1, "session_id": "sess-h", "new_agent": "agent_sarah"}],
        "total": 1,
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_hist)

    items = api_utils.get_session_assignment_history("sess-h")
    assert len(items) == 1
    assert items[0]["new_agent"] == "agent_sarah"

    fake_biz = {
        "is_open": True,
        "current_time": "2026-10-12T10:00:00",
        "next_open_at": None,
        "timezone": "UTC",
        "schedule": {"monday": "09:00 - 18:00"},
        "day_name": "Monday",
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_biz)

    biz_status = api_utils.get_business_hours_status()
    assert biz_status == fake_biz

    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "fail"})
    assert api_utils.get_business_hours_status() is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_business_hours_status() is None


def test_submit_csat_feedback_client(fake_requests, fake_st, monkeypatch):
    fake_payload = {"message": "CSAT feedback recorded.", "feedback_id": 77}
    fake_requests.response = FakeResponse(status_code=201, payload=fake_payload)

    res = api_utils.submit_csat_feedback(
        session_id="sess-csat",
        score=5,
        resolution_satisfaction=4,
        agent_helpfulness=5,
        response_speed=5,
        comment="Superb!",
        assigned_agent="agent_alice",
        escalation_tier="tier_1",
    )
    assert res == fake_payload
    method, url, kwargs = fake_requests.calls[0]
    assert method == "post"
    assert url.endswith("/feedback/csat")
    assert kwargs["json"]["score"] == 5  # noqa: PLR2004
    assert kwargs["json"]["comment"] == "Superb!"

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.submit_csat_feedback("missing", score=5) is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.submit_csat_feedback("boom", score=5) is None


def test_feedback_review_queue_and_update_client(fake_requests, fake_st, monkeypatch):
    fake_queue = {
        "items": [{"id": 10, "session_id": "s-10", "score": 2}],
        "total": 1,
        "limit": 50,
        "offset": 0,
    }
    fake_requests.response = FakeResponse(status_code=200, payload=fake_queue)

    q_res = api_utils.list_feedback_review_queue(
        review_status="pending_review",
        assigned_agent="agent_bob",
        escalation_tier="tier_2",
        min_score=1,
        max_score=2,
    )
    assert q_res == fake_queue
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/feedback/queue")
    assert kwargs["params"]["review_status"] == "pending_review"
    assert kwargs["params"]["max_score"] == 2  # noqa: PLR2004

    fake_updated = {"id": 10, "review_status": "reviewed", "reviewed_by": "qa_lead"}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_updated)
    u_res = api_utils.update_feedback_review(
        10,
        review_status="reviewed",
        reviewer_notes="Done",
        reviewed_by="qa_lead",
    )
    assert u_res == fake_updated

    # Error branches
    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "bad"})
    assert api_utils.list_feedback_review_queue()["total"] == 0
    assert api_utils.update_feedback_review(10, "reviewed") is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_feedback_review_queue()["total"] == 0
    assert api_utils.update_feedback_review(10, "reviewed") is None


def test_csat_summary_and_scorecards_client(fake_requests, fake_st, monkeypatch):
    fake_sum = {"total_responses": 12, "avg_csat_score": 4.4}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_sum)
    assert api_utils.get_csat_summary() == fake_sum

    fake_cards = {"scorecards": [{"agent_id": "agent_alice"}], "total_agents": 1}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_cards)
    assert api_utils.get_agent_scorecards() == fake_cards

    # Error branches
    fake_requests.response = FakeResponse(status_code=500, payload={"detail": "err"})
    assert api_utils.get_csat_summary() is None
    assert api_utils.get_agent_scorecards()["total_agents"] == 0

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_csat_summary() is None
    assert api_utils.get_agent_scorecards()["total_agents"] == 0


def test_knowledge_gap_client_helpers(fake_requests, fake_st, monkeypatch):
    # 1. record_knowledge_gap
    fake_gap = {"id": 1, "query": "Elevator booking", "status": "open"}
    fake_requests.response = FakeResponse(status_code=201, payload=fake_gap)
    res = api_utils.record_knowledge_gap("Elevator booking", category="policy")
    assert res == fake_gap

    fake_requests.response = FakeResponse(status_code=400, payload={"detail": "bad"})
    assert api_utils.record_knowledge_gap("Elevator booking") is None

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.record_knowledge_gap("Elevator booking") is None
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    # 2. list_knowledge_gaps
    fake_gaps_resp = {"items": [fake_gap], "total": 1}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_gaps_resp)
    items, tot = api_utils.list_knowledge_gaps(status="open", category="policy", priority="high")
    assert len(items) == 1
    assert tot == 1

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.list_knowledge_gaps() == ([], 0)

    # 3. scan_knowledge_gaps
    fake_scan = {"scanned_sessions_count": 10, "gaps_created": 2}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_scan)
    assert api_utils.scan_knowledge_gaps(limit=20) == fake_scan

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.scan_knowledge_gaps() is None

    # 4. update_knowledge_gap & delete_knowledge_gap
    fake_updated = {**fake_gap, "status": "resolved"}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_updated)
    assert api_utils.update_knowledge_gap(1, status="resolved") == fake_updated

    fake_requests.response = FakeResponse(status_code=200, payload={"status": "deleted"})
    assert api_utils.delete_knowledge_gap(1) is True

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.update_knowledge_gap(1, status="resolved") is None
    assert api_utils.delete_knowledge_gap(1) is False


def test_knowledge_article_client_helpers(fake_requests, fake_st):
    # 1. create_knowledge_article & draft_article_from_session
    fake_art = {"id": 10, "title": "Elevator Guide", "status": "draft"}
    fake_requests.response = FakeResponse(status_code=201, payload=fake_art)
    assert api_utils.create_knowledge_article("Elevator Guide", "# Guide") == fake_art
    assert api_utils.draft_article_from_session("sess-1", author="agent_alice") == fake_art

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.create_knowledge_article("Elevator Guide", "# Guide") is None
    assert api_utils.draft_article_from_session("sess-1") is None

    # 2. list_knowledge_articles & get_knowledge_article
    fake_arts_resp = {"items": [fake_art], "total": 1}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_arts_resp)
    art_items, art_tot = api_utils.list_knowledge_articles(search="Elevator")
    assert len(art_items) == 1
    assert art_tot == 1

    fake_requests.response = FakeResponse(status_code=200, payload=fake_art)
    assert api_utils.get_knowledge_article(10) == fake_art

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.list_knowledge_articles() == ([], 0)
    assert api_utils.get_knowledge_article(10) is None

    # 3. update_knowledge_article & delete_knowledge_article
    fake_requests.response = FakeResponse(status_code=200, payload=fake_art)
    assert api_utils.update_knowledge_article(10, title="New Title") == fake_art
    assert api_utils.delete_knowledge_article(10) is True

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.update_knowledge_article(10, title="New Title") is None
    assert api_utils.delete_knowledge_article(10) is False

    # 4. publish_knowledge_article & get_knowledge_analytics
    fake_pub = {"article": fake_art, "file_id": 50, "linked_gap_resolved": True}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_pub)
    assert api_utils.publish_knowledge_article(10, collection="default") == fake_pub

    fake_an = {"total_gaps": 5, "gap_resolution_rate": 80.0}
    fake_requests.response = FakeResponse(status_code=200, payload=fake_an)
    assert api_utils.get_knowledge_analytics() == fake_an

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.publish_knowledge_article(10) is None
    assert api_utils.get_knowledge_analytics() is None


def test_property_unit_client_helpers(fake_requests, fake_st, monkeypatch):
    """Test unit CRUD client helpers."""
    # 1. list_units
    mock_units = {"items": [{"id": "unit_101", "unit_number": "101"}], "total": 1}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_units)
    res_list = api_utils.list_units(property_name="Sunset", search="101")
    assert res_list == mock_units

    # Error response
    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.list_units() is None

    # Exception
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_units() is None
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    # 2. get_unit
    mock_unit = {"unit": {"id": "unit_101", "unit_number": "101"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_unit)
    assert api_utils.get_unit("unit_101") == mock_unit

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_unit("unit_101") is None

    # 3. create_unit
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=mock_unit)
    assert api_utils.create_unit({"id": "unit_101"}) == mock_unit

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.create_unit({"id": "unit_101"}) is None

    # 4. update_unit
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_unit)
    assert api_utils.update_unit("unit_101", {"monthly_rent": 1500.0}) == mock_unit

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.update_unit("unit_101", {"monthly_rent": 1500.0}) is None

    # 5. delete_unit
    del_payload = {"status": "deleted"}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=del_payload)
    assert api_utils.delete_unit("unit_101") is True

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.delete_unit("unit_101") is False

    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.delete_unit("unit_101") is False


def test_tenant_and_session_linking_client_helpers(fake_requests, fake_st, monkeypatch):
    """Test tenant CRUD, session linking, and context client helpers."""
    # 1. list_tenants
    mock_tenants = {"items": [{"id": "tenant_1", "first_name": "Sarah"}], "total": 1}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_tenants)
    res_list = api_utils.list_tenants(unit_id="unit_101", status="active", search="Sarah")
    assert res_list == mock_tenants

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.list_tenants() is None

    # 2. get_tenant
    mock_tenant = {"tenant": {"id": "tenant_1", "first_name": "Sarah"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_tenant)
    assert api_utils.get_tenant("tenant_1") == mock_tenant

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_tenant("tenant_1") is None

    # 3. create_tenant
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=mock_tenant)
    assert api_utils.create_tenant({"id": "tenant_1"}) == mock_tenant

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.create_tenant({"id": "tenant_1"}) is None

    # 4. update_tenant
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_tenant)
    assert api_utils.update_tenant("tenant_1", {"notes": "VIP"}) == mock_tenant

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.update_tenant("tenant_1", {"notes": "VIP"}) is None

    # 5. delete_tenant
    fake_del_resp = {"status": "deleted"}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=fake_del_resp)
    assert api_utils.delete_tenant("tenant_1") is True

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.delete_tenant("tenant_1") is False

    # 6. link_session_tenant
    mock_link = {"session_id": "s1", "tenant_id": "tenant_1", "unit_id": "unit_101"}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_link)
    assert api_utils.link_session_tenant("s1", tenant_id="tenant_1") == mock_link

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.link_session_tenant("s1", tenant_id="invalid") is None

    # 7. get_session_tenant_context
    mock_ctx = {"session_id": "s1", "tenant": mock_tenant["tenant"], "unit": None}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_ctx)
    assert api_utils.get_session_tenant_context("s1") == mock_ctx

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.get_session_tenant_context("s1") is None

    # 8. get_tenant_support_history
    mock_hist = {"tenant": mock_tenant["tenant"], "total_sessions": 1, "sessions": []}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_hist)
    assert api_utils.get_tenant_support_history("tenant_1") == mock_hist

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_tenant_support_history("tenant_1") is None

    # BoomRequests check
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.get_tenant_support_history("tenant_1") is None


def test_work_order_list_and_metrics_helpers(fake_requests, fake_st, monkeypatch):
    """Test work orders list, metrics, and unit/tenant queries."""
    mock_wo = {
        "id": "wo_101",
        "unit_id": "unit_101",
        "title": "Leaking sink",
        "category": "plumbing",
        "priority": "medium",
        "status": "submitted",
    }
    mock_list = {"items": [mock_wo], "total": 1, "limit": 50, "offset": 0}
    mock_metrics = {
        "total_work_orders": 3,
        "open_work_orders": 2,
        "emergency_work_orders": 0,
        "by_status": {"submitted": 1},
    }

    # 1. list_work_orders
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_list)
    res_list = api_utils.list_work_orders(
        unit_id="unit_101",
        tenant_id="tenant_1",
        status="submitted",
        priority="medium",
        category="plumbing",
        search="sink",
    )
    assert res_list == mock_list
    _, _, kwargs = fake_requests.calls[0]
    assert kwargs["params"]["unit_id"] == "unit_101"
    assert kwargs["params"]["tenant_id"] == "tenant_1"
    assert kwargs["params"]["status"] == "submitted"
    assert kwargs["params"]["priority"] == "medium"
    assert kwargs["params"]["category"] == "plumbing"
    assert kwargs["params"]["search"] == "sink"

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.list_work_orders() is None
    assert fake_st.errors

    # 2. get_work_order
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"work_order": mock_wo}
    )
    assert api_utils.get_work_order("wo_101") == {"work_order": mock_wo}

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_work_order("wo_101") is None

    # 3. get_work_order_metrics
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_metrics)
    assert api_utils.get_work_order_metrics() == mock_metrics

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.get_work_order_metrics() is None

    # 4. get_unit_work_orders
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_list)
    assert api_utils.get_unit_work_orders("unit_101", open_only=True) == mock_list

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.get_unit_work_orders("unit_101") is None

    # 5. get_tenant_work_orders
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_list)
    assert api_utils.get_tenant_work_orders("tenant_1", open_only=True) == mock_list

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.get_tenant_work_orders("tenant_1") is None

    # 6. BoomRequests check
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_work_orders() is None
    assert api_utils.get_work_order("wo_101") is None
    assert api_utils.get_work_order_metrics() is None
    assert api_utils.get_unit_work_orders("unit_101") is None
    assert api_utils.get_tenant_work_orders("tenant_1") is None


def test_work_order_crud_and_session_helpers(fake_requests, monkeypatch):
    """Test create, update, delete, and session conversion helpers."""
    mock_wo = {
        "id": "wo_101",
        "unit_id": "unit_101",
        "title": "Leaking sink",
        "category": "plumbing",
        "priority": "medium",
        "status": "submitted",
    }

    # 1. create_work_order
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_CREATED, payload={"work_order": mock_wo}
    )
    assert api_utils.create_work_order(mock_wo) == {"work_order": mock_wo}

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.create_work_order(mock_wo) is None

    # 2. update_work_order
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"work_order": mock_wo}
    )
    assert api_utils.update_work_order("wo_101", {"status": "in_progress"}) == {
        "work_order": mock_wo
    }

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.update_work_order("wo_101", {"status": "in_progress"}) is None

    # 3. delete_work_order
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK)
    assert api_utils.delete_work_order("wo_101") is True

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.delete_work_order("wo_101") is False

    # 4. create_work_order_from_session
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_CREATED, payload={"work_order": mock_wo}
    )
    assert api_utils.create_work_order_from_session("sess_1", mock_wo) == {"work_order": mock_wo}

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.create_work_order_from_session("sess_1", mock_wo) is None

    # 5. BoomRequests check
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.create_work_order(mock_wo) is None
    assert api_utils.update_work_order("wo_101", {}) is None
    assert api_utils.delete_work_order("wo_101") is False
    assert api_utils.create_work_order_from_session("sess_1", {}) is None


def test_billing_api_utils_helpers(fake_requests, fake_st, monkeypatch):  # noqa: PLR0915
    """Test client helpers for billing transactions, ledger, and payment operations."""
    mock_tx = {
        "id": "tx_test_1",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "amount": 1450.0,
        "transaction_type": "rent",
        "status": "posted",
        "description": "October rent",
    }
    mock_list = {"items": [mock_tx], "total": 1, "limit": 50, "offset": 0}
    mock_metrics = {"total_transactions": 5, "total_billed": 5000.0, "total_collected": 3500.0}
    mock_ledger = {
        "tenant_id": "tenant_1",
        "current_balance": 0.0,
        "recent_transactions": [mock_tx],
    }
    mock_pay_resp = {"transaction": mock_tx, "amount_paid": 1450.0, "new_balance": 0.0}

    # 1. list_billing_transactions
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_list)
    res_list = api_utils.list_billing_transactions(
        tenant_id="tenant_1", unit_id="unit_101", transaction_type="rent", status="posted"
    )
    assert res_list == mock_list

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.list_billing_transactions() is None
    assert fake_st.errors

    # 2. get_billing_metrics
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_metrics)
    assert api_utils.get_billing_metrics() == mock_metrics

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.get_billing_metrics() is None

    # 3. get_billing_transaction
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"transaction": mock_tx}
    )
    assert api_utils.get_billing_transaction("tx_test_1") == {"transaction": mock_tx}

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_billing_transaction("tx_test_1") is None

    # 4. create_billing_transaction
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_CREATED, payload={"transaction": mock_tx}
    )
    assert api_utils.create_billing_transaction(mock_tx) == {"transaction": mock_tx}

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.create_billing_transaction(mock_tx) is None

    # 5. update_billing_transaction
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"transaction": mock_tx}
    )
    assert api_utils.update_billing_transaction("tx_test_1", {"status": "paid"}) == {
        "transaction": mock_tx
    }

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.update_billing_transaction("tx_test_1", {"status": "paid"}) is None

    # 6. delete_billing_transaction
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK)
    assert api_utils.delete_billing_transaction("tx_test_1") is True

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.delete_billing_transaction("tx_test_1") is False

    # 7. record_tenant_payment
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=mock_pay_resp)
    assert api_utils.record_tenant_payment("tenant_1", {"amount": 1450.0}) == mock_pay_resp

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.record_tenant_payment("tenant_1", {"amount": 1450.0}) is None

    # 8. get_tenant_ledger
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_ledger)
    assert api_utils.get_tenant_ledger("tenant_1") == mock_ledger

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_tenant_ledger("tenant_1") is None

    # 9. record_session_payment
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=mock_pay_resp)
    assert api_utils.record_session_payment("sess_1", {"amount": 1450.0}) == mock_pay_resp

    fake_requests.response = FakeResponse(status_code=400)
    assert api_utils.record_session_payment("sess_1", {"amount": 1450.0}) is None

    # 10. BoomRequests exception handling
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_billing_transactions() is None
    assert api_utils.get_billing_metrics() is None
    assert api_utils.get_billing_transaction("tx_1") is None
    assert api_utils.create_billing_transaction({}) is None
    assert api_utils.update_billing_transaction("tx_1", {}) is None
    assert api_utils.delete_billing_transaction("tx_1") is False
    assert api_utils.record_tenant_payment("tenant_1", {}) is None
    assert api_utils.get_tenant_ledger("tenant_1") is None
    assert api_utils.record_session_payment("sess_1", {}) is None


def test_lease_renewals_client_helpers(fake_requests, fake_st, monkeypatch):  # noqa: PLR0915
    """Test all lease renewal and document client API helpers in app/api_utils.py."""
    mock_lr = {
        "id": "lr_test_101",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "proposed_rent": 1650.0,
        "term_months": 12,
        "status": "offered",
    }
    mock_list_resp = {"items": [mock_lr], "total": 1, "limit": 50, "offset": 0}
    mock_metrics_resp = {"total_renewals": 3, "renewal_rate": 75.0}
    mock_pub_resp = {"renewal_id": "lr_test_101", "indexed_in_chroma": True}

    # 1. list_lease_renewals
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_list_resp)
    res = api_utils.list_lease_renewals(tenant_id="tenant_1", status="offered")
    assert res == mock_list_resp
    _, url, kwargs = fake_requests.calls[0]
    assert url.endswith("/lease-renewals")
    assert kwargs["params"]["tenant_id"] == "tenant_1"

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.list_lease_renewals() is None

    # 2. get_lease_renewal
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"renewal": mock_lr}
    )
    assert api_utils.get_lease_renewal("lr_test_101") == {"renewal": mock_lr}

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_lease_renewal("lr_missing") is None

    # 3. get_lease_renewal_metrics
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_metrics_resp)
    assert api_utils.get_lease_renewal_metrics() == mock_metrics_resp

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.get_lease_renewal_metrics() is None

    # 4. create_lease_renewal
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_CREATED, payload={"renewal": mock_lr}
    )
    assert api_utils.create_lease_renewal(mock_lr) == {"renewal": mock_lr}

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.create_lease_renewal(mock_lr) is None

    # 5. update_lease_renewal
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"renewal": mock_lr}
    )
    assert api_utils.update_lease_renewal("lr_test_101", {"status": "accepted"}) == {
        "renewal": mock_lr
    }

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.update_lease_renewal("lr_test_101", {"status": "accepted"}) is None

    # 6. delete_lease_renewal
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK)
    assert api_utils.delete_lease_renewal("lr_test_101") is True

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.delete_lease_renewal("lr_test_101") is False

    # 7. sign_lease_renewal
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"renewal": mock_lr}
    )
    assert api_utils.sign_lease_renewal("lr_test_101", {"signature_name": "Test Signer"}) == {
        "renewal": mock_lr
    }

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.sign_lease_renewal("lr_test_101", {"signature_name": "Test Signer"}) is None

    # 8. publish_lease_renewal_document
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_pub_resp)
    assert api_utils.publish_lease_renewal_document("lr_test_101", {}) == mock_pub_resp

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.publish_lease_renewal_document("lr_test_101", {}) is None

    # 9. create_session_lease_renewal
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_CREATED, payload={"renewal": mock_lr}
    )
    assert api_utils.create_session_lease_renewal("sess_101", mock_lr) == {"renewal": mock_lr}

    fake_requests.response = FakeResponse(status_code=400)
    assert api_utils.create_session_lease_renewal("sess_101", mock_lr) is None

    # 10. get_tenant_lease_renewals
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_list_resp)
    assert api_utils.get_tenant_lease_renewals("tenant_1") == mock_list_resp

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_tenant_lease_renewals("tenant_1") is None

    # 11. Exception handling via BoomRequests
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_lease_renewals() is None
    assert api_utils.get_lease_renewal("lr_1") is None
    assert api_utils.get_lease_renewal_metrics() is None
    assert api_utils.create_lease_renewal({}) is None
    assert api_utils.update_lease_renewal("lr_1", {}) is None
    assert api_utils.delete_lease_renewal("lr_1") is False
    assert api_utils.sign_lease_renewal("lr_1", {}) is None
    assert api_utils.publish_lease_renewal_document("lr_1", {}) is None
    assert api_utils.create_session_lease_renewal("sess_1", {}) is None
    assert api_utils.get_tenant_lease_renewals("tenant_1") is None


def test_inspection_api_utils_crud(fake_requests):
    mock_insp = {
        "inspection_id": "insp_test_101",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "inspection_type": "move_out",
        "status": "scheduled",
        "total_estimated_deductions": 0.0,
    }
    mock_list_resp = {"items": [mock_insp], "total": 1, "limit": 50, "offset": 0}

    # 1. create_inspection
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_CREATED, payload={"inspection": mock_insp}
    )
    assert api_utils.create_inspection(mock_insp) == {"inspection": mock_insp}
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "post"
    assert url.endswith("/inspections")
    assert kwargs["json"] == mock_insp

    fake_requests.response = FakeResponse(status_code=400)
    assert api_utils.create_inspection(mock_insp) is None

    # 2. list_inspections
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_list_resp)
    assert api_utils.list_inspections({"status": "scheduled", "empty": ""}) == mock_list_resp
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "get"
    assert url.endswith("/inspections")
    assert kwargs["params"] == {"status": "scheduled"}

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.list_inspections() is None

    # 3. get_inspection
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"inspection": mock_insp}
    )
    assert api_utils.get_inspection("insp_test_101") == {"inspection": mock_insp}
    method, url, _ = fake_requests.calls[-1]
    assert method == "get"
    assert url.endswith("/inspections/insp_test_101")

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_inspection("insp_test_101") is None

    # 4. update_inspection
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"inspection": mock_insp}
    )
    assert api_utils.update_inspection("insp_test_101", {"status": "in_progress"}) == {
        "inspection": mock_insp
    }
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "patch"
    assert url.endswith("/inspections/insp_test_101")
    assert kwargs["json"] == {"status": "in_progress"}

    fake_requests.response = FakeResponse(status_code=422)
    assert api_utils.update_inspection("insp_test_101", {"status": "in_progress"}) is None

    # 5. delete_inspection
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload={"ok": True})
    assert api_utils.delete_inspection("insp_test_101") is True
    method, url, _ = fake_requests.calls[-1]
    assert method == "delete"
    assert url.endswith("/inspections/insp_test_101")

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.delete_inspection("insp_test_101") is False


def test_inspection_api_utils_actions(fake_requests):
    mock_insp = {
        "inspection_id": "insp_test_101",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "inspection_type": "move_out",
        "status": "scheduled",
    }
    mock_pub_resp = {
        "status": "indexed",
        "inspection_id": "insp_test_101",
        "chunks_indexed": 3,
        "collection": "default",
    }

    # 6. complete_inspection
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"inspection": mock_insp}
    )
    assert api_utils.complete_inspection("insp_test_101") == {"inspection": mock_insp}
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "post"
    assert url.endswith("/inspections/insp_test_101/complete")
    assert kwargs["json"] == {}

    fake_requests.response = FakeResponse(status_code=400)
    assert api_utils.complete_inspection("insp_test_101", {"deposit_base": 1500.0}) is None

    # 7. convert_inspection_item_to_work_order
    mock_wo_resp = {"work_order": {"id": "wo_99", "title": "Fix lock"}, "item_id": "item_1"}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_wo_resp)
    assert (
        api_utils.convert_inspection_item_to_work_order("insp_test_101", {"item_id": "item_1"})
        == mock_wo_resp
    )
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "post"
    assert url.endswith("/inspections/insp_test_101/convert-to-work-order")
    assert kwargs["json"] == {"item_id": "item_1"}

    fake_requests.response = FakeResponse(status_code=404)
    assert (
        api_utils.convert_inspection_item_to_work_order("insp_test_101", {"item_id": "item_1"})
        is None
    )

    # 8. publish_inspection_document
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_pub_resp)
    assert api_utils.publish_inspection_document("insp_test_101") == mock_pub_resp
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "post"
    assert url.endswith("/inspections/insp_test_101/publish-document")
    assert kwargs["json"]["collection"] == "default"

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.publish_inspection_document("insp_test_101") is None

    # 9. create_session_inspection
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_CREATED, payload={"inspection": mock_insp}
    )
    assert api_utils.create_session_inspection("sess_101", mock_insp) == {"inspection": mock_insp}
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "post"
    assert url.endswith("/sessions/sess_101/create-inspection")
    assert kwargs["json"] == mock_insp

    fake_requests.response = FakeResponse(status_code=400)
    assert api_utils.create_session_inspection("sess_101", mock_insp) is None


def test_inspection_api_utils_queries_and_errors(fake_requests, monkeypatch):
    mock_insp = {
        "inspection_id": "insp_test_101",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "inspection_type": "move_out",
        "status": "scheduled",
    }
    mock_list_resp = {"items": [mock_insp], "total": 1, "limit": 50, "offset": 0}
    mock_metrics = {
        "total_inspections": 10,
        "status_distribution": {"completed": 5, "scheduled": 3},
        "type_distribution": {"move_in": 6, "move_out": 4},
        "condition_distribution": {"good": 5},
        "deposit_accounting_summary": {
            "total_estimated_deductions": 450.0,
            "total_actual_deductions": 400.0,
            "total_refund_amounts": 1600.0,
            "average_turnover_deduction": 200.0,
        },
        "turnover_punchlist_summary": {
            "total_punchlist_items": 8,
            "total_converted_to_work_orders": 3,
            "pending_punchlist_actions": 5,
        },
    }

    # 10. get_tenant_inspections
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_list_resp)
    assert api_utils.get_tenant_inspections("tenant_1") == mock_list_resp
    method, url, _ = fake_requests.calls[-1]
    assert method == "get"
    assert url.endswith("/tenants/tenant_1/inspections")

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_tenant_inspections("tenant_1") is None

    # 11. get_unit_inspections
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_list_resp)
    assert api_utils.get_unit_inspections("unit_101") == mock_list_resp
    method, url, _ = fake_requests.calls[-1]
    assert method == "get"
    assert url.endswith("/units/unit_101/inspections")

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.get_unit_inspections("unit_101") is None

    # 12. get_inspection_metrics
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=mock_metrics)
    assert api_utils.get_inspection_metrics() == mock_metrics
    method, url, _ = fake_requests.calls[-1]
    assert method == "get"
    assert url.endswith("/inspections/metrics")

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.get_inspection_metrics() is None

    # 13. Exception handling via BoomRequests
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.create_inspection({}) is None
    assert api_utils.list_inspections() is None
    assert api_utils.get_inspection("insp_1") is None
    assert api_utils.update_inspection("insp_1", {}) is None
    assert api_utils.delete_inspection("insp_1") is False
    assert api_utils.complete_inspection("insp_1") is None
    assert api_utils.convert_inspection_item_to_work_order("insp_1", {}) is None
    assert api_utils.publish_inspection_document("insp_1") is None
    assert api_utils.create_session_inspection("sess_1", {}) is None
    assert api_utils.get_tenant_inspections("tenant_1") is None
    assert api_utils.get_unit_inspections("unit_1") is None
    assert api_utils.get_inspection_metrics() is None


def test_vendor_read_helpers(fake_requests, fake_st):
    listing = {"items": [{"id": "vnd_1"}], "total": 1, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=listing)
    assert api_utils.list_vendors(trade=" hvac ", status="active", search="cool") == listing
    method, url, kwargs = fake_requests.calls[0]
    assert method == "get"
    assert url.endswith("/vendors")
    assert kwargs["params"] == {
        "limit": 50,
        "offset": 0,
        "trade": "hvac",
        "status": "active",
        "search": "cool",
    }
    assert "headers" in kwargs

    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload={"vendor": {}})
    assert api_utils.get_vendor("vnd_1") == {"vendor": {}}
    assert fake_requests.calls[-1][1].endswith("/vendors/vnd_1")

    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload={"total": 2})
    assert api_utils.get_vendor_metrics() == {"total": 2}
    assert fake_requests.calls[-1][1].endswith("/vendors/metrics")

    fake_requests.response = FakeResponse(status_code=500)
    assert api_utils.get_vendor("vnd_1") is None
    assert fake_st.errors


def test_vendor_helpers_handle_network_errors(monkeypatch, fake_st):
    monkeypatch.setattr(api_utils, "requests", BoomRequests())
    assert api_utils.list_vendors() is None
    assert api_utils.get_vendor_metrics() is None
    assert any("network down" in str(e) for e in fake_st.errors)


def test_vendor_write_helpers(fake_requests, fake_st):
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_CREATED, payload={"vendor": {"id": "vnd_new"}}
    )
    assert api_utils.create_vendor({"name": "New"}) == {"vendor": {"id": "vnd_new"}}
    method, url, kwargs = fake_requests.calls[-1]
    assert (method, kwargs["json"]) == ("post", {"name": "New"})
    assert url.endswith("/vendors")

    # a 200 is not a successful create
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload={})
    assert api_utils.create_vendor({"name": "New"}) is None

    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload={"vendor": {}})
    assert api_utils.update_vendor("vnd_1", {"status": "inactive"}) == {"vendor": {}}
    method, url, kwargs = fake_requests.calls[-1]
    assert (method, kwargs["json"]) == ("patch", {"status": "inactive"})
    assert url.endswith("/vendors/vnd_1")

    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"status": "deleted"}
    )
    assert api_utils.delete_vendor("vnd_1") is True
    assert fake_requests.calls[-1][0] == "delete"

    fake_requests.response = FakeResponse(status_code=404)
    assert api_utils.delete_vendor("vnd_1") is False
    assert api_utils.update_vendor("vnd_1", {}) is None
    assert fake_st.errors


def test_vendor_dispatch_helpers(fake_requests, fake_st):
    dispatch = {"dispatch": {"id": "vdp_1"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=dispatch)
    assert api_utils.dispatch_vendor_to_work_order("wo_1", {"vendor_id": "vnd_1"}) == dispatch
    method, url, kwargs = fake_requests.calls[-1]
    assert (method, kwargs["json"]) == ("post", {"vendor_id": "vnd_1"})
    assert url.endswith("/work-orders/wo_1/dispatch-vendor")

    fake_requests.response = FakeResponse(status_code=409, payload={"detail": "dup"})
    assert api_utils.dispatch_vendor_to_work_order("wo_1", {"vendor_id": "vnd_1"}) is None
    assert fake_st.errors

    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=dispatch)
    assert api_utils.complete_vendor_dispatch("vdp_1", {"rating": 5}) == dispatch
    method, url, kwargs = fake_requests.calls[-1]
    assert (method, kwargs["json"]) == ("post", {"rating": 5})
    assert url.endswith("/vendor-dispatches/vdp_1/complete")

    listing = {"items": [], "total": 0, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=listing)
    assert api_utils.list_vendor_dispatches("vnd_1", status=" completed ") == listing
    _, url, kwargs = fake_requests.calls[-1]
    assert url.endswith("/vendors/vnd_1/dispatches")
    assert kwargs["params"] == {"limit": 50, "offset": 0, "status": "completed"}
    assert api_utils.list_vendor_dispatches("vnd_1") == listing
    assert "status" not in fake_requests.calls[-1][2]["params"]

    assert api_utils.list_work_order_dispatches("wo_1", status="dispatched") == listing
    _, url, kwargs = fake_requests.calls[-1]
    assert url.endswith("/work-orders/wo_1/dispatches")
    assert kwargs["params"] == {"limit": 50, "offset": 0, "status": "dispatched"}


def test_package_crud_helpers(fake_requests, fake_st):
    pkg_payload = {"package": {"id": "pkg_1", "carrier": "Amazon", "status": "delivered"}}

    # create_package_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=pkg_payload)
    assert api_utils.create_package_api({"tracking_number": "TBA1"}) == pkg_payload
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "post"
    assert url.endswith("/packages")
    assert kwargs["json"] == {"tracking_number": "TBA1"}

    # create_package_api failure
    fake_requests.response = FakeResponse(status_code=422, payload={"detail": "invalid"})
    assert api_utils.create_package_api({"tracking_number": ""}) is None
    assert fake_st.errors

    # list_packages_api
    list_payload = {"items": [pkg_payload["package"]], "total": 1, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_payload)
    res_list = api_utils.list_packages_api(
        carrier=" Amazon ", status=" delivered ", search=" query "
    )
    assert res_list == list_payload
    _, url, kwargs = fake_requests.calls[-1]
    assert url.endswith("/packages")
    assert kwargs["params"]["carrier"] == "Amazon"
    assert kwargs["params"]["status"] == "delivered"
    assert kwargs["params"]["search"] == "query"

    # get_package_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=pkg_payload)
    assert api_utils.get_package_api("pkg_1") == pkg_payload
    assert fake_requests.calls[-1][1].endswith("/packages/pkg_1")

    # update_package_api
    updated_payload = {"package": {"id": "pkg_1", "location": "Desk"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=updated_payload)
    assert api_utils.update_package_api("pkg_1", {"location": "Desk"}) == updated_payload
    assert fake_requests.calls[-1][0] == "patch"

    # delete_package_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload={"deleted": True})
    assert api_utils.delete_package_api("pkg_1") is True
    assert fake_requests.calls[-1][0] == "delete"

    fake_requests.response = FakeResponse(status_code=404, payload={"detail": "not found"})
    assert api_utils.delete_package_api("pkg_1") is False


def test_package_pickup_and_session_helpers(fake_requests, fake_st):
    pkg_payload = {"package": {"id": "pkg_1", "carrier": "Amazon", "status": "delivered"}}

    # pickup_package_api
    picked_payload = {"package": {"id": "pkg_1", "status": "picked_up"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=picked_payload)
    assert api_utils.pickup_package_api("pkg_1", "123456", "2026-10-30T10:00:00Z") == picked_payload
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "post"
    assert url.endswith("/packages/pkg_1/pickup")
    assert kwargs["json"] == {"pickup_pin": "123456", "picked_up_at": "2026-10-30T10:00:00Z"}

    # get_package_metrics_api
    metrics_payload = {"total_packages": 10, "delivered_packages": 4}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=metrics_payload)
    assert api_utils.get_package_metrics_api() == metrics_payload
    assert fake_requests.calls[-1][1].endswith("/packages/metrics")

    # list_tenant_packages_api
    list_payload = {"items": [pkg_payload["package"]], "total": 1, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_payload)
    assert api_utils.list_tenant_packages_api("tenant_1", pending_only=True) == list_payload
    assert fake_requests.calls[-1][1].endswith("/tenants/tenant_1/packages")
    assert fake_requests.calls[-1][2]["params"]["pending_only"] is True

    # session_intake_package_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=pkg_payload)
    assert api_utils.session_intake_package_api("sess_1", {"carrier": "FedEx"}) == pkg_payload
    assert fake_requests.calls[-1][1].endswith("/sessions/sess_1/intake-package")

    # Network exception handling in _package_call
    def raise_err(*args, **kwargs):
        raise api_utils.requests.RequestException("connection failed")

    orig_post = fake_requests.post
    fake_requests.post = raise_err
    try:
        assert api_utils.create_package_api({"carrier": "UPS"}) is None
        assert fake_st.errors
    finally:
        fake_requests.post = orig_post


def test_amenity_and_reservation_api_helpers():
    """Verify community amenity and reservation client API helpers."""
    fake_requests = FakeRequests(FakeResponse())
    fake_st = FakeStreamlit()
    api_utils.requests = fake_requests
    api_utils.st = fake_st

    # create_amenity_api
    am_payload = {"amenity": {"id": "am_1", "name": "Skyline Lounge"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=am_payload)
    assert api_utils.create_amenity_api({"name": "Skyline Lounge"}) == am_payload
    method, url, kwargs = fake_requests.calls[-1]
    assert method == "post"
    assert url.endswith("/amenities")
    assert kwargs["json"] == {"name": "Skyline Lounge"}

    # list_amenities_api
    list_ams_payload = {"items": [am_payload["amenity"]], "total": 1, "limit": 100, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_ams_payload)
    assert api_utils.list_amenities_api(category="rooftop", is_active=True) == list_ams_payload
    assert fake_requests.calls[-1][1].endswith("/amenities")
    assert fake_requests.calls[-1][2]["params"]["category"] == "rooftop"

    # get_amenity_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=am_payload)
    assert api_utils.get_amenity_api("am_1") == am_payload
    assert fake_requests.calls[-1][1].endswith("/amenities/am_1")

    # update_amenity_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=am_payload)
    assert api_utils.update_amenity_api("am_1", {"name": "Skyline Lounge VIP"}) == am_payload
    assert fake_requests.calls[-1][1].endswith("/amenities/am_1")

    # create_reservation_api
    res_payload = {"reservation": {"id": "res_1", "status": "confirmed"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=res_payload)
    assert api_utils.create_reservation_api({"amenity_id": "am_1"}) == res_payload
    assert fake_requests.calls[-1][1].endswith("/amenity-reservations")

    # list_reservations_api
    list_res_payload = {
        "items": [res_payload["reservation"]],
        "total": 1,
        "limit": 100,
        "offset": 0,
    }
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_res_payload)
    assert api_utils.list_reservations_api(tenant_id="tenant_1") == list_res_payload
    assert fake_requests.calls[-1][1].endswith("/amenity-reservations")

    # get_reservation_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=res_payload)
    assert api_utils.get_reservation_api("res_1") == res_payload
    assert fake_requests.calls[-1][1].endswith("/amenity-reservations/res_1")

    # update_reservation_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=res_payload)
    assert api_utils.update_reservation_api("res_1", {"status": "cancelled"}) == res_payload
    assert fake_requests.calls[-1][1].endswith("/amenity-reservations/res_1")

    # delete_reservation_api
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"status": "deleted"}
    )
    assert api_utils.delete_reservation_api("res_1") is True
    assert fake_requests.calls[-1][1].endswith("/amenity-reservations/res_1")

    # get_amenity_metrics_api
    metrics_payload = {"total_reservations": 10, "active_amenities_count": 5}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=metrics_payload)
    assert api_utils.get_amenity_metrics_api() == metrics_payload
    assert fake_requests.calls[-1][1].endswith("/amenity-reservations/metrics")

    # list_tenant_reservations_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_res_payload)
    assert api_utils.list_tenant_reservations_api("tenant_1") == list_res_payload
    assert fake_requests.calls[-1][1].endswith("/tenants/tenant_1/amenity-reservations")

    # session_create_reservation_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=res_payload)
    assert api_utils.session_create_reservation_api("sess_1", {"amenity_id": "am_1"}) == res_payload
    assert fake_requests.calls[-1][1].endswith("/sessions/sess_1/create-reservation")


def test_parking_spots_and_vehicles_api_utils(monkeypatch):
    """Verify spots and vehicles API client helpers."""
    fake_st = FakeStreamlit()
    fake_requests = FakeRequests(response=FakeResponse(status_code=200, payload={"status": "ok"}))
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    # 1. create_parking_spot_api
    spot_payload = {"spot": {"id": "spot_1", "spot_number": "P-101", "zone": "Garage"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=spot_payload)
    assert api_utils.create_parking_spot_api({"spot_number": "P-101"}) == spot_payload
    m, u, _ = fake_requests.calls[-1]
    assert m == "post"
    assert u.endswith("/parking/spots")

    # 2. list_parking_spots_api
    list_spots_payload = {"items": [spot_payload["spot"]], "total": 1, "limit": 100, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_spots_payload)
    assert api_utils.list_parking_spots_api(zone="Garage", status="vacant") == list_spots_payload
    assert fake_requests.calls[-1][1].endswith("/parking/spots")
    assert fake_requests.calls[-1][2]["params"]["zone"] == "Garage"

    # 3. get_parking_spot_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=spot_payload)
    assert api_utils.get_parking_spot_api("spot_1") == spot_payload
    assert fake_requests.calls[-1][1].endswith("/parking/spots/spot_1")

    # 4. update_parking_spot_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=spot_payload)
    assert api_utils.update_parking_spot_api("spot_1", {"status": "assigned"}) == spot_payload
    assert fake_requests.calls[-1][1].endswith("/parking/spots/spot_1")

    # 5. register_vehicle_api
    veh_payload = {"vehicle": {"id": "veh_1", "license_plate": "7ABC123"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=veh_payload)
    assert api_utils.register_vehicle_api({"license_plate": "7ABC123"}) == veh_payload
    assert fake_requests.calls[-1][1].endswith("/parking/vehicles")

    # 6. list_vehicles_api
    list_vehs_payload = {"items": [veh_payload["vehicle"]], "total": 1, "limit": 100, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_vehs_payload)
    assert api_utils.list_vehicles_api(tenant_id="tenant_1", is_active=True) == list_vehs_payload
    assert fake_requests.calls[-1][1].endswith("/parking/vehicles")

    # 7. get_vehicle_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=veh_payload)
    assert api_utils.get_vehicle_api("veh_1") == veh_payload
    assert fake_requests.calls[-1][1].endswith("/parking/vehicles/veh_1")

    # 8. update_vehicle_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=veh_payload)
    assert api_utils.update_vehicle_api("veh_1", {"color": "Blue"}) == veh_payload
    assert fake_requests.calls[-1][1].endswith("/parking/vehicles/veh_1")

    # 9. delete_vehicle_api
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"status": "deleted"}
    )
    assert api_utils.delete_vehicle_api("veh_1") is True
    assert fake_requests.calls[-1][1].endswith("/parking/vehicles/veh_1")

    # 10. list_tenant_vehicles_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_vehs_payload)
    assert api_utils.list_tenant_vehicles_api("tenant_1") == list_vehs_payload
    assert fake_requests.calls[-1][1].endswith("/tenants/tenant_1/vehicles")


def test_parking_passes_and_violations_api_utils(monkeypatch):
    """Verify visitor passes, violations, and metrics API client helpers."""
    fake_st = FakeStreamlit()
    fake_requests = FakeRequests(response=FakeResponse(status_code=200, payload={"status": "ok"}))
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    # 1. issue_visitor_pass_api
    pass_payload = {"visitor_pass": {"id": "vp_1", "pass_code": "VP-999"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=pass_payload)
    assert api_utils.issue_visitor_pass_api({"visitor_name": "Alice"}) == pass_payload
    assert fake_requests.calls[-1][1].endswith("/parking/visitor-passes")

    # 2. list_visitor_passes_api
    list_passes_payload = {
        "items": [pass_payload["visitor_pass"]],
        "total": 1,
        "limit": 100,
        "offset": 0,
    }
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload=list_passes_payload
    )
    res = api_utils.list_visitor_passes_api(unit_id="unit_101", status="active")
    assert res == list_passes_payload
    assert fake_requests.calls[-1][1].endswith("/parking/visitor-passes")

    # 3. get_visitor_pass_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=pass_payload)
    assert api_utils.get_visitor_pass_api("vp_1") == pass_payload
    assert fake_requests.calls[-1][1].endswith("/parking/visitor-passes/vp_1")

    # 4. update_visitor_pass_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=pass_payload)
    assert api_utils.update_visitor_pass_api("vp_1", {"status": "expired"}) == pass_payload
    assert fake_requests.calls[-1][1].endswith("/parking/visitor-passes/vp_1")

    # 5. session_issue_visitor_pass_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=pass_payload)
    call_res = api_utils.session_issue_visitor_pass_api("sess_1", {"visitor_name": "Bob"})
    assert call_res == pass_payload
    assert fake_requests.calls[-1][1].endswith("/sessions/sess_1/issue-visitor-pass")

    # 6. record_parking_violation_api
    viol_payload = {"violation": {"id": "viol_1", "license_plate": "BAD123"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=viol_payload)
    assert api_utils.record_parking_violation_api({"license_plate": "BAD123"}) == viol_payload
    assert fake_requests.calls[-1][1].endswith("/parking/violations")

    # 7. list_parking_violations_api
    list_viols_payload = {
        "items": [viol_payload["violation"]],
        "total": 1,
        "limit": 100,
        "offset": 0,
    }
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_viols_payload)
    assert api_utils.list_parking_violations_api(status="issued") == list_viols_payload
    assert fake_requests.calls[-1][1].endswith("/parking/violations")

    # 8. get_parking_violation_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=viol_payload)
    assert api_utils.get_parking_violation_api("viol_1") == viol_payload
    assert fake_requests.calls[-1][1].endswith("/parking/violations/viol_1")

    # 9. update_parking_violation_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=viol_payload)
    assert api_utils.update_parking_violation_api("viol_1", {"status": "paid"}) == viol_payload
    assert fake_requests.calls[-1][1].endswith("/parking/violations/viol_1")

    # 10. get_parking_metrics_api
    metrics_payload = {"total_spots": 20, "occupancy_rate_pct": 80.0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=metrics_payload)
    assert api_utils.get_parking_metrics_api() == metrics_payload
    assert fake_requests.calls[-1][1].endswith("/parking/metrics")


def test_parking_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in parking helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.create_parking_spot_api({"spot_number": "P-FAIL"}) is None
    assert api_utils.list_parking_spots_api() is None
    assert api_utils.get_parking_spot_api("spot_x") is None
    assert api_utils.register_vehicle_api({}) is None
    assert api_utils.issue_visitor_pass_api({}) is None
    assert api_utils.delete_vehicle_api("veh_x") is False


def test_resident_pets_api_utils(monkeypatch):
    """Verify resident pet API client helpers."""
    fake_st = FakeStreamlit()
    fake_requests = FakeRequests(response=FakeResponse(status_code=200, payload={"status": "ok"}))
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    # 1. create_pet_api
    pet_payload = {"pet": {"id": "pet_1", "name": "Barnaby", "pet_type": "dog"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=pet_payload)
    assert api_utils.create_pet_api({"name": "Barnaby"}) == pet_payload
    m, u, _ = fake_requests.calls[-1]
    assert m == "post"
    assert u.endswith("/pets")

    # 2. list_pets_api
    list_pets_payload = {"items": [pet_payload["pet"]], "total": 1, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_pets_payload)
    assert api_utils.list_pets_api(tenant_id="tenant_3", pet_type="dog") == list_pets_payload
    assert fake_requests.calls[-1][1].endswith("/pets")

    # 3. get_pet_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=pet_payload)
    assert api_utils.get_pet_api("pet_1") == pet_payload
    assert fake_requests.calls[-1][1].endswith("/pets/pet_1")

    # 4. update_pet_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=pet_payload)
    assert api_utils.update_pet_api("pet_1", {"weight_lbs": 40.0}) == pet_payload
    assert fake_requests.calls[-1][1].endswith("/pets/pet_1")

    # 5. delete_pet_api
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"status": "deleted"}
    )
    assert api_utils.delete_pet_api("pet_1") is True
    assert fake_requests.calls[-1][1].endswith("/pets/pet_1")

    # 6. list_tenant_pets_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_pets_payload)
    assert api_utils.list_tenant_pets_api("tenant_3") == list_pets_payload
    assert fake_requests.calls[-1][1].endswith("/tenants/tenant_3/pets")

    # 7. session_register_pet_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=pet_payload)
    assert api_utils.session_register_pet_api("sess_1", {"name": "Barnaby"}) == pet_payload
    assert fake_requests.calls[-1][1].endswith("/sessions/sess_1/register-pet")


def test_pet_policies_and_incidents_api_utils(monkeypatch):
    """Verify pet policies and incidents API client helpers."""
    fake_st = FakeStreamlit()
    fake_requests = FakeRequests(response=FakeResponse(status_code=200, payload={"status": "ok"}))
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    # 1. create_pet_policy_api
    policy_payload = {"policy": {"id": "pol_1", "max_weight_lbs": 65.0}}
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_CREATED, payload=policy_payload
    )
    assert api_utils.create_pet_policy_api({"max_weight_lbs": 65.0}) == policy_payload
    assert fake_requests.calls[-1][1].endswith("/pet-policies")

    # 2. list_pet_policies_api
    list_pol_payload = {"items": [policy_payload["policy"]], "total": 1}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_pol_payload)
    assert api_utils.list_pet_policies_api(building="Building A") == list_pol_payload
    assert fake_requests.calls[-1][1].endswith("/pet-policies")

    # 3. get_pet_policy_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=policy_payload)
    assert api_utils.get_pet_policy_api("pol_1") == policy_payload
    assert fake_requests.calls[-1][1].endswith("/pet-policies/pol_1")

    # 4. update_pet_policy_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=policy_payload)
    assert api_utils.update_pet_policy_api("pol_1", {"monthly_pet_rent": 40.0}) == policy_payload
    assert fake_requests.calls[-1][1].endswith("/pet-policies/pol_1")

    # 5. record_pet_incident_api
    inc_payload = {"incident": {"id": "inc_1", "incident_type": "noise_barking"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=inc_payload)
    assert api_utils.record_pet_incident_api({"incident_type": "noise_barking"}) == inc_payload
    assert fake_requests.calls[-1][1].endswith("/pet-incidents")

    # 6. list_pet_incidents_api
    list_inc_payload = {"items": [inc_payload["incident"]], "total": 1, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_inc_payload)
    assert api_utils.list_pet_incidents_api(status="reported") == list_inc_payload
    assert fake_requests.calls[-1][1].endswith("/pet-incidents")

    # 7. get_pet_incident_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=inc_payload)
    assert api_utils.get_pet_incident_api("inc_1") == inc_payload
    assert fake_requests.calls[-1][1].endswith("/pet-incidents/inc_1")

    # 8. update_pet_incident_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=inc_payload)
    assert api_utils.update_pet_incident_api("inc_1", {"status": "resolved"}) == inc_payload
    assert fake_requests.calls[-1][1].endswith("/pet-incidents/inc_1")

    # 9. get_pet_metrics_api
    metrics_payload = {"total_active_pets": 10, "monthly_pet_revenue": 350.0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=metrics_payload)
    assert api_utils.get_pet_metrics_api() == metrics_payload
    assert fake_requests.calls[-1][1].endswith("/pets/metrics")


def test_pet_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in pet helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.create_pet_api({"name": "Ghost"}) is None
    assert api_utils.list_pets_api() is None
    assert api_utils.get_pet_api("pet_fail") is None
    assert api_utils.update_pet_api("pet_fail", {}) is None
    assert api_utils.delete_pet_api("pet_fail") is False
    assert api_utils.list_tenant_pets_api("tenant_fail") is None
    assert api_utils.session_register_pet_api("sess_fail", {}) is None
    assert api_utils.create_pet_policy_api({}) is None
    assert api_utils.list_pet_policies_api() is None
    assert api_utils.get_pet_policy_api("pol_fail") is None
    assert api_utils.update_pet_policy_api("pol_fail", {}) is None
    assert api_utils.record_pet_incident_api({}) is None
    assert api_utils.list_pet_incidents_api() is None
    assert api_utils.get_pet_incident_api("inc_fail") is None
    assert api_utils.update_pet_incident_api("inc_fail", {}) is None
    assert api_utils.get_pet_metrics_api() is None


def test_access_control_credentials_api_utils(monkeypatch):
    """Verify happy-path execution for access credentials API client helpers."""
    fake_st = FakeStreamlit()
    fake_requests = FakeRequests(response=FakeResponse(status_code=200, payload={"status": "ok"}))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    monkeypatch.setattr(api_utils, "st", fake_st)

    # 1. create_access_credential_api
    cred_payload = {
        "credential": {
            "id": "cred_1",
            "credential_number": "FOB-101",
            "status": "active",
        }
    }
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=cred_payload)
    assert (
        api_utils.create_access_credential_api({"tenant_id": "t1", "unit_id": "u1"}) == cred_payload
    )
    assert fake_requests.calls[-1][1].endswith("/access/credentials")

    # 2. list_access_credentials_api
    list_payload = {
        "items": [cred_payload["credential"]],
        "total": 1,
        "limit": 50,
        "offset": 0,
    }
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_payload)
    assert (
        api_utils.list_access_credentials_api(
            tenant_id="t1", status="active", credential_type="key_fob"
        )
        == list_payload
    )
    assert fake_requests.calls[-1][1].endswith("/access/credentials")

    # 3. get_access_credential_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=cred_payload)
    assert api_utils.get_access_credential_api("cred_1") == cred_payload
    assert fake_requests.calls[-1][1].endswith("/access/credentials/cred_1")

    # 4. update_access_credential_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=cred_payload)
    assert api_utils.update_access_credential_api("cred_1", {"status": "lost"}) == cred_payload
    assert fake_requests.calls[-1][1].endswith("/access/credentials/cred_1")

    # 5. delete_access_credential_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload={"deleted": True})
    assert api_utils.delete_access_credential_api("cred_1") is True
    assert fake_requests.calls[-1][1].endswith("/access/credentials/cred_1")

    # 6. list_tenant_credentials_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_payload)
    assert api_utils.list_tenant_credentials_api("t1") == list_payload
    assert fake_requests.calls[-1][1].endswith("/tenants/t1/credentials")

    # 7. session_report_lost_fob_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=cred_payload)
    assert api_utils.session_report_lost_fob_api("s1", {"credential_id": "cred_1"}) == cred_payload
    assert fake_requests.calls[-1][1].endswith("/sessions/s1/report-lost-fob")


def test_access_control_passes_and_intercom_api_utils(monkeypatch):
    """Verify happy-path execution for guest passes and intercom directory client helpers."""
    fake_st = FakeStreamlit()
    fake_requests = FakeRequests(response=FakeResponse(status_code=200, payload={"status": "ok"}))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    monkeypatch.setattr(api_utils, "st", fake_st)

    # 1. create_guest_pass_api
    pass_payload = {
        "guest_pass": {
            "id": "pass_1",
            "guest_name": "Dog Walker",
            "access_code": "654321",
        }
    }
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=pass_payload)
    assert (
        api_utils.create_guest_pass_api({"tenant_id": "t1", "guest_name": "Dog Walker"})
        == pass_payload
    )
    assert fake_requests.calls[-1][1].endswith("/access/guest-passes")

    # 2. list_guest_passes_api
    list_pass_payload = {
        "items": [pass_payload["guest_pass"]],
        "total": 1,
        "limit": 50,
        "offset": 0,
    }
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_pass_payload)
    assert api_utils.list_guest_passes_api(tenant_id="t1", status="active") == list_pass_payload
    assert fake_requests.calls[-1][1].endswith("/access/guest-passes")

    # 3. get_guest_pass_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=pass_payload)
    assert api_utils.get_guest_pass_api("pass_1") == pass_payload
    assert fake_requests.calls[-1][1].endswith("/access/guest-passes/pass_1")

    # 4. update_guest_pass_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=pass_payload)
    assert api_utils.update_guest_pass_api("pass_1", {"increment_use": True}) == pass_payload
    assert fake_requests.calls[-1][1].endswith("/access/guest-passes/pass_1")

    # 5. delete_guest_pass_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload={"deleted": True})
    assert api_utils.delete_guest_pass_api("pass_1") is True
    assert fake_requests.calls[-1][1].endswith("/access/guest-passes/pass_1")

    # 6. list_tenant_guest_passes_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_pass_payload)
    assert api_utils.list_tenant_guest_passes_api("t1") == list_pass_payload
    assert fake_requests.calls[-1][1].endswith("/tenants/t1/guest-passes")

    # 7. session_generate_guest_pass_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=pass_payload)
    assert (
        api_utils.session_generate_guest_pass_api("s1", {"guest_name": "Dog Walker"})
        == pass_payload
    )
    assert fake_requests.calls[-1][1].endswith("/sessions/s1/generate-guest-pass")

    # 8. create_intercom_entry_api
    dir_payload = {"entry": {"id": "dir_1", "directory_code": "101"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=dir_payload)
    assert api_utils.create_intercom_entry_api({"directory_code": "101"}) == dir_payload
    assert fake_requests.calls[-1][1].endswith("/access/intercom")

    # 9. list_intercom_entries_api
    list_dir_payload = {"items": [dir_payload["entry"]], "total": 1}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_dir_payload)
    assert api_utils.list_intercom_entries_api(unit_id="u1") == list_dir_payload
    assert fake_requests.calls[-1][1].endswith("/access/intercom")

    # 10. get_intercom_entry_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=dir_payload)
    assert api_utils.get_intercom_entry_api("dir_1") == dir_payload
    assert fake_requests.calls[-1][1].endswith("/access/intercom/dir_1")

    # 11. update_intercom_entry_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=dir_payload)
    assert api_utils.update_intercom_entry_api("dir_1", {"buzzer_enabled": False}) == dir_payload
    assert fake_requests.calls[-1][1].endswith("/access/intercom/dir_1")

    # 12. delete_intercom_entry_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload={"deleted": True})
    assert api_utils.delete_intercom_entry_api("dir_1") is True
    assert fake_requests.calls[-1][1].endswith("/access/intercom/dir_1")

    # 13. get_access_control_metrics_api
    metrics_payload = {"total_credentials": 25, "active_guest_passes": 5}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=metrics_payload)
    assert api_utils.get_access_control_metrics_api() == metrics_payload
    assert fake_requests.calls[-1][1].endswith("/access/metrics")


def test_access_control_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in access control client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.create_access_credential_api({}) is None
    assert api_utils.list_access_credentials_api() is None
    assert api_utils.get_access_credential_api("fail") is None
    assert api_utils.update_access_credential_api("fail", {}) is None
    assert api_utils.delete_access_credential_api("fail") is False
    assert api_utils.list_tenant_credentials_api("fail") is None
    assert api_utils.create_guest_pass_api({}) is None
    assert api_utils.list_guest_passes_api() is None
    assert api_utils.get_guest_pass_api("fail") is None
    assert api_utils.update_guest_pass_api("fail", {}) is None
    assert api_utils.delete_guest_pass_api("fail") is False
    assert api_utils.list_tenant_guest_passes_api("fail") is None
    assert api_utils.create_intercom_entry_api({}) is None
    assert api_utils.list_intercom_entries_api() is None
    assert api_utils.get_intercom_entry_api("fail") is None
    assert api_utils.update_intercom_entry_api("fail", {}) is None
    assert api_utils.delete_intercom_entry_api("fail") is False
    assert api_utils.session_generate_guest_pass_api("fail", {}) is None
    assert api_utils.session_report_lost_fob_api("fail", {}) is None
    assert api_utils.get_access_control_metrics_api() is None


def test_incidents_api_utils(monkeypatch):
    """Verify happy-path execution for incident API client helpers."""
    fake_st = FakeStreamlit()
    fake_requests = FakeRequests(response=FakeResponse(status_code=200, payload={"status": "ok"}))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    monkeypatch.setattr(api_utils, "st", fake_st)

    # 1. create_incident_api
    inc_payload = {"incident": {"id": "inc_1", "incident_number": "INC-2026-101"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=inc_payload)
    assert api_utils.create_incident_api({"description": "Test"}) == inc_payload
    assert fake_requests.calls[-1][1].endswith("/incidents")

    # 2. list_incidents_api
    list_payload = {"items": [inc_payload["incident"]], "total": 1, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_payload)
    assert api_utils.list_incidents_api(severity="medium") == list_payload
    params = fake_requests.calls[-1][2].get("params", {})
    assert "severity=medium" in fake_requests.calls[-1][1] or params.get("severity") == "medium"

    # 3. get_incident_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=inc_payload)
    assert api_utils.get_incident_api("inc_1") == inc_payload
    assert fake_requests.calls[-1][1].endswith("/incidents/inc_1")

    # 4. update_incident_api
    updated_payload = {"incident": {"id": "inc_1", "status": "resolved"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=updated_payload)
    assert api_utils.update_incident_api("inc_1", {"status": "resolved"}) == updated_payload
    assert fake_requests.calls[-1][1].endswith("/incidents/inc_1")

    # 5. delete_incident_api
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"status": "deleted"}
    )
    assert api_utils.delete_incident_api("inc_1") is True
    assert fake_requests.calls[-1][1].endswith("/incidents/inc_1")

    # 6. list_tenant_incidents_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=list_payload)
    assert api_utils.list_tenant_incidents_api("tenant_1") == list_payload
    assert fake_requests.calls[-1][1].endswith("/tenants/tenant_1/incidents")


def test_violations_and_appeals_api_utils(monkeypatch):
    """Verify happy-path execution for violation notices and appeals client helpers."""
    fake_st = FakeStreamlit()
    fake_requests = FakeRequests(response=FakeResponse(status_code=200, payload={"status": "ok"}))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    monkeypatch.setattr(api_utils, "st", fake_st)

    # 1. create_violation_notice_api
    vn_payload = {"notice": {"id": "viol_1", "notice_number": "VN-2026-089"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=vn_payload)
    assert api_utils.create_violation_notice_api({"tenant_id": "t1"}) == vn_payload
    assert fake_requests.calls[-1][1].endswith("/violations")

    # 2. list_violation_notices_api
    vn_list = {"items": [vn_payload["notice"]], "total": 1, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=vn_list)
    assert api_utils.list_violation_notices_api(tenant_id="t1") == vn_list
    assert fake_requests.calls[-1][1].endswith("/violations")

    # 3. get_violation_notice_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=vn_payload)
    assert api_utils.get_violation_notice_api("viol_1") == vn_payload
    assert fake_requests.calls[-1][1].endswith("/violations/viol_1")

    # 4. update_violation_notice_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=vn_payload)
    assert api_utils.update_violation_notice_api("viol_1", {"status": "cured"}) == vn_payload

    # 5. delete_violation_notice_api
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"status": "deleted"}
    )
    assert api_utils.delete_violation_notice_api("viol_1") is True

    # 6. list_tenant_violation_notices_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=vn_list)
    assert api_utils.list_tenant_violation_notices_api("t1") == vn_list
    assert fake_requests.calls[-1][1].endswith("/tenants/t1/violations")

    # 7. create_violation_appeal_api
    apl_payload = {"appeal": {"id": "apl_1", "appeal_number": "APL-2026-042"}}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=apl_payload)
    assert api_utils.create_violation_appeal_api({"reason": "Test"}) == apl_payload
    assert fake_requests.calls[-1][1].endswith("/appeals")

    # 8. list_violation_appeals_api
    apl_list = {"items": [apl_payload["appeal"]], "total": 1, "limit": 50, "offset": 0}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=apl_list)
    assert api_utils.list_violation_appeals_api(tenant_id="t1") == apl_list
    assert fake_requests.calls[-1][1].endswith("/appeals")

    # 9. get_violation_appeal_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=apl_payload)
    assert api_utils.get_violation_appeal_api("apl_1") == apl_payload

    # 10. update_violation_appeal_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=apl_payload)
    assert api_utils.update_violation_appeal_api("apl_1", {"status": "waived"}) == apl_payload

    # 11. delete_violation_appeal_api
    fake_requests.response = FakeResponse(
        status_code=api_utils.HTTP_OK, payload={"status": "deleted"}
    )
    assert api_utils.delete_violation_appeal_api("apl_1") is True

    # 12. list_tenant_violation_appeals_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=apl_list)
    assert api_utils.list_tenant_violation_appeals_api("t1") == apl_list
    assert fake_requests.calls[-1][1].endswith("/tenants/t1/appeals")

    # 13. session_issue_violation_notice_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=vn_payload)
    assert api_utils.session_issue_violation_notice_api("sess_1", {}) == vn_payload
    assert fake_requests.calls[-1][1].endswith("/sessions/sess_1/issue-violation-notice")

    # 14. session_submit_violation_appeal_api
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_CREATED, payload=apl_payload)
    assert api_utils.session_submit_violation_appeal_api("sess_1", {}) == apl_payload
    assert fake_requests.calls[-1][1].endswith("/sessions/sess_1/submit-violation-appeal")

    # 15. get_incident_metrics_api
    metrics_payload = {"total_incidents": 10, "total_violations": 5}
    fake_requests.response = FakeResponse(status_code=api_utils.HTTP_OK, payload=metrics_payload)
    assert api_utils.get_incident_metrics_api() == metrics_payload
    assert fake_requests.calls[-1][1].endswith("/incidents/metrics")


def test_incident_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in incident client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.create_incident_api({}) is None
    assert api_utils.list_incidents_api() is None
    assert api_utils.get_incident_api("fail") is None
    assert api_utils.update_incident_api("fail", {}) is None
    assert api_utils.delete_incident_api("fail") is False
    assert api_utils.list_tenant_incidents_api("fail") is None

    assert api_utils.create_violation_notice_api({}) is None
    assert api_utils.list_violation_notices_api() is None
    assert api_utils.get_violation_notice_api("fail") is None
    assert api_utils.update_violation_notice_api("fail", {}) is None
    assert api_utils.delete_violation_notice_api("fail") is False
    assert api_utils.list_tenant_violation_notices_api("fail") is None

    assert api_utils.create_violation_appeal_api({}) is None
    assert api_utils.list_violation_appeals_api() is None
    assert api_utils.get_violation_appeal_api("fail") is None
    assert api_utils.update_violation_appeal_api("fail", {}) is None
    assert api_utils.delete_violation_appeal_api("fail") is False
    assert api_utils.list_tenant_violation_appeals_api("fail") is None

    assert api_utils.session_issue_violation_notice_api("fail", {}) is None
    assert api_utils.session_submit_violation_appeal_api("fail", {}) is None
    assert api_utils.get_incident_metrics_api() is None


def test_announcements_api_utils(monkeypatch):
    """Verify happy path requests and URL routing for announcement API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    # 1. Create announcement
    ann_payload = {"announcement": {"id": "ann_1", "title": "Fire Drill"}}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=ann_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.create_announcement_api({"title": "Fire Drill"}) == ann_payload
    assert fake_requests.calls[0][0] == "post"
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/announcements"

    # 2. List announcements
    list_payload = {"announcements": [{"id": "ann_1"}], "total": 1}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=list_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_announcements_api(category="emergency_alert") == list_payload
    assert fake_requests.calls[0][0] == "get"
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/announcements"

    # 3. Get announcement
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=ann_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_announcement_api("ann_1") == ann_payload
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/announcements/ann_1"

    # 4. Update announcement
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=ann_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.update_announcement_api("ann_1", {"title": "Fire Drill Rescheduled"})
        == ann_payload
    )
    assert fake_requests.calls[0][0] == "patch"

    # 5. Delete announcement
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload={"success": True}))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.delete_announcement_api("ann_1") is True
    assert fake_requests.calls[0][0] == "delete"

    # 6. List tenant announcements
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=list_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_tenant_announcements_api("tenant_1") == list_payload
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/tenants/tenant_1/announcements"

    # 7. Acknowledge announcement
    ack_payload = {"acknowledgment": {"id": "ack_1", "announcement_id": "ann_1"}}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=ack_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.acknowledge_announcement_api("ann_1", {"tenant_id": "tenant_1"})
        == ack_payload
    )
    assert (
        fake_requests.calls[0][1]
        == f"{api_utils.API_BASE_URL}/announcements/ann_1/acknowledge"
    )

    # 8. List acknowledgments
    ack_list = {"acknowledgments": [{"id": "ack_1"}], "total": 1}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=ack_list))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_announcement_acknowledgments_api("ann_1") == ack_list
    assert (
        fake_requests.calls[0][1]
        == f"{api_utils.API_BASE_URL}/announcements/ann_1/acknowledgments"
    )

    # 9. Session acknowledge alert
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=ack_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.session_acknowledge_alert_api("sess_1", {"announcement_id": "ann_1"})
        == ack_payload
    )
    assert (
        fake_requests.calls[0][1]
        == f"{api_utils.API_BASE_URL}/sessions/sess_1/acknowledge-alert"
    )

    # 10. Metrics
    metrics_payload = {"metrics": {"active_announcements": 2}}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=metrics_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_announcements_metrics_api() == metrics_payload
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/announcements/metrics"


def test_concierge_api_utils(monkeypatch):
    """Verify happy path requests and URL routing for concierge API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    # 1. Create concierge request
    con_payload = {"concierge_request": {"id": "con_1", "request_type": "dry_cleaning"}}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=con_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.create_concierge_request_api({"request_type": "dry_cleaning"}) == con_payload
    assert fake_requests.calls[0][0] == "post"
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/concierge"

    # 2. List concierge requests
    list_payload = {"concierge_requests": [{"id": "con_1"}], "total": 1}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=list_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_concierge_requests_api(status="pending") == list_payload
    assert fake_requests.calls[0][0] == "get"
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/concierge"

    # 3. Get concierge request
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=con_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_concierge_request_api("con_1") == con_payload
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/concierge/con_1"

    # 4. Update concierge request
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=con_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.update_concierge_request_api("con_1", {"status": "completed"})
        == con_payload
    )
    assert fake_requests.calls[0][0] == "patch"

    # 5. Delete concierge request
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload={"success": True}))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.delete_concierge_request_api("con_1") is True
    assert fake_requests.calls[0][0] == "delete"

    # 6. List tenant concierge requests
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=list_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_tenant_concierge_requests_api("tenant_1") == list_payload
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/tenants/tenant_1/concierge"

    # 7. Session request concierge
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=con_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.session_request_concierge_api("sess_1", {"request_type": "package_hold"})
        == con_payload
    )
    assert (
        fake_requests.calls[0][1]
        == f"{api_utils.API_BASE_URL}/sessions/sess_1/request-concierge"
    )


def test_announcements_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in announcement and concierge client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.create_announcement_api({}) is None
    assert api_utils.list_announcements_api() is None
    assert api_utils.get_announcement_api("fail") is None
    assert api_utils.update_announcement_api("fail", {}) is None
    assert api_utils.delete_announcement_api("fail") is False
    assert api_utils.list_tenant_announcements_api("fail") is None
    assert api_utils.acknowledge_announcement_api("fail", {}) is None
    assert api_utils.list_announcement_acknowledgments_api("fail") is None
    assert api_utils.get_announcements_metrics_api() is None

    assert api_utils.create_concierge_request_api({}) is None
    assert api_utils.list_concierge_requests_api() is None
    assert api_utils.get_concierge_request_api("fail") is None
    assert api_utils.update_concierge_request_api("fail", {}) is None
    assert api_utils.delete_concierge_request_api("fail") is False
    assert api_utils.list_tenant_concierge_requests_api("fail") is None

    assert api_utils.session_acknowledge_alert_api("fail", {}) is None
    assert api_utils.session_request_concierge_api("fail", {}) is None



def test_move_logistics_api_utils_success(monkeypatch):
    """Verify happy-path execution of move logistics and elevator booking client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    move_payload = {"move_event": {"id": "move_1", "move_number": "MOV-100"}}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=move_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    assert api_utils.create_move_event_api({"tenant_id": "t1"}) == move_payload
    assert fake_requests.calls[0][1] == f"{api_utils.API_BASE_URL}/move-logistics"

    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=move_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    assert api_utils.list_move_events_api(tenant_id="t1") == move_payload
    assert api_utils.get_move_event_api("move_1") == move_payload
    assert api_utils.update_move_event_api("move_1", {"status": "completed"}) == move_payload
    assert api_utils.toggle_move_checklist_api("move_1", {"item_id": "coi"}) == move_payload

    # Elevator bookings
    elv_payload = {"booking": {"id": "elv_1", "time_slot": "08:00-12:00"}}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=elv_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    assert api_utils.book_freight_elevator_api({"tenant_id": "t1"}) == elv_payload

    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=elv_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)

    assert api_utils.list_freight_elevator_bookings_api() == elv_payload
    assert api_utils.get_freight_elevator_booking_api("elv_1") == elv_payload
    assert api_utils.cancel_freight_elevator_booking_api("elv_1") == elv_payload

    # Session actions
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=move_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.session_schedule_move_api("sess_1", {"move_type": "move_in"}) == move_payload

    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=elv_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.session_reserve_elevator_api("sess_1", {"booking_date": "2026-11-20"})
        == elv_payload
    )

    # Metrics
    metrics_payload = {"total_moves": 4, "active_elevator_bookings": 2}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=metrics_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_move_logistics_metrics_api() == metrics_payload


def test_move_logistics_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in move logistics client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.create_move_event_api({}) is None
    assert api_utils.list_move_events_api() is None
    assert api_utils.get_move_event_api("fail") is None
    assert api_utils.update_move_event_api("fail", {}) is None
    assert api_utils.toggle_move_checklist_api("fail", {}) is None

    assert api_utils.book_freight_elevator_api({}) is None
    assert api_utils.list_freight_elevator_bookings_api() is None
    assert api_utils.get_freight_elevator_booking_api("fail") is None
    assert api_utils.cancel_freight_elevator_booking_api("fail") is None

    assert api_utils.session_schedule_move_api("fail", {}) is None
    assert api_utils.session_reserve_elevator_api("fail", {}) is None
    assert api_utils.get_move_logistics_metrics_api() is None


def test_utility_submetering_api_utils_success(monkeypatch):
    """Verify happy-path execution of utility submetering client API helpers."""
    meter_payload = {"meter": {"id": "mtr_1", "meter_type": "electricity"}}
    reading_payload = {"reading": {"id": "rd_1", "consumption": 120.5}}
    invoice_payload = {"invoice": {"id": "inv_1", "total_amount": 85.0}}
    metrics_payload = {"total_meters": 10, "active_anomalies": 1}
    summary_payload = {"unit_id": "unit_101", "meters": []}

    # Meter CRUD
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=meter_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.create_utility_meter_api({"meter_type": "electricity"}) == meter_payload

    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=meter_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_utility_meters_api(unit_id="unit_101") == meter_payload
    assert api_utils.get_utility_meter_api("mtr_1") == meter_payload
    assert api_utils.update_utility_meter_api("mtr_1", {"status": "inactive"}) == meter_payload

    # Readings
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=reading_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.record_meter_reading_api({"meter_id": "mtr_1", "reading_value": 150.0})
        == reading_payload
    )

    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=reading_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_meter_readings_api(unit_id="unit_101") == reading_payload
    assert api_utils.get_meter_reading_api("rd_1") == reading_payload

    # Invoices
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=invoice_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.create_utility_invoice_api({"unit_id": "unit_101"}) == invoice_payload

    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=invoice_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_utility_invoices_api(unit_id="unit_101") == invoice_payload
    assert api_utils.get_utility_invoice_api("inv_1") == invoice_payload
    assert api_utils.post_utility_invoice_to_ledger_api("inv_1") == invoice_payload

    # Summaries & Metrics
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=metrics_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_utility_metrics_api() == metrics_payload

    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=summary_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_unit_utilities_summary_api("unit_101") == summary_payload
    assert api_utils.get_tenant_utilities_summary_api("tenant_1") == summary_payload

    # Session actions
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=reading_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.session_record_meter_reading_api("sess_1", {"reading_value": 300.0})
        == reading_payload
    )

    leak_payload = {"work_order": {"id": "wo_leak_1"}, "success": True}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=leak_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.session_report_utility_leak_api("sess_1", {"meter_type": "water"})
        == leak_payload
    )


def test_utility_submetering_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in utility client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_utility_metrics_api() is None
    assert api_utils.create_utility_meter_api({}) is None
    assert api_utils.list_utility_meters_api() is None
    assert api_utils.get_utility_meter_api("fail") is None
    assert api_utils.update_utility_meter_api("fail", {}) is None

    assert api_utils.record_meter_reading_api({}) is None
    assert api_utils.list_meter_readings_api() is None
    assert api_utils.get_meter_reading_api("fail") is None

    assert api_utils.create_utility_invoice_api({}) is None
    assert api_utils.list_utility_invoices_api() is None
    assert api_utils.get_utility_invoice_api("fail") is None
    assert api_utils.post_utility_invoice_to_ledger_api("fail") is None

    assert api_utils.get_unit_utilities_summary_api("fail") is None
    assert api_utils.get_tenant_utilities_summary_api("fail") is None
    assert api_utils.session_record_meter_reading_api("fail", {}) is None
    assert api_utils.session_report_utility_leak_api("fail", {}) is None


def test_insurance_compliance_api_utils(monkeypatch):
    """Verify renters insurance compliance and claims client API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    policy_payload = {"policy": {"id": "pol_1", "policy_number": "POL-101", "status": "active"}}
    claim_payload = {"claim": {"id": "clm_1", "claim_number": "CLM-101", "status": "submitted"}}
    metrics_payload = {"total_policies": 10, "active_policies": 8, "compliance_rate_pct": 80.0}
    summary_payload = {"tenant_id": "tenant_1", "policies_count": 1, "is_compliant": True}

    # Policies
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=policy_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.create_insurance_policy_api({"policy_number": "POL-101"}) == policy_payload

    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=policy_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_insurance_policies_api(tenant_id="tenant_1") == policy_payload
    assert api_utils.get_insurance_policy_api("pol_1") == policy_payload
    assert api_utils.verify_insurance_policy_api("pol_1", {"is_approved": True}) == policy_payload
    assert api_utils.assess_insurance_fee_api("pol_1") == policy_payload

    # Claims
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=claim_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.create_insurance_claim_api({"claim_type": "water_damage"}) == claim_payload

    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=claim_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_insurance_claims_api(tenant_id="tenant_1") == claim_payload
    assert api_utils.get_insurance_claim_api("clm_1") == claim_payload
    assert api_utils.update_insurance_claim_api("clm_1", {"status": "approved"}) == claim_payload

    # Summaries & Metrics
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=metrics_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_insurance_metrics_api() == metrics_payload

    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=summary_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_unit_insurance_summary_api("unit_101") == summary_payload
    assert api_utils.get_tenant_insurance_summary_api("tenant_1") == summary_payload

    # Session actions
    sub_payload = {"status": "submitted", "policy": policy_payload["policy"]}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=sub_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.session_submit_insurance_api("sess_1", {"carrier_name": "Lemonade"})
        == sub_payload
    )

    file_payload = {"status": "filed", "claim": claim_payload["claim"]}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=file_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.session_file_insurance_claim_api("sess_1", {"claim_type": "theft"})
        == file_payload
    )


def test_insurance_compliance_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in insurance client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_insurance_metrics_api() is None
    assert api_utils.create_insurance_policy_api({}) is None
    assert api_utils.list_insurance_policies_api() is None
    assert api_utils.get_insurance_policy_api("fail") is None
    assert api_utils.verify_insurance_policy_api("fail", {}) is None
    assert api_utils.assess_insurance_fee_api("fail") is None

    assert api_utils.create_insurance_claim_api({}) is None
    assert api_utils.list_insurance_claims_api() is None
    assert api_utils.get_insurance_claim_api("fail") is None
    assert api_utils.update_insurance_claim_api("fail", {}) is None

    assert api_utils.get_unit_insurance_summary_api("fail") is None
    assert api_utils.get_tenant_insurance_summary_api("fail") is None
    assert api_utils.session_submit_insurance_api("fail", {}) is None
    assert api_utils.session_file_insurance_claim_api("fail", {}) is None



def test_sublet_client_api_utils_requests_success(monkeypatch):
    """Verify success paths for sublet request client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    # Metrics
    metrics_payload = {"total_sublet_requests": 5, "active_sublets": 2}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=metrics_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_sublet_metrics_api() == metrics_payload

    # Create sublet
    sub_payload = {"sublet": {"id": "sub_1", "subtenant_name": "Marcus"}}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=sub_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.create_sublet_request_api({"tenant_id": "t1", "subtenant_name": "Marcus"})
        == sub_payload
    )

    # List sublets
    list_payload = {"sublets": [sub_payload["sublet"]], "count": 1}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=list_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_sublet_requests_api(tenant_id="t1") == [sub_payload["sublet"]]

    # Get sublet
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=sub_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_sublet_request_api("sub_1") == sub_payload

    # Update sublet
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=sub_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.update_sublet_request_api("sub_1", {"monthly_rent": 1500.0}) == sub_payload

    # Approve sublet
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=sub_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.approve_sublet_request_api("sub_1", reviewed_by="Manager", assess_fee=True)
        == sub_payload
    )

    # Reject sublet
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=sub_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.reject_sublet_request_api("sub_1", "Over capacity", "Manager") == sub_payload

    # Assess fee
    fee_payload = {"status": "posted", "fee_amount": 150.0}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=fee_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.assess_sublet_fee_api("sub_1", 150.0) == fee_payload

    # Session submit
    sess_sub_payload = {"status": "submitted", "sublet": sub_payload["sublet"]}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=sess_sub_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.session_submit_sublet_api("sess_1", {"subtenant_name": "Marcus"})
        == sess_sub_payload
    )


def test_occupants_and_alerts_client_api_utils_success(monkeypatch):
    """Verify success paths for occupant, occupancy calculation, and rental alert client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    # Register occupant
    occ_payload = {"occupant": {"id": "occ_1", "full_name": "Octavia"}}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=occ_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.register_occupant_api({"full_name": "Octavia", "unit_id": "u1"})
        == occ_payload
    )

    # List occupants
    occ_list_payload = {"occupants": [occ_payload["occupant"]], "count": 1}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=occ_list_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_occupants_api(unit_id="u1") == [occ_payload["occupant"]]

    # Get occupant
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=occ_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_occupant_api("occ_1") == occ_payload

    # Update occupant
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=occ_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.update_occupant_api("occ_1", {"status": "departed"}) == occ_payload

    # Unit occupancy calculation
    calc_payload = {"unit_id": "u1", "max_occupancy_limit": 5, "total_current_occupancy": 2}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=calc_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_unit_occupancy_api("u1") == calc_payload

    # Report unauthorized rental
    alert_payload = {"alert": {"id": "ura_1", "platform": "airbnb"}}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=alert_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.report_unauthorized_rental_api({"platform": "airbnb", "unit_id": "u1"})
        == alert_payload
    )

    # List rental alerts
    alert_list_payload = {"alerts": [alert_payload["alert"]], "count": 1}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=alert_list_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.list_unauthorized_rental_alerts_api(unit_id="u1") == [alert_payload["alert"]]

    # Get rental alert
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=alert_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_unauthorized_rental_alert_api("ura_1") == alert_payload

    # Update rental alert
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=alert_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.update_unauthorized_rental_alert_api("ura_1", {"status": "investigating"})
        == alert_payload
    )

    # Assess fine
    fine_payload = {"status": "posted", "fine_amount": 250.0}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=fine_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.assess_unauthorized_rental_fine_api("ura_1", 250.0) == fine_payload

    # Summaries
    sum_payload = {"unit_id": "u1", "sublets": []}
    fake_requests = FakeRequests(FakeResponse(status_code=200, payload=sum_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert api_utils.get_unit_sublet_summary_api("u1") == sum_payload
    assert api_utils.get_tenant_sublet_summary_api("t1") == sum_payload

    # Session report
    sess_rep_payload = {"status": "reported", "alert": alert_payload["alert"]}
    fake_requests = FakeRequests(FakeResponse(status_code=201, payload=sess_rep_payload))
    monkeypatch.setattr(api_utils, "requests", fake_requests)
    assert (
        api_utils.session_report_unauthorized_rental_api("sess_1", {"platform": "airbnb"})
        == sess_rep_payload
    )


def test_sublet_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in sublet client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_sublet_metrics_api() is None
    assert api_utils.create_sublet_request_api({}) is None
    assert api_utils.list_sublet_requests_api() == []
    assert api_utils.get_sublet_request_api("fail") is None
    assert api_utils.update_sublet_request_api("fail", {}) is None
    assert api_utils.approve_sublet_request_api("fail", "PM") is None
    assert api_utils.reject_sublet_request_api("fail", "r", "PM") is None
    assert api_utils.assess_sublet_fee_api("fail") is None

    assert api_utils.register_occupant_api({}) is None
    assert api_utils.list_occupants_api() == []
    assert api_utils.get_occupant_api("fail") is None
    assert api_utils.update_occupant_api("fail", {}) is None
    assert api_utils.get_unit_occupancy_api("fail") is None

    assert api_utils.report_unauthorized_rental_api({}) is None
    assert api_utils.list_unauthorized_rental_alerts_api() == []
    assert api_utils.get_unauthorized_rental_alert_api("fail") is None
    assert api_utils.update_unauthorized_rental_alert_api("fail", {}) is None
    assert api_utils.assess_unauthorized_rental_fine_api("fail") is None

    assert api_utils.get_unit_sublet_summary_api("fail") is None
    assert api_utils.get_tenant_sublet_summary_api("fail") is None
    assert api_utils.session_submit_sublet_api("fail", {}) is None
    assert api_utils.session_report_unauthorized_rental_api("fail", {}) is None


def test_pm_client_api_utils_success(monkeypatch):
    """Verify happy-path behavior of preventative maintenance client API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    class PMRouter:
        def get(self, url, **kwargs):
            if url.endswith("/pm/metrics"):
                return FakeResponse(200, {"total_schedules": 2, "pass_rate_pct": 100.0})
            if url.endswith("/pm/schedules"):
                return FakeResponse(200, {"schedules": [{"id": "pms_1"}], "total": 1})
            if url.endswith("/pm/tasks"):
                return FakeResponse(200, {"tasks": [{"id": "pmt_1"}], "total": 1})
            if url.endswith("/pm/summary"):
                return FakeResponse(200, {"compliance_status": "scheduled", "total_tasks": 1})
            return FakeResponse(404, {"detail": "Not found"})

        def post(self, url, **kwargs):
            if url.endswith("/pm/schedules"):
                return FakeResponse(201, {"schedule": {"id": "pms_new"}})
            if url.endswith("/pm/tasks") or url.endswith("/schedule-pm-task"):
                return FakeResponse(201, {"task": {"id": "pmt_new"}})
            if url.endswith("/entry-notice") or url.endswith("/complete") or url.endswith(
                "/send-pm-entry-notice"
            ):
                return FakeResponse(200, {"task": {"id": "pmt_upd", "entry_notice_sent": True}})
            return FakeResponse(400, {"detail": "Bad request"})

        def patch(self, url, **kwargs):
            if "/pm/schedules/" in url:
                return FakeResponse(200, {"schedule": {"id": "pms_1", "is_active": False}})
            return FakeResponse(404, {"detail": "Not found"})

    monkeypatch.setattr(api_utils, "requests", PMRouter())

    expected_schedules = 2
    assert api_utils.get_pm_metrics_api()["total_schedules"] == expected_schedules
    assert api_utils.create_pm_schedule_api({"title": "HVAC"})["id"] == "pms_new"
    assert len(api_utils.list_pm_schedules_api(category="hvac_filter")) == 1
    assert api_utils.update_pm_schedule_api("pms_1", {"is_active": False})["is_active"] is False

    assert api_utils.create_pm_task_api({"schedule_id": "pms_1"})["id"] == "pmt_new"
    assert len(api_utils.list_pm_tasks_api(unit_id="unit_101", status="scheduled")) == 1
    assert api_utils.send_pm_entry_notice_api("pmt_1")["entry_notice_sent"] is True
    assert api_utils.complete_pm_task_api("pmt_1", passed=True)["id"] == "pmt_upd"
    assert api_utils.get_unit_pm_summary_api("unit_101")["compliance_status"] == "scheduled"
    assert api_utils.get_tenant_pm_summary_api("tenant_1")["compliance_status"] == "scheduled"
    assert api_utils.session_send_pm_entry_notice_api("s1", {"task_id": "pmt_1"})["id"] == "pmt_upd"
    assert api_utils.session_schedule_pm_task_api("s1", {"schedule_id": "pms_1"})["id"] == "pmt_new"


def test_pm_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in preventative maintenance client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_pm_metrics_api() is None
    assert api_utils.create_pm_schedule_api({}) is None
    assert api_utils.list_pm_schedules_api() == []
    assert api_utils.update_pm_schedule_api("pms_1", {}) is None
    assert api_utils.create_pm_task_api({}) is None
    assert api_utils.list_pm_tasks_api() == []
    assert api_utils.send_pm_entry_notice_api("pmt_1") is None
    assert api_utils.complete_pm_task_api("pmt_1", passed=False) is None
    assert api_utils.get_unit_pm_summary_api("unit_101") is None
    assert api_utils.get_tenant_pm_summary_api("tenant_1") is None
    assert api_utils.session_send_pm_entry_notice_api("s1", {}) is None
    assert api_utils.session_schedule_pm_task_api("s1", {}) is None


def test_deposit_client_api_utils(monkeypatch):
    """Verify security deposit API client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    class DepositRouter:
        def get(self, url, **kwargs):
            if url.endswith("/deposits/metrics"):
                return FakeResponse(200, {"total_deposits": 2, "statutory_compliance_rate": 100.0})
            if url.endswith("/deposits/disputes"):
                return FakeResponse(200, {"disputes": [{"id": "dsp_1"}], "total": 1})
            if url.endswith("/deposits"):
                return FakeResponse(200, {"deposits": [{"id": "dep_1"}], "total": 1})
            if url.endswith("/deposits/dep_1"):
                return FakeResponse(200, {"id": "dep_1", "status": "held"})
            if url.endswith("/tenants/tenant_1/deposits/summary"):
                return FakeResponse(200, {"tenant_id": "tenant_1", "total_deposits": 1})
            return FakeResponse(404, {"detail": "Not found"})

        def post(self, url, **kwargs):
            routes = [
                ("/deposits", 201, {"id": "dep_new"}),
                ("/deductions", 201, {"id": "ded_new"}),
                ("/add-deduction", 201, {"id": "ded_new"}),
                ("/disputes", 201, {"id": "dsp_new"}),
                ("/open-dispute", 201, {"id": "dsp_new"}),
                ("/statement", 200, {"id": "dep_1", "statement_markdown": "# Statement"}),
                ("/refund", 200, {"id": "dep_1", "status": "refunded"}),
                ("/resolve", 200, {"id": "dsp_1", "status": "resolved_adjusted"}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(400, {"detail": "Bad request"})

        def delete(self, url, **kwargs):
            if "/deposits/deductions/" in url:
                return FakeResponse(200, {"deleted": True})
            return FakeResponse(404, {"detail": "Not found"})

    monkeypatch.setattr(api_utils, "requests", DepositRouter())

    expected_count = 2
    assert api_utils.get_deposit_metrics_api()["total_deposits"] == expected_count
    assert api_utils.create_deposit_api({"unit_id": "unit_101"})["id"] == "dep_new"
    assert len(api_utils.list_deposits_api(unit_id="unit_101", status="held")) == 1
    assert api_utils.get_deposit_api("dep_1")["status"] == "held"
    assert api_utils.add_deposit_deduction_api("dep_1", {"amount": 50.0})["id"] == "ded_new"
    assert api_utils.delete_deposit_deduction_api("ded_new") is True
    assert api_utils.issue_deposit_statement_api("dep_1")["statement_markdown"] == "# Statement"
    ref = api_utils.issue_deposit_refund_api("dep_1", {"refund_method": "ach"})
    assert ref["status"] == "refunded"
    assert len(api_utils.list_deposit_disputes_api(deposit_id="dep_1")) == 1
    assert api_utils.open_deposit_dispute_api("dep_1", {"disputed_amount": 50.0})["id"] == "dsp_new"
    assert (
        api_utils.resolve_deposit_dispute_api("dsp_1", {"status": "resolved_adjusted"})["status"]
        == "resolved_adjusted"
    )
    assert api_utils.get_tenant_deposit_summary_api("tenant_1")["total_deposits"] == 1
    sess_ded = api_utils.session_add_deposit_deduction_api("s1", {"deposit_id": "dep_1"})
    assert sess_ded["id"] == "ded_new"
    sess_dsp = api_utils.session_open_deposit_dispute_api("s1", {"deposit_id": "dep_1"})
    assert sess_dsp["id"] == "dsp_new"


def test_deposit_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in deposit API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_deposit_metrics_api() is None
    assert api_utils.create_deposit_api({}) is None
    assert api_utils.list_deposits_api() == []
    assert api_utils.get_deposit_api("dep_1") is None
    assert api_utils.add_deposit_deduction_api("dep_1", {}) is None
    assert api_utils.delete_deposit_deduction_api("ded_1") is False
    assert api_utils.issue_deposit_statement_api("dep_1") is None
    assert api_utils.issue_deposit_refund_api("dep_1", {}) is None
    assert api_utils.list_deposit_disputes_api() == []
    assert api_utils.open_deposit_dispute_api("dep_1", {}) is None
    assert api_utils.resolve_deposit_dispute_api("dsp_1", {}) is None
    assert api_utils.get_tenant_deposit_summary_api("tenant_1") is None
    assert api_utils.session_add_deposit_deduction_api("s1", {}) is None
    assert api_utils.session_open_deposit_dispute_api("s1", {}) is None


def test_leasing_crm_client_api_utils(monkeypatch):
    """Verify leasing CRM, tour, and rental application API client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    class LeasingRouter:
        def get(self, url, **kwargs):
            routes = [
                ("/leasing/metrics", 200, {"total_prospects": 2, "approval_rate_pct": 100.0}),
                ("/leasing/prospects", 200, {"prospects": [{"id": "prs_1"}], "total": 1}),
                ("/leasing/tours", 200, {"tours": [{"id": "tur_1"}], "total": 1}),
                ("/leasing/applications", 200, {"applications": [{"id": "app_1"}], "total": 1}),
                ("/leasing/summary", 200, {"unit_id": "unit_101", "demand_status": "high_demand"}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(404, {"detail": "Not found"})

        def post(self, url, **kwargs):
            routes = [
                ("/leasing/prospects", 201, {"id": "prs_new"}),
                ("/leasing/tours", 201, {"id": "tur_new"}),
                ("/schedule-tour", 201, {"id": "tur_sess"}),
                ("/leasing/applications", 201, {"id": "app_new"}),
                ("/submit-application", 201, {"id": "app_sess"}),
                ("/complete", 200, {"id": "tur_1", "status": "completed"}),
                ("/cancel", 200, {"id": "tur_1", "status": "cancelled"}),
                ("/screen", 200, {"id": "app_1", "recommended_decision": "approved"}),
                ("/decision", 200, {"id": "app_1", "status": "approved"}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(400, {"detail": "Bad request"})

    monkeypatch.setattr(api_utils, "requests", LeasingRouter())

    expected_prospects = 2
    assert api_utils.get_leasing_metrics_api()["total_prospects"] == expected_prospects
    assert api_utils.create_leasing_prospect_api({"full_name": "Test"})["id"] == "prs_new"
    assert len(api_utils.list_leasing_prospects_api(stage="new")) == 1
    assert api_utils.schedule_leasing_tour_api({"prospect_id": "prs_1"})["id"] == "tur_new"
    assert len(api_utils.list_leasing_tours_api(unit_id="unit_101")) == 1
    assert api_utils.complete_leasing_tour_api("tur_1")["status"] == "completed"
    assert api_utils.cancel_leasing_tour_api("tur_1")["status"] == "cancelled"
    assert api_utils.submit_rental_application_api({"prospect_id": "prs_1"})["id"] == "app_new"
    assert len(api_utils.list_rental_applications_api(status="submitted")) == 1
    scr = api_utils.screen_rental_application_api("app_1", {"credit_score": 720})
    assert scr["recommended_decision"] == "approved"
    dec = api_utils.decide_rental_application_api("app_1", {"decision": "approved"})
    assert dec["status"] == "approved"
    assert api_utils.get_unit_leasing_summary_api("unit_101")["demand_status"] == "high_demand"
    assert api_utils.session_schedule_tour_api("s1", {"prospect_id": "prs_1"})["id"] == "tur_sess"
    sess_app = api_utils.session_submit_application_api("s1", {"prospect_id": "prs_1"})
    assert sess_app["id"] == "app_sess"


def test_leasing_crm_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in leasing CRM API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_leasing_metrics_api() is None
    assert api_utils.create_leasing_prospect_api({}) is None
    assert api_utils.list_leasing_prospects_api() == []
    assert api_utils.schedule_leasing_tour_api({}) is None
    assert api_utils.list_leasing_tours_api() == []
    assert api_utils.complete_leasing_tour_api("tur_1") is None
    assert api_utils.cancel_leasing_tour_api("tur_1") is None
    assert api_utils.submit_rental_application_api({}) is None
    assert api_utils.list_rental_applications_api() == []
    assert api_utils.screen_rental_application_api("app_1", {}) is None
    assert api_utils.decide_rental_application_api("app_1", {}) is None
    assert api_utils.get_unit_leasing_summary_api("unit_101") is None
    assert api_utils.session_schedule_tour_api("s1", {}) is None
    assert api_utils.session_submit_application_api("s1", {}) is None


def test_owner_portal_client_api_utils(monkeypatch):
    """Verify owner portal, statements, and CapEx approvals API client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    class OwnerRouter:
        def get(self, url, **kwargs):
            routes = [
                ("/owners/metrics", 200, {"total_owners": 2, "approval_rate_pct": 100.0}),
                ("/owners/statements", 200, {"statements": [{"id": "stm_1"}], "total": 1}),
                ("/owners/approvals", 200, {"approvals": [{"id": "apr_1"}], "total": 1}),
                ("/owners", 200, {"owners": [{"id": "own_1"}], "total": 1}),
                ("/owner-approvals/summary", 200, {"unit_id": "unit_101", "pending_count": 1}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(404, {"detail": "Not found"})

        def post(self, url, **kwargs):
            routes = [
                ("/owners", 201, {"id": "own_new"}),
                ("/statements", 201, {"id": "stm_new"}),
                ("/approvals", 201, {"id": "apr_new"}),
                ("/request-approval", 201, {"id": "apr_sess"}),
                ("/disburse", 200, {"id": "stm_1", "status": "disbursed"}),
                ("/decision", 200, {"id": "apr_1", "status": "approved"}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(400, {"detail": "Bad request"})

    monkeypatch.setattr(api_utils, "requests", OwnerRouter())

    expected_owners = 2
    assert api_utils.get_owner_portal_metrics_api()["total_owners"] == expected_owners
    assert api_utils.create_property_owner_api({"full_name": "Elena"})["id"] == "own_new"
    assert len(api_utils.list_property_owners_api(status="active")) == 1
    assert api_utils.generate_owner_statement_api("own_1", {"period_month": "2099-05"})["id"] == (
        "stm_new"
    )
    assert len(api_utils.list_owner_statements_api(owner_id="own_1")) == 1
    assert api_utils.disburse_owner_statement_api("stm_1")["status"] == "disbursed"
    assert api_utils.create_owner_approval_api("own_1", {"title": "HVAC"})["id"] == "apr_new"
    assert len(api_utils.list_owner_approvals_api(owner_id="own_1")) == 1
    assert api_utils.decide_owner_approval_api("apr_1", {"decision": "approved"})["status"] == (
        "approved"
    )
    assert api_utils.get_unit_owner_approvals_summary_api("unit_101")["pending_count"] == 1
    sess_apr = api_utils.session_request_owner_approval_api("s1", {"owner_id": "own_1"})
    assert sess_apr["id"] == "apr_sess"


def test_owner_portal_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in owner portal API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_owner_portal_metrics_api() is None
    assert api_utils.create_property_owner_api({}) is None
    assert api_utils.list_property_owners_api() == []
    assert api_utils.generate_owner_statement_api("own_1", {}) is None
    assert api_utils.list_owner_statements_api() == []
    assert api_utils.disburse_owner_statement_api("stm_1") is None
    assert api_utils.create_owner_approval_api("own_1", {}) is None
    assert api_utils.list_owner_approvals_api() == []
    assert api_utils.decide_owner_approval_api("apr_1", {}) is None
    assert api_utils.get_unit_owner_approvals_summary_api("unit_101") is None
    assert api_utils.session_request_owner_approval_api("s1", {}) is None


def test_evictions_client_api_utils(monkeypatch):
    """Verify eviction compliance and payment plan API client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    class EvictionRouter:
        def get(self, url, **kwargs):
            routes = [
                ("/evictions/metrics", 200, {"total_cases": 2, "cure_rate_pct": 100.0}),
                ("/evictions/cases", 200, {"cases": [{"id": "evc_1"}], "total": 1}),
                ("/evictions/payment-plans", 200, {"payment_plans": [{"id": "ppl_1"}], "total": 1}),
                ("/evictions/summary", 200, {"tenant_id": "tenant_1", "active_cases_count": 1}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(404, {"detail": "Not found"})

        def post(self, url, **kwargs):
            routes = [
                ("/evictions/cases", 201, {"id": "evc_new"}),
                ("/evictions/payment-plans", 201, {"id": "ppl_new"}),
                ("/serve-notice", 201, {"id": "evc_sess"}),
                ("/create-payment-plan", 201, {"id": "ppl_sess"}),
                ("/file-court", 200, {"id": "evc_1", "status": "filed_in_court"}),
                ("/close", 200, {"id": "evc_1", "status": "cured_dismissed"}),
                ("/installment", 200, {"id": "ppl_1", "status": "completed"}),
                ("/default", 200, {"id": "ppl_1", "status": "defaulted"}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(400, {"detail": "Bad request"})

    monkeypatch.setattr(api_utils, "requests", EvictionRouter())

    expected_cases = 2
    assert api_utils.get_eviction_metrics_api()["total_cases"] == expected_cases
    assert api_utils.create_eviction_case_api({"reason": "Late"})["id"] == "evc_new"
    assert len(api_utils.list_eviction_cases_api(tenant_id="tenant_1")) == 1
    assert api_utils.record_court_filing_api("evc_1", {"court_case_number": "CV-1"})["status"] == (
        "filed_in_court"
    )
    assert api_utils.close_eviction_case_api("evc_1", {"status": "cured_dismissed"})["status"] == (
        "cured_dismissed"
    )
    assert api_utils.create_payment_plan_api({"total_arrears": 1000.0})["id"] == "ppl_new"
    assert len(api_utils.list_payment_plans_api(tenant_id="tenant_1")) == 1
    assert api_utils.record_payment_plan_installment_api("ppl_1", {"amount": 500.0})["status"] == (
        "completed"
    )
    assert api_utils.default_payment_plan_api("ppl_1")["status"] == "defaulted"
    assert api_utils.get_tenant_eviction_summary_api("tenant_1")["active_cases_count"] == 1
    assert api_utils.session_serve_notice_api("s1", {"reason": "Late"})["id"] == "evc_sess"
    assert api_utils.session_create_payment_plan_api("s1", {"total_arrears": 500.0})["id"] == (
        "ppl_sess"
    )


def test_evictions_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in eviction API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_eviction_metrics_api() is None
    assert api_utils.create_eviction_case_api({}) is None
    assert api_utils.list_eviction_cases_api() == []
    assert api_utils.record_court_filing_api("evc_1", {}) is None
    assert api_utils.close_eviction_case_api("evc_1", {}) is None
    assert api_utils.create_payment_plan_api({}) is None
    assert api_utils.list_payment_plans_api() == []
    assert api_utils.record_payment_plan_installment_api("ppl_1", {}) is None
    assert api_utils.default_payment_plan_api("ppl_1") is None
    assert api_utils.get_tenant_eviction_summary_api("tenant_1") is None
    assert api_utils.session_serve_notice_api("s1", {}) is None
    assert api_utils.session_create_payment_plan_api("s1", {}) is None


def test_accommodations_client_api_utils(monkeypatch):
    """Verify Fair Housing & ADA accommodation API client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    class AccommodationRouter:
        def get(self, url, **kwargs):
            routes = [
                (
                    "/accommodations/metrics",
                    200,
                    {"total_requests": 2, "sla_compliance_rate_pct": 100.0},
                ),
                ("/accommodations", 200, {"requests": [{"id": "acc_1"}], "total": 1}),
                ("/accommodations/summary", 200, {"tenant_id": "tenant_1", "active_requests": 1}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(404, {"detail": "Not found"})

        def post(self, url, **kwargs):
            routes = [
                ("/accommodations", 201, {"id": "acc_new"}),
                ("/accommodations/submit", 201, {"id": "acc_sess"}),
                ("/request-verification", 200, {"id": "acc_1", "status": "verification_requested"}),
                ("/verify", 200, {"id": "acc_1", "verification_status": "verified"}),
                ("/decision", 200, {"id": "acc_1", "status": "approved"}),
                ("/complete", 200, {"id": "acc_1", "status": "completed"}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(400, {"detail": "Bad request"})

    monkeypatch.setattr(api_utils, "requests", AccommodationRouter())

    expected_total = 2
    assert api_utils.get_accommodation_metrics_api()["total_requests"] == expected_total
    assert api_utils.create_accommodation_request_api({"title": "Ramp"})["id"] == "acc_new"
    assert len(api_utils.list_accommodation_requests_api(tenant_id="tenant_1")) == 1
    assert (
        api_utils.request_accommodation_verification_api("acc_1")["status"]
        == "verification_requested"
    )
    assert (
        api_utils.record_accommodation_verification_api(
            "acc_1", {"verification_status": "verified"}
        )["verification_status"]
        == "verified"
    )
    assert (
        api_utils.decide_accommodation_request_api("acc_1", {"decision": "approved"})["status"]
        == "approved"
    )
    assert api_utils.complete_accommodation_request_api("acc_1")["status"] == "completed"
    assert api_utils.get_tenant_accommodations_summary_api("tenant_1")["active_requests"] == 1
    assert api_utils.session_submit_accommodation_api("s1", {"title": "ESA"})["id"] == "acc_sess"


def test_accommodations_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in accommodation API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_accommodation_metrics_api() is None
    assert api_utils.create_accommodation_request_api({}) is None
    assert api_utils.list_accommodation_requests_api() == []
    assert api_utils.request_accommodation_verification_api("acc_1") is None
    assert api_utils.record_accommodation_verification_api("acc_1", {}) is None
    assert api_utils.decide_accommodation_request_api("acc_1", {}) is None
    assert api_utils.complete_accommodation_request_api("acc_1") is None
    assert api_utils.get_tenant_accommodations_summary_api("tenant_1") is None
    assert api_utils.session_submit_accommodation_api("s1", {}) is None


def test_unit_transfers_client_api_utils(monkeypatch):
    """Verify resident unit transfer and waitlist API client helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    class TransferRouter:
        def get(self, url, **kwargs):
            routes = [
                ("/transfers/metrics", 200, {"total_requests": 2, "conversion_rate_pct": 100.0}),
                ("/transfers", 200, {"requests": [{"id": "xfr_1"}], "total": 1}),
                ("/transfers/summary", 200, {"tenant_id": "tenant_1", "active_requests": 1}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(404, {"detail": "Not found"})

        def post(self, url, **kwargs):
            routes = [
                ("/transfers", 201, {"id": "xfr_new"}),
                ("/transfers/submit", 201, {"id": "xfr_sess"}),
                ("/offer-unit", 200, {"id": "xfr_1", "status": "unit_offered"}),
                ("/respond-offer", 200, {"id": "xfr_1", "status": "offer_accepted"}),
                ("/inspection", 200, {"id": "xfr_1", "status": "approved"}),
                ("/complete", 200, {"id": "xfr_1", "status": "completed"}),
            ]
            for suffix, code, payload in routes:
                if url.endswith(suffix):
                    return FakeResponse(code, payload)
            return FakeResponse(400, {"detail": "Bad request"})

    monkeypatch.setattr(api_utils, "requests", TransferRouter())

    expected_total = 2
    assert api_utils.get_transfer_metrics_api()["total_requests"] == expected_total
    assert api_utils.create_transfer_request_api({"desired_bedrooms": 2})["id"] == "xfr_new"
    assert len(api_utils.list_transfer_requests_api(tenant_id="tenant_1")) == 1
    assert (
        api_utils.offer_transfer_unit_api("xfr_1", {"target_unit_id": "unit_202"})["status"]
        == "unit_offered"
    )
    assert (
        api_utils.respond_transfer_offer_api("xfr_1", {"accepted": True})["status"]
        == "offer_accepted"
    )
    assert (
        api_utils.record_transfer_inspection_api("xfr_1", {"inspection_status": "passed"})["status"]
        == "approved"
    )
    assert api_utils.complete_transfer_request_api("xfr_1")["status"] == "completed"
    assert api_utils.get_tenant_transfers_summary_api("tenant_1")["active_requests"] == 1
    assert api_utils.session_submit_transfer_api("s1", {"desired_bedrooms": 2})["id"] == "xfr_sess"


def test_unit_transfers_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in unit transfer API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_transfer_metrics_api() is None
    assert api_utils.create_transfer_request_api({}) is None
    assert api_utils.list_transfer_requests_api() == []
    assert api_utils.offer_transfer_unit_api("xfr_1", {}) is None
    assert api_utils.respond_transfer_offer_api("xfr_1", {}) is None
    assert api_utils.record_transfer_inspection_api("xfr_1", {}) is None
    assert api_utils.complete_transfer_request_api("xfr_1") is None
    assert api_utils.get_tenant_transfers_summary_api("tenant_1") is None
    assert api_utils.session_submit_transfer_api("s1", {}) is None


def test_unit_turnovers_client_api_utils_happy_path(monkeypatch):
    """Verify happy-path calls for all unit turnover client API wrappers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    class TurnoverRouter:
        def get(self, url, **kwargs):
            if url.endswith("/turnovers/metrics"):
                return FakeResponse(200, {"total_turnovers": 2, "active_turnovers": 1})
            if url.endswith("/turnovers"):
                return FakeResponse(200, {"turnovers": [{"id": "trn_1"}], "total": 1})
            if url.endswith("/units/unit_101/turnovers/summary"):
                return FakeResponse(200, {"unit_id": "unit_101", "active_turnovers": 1})
            return FakeResponse(404, {"detail": "Not found"})

        def post(self, url, **kwargs):
            if url.endswith("/turnovers"):
                return FakeResponse(201, {"id": "trn_new"})
            if url.endswith("/tasks"):
                return FakeResponse(201, {"id": "tsk_new"})
            if url.endswith("/qc"):
                return FakeResponse(200, {"id": "trn_1", "status": "rent_ready"})
            if url.endswith("/mark-occupied"):
                return FakeResponse(200, {"id": "trn_1", "status": "occupied"})
            if url.endswith("/turnovers/submit"):
                return FakeResponse(201, {"id": "trn_sess"})
            return FakeResponse(400, {"detail": "Bad request"})

        def patch(self, url, **kwargs):
            if "/tasks/" in url:
                return FakeResponse(200, {"id": "tsk_1", "status": "completed"})
            return FakeResponse(200, {"id": "trn_1", "status": "vacated"})

        def delete(self, url, **kwargs):
            return FakeResponse(200, {"id": "trn_1", "message": "deleted"})

    monkeypatch.setattr(api_utils, "requests", TurnoverRouter())

    expected_total = 2
    assert api_utils.get_turnover_metrics_api()["total_turnovers"] == expected_total
    assert api_utils.list_turnovers_api(unit_id="unit_101", overdue_only=True)["total"] == 1
    assert api_utils.create_turnover_api({"unit_id": "unit_101"})["id"] == "trn_new"
    assert api_utils.update_turnover_api("trn_1", {"status": "vacated"})["status"] == "vacated"
    assert api_utils.delete_turnover_api("trn_1")["id"] == "trn_1"
    assert api_utils.add_turnover_task_api("trn_1", {"title": "Clean"})["id"] == "tsk_new"
    assert (
        api_utils.update_turnover_task_api("trn_1", "tsk_1", {"status": "completed"})["status"]
        == "completed"
    )
    assert api_utils.record_turnover_qc_api("trn_1", {"qc_status": "passed"})["status"] == (
        "rent_ready"
    )
    assert api_utils.mark_turnover_occupied_api("trn_1")["status"] == "occupied"
    assert api_utils.get_unit_turnovers_summary_api("unit_101")["active_turnovers"] == 1
    assert api_utils.session_submit_turnover_api("s1", {})["id"] == "trn_sess"


def test_unit_turnovers_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in unit turnover API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_turnover_metrics_api() is None
    assert api_utils.list_turnovers_api() is None
    assert api_utils.create_turnover_api({}) is None
    assert api_utils.update_turnover_api("trn_1", {}) is None
    assert api_utils.delete_turnover_api("trn_1") is None
    assert api_utils.add_turnover_task_api("trn_1", {}) is None
    assert api_utils.update_turnover_task_api("trn_1", "tsk_1", {}) is None
    assert api_utils.record_turnover_qc_api("trn_1", {}) is None
    assert api_utils.mark_turnover_occupied_api("trn_1") is None
    assert api_utils.get_unit_turnovers_summary_api("unit_101") is None
    assert api_utils.session_submit_turnover_api("s1", {}) is None


def test_assets_client_api_utils_happy_paths(monkeypatch):
    """Verify happy-path responses across all appliance & asset warranty API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    class AssetRouter:
        def get(self, url, **kwargs):
            if url.endswith("/assets/metrics"):
                return FakeResponse(200, {"total_assets": 3})
            if url.endswith("/assets/summary"):
                return FakeResponse(200, {"active_assets": 2})
            return FakeResponse(200, {"assets": [{"id": "ast_1"}], "total": 1})

        def post(self, url, **kwargs):
            if url.endswith("/assets"):
                return FakeResponse(201, {"id": "ast_new"})
            if url.endswith("/service-logs"):
                return FakeResponse(201, {"id": "ast_1", "service_count": 1})
            if url.endswith("/decommission"):
                return FakeResponse(200, {"id": "ast_1", "condition": "decommissioned"})
            if url.endswith("/assets/submit"):
                return FakeResponse(201, {"id": "ast_sess"})
            return FakeResponse(400, {"detail": "Bad request"})

        def patch(self, url, **kwargs):
            return FakeResponse(200, {"id": "ast_1", "condition": "needs_repair"})

        def delete(self, url, **kwargs):
            return FakeResponse(200, {"deleted": True, "id": "ast_1"})

    monkeypatch.setattr(api_utils, "requests", AssetRouter())

    expected_total = 3
    expected_active = 2
    assert api_utils.get_asset_metrics_api()["total_assets"] == expected_total
    assert (
        api_utils.list_assets_api(
            unit_id="unit_4b",
            category="hvac",
            condition="good",
            warranty_status="active",
            recommend_replace=False,
        )["total"]
        == 1
    )
    assert api_utils.create_asset_api({"unit_id": "unit_4b", "name": "HVAC"})["id"] == "ast_new"
    assert api_utils.update_asset_api("ast_1", {"condition": "needs_repair"})["condition"] == (
        "needs_repair"
    )
    assert api_utils.delete_asset_api("ast_1")["deleted"] is True
    assert api_utils.log_asset_service_api("ast_1", {"cost": 100.0})["service_count"] == 1
    assert api_utils.decommission_asset_api("ast_1")["condition"] == "decommissioned"
    assert api_utils.get_unit_assets_summary_api("unit_4b")["active_assets"] == expected_active
    assert api_utils.session_submit_asset_api("s1", {"name": "Microwave"})["id"] == "ast_sess"


def test_assets_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in asset API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_asset_metrics_api() is None
    assert api_utils.list_assets_api() is None
    assert api_utils.create_asset_api({}) is None
    assert api_utils.update_asset_api("ast_1", {}) is None
    assert api_utils.delete_asset_api("ast_1") is None
    assert api_utils.log_asset_service_api("ast_1", {}) is None
    assert api_utils.decommission_asset_api("ast_1") is None
    assert api_utils.get_unit_assets_summary_api("unit_4b") is None
    assert api_utils.session_submit_asset_api("s1", {}) is None


def test_pest_control_client_api_utils(monkeypatch):
    """Verify happy-path calls for all pest control API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    routes = {
        ("get", "/pest-control/metrics"): (200, {"total_reports": 3}),
        ("get", "/pest-control"): (200, {"reports": [], "total": 1}),
        ("post", "/pest-control"): (201, {"id": "pst_new"}),
        ("patch", "/pest-control/pst_1"): (200, {"status": "scheduled"}),
        ("delete", "/pest-control/pst_1"): (200, {"deleted": True}),
        ("post", "/pest-control/pst_1/treatments"): (200, {"status": "treated"}),
        ("post", "/pest-control/pst_1/resolve"): (200, {"status": "resolved"}),
        ("post", "/pest-control/pst_1/cancel"): (200, {"status": "cancelled"}),
        ("get", "/units/unit_101/pest-control/summary"): (200, {"open_reports": 1}),
        ("post", "/sessions/s1/pest-control/submit"): (201, {"id": "pst_sess"}),
    }

    class FakePestRequests:
        def get(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "get" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

        def post(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "post" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

        def patch(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "patch" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

        def delete(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "delete" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

    monkeypatch.setattr(api_utils, "requests", FakePestRequests())

    expected_total = 3
    assert api_utils.get_pest_metrics_api()["total_reports"] == expected_total
    assert (
        api_utils.list_pest_reports_api(
            unit_id="unit_101",
            status="reported",
            severity="high",
            pest_type="ants",
            overdue_only=True,
        )["total"]
        == 1
    )
    assert api_utils.create_pest_report_api({"unit_id": "unit_101"})["id"] == "pst_new"
    assert api_utils.update_pest_report_api("pst_1", {"status": "scheduled"})["status"] == (
        "scheduled"
    )
    assert api_utils.delete_pest_report_api("pst_1")["deleted"] is True
    assert api_utils.log_pest_treatment_api("pst_1", {"cost": 100.0})["status"] == "treated"
    assert api_utils.resolve_pest_report_api("pst_1")["status"] == "resolved"
    assert api_utils.cancel_pest_report_api("pst_1")["status"] == "cancelled"
    assert api_utils.get_unit_pest_summary_api("unit_101")["open_reports"] == 1
    assert api_utils.session_submit_pest_report_api("s1", {"unit_id": "unit_101"})["id"] == (
        "pst_sess"
    )


def test_pest_control_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in pest control API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_pest_metrics_api() is None
    assert api_utils.list_pest_reports_api() is None
    assert api_utils.create_pest_report_api({}) is None
    assert api_utils.update_pest_report_api("pst_1", {}) is None
    assert api_utils.delete_pest_report_api("pst_1") is None
    assert api_utils.log_pest_treatment_api("pst_1", {}) is None
    assert api_utils.resolve_pest_report_api("pst_1") is None
    assert api_utils.cancel_pest_report_api("pst_1") is None
    assert api_utils.get_unit_pest_summary_api("unit_101") is None
    assert api_utils.session_submit_pest_report_api("s1", {}) is None


def test_keys_client_api_utils(monkeypatch):
    """Verify happy-path calls for all key inventory API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    routes = {
        ("get", "/keys/metrics"): (200, {"total_keys": 3}),
        ("get", "/keys"): (200, {"keys": [], "total": 1}),
        ("post", "/keys"): (201, {"id": "key_new"}),
        ("patch", "/keys/key_1"): (200, {"lockbox_location": "Board B-1"}),
        ("delete", "/keys/key_1"): (200, {"deleted": True}),
        ("post", "/keys/key_1/checkout"): (200, {"status": "checked_out"}),
        ("post", "/keys/key_1/return"): (200, {"status": "available"}),
        ("post", "/keys/key_1/report-lost"): (200, {"status": "rekey_pending"}),
        ("post", "/keys/key_1/rekey"): (200, {"status": "available"}),
        ("get", "/units/unit_101/keys/summary"): (200, {"total_keys": 1}),
        ("post", "/sessions/s1/keys/report-lost"): (201, {"id": "key_sess"}),
    }

    class FakeKeyRequests:
        def get(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "get" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

        def post(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "post" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

        def patch(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "patch" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

        def delete(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "delete" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

    monkeypatch.setattr(api_utils, "requests", FakeKeyRequests())

    expected_total = 3
    assert api_utils.get_key_metrics_api()["total_keys"] == expected_total
    assert (
        api_utils.list_keys_api(
            unit_id="unit_101",
            key_type="unit",
            status="available",
            overdue_only=True,
        )["total"]
        == 1
    )
    assert api_utils.create_key_api({"unit_id": "unit_101", "key_tag": "K-1"})["id"] == "key_new"
    assert api_utils.update_key_api("key_1", {"lockbox_location": "Board B-1"})[
        "lockbox_location"
    ] == "Board B-1"
    assert api_utils.delete_key_api("key_1")["deleted"] is True
    assert api_utils.checkout_key_api("key_1", {"borrower_name": "Alex"})["status"] == (
        "checked_out"
    )
    assert api_utils.return_key_api("key_1")["status"] == "available"
    assert api_utils.report_key_lost_api("key_1")["status"] == "rekey_pending"
    assert api_utils.complete_rekey_api("key_1", {"rekey_cost": 90.0})["status"] == "available"
    assert api_utils.get_unit_keys_summary_api("unit_101")["total_keys"] == 1
    assert (
        api_utils.session_report_lost_key_api("s1", {"unit_id": "unit_101", "key_tag": "K-1"})[
            "id"
        ]
        == "key_sess"
    )


def test_keys_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in key inventory API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_key_metrics_api() is None
    assert api_utils.list_keys_api() is None
    assert api_utils.create_key_api({}) is None
    assert api_utils.update_key_api("key_1", {}) is None
    assert api_utils.delete_key_api("key_1") is None
    assert api_utils.checkout_key_api("key_1", {}) is None
    assert api_utils.return_key_api("key_1") is None
    assert api_utils.report_key_lost_api("key_1") is None
    assert api_utils.complete_rekey_api("key_1") is None
    assert api_utils.get_unit_keys_summary_api("unit_101") is None
    assert api_utils.session_report_lost_key_api("s1", {}) is None


def test_waste_client_api_utils(monkeypatch):
    """Verify happy-path calls for all waste & recycling API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)

    routes = {
        ("get", "/waste/metrics"): (200, {"total_requests": 3}),
        ("get", "/waste"): (200, {"requests": [], "total": 1}),
        ("post", "/waste"): (201, {"id": "wst_new"}),
        ("patch", "/waste/wst_1"): (200, {"status": "scheduled"}),
        ("delete", "/waste/wst_1"): (200, {"deleted": True}),
        ("post", "/waste/wst_1/logs"): (200, {"total_disposal_fee": 45.0}),
        ("post", "/waste/wst_1/fine"): (200, {"status": "fined"}),
        ("post", "/waste/wst_1/complete"): (200, {"status": "completed"}),
        ("post", "/waste/wst_1/cancel"): (200, {"status": "cancelled"}),
        ("get", "/units/unit_101/waste/summary"): (200, {"open_requests": 1}),
        ("post", "/sessions/s1/waste/submit"): (201, {"id": "wst_sess"}),
    }

    class FakeWasteRequests:
        def get(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "get" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

        def post(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "post" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

        def patch(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "patch" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

        def delete(self, url, **kwargs):
            for (method, path), (code, data) in routes.items():
                if method == "delete" and url.endswith(path):
                    return FakeResponse(code, data)
            return FakeResponse(404, {})

    monkeypatch.setattr(api_utils, "requests", FakeWasteRequests())

    expected_total = 3
    assert api_utils.get_waste_metrics_api()["total_requests"] == expected_total
    assert (
        api_utils.list_waste_requests_api(
            unit_id="unit_101",
            category="bulk_pickup",
            status="scheduled",
            violations_only=True,
            overdue_only=True,
        )["total"]
        == 1
    )
    assert api_utils.create_waste_request_api({"unit_id": "unit_101"})["id"] == "wst_new"
    assert api_utils.update_waste_request_api("wst_1", {"status": "scheduled"})["status"] == (
        "scheduled"
    )
    assert api_utils.delete_waste_request_api("wst_1")["deleted"] is True
    assert api_utils.log_waste_action_api("wst_1", {"fee": 45.0})["total_disposal_fee"] > 0
    assert api_utils.assess_waste_fine_api("wst_1", {"fine_amount": 50.0})["status"] == "fined"
    assert api_utils.complete_waste_request_api("wst_1")["status"] == "completed"
    assert api_utils.cancel_waste_request_api("wst_1")["status"] == "cancelled"
    assert api_utils.get_unit_waste_summary_api("unit_101")["open_requests"] == 1
    assert api_utils.session_submit_waste_api("s1", {"unit_id": "unit_101"})["id"] == "wst_sess"


def test_waste_client_api_utils_errors(monkeypatch):
    """Verify error handling and network exceptions in waste API helpers."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(api_utils, "st", fake_st)
    monkeypatch.setattr(api_utils, "requests", BoomRequests())

    assert api_utils.get_waste_metrics_api() is None
    assert api_utils.list_waste_requests_api() is None
    assert api_utils.create_waste_request_api({}) is None
    assert api_utils.update_waste_request_api("wst_1", {}) is None
    assert api_utils.delete_waste_request_api("wst_1") is None
    assert api_utils.log_waste_action_api("wst_1", {}) is None
    assert api_utils.assess_waste_fine_api("wst_1", {}) is None
    assert api_utils.complete_waste_request_api("wst_1") is None
    assert api_utils.cancel_waste_request_api("wst_1") is None
    assert api_utils.get_unit_waste_summary_api("unit_101") is None
    assert api_utils.session_submit_waste_api("s1", {}) is None
