import importlib
import sys

import pytest
import requests
from app import api_utils, chat_interface, sidebar
from tests.fake_streamlit import FakeStreamlit


@pytest.fixture(autouse=True)
def _block_unmocked_http(monkeypatch):
    """Fail fast on unmocked HTTP calls in UI unit tests instead of waiting for TCP timeouts."""

    def _fail_fast(*args, **kwargs):
        raise requests.exceptions.ConnectionError("Unmocked HTTP call in UI unit test")

    monkeypatch.setattr(api_utils.requests, "get", _fail_fast)
    monkeypatch.setattr(api_utils.requests, "post", _fail_fast)
    monkeypatch.setattr(api_utils.requests, "patch", _fail_fast)
    monkeypatch.setattr(api_utils.requests, "delete", _fail_fast)


def _session_state(messages=None, session_id=None):
    st = FakeStreamlit()
    st.session_state["messages"] = messages if messages is not None else []
    st.session_state["session_id"] = session_id
    return st


# --- chat_interface -------------------------------------------------------


def test_render_feedback_widget_posts_once(monkeypatch):
    st = _session_state(messages=[{"role": "human", "content": "q"}])
    st.values["feedback_s1_1"] = 0  # thumbs up
    monkeypatch.setattr(chat_interface, "st", st)

    submitted = []

    def fake_submit(sid, rating):
        submitted.append((sid, rating))
        return True

    monkeypatch.setattr(chat_interface, "submit_feedback", fake_submit)

    chat_interface._render_feedback_widget("s1")
    chat_interface._render_feedback_widget("s1")

    assert submitted == [("s1", 1)]
    assert st.toasts == ["Thanks for the feedback!"]
    assert st.session_state["rated_feedback"]["feedback_s1_1"] == 0


def test_render_feedback_widget_no_selection_does_not_submit(monkeypatch):
    st = _session_state(messages=[{"role": "human", "content": "q"}])
    monkeypatch.setattr(chat_interface, "st", st)
    called = []
    monkeypatch.setattr(
        chat_interface, "submit_feedback", lambda sid, rating: called.append(rating)
    )  # noqa: E501

    chat_interface._render_feedback_widget("s1")

    assert called == []


def test_handle_streaming_response_parses_answer_and_sources(monkeypatch):
    st = _session_state()
    monkeypatch.setattr(chat_interface, "st", st)
    lines = [
        "data: Hello",
        "",
        "event: sources",
        'data: [{"filename": "a.pdf", "page": 2}]',
        "",
        "data: world",
        "",
    ]
    monkeypatch.setattr(chat_interface, "get_api_stream_response", lambda *a, **k: iter(lines))

    answer, sources, session_id = chat_interface._handle_streaming_response(
        "q", "s1", "gpt-4o-mini"
    )

    assert answer == "Helloworld"
    assert sources == [{"filename": "a.pdf", "page": 2}]
    assert session_id == "s1"
    assert st.errors == []


def test_handle_streaming_response_no_stream_returns_none(monkeypatch):
    st = _session_state()
    monkeypatch.setattr(chat_interface, "st", st)
    monkeypatch.setattr(chat_interface, "get_api_stream_response", lambda *a, **k: None)

    assert chat_interface._handle_streaming_response("q", "s1", "m") == (None, None, None)


def test_handle_streaming_response_error_event_aborts(monkeypatch):
    st = _session_state()
    monkeypatch.setattr(chat_interface, "st", st)
    lines = ["data: partial", "", "event: error", "data: Failed to generate response", ""]
    monkeypatch.setattr(chat_interface, "get_api_stream_response", lambda *a, **k: iter(lines))

    result = chat_interface._handle_streaming_response("q", "s1", "m")

    assert result == (None, None, None)
    assert st.errors == ["Failed to generate response"]


def test_handle_streaming_response_ignores_invalid_sources_json(monkeypatch):
    st = _session_state()
    monkeypatch.setattr(chat_interface, "st", st)
    lines = ["data: ok", "", "event: sources", "data: {not json", ""]
    monkeypatch.setattr(chat_interface, "get_api_stream_response", lambda *a, **k: iter(lines))

    answer, sources, _ = chat_interface._handle_streaming_response("q", "s1", "m")

    assert answer == "ok"
    assert sources == []


def test_handle_non_streaming_response_success(monkeypatch):
    st = _session_state()
    monkeypatch.setattr(chat_interface, "st", st)
    monkeypatch.setattr(
        chat_interface,
        "get_api_response",
        lambda *a, **k: {"answer": "hi", "sources": [{"filename": "a.pdf"}], "session_id": "s9"},
    )

    answer, sources, session_id = chat_interface._handle_non_streaming_response("q", "s1", "m")

    assert (answer, sources, session_id) == ("hi", [{"filename": "a.pdf"}], "s9")


def test_handle_non_streaming_response_none_returns_none(monkeypatch):
    st = _session_state()
    monkeypatch.setattr(chat_interface, "st", st)
    monkeypatch.setattr(chat_interface, "get_api_response", lambda *a, **k: None)

    assert chat_interface._handle_non_streaming_response("q", "s1", "m") == (None, None, None)


@pytest.mark.parametrize("streaming", [True, False])
def test_display_chat_interface_submits_and_records_message(monkeypatch, streaming):
    st = _session_state(messages=[], session_id="old")
    st.values["use_streaming"] = streaming
    st._chat_input_value = "hello there"
    monkeypatch.setattr(chat_interface, "st", st)

    handler = "_handle_streaming_response" if streaming else "_handle_non_streaming_response"
    other = "_handle_non_streaming_response" if streaming else "_handle_streaming_response"
    monkeypatch.setattr(chat_interface, handler, lambda *a, **k: ("hi back", [], "new-s1"))
    monkeypatch.setattr(chat_interface, other, lambda *a, **k: None)

    chat_interface.display_chat_interface()

    assert st.session_state["messages"] == [
        {"role": "user", "content": "hello there"},
        {"role": "assistant", "content": "hi back"},
    ]
    assert st.session_state["session_id"] == "new-s1"


def test_display_chat_interface_failed_response_keeps_session(monkeypatch):
    st = _session_state(messages=[], session_id="old")
    st.values["use_streaming"] = False
    st._chat_input_value = "hello"
    monkeypatch.setattr(chat_interface, "st", st)
    monkeypatch.setattr(
        chat_interface, "_handle_non_streaming_response", lambda *a, **k: (None, None, None)
    )

    chat_interface.display_chat_interface()

    assert st.session_state["session_id"] == "old"
    assert st.errors == ["Failed to get a response from the API. Please try again."]
    assert st.session_state["messages"] == [{"role": "user", "content": "hello"}]


@pytest.mark.parametrize("streaming", [True, False])
def test_display_chat_interface_forwards_doc_filters_and_hybrid(monkeypatch, streaming):
    st = _session_state(messages=[], session_id="old")
    st.values["use_streaming"] = streaming
    st._chat_input_value = "query"
    st.session_state["selected_doc_ids"] = [3, 7]
    st.session_state["use_hybrid"] = True
    monkeypatch.setattr(chat_interface, "st", st)

    handler = "_handle_streaming_response" if streaming else "_handle_non_streaming_response"
    other = "_handle_non_streaming_response" if streaming else "_handle_streaming_response"
    captured = {}

    def fake_handler(*args, **kwargs):
        captured["file_ids"] = args[6]
        captured["use_hybrid"] = args[7]
        return ("hi", [], "new-s1")

    monkeypatch.setattr(chat_interface, handler, fake_handler)
    monkeypatch.setattr(chat_interface, other, lambda *a, **k: None)

    chat_interface.display_chat_interface()

    assert captured == {"file_ids": [3, 7], "use_hybrid": True}


def test_handle_streaming_response_forwards_file_ids_and_hybrid(monkeypatch):
    st = _session_state()
    monkeypatch.setattr(chat_interface, "st", st)
    captured = {}

    def fake_stream(*args, **kwargs):
        captured["args"] = args
        return iter(["data: hi", ""])

    monkeypatch.setattr(chat_interface, "get_api_stream_response", fake_stream)

    chat_interface._handle_streaming_response(
        "q", "s1", "m", None, None, None, [3, 7], True, None, None
    )

    assert captured["args"] == (
        "q",
        "s1",
        "m",
        None,
        None,
        None,
        [3, 7],
        True,
        None,
        None,
    )


def test_handle_non_streaming_response_forwards_file_ids_and_hybrid(monkeypatch):
    st = _session_state()
    monkeypatch.setattr(chat_interface, "st", st)
    captured = {}

    def fake_response(*args, **kwargs):
        captured["args"] = args
        return {"answer": "hi", "sources": [], "session_id": "s1"}

    monkeypatch.setattr(chat_interface, "get_api_response", fake_response)

    chat_interface._handle_non_streaming_response(
        "q", "s1", "m", None, None, None, [3, 7], True, None, None
    )

    assert captured["args"] == ("q", "s1", "m", None, None, None, [3, 7], True, None, None)


# --- sidebar ---------------------------------------------------------------


def test_default_model_index_matches_settings_default():
    expected = sidebar.MODEL_OPTIONS.index("gpt-4o-mini")
    assert sidebar.get_default_model_index() == expected


def test_render_health_status_healthy(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_health", lambda: {"status": "ok", "version": "0.20.0"})

    sidebar._render_health_status()

    assert st.successes == ["Backend: ok (0.20.0)"]


def test_render_health_status_unavailable(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_health", lambda: None)

    sidebar._render_health_status()

    assert st.errors == ["Backend unavailable"]


def test_render_reset_chat(monkeypatch):
    st = _session_state(messages=[{"role": "user", "content": "x"}], session_id="s1")
    st.buttons["Reset Chat"] = True
    monkeypatch.setattr(sidebar, "st", st)

    sidebar._render_reset_chat()

    assert st.session_state["messages"] == []
    assert st.session_state["session_id"] is None
    assert st.reruns == 1


def test_render_session_history_empty(monkeypatch):
    st = FakeStreamlit()
    st.session_state["sessions"] = []
    monkeypatch.setattr(sidebar, "st", st)

    sidebar._render_session_history()

    assert any(c.fn == "caption" for c in st.calls)


@pytest.mark.parametrize(
    "session",
    [
        {"session_id": "s1", "message_count": 3, "preview": "Hi", "label": "Project"},
        {"session_id": "s1", "message_count": 3, "preview": "Hi"},
    ],
)
def test_render_session_history_builds_labels(monkeypatch, session):
    st = FakeStreamlit()
    st.session_state["sessions"] = [session]
    st.values["session_picker"] = "(current)"
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [session])

    sidebar._render_session_history()

    selectbox_calls = [c for c in st.calls if c.fn == "selectbox"]
    EXPECTED_SELECTBOX_COUNT = 4
    assert len(selectbox_calls) == EXPECTED_SELECTBOX_COUNT
    # The session picker is one of the selectbox calls
    session_picker_call = next(c for c in selectbox_calls if c.args[0] == "Open a session")
    labels = session_picker_call.kwargs["format_func"]
    assert "msgs)" in labels(session["session_id"])


def test_render_session_history_load_session(monkeypatch):
    history = [{"role": "human", "content": "old q"}]
    st = _session_state(messages=[], session_id=None)
    st.session_state["sessions"] = [{"session_id": "s1", "message_count": 1, "preview": "q"}]
    st.values["session_picker"] = "s1"
    st.buttons["Load Session"] = True
    st.buttons["Delete"] = False
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_session_history", lambda sid: history)

    sidebar._render_session_history()

    assert st.session_state["session_id"] == "s1"
    assert st.session_state["messages"] == [{"role": "human", "content": "old q"}]
    assert st.reruns == 1


def test_render_collection_picker_all_collections(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    seen = []
    monkeypatch.setattr(sidebar, "list_collections", lambda: ["default"])
    monkeypatch.setattr(sidebar, "list_documents", lambda collection: seen.append(collection) or [])

    active = sidebar._render_collection_picker()

    assert active is None
    assert st.session_state["active_collection"] is None
    assert seen == []  # docs_collection unset matches active None


def test_render_collection_picker_active_rename(monkeypatch):
    st = FakeStreamlit()
    st.values["collection_picker"] = "rentals"
    st.values["rename_collection"] = "rentals-v2"
    st.buttons["Rename"] = True
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_collections", lambda: ["default", "rentals"])
    renamed = {"collection": "rentals-v2"}
    call_log = []

    def fake_rename(active, new):
        call_log.append((active, new))
        return renamed

    monkeypatch.setattr(sidebar, "rename_collection", fake_rename)
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])

    sidebar._render_collection_picker()

    assert call_log == [("rentals", "rentals-v2")]
    assert st.reruns == 1  # renamed after success


def test_render_ops_metrics_unavailable(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_metrics", lambda: None)

    sidebar._render_ops_metrics()

    assert any(c.fn == "caption" for c in st.calls)


def test_render_ops_metrics_aggregates_latency(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    metrics = {
        "chat_requests": 2,
        "stream_requests": 1,
        "uploads": 1,
        "deletes": 1,
        "chat_errors": 1,
        "prompt_tokens_est": 100,
        "completion_tokens_est": 200,
        "latency_avg_seconds_chat": 1.5,
    }
    monkeypatch.setattr(sidebar, "get_metrics", lambda: metrics)
    monkeypatch.setattr(
        sidebar, "get_stats", lambda: {"documents": 3, "collections": 1, "sessions": 2}
    )
    monkeypatch.setattr(sidebar, "get_quota", lambda: {"unlimited": True})

    sidebar._render_ops_metrics()

    labels = [c.args[0] for c in st.calls if c.fn == "metric"]
    assert "Requests" in labels and "Errors" in labels
    assert "Daily token quota left (est.)" not in labels


def test_render_upload_document_single_file(monkeypatch):
    upload = type("F", (), {"name": "a.pdf", "type": "application/pdf"})()
    st = FakeStreamlit(uploads=[upload])
    st.session_state["active_collection"] = "rentals"
    st.buttons["Upload"] = True
    monkeypatch.setattr(sidebar, "st", st)
    seen = []

    def fake_upload(file, collection):
        seen.append(collection)
        return {"file_id": "abc"}

    monkeypatch.setattr(sidebar, "upload_document", fake_upload)
    monkeypatch.setattr(sidebar, "list_collections", lambda: ["rentals"])
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])

    sidebar._render_upload_document("rentals")

    assert seen == ["rentals"]
    assert st.successes == ["File 'a.pdf' uploaded successfully with ID abc."]


def test_render_document_list_delete(monkeypatch):
    st = FakeStreamlit()
    doc = {"filename": "a.pdf", "id": "doc-1", "collection": "default", "upload_timestamp": "t"}
    st.session_state["documents"] = [doc]
    st.buttons["Delete Selected Document"] = True
    monkeypatch.setattr(sidebar, "st", st)
    deleted = []
    monkeypatch.setattr(
        sidebar, "delete_document", lambda fid: deleted.append(fid) or {"deleted": True}
    )
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])

    sidebar._render_document_list()

    assert deleted == ["doc-1"]
    assert st.successes == ["Document with ID doc-1 deleted successfully."]


def test_render_document_list_empty_is_noop(monkeypatch):
    st = FakeStreamlit()
    st.session_state["documents"] = []
    monkeypatch.setattr(sidebar, "st", st)

    sidebar._render_document_list()

    assert not any(c.fn in {"selectbox", "button"} for c in st.calls)


def test_render_retrieval_filters_with_documents(monkeypatch):
    st = FakeStreamlit()
    docs = [
        {"filename": "a.pdf", "id": 3},
        {"filename": "b.pdf", "id": 7},
    ]
    st.session_state["documents"] = docs
    monkeypatch.setattr(sidebar, "st", st)
    st.values["selected_doc_ids"] = [7]

    sidebar._render_retrieval_filters()

    multiselects = [c for c in st.calls if c.fn == "multiselect"]
    assert len(multiselects) == 1
    assert multiselects[0].kwargs["options"] == [3, 7]
    assert multiselects[0].kwargs["key"] == "selected_doc_ids"
    assert multiselects[0].kwargs["format_func"](7) == "b.pdf"
    checkboxes = [c for c in st.calls if c.fn == "checkbox"]
    EXPECTED_CHECKBOX_COUNT = 2
    assert len(checkboxes) == EXPECTED_CHECKBOX_COUNT
    assert checkboxes[0].kwargs["key"] == "use_hybrid"
    assert checkboxes[1].kwargs["key"] == "use_cross_encoder_rerank"


def test_render_retrieval_filters_without_documents_resets(monkeypatch):
    st = FakeStreamlit()
    st.session_state["documents"] = []
    st.session_state["selected_doc_ids"] = [3]
    monkeypatch.setattr(sidebar, "st", st)

    sidebar._render_retrieval_filters()

    assert st.session_state["selected_doc_ids"] == []
    assert not any(c.fn == "multiselect" for c in st.calls)


def test_render_collection_picker_resets_doc_filter_on_scope_change(monkeypatch):
    st = FakeStreamlit()
    st.values["collection_picker"] = "rentals"
    st.session_state["docs_collection"] = "old"
    st.session_state["selected_doc_ids"] = [3]
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_collections", lambda: ["default", "rentals"])
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])

    sidebar._render_collection_picker()

    assert st.session_state["selected_doc_ids"] == []


def test_render_session_export_download(monkeypatch):
    st = _session_state()
    st.session_state["export_session_id"] = "s1"
    st.session_state["export_text"] = "# transcript"
    monkeypatch.setattr(sidebar, "st", st)

    sidebar._render_session_export("s1")

    downloads = [c for c in st.calls if c.fn == "download_button"]
    assert len(downloads) == 1
    assert downloads[0].kwargs["file_name"] == "s1.md"


def test_render_session_history_refresh_and_actions(monkeypatch):
    st = _session_state()
    st.buttons["Refresh Sessions"] = True
    monkeypatch.setattr(sidebar, "st", st)
    called = []
    sessions_data = [{"session_id": "s1", "label": "First", "message_count": 2}]
    monkeypatch.setattr(sidebar, "list_sessions", lambda: (called.append("list"), sessions_data)[1])

    sidebar._render_session_history()
    assert "list" in called
    assert st.session_state["sessions"] == sessions_data


def test_render_session_history_rename_flow(monkeypatch):
    st = _session_state()
    st.session_state["sessions"] = [{"session_id": "s1", "label": "Old", "message_count": 2}]
    st.values["session_picker"] = "s1"
    st.values["rename_session"] = "New Label"
    st.buttons["Rename"] = True
    monkeypatch.setattr(sidebar, "st", st)
    renamed = []
    monkeypatch.setattr(
        sidebar, "rename_session", lambda sid, lbl: (renamed.append((sid, lbl)), True)[1]
    )
    monkeypatch.setattr(
        sidebar,
        "list_sessions",
        lambda: [{"session_id": "s1", "label": "New Label", "message_count": 2}],
    )

    sidebar._render_session_history()
    assert renamed == [("s1", "New Label")]
    assert st.reruns == 1


def test_render_session_history_load_flow(monkeypatch):
    st = _session_state()
    st.session_state["sessions"] = [{"session_id": "s1", "label": "Old", "message_count": 1}]
    st.values["session_picker"] = "s1"
    st.buttons["Load Session"] = True
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(
        sidebar, "get_session_history", lambda sid: [{"role": "human", "content": "hello"}]
    )

    sidebar._render_session_history()
    assert st.session_state["session_id"] == "s1"
    assert st.session_state["messages"] == [{"role": "human", "content": "hello"}]
    assert st.reruns == 1


def test_render_session_history_delete_flow(monkeypatch):
    st = _session_state(session_id="s1", messages=[{"role": "human", "content": "hi"}])
    st.session_state["sessions"] = [{"session_id": "s1", "label": "Old", "message_count": 1}]
    st.session_state["export_text"] = "old text"
    st.session_state["export_session_id"] = "s1"
    st.values["session_picker"] = "s1"
    st.buttons["Delete"] = True
    monkeypatch.setattr(sidebar, "st", st)
    deleted = []
    monkeypatch.setattr(sidebar, "delete_session", lambda sid: (deleted.append(sid), True)[1])
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [])

    sidebar._render_session_history()
    assert deleted == ["s1"]
    assert st.session_state["session_id"] is None
    assert st.session_state["messages"] == []
    assert "export_text" not in st.session_state
    assert st.reruns == 1


def test_render_session_export_prepare_button(monkeypatch):
    st = _session_state()
    st.buttons["Prepare Export"] = True
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "export_session", lambda sid: "# Export content")

    sidebar._render_session_export("s1")
    assert st.session_state["export_text"] == "# Export content"
    assert st.session_state["export_session_id"] == "s1"


def test_render_collection_picker_rename_and_delete(monkeypatch):
    # Test rename
    st = FakeStreamlit()
    st.session_state["collections"] = ["default", "clients-old"]
    st.values["collection_picker"] = "clients-old"
    st.values["rename_collection"] = "clients-new"
    st.buttons["Rename"] = True
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "rename_collection", lambda old, new: {"collection": new})
    monkeypatch.setattr(sidebar, "list_collections", lambda: ["default", "clients-new"])
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])

    sidebar._render_collection_picker()
    assert st.session_state["active_collection"] == "clients-new"
    assert st.reruns == 1

    # Test delete
    st_del = FakeStreamlit()
    st_del.session_state["collections"] = ["default", "clients-old"]
    st_del.values["collection_picker"] = "clients-old"
    st_del.buttons["Delete"] = True
    monkeypatch.setattr(sidebar, "st", st_del)
    monkeypatch.setattr(sidebar, "delete_collection", lambda name: True)
    monkeypatch.setattr(sidebar, "list_collections", lambda: ["default"])
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])

    sidebar._render_collection_picker()
    assert st_del.session_state["active_collection"] is None
    assert st_del.reruns == 1


def test_render_upload_document_bulk_results(monkeypatch):
    st = FakeStreamlit()
    f1 = type("F", (), {"name": "doc1.txt"})()
    f2 = type("F", (), {"name": "doc2.txt"})()
    st.uploads = [f1, f2]
    st.buttons["Upload"] = True
    monkeypatch.setattr(sidebar, "st", st)
    bulk_result = {
        "uploaded": 1,
        "failed": 1,
        "results": [
            {"filename": "doc1.txt", "status": "ok"},
            {"filename": "doc2.txt", "status": "error", "detail": "corrupted file"},
        ],
    }
    monkeypatch.setattr(sidebar, "upload_documents", lambda files, target: bulk_result)
    monkeypatch.setattr(sidebar, "list_collections", lambda: ["default"])
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])

    sidebar._render_upload_document("default")
    assert any("Uploaded 1 of 2 files." in s for s in st.successes)
    assert any("doc2.txt: corrupted file" in e for e in st.errors)


def test_render_refresh_documents_button(monkeypatch):
    st = FakeStreamlit()
    st.buttons["Refresh Document List"] = True
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [{"id": 99, "filename": "x.pdf"}])

    sidebar._render_refresh_documents("default")
    assert st.session_state["documents"] == [{"id": 99, "filename": "x.pdf"}]


def test_render_document_list_delete_error(monkeypatch):
    st = FakeStreamlit()
    st.session_state["documents"] = [
        {"id": 10, "filename": "contract.pdf", "upload_timestamp": "2026-09-01"}
    ]
    st.values["Select a document to delete"] = 10
    st.buttons["Delete Selected Document"] = True
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "delete_document", lambda fid: None)

    sidebar._render_document_list()
    assert any("Failed to delete document with ID 10." in e for e in st.errors)


def test_render_ops_metrics_quota_and_latencies(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    metrics = {
        "chat_requests": 10,
        "stream_requests": 5,
        "uploads": 2,
        "deletes": 1,
        "chat_errors": 0,
        "upload_errors": 0,
        "prompt_tokens_est": 120,
        "completion_tokens_est": 80,
        "latency_avg_seconds_chat": 0.45,
        "latency_avg_seconds_search": 0.12,
    }
    monkeypatch.setattr(sidebar, "get_metrics", lambda: metrics)
    monkeypatch.setattr(
        sidebar, "get_stats", lambda: {"documents": 5, "collections": 2, "sessions": 3}
    )
    expected_remaining = 4500
    monkeypatch.setattr(
        sidebar, "get_quota", lambda: {"unlimited": False, "remaining": expected_remaining}
    )

    sidebar._render_ops_metrics()

    metric_calls = [c for c in st.calls if c.fn == "metric"]
    labels = [c.args[0] for c in metric_calls]
    assert "Daily token quota left (est.)" in labels
    assert any(
        c.args[1] == expected_remaining
        for c in metric_calls
        if c.args[0] == "Daily token quota left (est.)"
    )

    write_calls = [c for c in st.calls if c.fn == "write"]
    written_text = [c.args[0] for c in write_calls]
    assert any("chat: 0.45" in text for text in written_text)
    assert any("search: 0.12" in text for text in written_text)


def test_display_sidebar_complete(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_health", lambda: {"status": "ok", "version": "0.20.0"})
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [])
    monkeypatch.setattr(sidebar, "list_collections", lambda: ["default"])
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])
    monkeypatch.setattr(sidebar, "get_metrics", lambda: {"chat_requests": 1})
    monkeypatch.setattr(sidebar, "get_stats", lambda: None)
    monkeypatch.setattr(sidebar, "get_quota", lambda: None)
    monkeypatch.setattr(sidebar, "list_feedback", lambda **kw: {"items": [], "total": 0})
    monkeypatch.setattr(sidebar, "list_macro_categories", lambda: [])
    monkeypatch.setattr(sidebar, "list_macros", lambda **kw: [])
    monkeypatch.setattr(sidebar, "list_webhooks", lambda: [])
    monkeypatch.setattr(sidebar, "list_webhook_deliveries", lambda **kw: {"items": [], "total": 0})
    monkeypatch.setattr(sidebar, "get_sla_compliance_analytics", lambda: None)
    monkeypatch.setattr(sidebar, "list_sla_policies", lambda: [])

    sidebar.display_sidebar()
    assert any(c.fn == "caption" for c in st.calls)


def test_render_session_history_search_filter(monkeypatch):
    st = _session_state()
    st.session_state["sessions"] = [
        {"session_id": "s1", "label": "Lease", "message_count": 2},
        {"session_id": "s2", "label": "Maintenance", "message_count": 1},
    ]
    st.values["session_search_query"] = "maintenance"
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "search_sessions", lambda q: [{"session_id": "s2"}])

    sidebar._render_session_history()
    picker_calls = [c for c in st.calls if c.fn == "selectbox" and c.args[0] == "Open a session"]
    assert len(picker_calls) == 1
    options = picker_calls[0].kwargs["options"]
    assert "(current)" in options
    assert "s2" in options
    assert "s1" not in options

    st_none = _session_state()
    st_none.session_state["sessions"] = [
        {"session_id": "s1", "label": "Lease", "message_count": 2},
    ]
    st_none.values["session_search_query"] = "nonexistent"
    monkeypatch.setattr(sidebar, "st", st_none)
    monkeypatch.setattr(sidebar, "search_sessions", lambda q: [])

    sidebar._render_session_history()
    captions = [c.args[0] for c in st_none.calls if c.fn == "caption"]
    assert "No matching conversations found." in captions


def test_render_document_inspector(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)

    st.session_state["documents"] = []
    sidebar._render_document_inspector()
    assert not any(c.fn == "expander" for c in st.calls)

    doc_id = 42
    st.session_state["documents"] = [{"id": doc_id, "filename": "test.pdf"}]
    st.values["inspect_doc_id"] = doc_id
    st.buttons["Load Details"] = True
    fake_details = {
        "id": doc_id,
        "filename": "test.pdf",
        "chunk_count": 1,
        "sha256": "1234567890abcdef123456",
        "chunks": [{"chunk_index": 0, "page": 1, "preview": "Hello chunk preview"}],
    }
    monkeypatch.setattr(sidebar, "get_document_details", lambda fid: fake_details)

    sidebar._render_document_inspector()
    assert st.session_state["inspect_doc_details"] == fake_details
    markdowns = [c.args[0] for c in st.calls if c.fn == "markdown"]
    assert any("Total chunks" in m for m in markdowns)
    texts = [c.args[0] for c in st.calls if c.fn == "text"]
    assert "Hello chunk preview" in texts


def test_render_document_inspector_displays_chunking_settings(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)

    doc_id = 42
    st.session_state["documents"] = [{"id": doc_id, "filename": "terms.pdf"}]
    st.values["inspect_doc_id"] = doc_id
    fake_details = {
        "id": doc_id,
        "filename": "terms.pdf",
        "chunk_count": 3,
        "chunking_strategy": "semantic",
        "chunk_size": 450,
        "chunk_overlap": 45,
        "chunks": [],
    }
    st.session_state["inspect_doc_details"] = fake_details

    sidebar._render_document_inspector()
    markdowns = [c.args[0] for c in st.calls if c.fn == "markdown"]
    assert any("Semantic" in m for m in markdowns)
    assert any("450" in m and "45" in m for m in markdowns)


def test_render_document_inspector_rechunk_action(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)

    doc_id = 42
    st.session_state["documents"] = [{"id": doc_id, "filename": "terms.pdf"}]
    st.values["inspect_doc_id"] = doc_id
    initial_details = {
        "id": doc_id,
        "filename": "terms.pdf",
        "chunk_count": 2,
        "chunking_strategy": "recursive",
        "chunk_size": 1000,
        "chunk_overlap": 200,
        "chunks": [],
    }
    st.session_state["inspect_doc_details"] = initial_details
    st.values[f"rechunk_strat_{doc_id}"] = "semantic"
    st.values[f"rechunk_size_{doc_id}"] = 500
    st.values[f"rechunk_overlap_{doc_id}"] = 50
    st.buttons[f"rechunk_btn_{doc_id}"] = True

    updated_details = {
        "id": doc_id,
        "filename": "terms.pdf",
        "chunk_count": 4,
        "chunking_strategy": "semantic",
        "chunk_size": 500,
        "chunk_overlap": 50,
        "chunks": [],
    }
    rechunk_called = []

    def fake_rechunk(file_id, chunking_strategy, chunk_size, chunk_overlap):
        rechunk_called.append((file_id, chunking_strategy, chunk_size, chunk_overlap))
        return updated_details

    monkeypatch.setattr(sidebar, "rechunk_document", fake_rechunk)

    sidebar._render_document_inspector()
    assert len(rechunk_called) == 1
    assert rechunk_called[0] == (doc_id, "semantic", 500, 50)
    assert st.session_state["inspect_doc_details"] == updated_details
    assert st.reruns == 1
    assert any("re-chunked successfully" in s for s in st.successes)


def test_render_document_list_bulk_delete(monkeypatch):
    st = FakeStreamlit()
    doc_ids = [10, 11]
    st.session_state["documents"] = [
        {"id": 10, "filename": "a.pdf", "upload_timestamp": "2026-09-01"},
        {"id": 11, "filename": "b.pdf", "upload_timestamp": "2026-09-01"},
    ]
    st.values["bulk_delete_mode"] = True
    st.values["bulk_delete_ids"] = doc_ids
    st.buttons["Delete Selected Documents"] = True
    monkeypatch.setattr(sidebar, "st", st)
    expected_deleted = 2
    monkeypatch.setattr(sidebar, "delete_documents", lambda fids: {"deleted": expected_deleted})
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])

    sidebar._render_document_list()
    assert any("Deleted 2 document(s)." in s for s in st.successes)
    assert st.reruns == 1

    st_fail = FakeStreamlit()
    st_fail.session_state["documents"] = [
        {"id": 10, "filename": "a.pdf", "upload_timestamp": "2026-09-01"}
    ]
    st_fail.values["bulk_delete_mode"] = True
    st_fail.values["bulk_delete_ids"] = [10]
    st_fail.buttons["Delete Selected Documents"] = True
    monkeypatch.setattr(sidebar, "st", st_fail)
    monkeypatch.setattr(sidebar, "delete_documents", lambda fids: None)

    sidebar._render_document_list()
    assert any("Failed to delete documents." in e for e in st_fail.errors)


# --- streamlit_app entry point ----------------------------------------------


def test_streamlit_app_initializes_state(monkeypatch):
    fake = FakeStreamlit()
    monkeypatch.setitem(sys.modules, "streamlit", fake)
    sidebar_called = []
    chat_called = []
    monkeypatch.setattr(sidebar, "display_sidebar", lambda: sidebar_called.append(True))
    monkeypatch.setattr(chat_interface, "display_chat_interface", lambda: chat_called.append(True))

    if "app.streamlit_app" in sys.modules:
        importlib.reload(sys.modules["app.streamlit_app"])
    else:
        importlib.import_module("app.streamlit_app")

    assert fake.session_state["messages"] == []
    assert fake.session_state["session_id"] is None
    assert any(c.fn == "set_page_config" for c in fake.calls)
    assert any(c.fn == "title" for c in fake.calls)
    assert sidebar_called == [True]
    assert chat_called == [True]


# --- config discovery & limit integration ----------------------------------


def test_init_config_fetches_and_caches(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    called = []

    fake_conf = {"supported_models": ["m1", "m2"], "default_model": "m2"}
    monkeypatch.setattr(sidebar, "get_config", lambda: called.append(1) or fake_conf)

    assert sidebar._init_config() == fake_conf
    assert st.session_state.config == fake_conf
    # Second call should use cache
    assert sidebar._init_config() == fake_conf
    assert len(called) == 1


def test_get_model_options_and_default_index():
    # Without config
    assert sidebar.get_model_options(None) == sidebar.MODEL_OPTIONS
    default_idx = sidebar.get_default_model_index()
    assert sidebar.MODEL_OPTIONS[default_idx] == "gpt-4o-mini"

    # With config
    conf = {"supported_models": ["custom-1", "custom-2"], "default_model": "custom-2"}
    opts = sidebar.get_model_options(conf)
    assert opts == ["custom-1", "custom-2"]
    assert sidebar.get_default_model_index(opts, conf) == 1

    # With unknown default model fallback
    conf_unknown = {"supported_models": ["a", "b"], "default_model": "c"}
    assert sidebar.get_default_model_index(["a", "b"], conf_unknown) == 0


def test_render_model_selector_uses_config(monkeypatch):
    st = FakeStreamlit()
    st.session_state.config = {
        "supported_models": ["model-a", "model-b"],
        "default_model": "model-b",
    }
    monkeypatch.setattr(sidebar, "st", st)
    sidebar._render_model_selector()

    call = next(c for c in st.calls if c.fn == "selectbox" and c.args[0] == "Select Model")
    assert call.kwargs["options"] == ["model-a", "model-b"]
    assert call.kwargs["index"] == 1


def test_render_upload_document_enforces_max_bulk_limit(monkeypatch):
    st = FakeStreamlit(
        uploads=[type("F", (), {"name": f"f{i}.txt", "read": lambda: b"x"})() for i in range(5)],
        buttons={"Upload": True},
    )
    st.session_state.config = {
        "max_upload_size_bytes": 10485760,
        "max_bulk_upload_files": 3,
    }
    monkeypatch.setattr(sidebar, "st", st)
    upload_mock = []
    monkeypatch.setattr(sidebar, "upload_documents", lambda *a: upload_mock.append(a))

    sidebar._render_upload_document("default")

    assert upload_mock == []
    assert any("Cannot upload more than 3 files" in err for err in st.errors)


def test_display_sidebar_initializes_config(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "_render_health_status", lambda: None)
    monkeypatch.setattr(sidebar, "_render_reset_chat", lambda: None)
    monkeypatch.setattr(sidebar, "_render_session_history", lambda: None)
    monkeypatch.setattr(sidebar, "_render_model_selector", lambda: None)
    monkeypatch.setattr(sidebar, "_render_collection_picker", lambda: "default")
    monkeypatch.setattr(sidebar, "_render_upload_document", lambda c: None)
    monkeypatch.setattr(sidebar, "_render_refresh_documents", lambda c: None)
    monkeypatch.setattr(sidebar, "_render_document_inspector", lambda: None)
    monkeypatch.setattr(sidebar, "_render_retrieval_filters", lambda: None)
    monkeypatch.setattr(sidebar, "_render_document_list", lambda: None)
    monkeypatch.setattr(sidebar, "_render_feedback_review", lambda: None)
    monkeypatch.setattr(sidebar, "_render_support_triage_analytics", lambda: None)
    monkeypatch.setattr(sidebar, "_render_quick_responses_panel", lambda: None)
    monkeypatch.setattr(sidebar, "_render_webhook_manager", lambda: None)
    monkeypatch.setattr(sidebar, "_render_sla_manager", lambda: None)
    monkeypatch.setattr(sidebar, "_render_ops_metrics", lambda: None)

    conf = {"version": "0.21.0"}
    monkeypatch.setattr(sidebar, "get_config", lambda: conf)

    sidebar.display_sidebar()
    assert st.session_state.config == conf


def test_render_session_history_bulk_delete_success(monkeypatch):
    sessions = [
        {"session_id": "s1", "label": "Session 1", "message_count": 2},
        {"session_id": "s2", "label": "Session 2", "message_count": 4},
    ]
    st = FakeStreamlit(
        values={"bulk_delete_sessions_mode": True, "bulk_delete_session_ids": ["s1"]},
        buttons={"Delete Selected Sessions": True},
    )
    st.session_state.sessions = list(sessions)
    st.session_state.session_id = "s1"
    st.session_state.messages = [{"role": "user", "content": "hello"}]
    st.session_state.export_session_id = "s1"
    st.session_state.export_text = "some export"
    monkeypatch.setattr(sidebar, "st", st)

    deleted_args = []
    monkeypatch.setattr(
        sidebar,
        "delete_sessions",
        lambda ids: deleted_args.append(ids) or {"deleted": len(ids), "failed": 0, "results": []},
    )
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [sessions[1]])

    sidebar._render_session_history()

    assert deleted_args == [["s1"]]
    assert any("Deleted 1 session(s)." in s for s in st.successes)
    assert st.session_state.session_id is None
    assert st.session_state.messages == []
    assert "export_session_id" not in st.session_state
    assert st.reruns == 1


def test_render_session_history_bulk_delete_failure(monkeypatch):
    sessions = [{"session_id": "s1", "label": "Session 1", "message_count": 2}]
    st = FakeStreamlit(
        values={"bulk_delete_sessions_mode": True, "bulk_delete_session_ids": ["s1"]},
        buttons={"Delete Selected Sessions": True},
    )
    st.session_state.sessions = list(sessions)
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "delete_sessions", lambda ids: None)

    sidebar._render_session_history()

    assert any("Failed to delete sessions." in e for e in st.errors)


def test_get_export_formats():
    assert sidebar.get_export_formats(None) == ["markdown", "json", "csv"]
    conf = {"supported_export_formats": ["markdown", "json"]}
    assert sidebar.get_export_formats(conf) == ["markdown", "json"]


def test_render_session_export_json_and_csv(monkeypatch):
    # Test JSON export
    st_json = FakeStreamlit(
        values={"export_format_selector": "json"},
        buttons={"Prepare Export": True},
    )
    monkeypatch.setattr(sidebar, "st", st_json)
    called_args = []
    monkeypatch.setattr(
        sidebar,
        "export_session",
        lambda sid, format="markdown": called_args.append((sid, format)) or '{"session_id": "s1"}',
    )

    sidebar._render_session_export("s1")

    assert called_args == [("s1", "json")]
    assert st_json.session_state["export_text"] == '{"session_id": "s1"}'
    assert st_json.session_state["export_format"] == "json"
    download = next(c for c in st_json.calls if c.fn == "download_button")
    assert download.kwargs["file_name"] == "s1.json"
    assert download.kwargs["mime"] == "application/json"

    # Test CSV export
    st_csv = FakeStreamlit(
        values={"export_format_selector": "csv"},
        buttons={"Prepare Export": True},
    )
    monkeypatch.setattr(sidebar, "st", st_csv)
    called_csv = []
    monkeypatch.setattr(
        sidebar,
        "export_session",
        lambda sid, format="markdown": called_csv.append((sid, format)) or "role,content\n",
    )

    sidebar._render_session_export("s1")

    assert called_csv == [("s1", "csv")]
    assert st_csv.session_state["export_format"] == "csv"
    download_csv = next(c for c in st_csv.calls if c.fn == "download_button")
    assert download_csv.kwargs["file_name"] == "s1.csv"
    assert download_csv.kwargs["mime"] == "text/csv"


# --- feedback review panel -------------------------------------------------


def test_render_feedback_review_empty(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(
        sidebar, "list_feedback", lambda rating=None, limit=20: {"items": [], "total": 0}
    )

    sidebar._render_feedback_review()

    captions = [c.args[0] for c in st.calls if c.fn == "caption"]
    assert any("No feedback recorded yet." in c for c in captions)


def test_render_feedback_review_items_and_ratings(monkeypatch):
    items = [
        {
            "id": 1,
            "session_id": "sess-alpha-12345",
            "rating": 1,
            "comment": "Great answer!",
            "created_at": "2026-09-21 10:00:00",
        },
        {
            "id": 2,
            "session_id": "sess-beta-67890",
            "rating": -1,
            "comment": None,
            "created_at": "2026-09-21 10:05:00",
        },
    ]
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(
        sidebar, "list_feedback", lambda rating=None, limit=20: {"items": items, "total": 2}
    )

    sidebar._render_feedback_review()

    markdowns = [c.args[0] for c in st.calls if c.fn == "markdown"]
    assert any("👍 sess-alp" in m and "Great answer!" in m for m in markdowns)
    assert any("👎 sess-bet" in m and "*(no comment)*" in m for m in markdowns)


def test_render_feedback_review_rating_filters(monkeypatch):
    calls = []

    def fake_list(rating=None, limit=20):
        calls.append(rating)
        return {"items": [], "total": 0}

    monkeypatch.setattr(sidebar, "list_feedback", fake_list)

    # Filter by positive
    st_pos = FakeStreamlit(values={"feedback_rating_filter": "Positive (👍)"})
    monkeypatch.setattr(sidebar, "st", st_pos)
    sidebar._render_feedback_review()
    assert calls[-1] == 1

    # Filter by negative
    st_neg = FakeStreamlit(values={"feedback_rating_filter": "Negative (👎)"})
    monkeypatch.setattr(sidebar, "st", st_neg)
    sidebar._render_feedback_review()
    assert calls[-1] == -1


def test_render_feedback_review_open_session(monkeypatch):
    items = [
        {
            "id": 10,
            "session_id": "session-xyz",
            "rating": -1,
            "comment": "Inaccurate info",
            "created_at": "2026-09-21 10:10:00",
        }
    ]
    st = FakeStreamlit(
        buttons={"open_fb_10": True},
    )
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(
        sidebar, "list_feedback", lambda rating=None, limit=20: {"items": items, "total": 1}
    )
    history = [
        {"role": "user", "content": "What is the pet policy?"},
        {"role": "assistant", "content": "No pets allowed."},
    ]
    monkeypatch.setattr(sidebar, "get_session_history", lambda sid: history)

    sidebar._render_feedback_review()

    assert st.session_state.session_id == "session-xyz"
    assert st.session_state.messages == history
    assert st.reruns == 1


def test_render_feedback_review_refresh(monkeypatch):
    st = FakeStreamlit(
        buttons={"refresh_feedback_btn": True},
    )
    monkeypatch.setattr(sidebar, "st", st)
    called = []
    monkeypatch.setattr(
        sidebar,
        "list_feedback",
        lambda rating=None, limit=20: called.append(1) or {"items": [], "total": 0},
    )

    sidebar._render_feedback_review()

    assert len(called) >= 1


def test_render_collection_insights_renders_chunk_analytics(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    mock_details = [
        {
            "collection": "legal",
            "document_count": 2,
            "chunk_count": 8,
            "file_formats": {"pdf": 2},
            "earliest_upload": "2026-09-01",
            "latest_upload": "2026-09-02",
        }
    ]
    mock_analytics = {
        "collection": "legal",
        "total_documents": 2,
        "total_chunks": 8,
        "avg_chunk_length": 450.2,
        "min_chunk_length": 120,
        "max_chunk_length": 980,
        "median_chunk_length": 430.0,
        "strategy_distribution": {"recursive": 5, "semantic": 3},
        "length_histogram": {"200-500": 5, "500-1000": 3},
    }
    monkeypatch.setattr(sidebar, "get_collections_details", lambda: mock_details)
    monkeypatch.setattr(sidebar, "get_collection_analytics", lambda col: mock_analytics)

    sidebar._render_collection_insights("legal")

    metric_labels = [c.args[0] for c in st.calls if c.fn == "metric"]
    assert "Avg Chunk Length" in metric_labels
    assert "Documents" in metric_labels
    assert "Chunks" in metric_labels

    captions = [c.args[0] for c in st.calls if c.fn == "caption"]
    assert any("Strategies:" in cap for cap in captions)
    assert any("Min / Max" in cap for cap in captions)


def test_render_batch_rechunk_action_success(monkeypatch):
    st = FakeStreamlit(
        buttons={"btn_batch_rechunk_legal": True},
        values={
            "batch_rechunk_strat_legal": "semantic",
            "batch_rechunk_size_legal": 600,
            "batch_rechunk_overlap_legal": 60,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)
    called = []

    def fake_rechunk(collection, chunking_strategy, chunk_size, chunk_overlap):
        called.append((collection, chunking_strategy, chunk_size, chunk_overlap))
        return {
            "collection": collection,
            "rechunked_documents": 3,
            "skipped_documents": 0,
        }

    monkeypatch.setattr(sidebar, "rechunk_collection", fake_rechunk)
    monkeypatch.setattr(sidebar, "list_documents", lambda c: [])

    sidebar._render_batch_rechunk("legal")

    assert len(called) == 1
    assert called[0] == ("legal", "semantic", 600, 60)
    assert any("re-chunked" in msg for msg in st.successes)
    assert st.reruns == 1


def test_render_batch_rechunk_action_failure(monkeypatch):
    st = FakeStreamlit(
        buttons={"btn_batch_rechunk_legal": True},
    )
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "rechunk_collection", lambda *args, **kwargs: None)

    sidebar._render_batch_rechunk("legal")

    assert any("failed" in err.lower() for err in st.errors)
    assert st.reruns == 0


def test_render_session_metadata_displays_summary_and_notes(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    sessions = [
        {
            "session_id": "s1",
            "status": "resolved",
            "tags": "billing, urgent",
            "summary": "Resolved invoice discrepancy.",
            "resolution_notes": "Issued credit note.",
        }
    ]

    sidebar._render_session_metadata("s1", sessions)

    captions = [c.args[0] for c in st.calls if c.fn == "caption"]
    assert any("Resolved invoice discrepancy." in cap for cap in captions)
    text_areas = [c for c in st.calls if c.fn == "text_area"]
    assert any(c.kwargs.get("value") == "Issued credit note." for c in text_areas)


def test_render_session_metadata_auto_summarize_success(monkeypatch):
    st = FakeStreamlit(buttons={"btn_summarize_s1": True})
    monkeypatch.setattr(sidebar, "st", st)
    called = []
    monkeypatch.setattr(
        sidebar,
        "summarize_session",
        lambda sid, save_summary=True: (
            called.append((sid, save_summary))
            or {
                "summary": "Auto generated summary",
                "sentiment": "positive",
            }
        ),
    )
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [])

    sidebar._render_session_metadata("s1", [{"session_id": "s1"}])

    assert len(called) == 1
    assert called[0] == ("s1", True)
    assert any("Session summarized!" in s for s in st.successes)
    assert st.reruns == 1


def test_render_session_metadata_auto_summarize_failure(monkeypatch):
    st = FakeStreamlit(buttons={"btn_summarize_s1": True})
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "summarize_session", lambda *args, **kwargs: None)

    sidebar._render_session_metadata("s1", [{"session_id": "s1"}])

    assert any("Failed to summarize session." in e for e in st.errors)
    assert st.reruns == 0


def test_render_session_metadata_update_action(monkeypatch):
    st = FakeStreamlit(
        buttons={"btn_update_meta_s1": True},
        values={
            "session_status_s1": "resolved",
            "session_tags_s1": "billing, urgent",
            "session_notes_s1": "Refund processed.",
        },
    )
    monkeypatch.setattr(sidebar, "st", st)
    called = []

    def fake_update(session_id, status=None, tags=None, resolution_notes=None, priority=None):
        called.append((session_id, status, tags, resolution_notes, priority))
        return {"session_id": session_id}

    monkeypatch.setattr(sidebar, "update_session", fake_update)
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [])

    sidebar._render_session_metadata("s1", [{"session_id": "s1"}])

    assert len(called) == 1
    assert called[0] == ("s1", "resolved", ["billing", "urgent"], "Refund processed.", "medium")
    assert any("Session metadata updated." in s for s in st.successes)
    assert st.reruns == 1


def test_render_support_triage_analytics_renders_kpis(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    fake_analytics = {
        "total_sessions": 10,
        "active_count": 3,
        "resolved_count": 5,
        "escalated_count": 2,
        "closed_count": 0,
        "resolution_rate": 50.0,
        "escalation_rate": 20.0,
        "avg_turns_per_session": 2.8,
        "top_tags": [{"tag": "lease", "count": 4}, {"tag": "deposit", "count": 2}],
    }
    monkeypatch.setattr(sidebar, "get_support_triage_analytics", lambda: fake_analytics)

    sidebar._render_support_triage_analytics()

    metric_labels = [c.args[0] for c in st.calls if c.fn == "metric"]
    assert "Total Sessions" in metric_labels
    assert "Resolution Rate" in metric_labels
    assert "Escalation Rate" in metric_labels
    assert "Avg Turns" in metric_labels

    markdowns = [c.args[0] for c in st.calls if c.fn == "markdown"]
    assert any("Top Tags:" in md for md in markdowns)
    assert any("`lease` (4)" in md for md in markdowns)


def test_render_support_triage_analytics_empty_and_error(monkeypatch):
    st_empty = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st_empty)
    monkeypatch.setattr(sidebar, "get_support_triage_analytics", lambda: None)

    sidebar._render_support_triage_analytics()
    captions = [c.args[0] for c in st_empty.calls if c.fn == "caption"]
    assert any("No triage analytics available." in c for c in captions)

    st_err = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st_err)

    def boom():
        raise RuntimeError("DB connection dropped")

    monkeypatch.setattr(sidebar, "get_support_triage_analytics", boom)

    sidebar._render_support_triage_analytics()
    captions_err = [c.args[0] for c in st_err.calls if c.fn == "caption"]
    assert any("Error loading triage analytics" in c for c in captions_err)


def test_render_webhook_manager_empty(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_webhooks", lambda: [])
    monkeypatch.setattr(
        sidebar, "list_webhook_deliveries", lambda limit=5: {"items": [], "total": 0}
    )

    sidebar._render_webhook_manager()

    captions = [c.args[0] for c in st.calls if c.fn == "caption"]
    assert any("No webhooks registered." in c for c in captions)
    assert any("No delivery logs yet." in c for c in captions)


def test_render_webhook_manager_populated(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    fake_hooks = [
        {
            "id": 1,
            "url": "https://example.com/alerts",
            "events": "session.escalated",
            "is_active": True,
            "failure_count": 0,
        }
    ]
    fake_deliveries = {
        "items": [
            {
                "id": 10,
                "event": "session.escalated",
                "status_code": 200,
                "success": True,
                "url": "https://example.com/alerts",
                "error_message": None,
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_webhooks", lambda: fake_hooks)
    monkeypatch.setattr(sidebar, "list_webhook_deliveries", lambda limit=5: fake_deliveries)

    sidebar._render_webhook_manager()

    markdowns = [c.args[0] for c in st.calls if c.fn == "markdown"]
    assert any("**#1**" in md for md in markdowns)
    assert any("`session.escalated`" in md for md in markdowns)
    assert any("session.escalated" in md and "HTTP 200" in md for md in markdowns)


def test_render_webhook_manager_actions(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    fake_hooks = [
        {
            "id": 1,
            "url": "https://example.com/alerts",
            "events": "*",
            "is_active": True,
            "failure_count": 0,
        }
    ]
    monkeypatch.setattr(sidebar, "list_webhooks", lambda: fake_hooks)
    monkeypatch.setattr(
        sidebar, "list_webhook_deliveries", lambda limit=5: {"items": [], "total": 0}
    )

    pinged = []
    monkeypatch.setattr(
        sidebar,
        "ping_webhook",
        lambda wid: pinged.append(wid) or {"success": True},
    )
    st.buttons["ping_wh_1"] = True

    sidebar._render_webhook_manager()
    assert pinged == [1]
    assert any("Ping delivered!" in s for s in st.successes)


def test_render_webhook_manager_registration(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_webhooks", lambda: [])
    monkeypatch.setattr(
        sidebar, "list_webhook_deliveries", lambda limit=5: {"items": [], "total": 0}
    )

    st.values["new_webhook_url"] = "https://example.com/webhook"
    st.values["new_webhook_events"] = "session.escalated"
    st.values["new_webhook_secret"] = "sec123"
    st.values["new_webhook_active"] = True
    st.buttons["submit_new_webhook"] = True

    created_args = []

    def fake_create(url, events, secret, is_active):
        created_args.append((url, events, secret, is_active))
        return {"id": 2, "url": url}

    monkeypatch.setattr(sidebar, "create_webhook", fake_create)

    sidebar._render_webhook_manager()

    assert len(created_args) == 1
    assert created_args[0] == (
        "https://example.com/webhook",
        "session.escalated",
        "sec123",
        True,
    )
    assert any("Webhook #2 registered!" in s for s in st.successes)
    assert st.reruns == 1


def test_render_quick_responses_panel_empty(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_macro_categories", lambda: [])
    monkeypatch.setattr(sidebar, "list_macros", lambda category=None: [])

    sidebar._render_quick_responses_panel()
    captions = [c.args[0] for c in st.calls if c.fn == "caption"]
    assert any("No macro templates found." in cap for cap in captions)


def test_render_quick_responses_panel_preview(monkeypatch):
    target_macro_id = 1
    fake_macro = {
        "id": target_macro_id,
        "title": "Rent Payment Instructions",
        "shortcut": "/rent-pay",
        "category": "Billing",
        "content": "Hello {customer_name}, your balance is due.",
        "tags": ["rent"],
        "status_action": None,
    }
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_macro_categories", lambda: ["Billing"])
    monkeypatch.setattr(sidebar, "list_macros", lambda category=None: [fake_macro])

    st.values["selected_macro_choice"] = "Rent Payment Instructions (/rent-pay)"
    st.values[f"macro_var_{target_macro_id}_customer_name"] = "Alice"
    st.buttons[f"preview_macro_{target_macro_id}"] = True

    rendered_calls = []

    def fake_render(mid, variables=None, fallback_defaults=True):
        rendered_calls.append((mid, variables))
        return {"macro_id": mid, "rendered_content": "Hello Alice, your balance is due."}

    monkeypatch.setattr(sidebar, "render_macro", fake_render)

    sidebar._render_quick_responses_panel()

    assert len(rendered_calls) == 1
    assert rendered_calls[0][0] == target_macro_id
    assert rendered_calls[0][1]["customer_name"] == "Alice"
    expected_preview = "Hello Alice, your balance is due."
    assert st.session_state[f"macro_preview_{target_macro_id}"] == expected_preview


def test_render_quick_responses_panel_apply(monkeypatch):
    target_macro_id = 1
    fake_macro = {
        "id": target_macro_id,
        "title": "Resolve Ticket",
        "shortcut": "/resolve",
        "category": "General",
        "content": "Resolved for {session_id}.",
        "tags": ["resolved"],
        "status_action": "resolved",
    }
    st = FakeStreamlit()
    st.session_state["session_id"] = "sess-abc"
    st.session_state["messages"] = []
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_macro_categories", lambda: ["General"])
    monkeypatch.setattr(sidebar, "list_macros", lambda category=None: [fake_macro])
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [{"session_id": "sess-abc"}])

    st.values["selected_macro_choice"] = "Resolve Ticket (/resolve)"
    st.buttons[f"apply_macro_{target_macro_id}"] = True

    applied_calls = []

    def fake_apply(session_id, macro_id, variables, update_status, append_tags):
        applied_calls.append((session_id, macro_id, variables))
        return {
            "session_id": session_id,
            "macro_id": macro_id,
            "rendered_content": "Resolved for sess-abc.",
            "applied_status": "resolved",
            "applied_tags": ["resolved"],
        }

    monkeypatch.setattr(sidebar, "apply_macro_to_session", fake_apply)

    sidebar._render_quick_responses_panel()

    assert len(applied_calls) == 1
    assert applied_calls[0][0] == "sess-abc"
    assert applied_calls[0][1] == target_macro_id
    expected_message_count = 2
    assert len(st.session_state["messages"]) == expected_message_count
    assert st.session_state["messages"][0]["content"] == "[Applied Macro: Resolve Ticket]"
    assert st.session_state["messages"][1]["content"] == "Resolved for sess-abc."
    assert st.reruns == 1


def test_render_quick_responses_panel_apply_no_session(monkeypatch):
    target_macro_id = 1
    fake_macro = {
        "id": target_macro_id,
        "title": "Resolve Ticket",
        "shortcut": "/resolve",
        "category": "General",
        "content": "Resolved.",
        "tags": [],
        "status_action": None,
    }
    st = FakeStreamlit()
    st.session_state["session_id"] = None
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_macro_categories", lambda: ["General"])
    monkeypatch.setattr(sidebar, "list_macros", lambda category=None: [fake_macro])

    st.values["selected_macro_choice"] = "Resolve Ticket (/resolve)"
    st.buttons[f"apply_macro_{target_macro_id}"] = True

    sidebar._render_quick_responses_panel()

    assert any("No active chat session" in err for err in st.errors)


def test_render_quick_responses_panel_delete(monkeypatch):
    target_macro_id = 1
    fake_macro = {
        "id": target_macro_id,
        "title": "Temp",
        "shortcut": "/temp",
        "category": "General",
        "content": "Temp",
        "tags": [],
        "status_action": None,
    }
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_macro_categories", lambda: [])
    monkeypatch.setattr(sidebar, "list_macros", lambda category=None: [fake_macro])

    deleted_ids = []
    monkeypatch.setattr(
        sidebar,
        "delete_macro",
        lambda mid: deleted_ids.append(mid) or True,
    )
    st.buttons[f"del_macro_{target_macro_id}"] = True

    sidebar._render_quick_responses_panel()

    assert deleted_ids == [target_macro_id]
    assert st.reruns == 1


def test_render_quick_responses_panel_create_macro(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "list_macro_categories", lambda: [])
    monkeypatch.setattr(sidebar, "list_macros", lambda category=None: [])

    st.values["new_macro_title"] = "Move-Out Checklist"
    st.values["new_macro_shortcut"] = "/move-out"
    st.values["new_macro_category"] = "Leasing"
    st.values["new_macro_status_action"] = "resolved"
    st.values["new_macro_tags"] = "inspection, deposit"
    st.values["new_macro_content"] = "Move out instructions for {unit_id}."
    st.buttons["save_new_macro"] = True

    created_args = []

    def fake_create(title, shortcut, category, content, tags, status_action):  # noqa: PLR0913, PLR0917
        created_args.append((title, shortcut, category, content, tags, status_action))
        return {"id": 10, "title": title}

    monkeypatch.setattr(sidebar, "create_macro", fake_create)

    sidebar._render_quick_responses_panel()

    assert len(created_args) == 1
    assert created_args[0] == (
        "Move-Out Checklist",
        "/move-out",
        "Leasing",
        "Move out instructions for {unit_id}.",
        ["inspection", "deposit"],
        "resolved",
    )
    assert st.reruns == 1


def test_render_smart_macro_suggestions_no_session(monkeypatch):
    st = FakeStreamlit()
    st.session_state = {}
    monkeypatch.setattr(sidebar, "st", st)
    called = []
    monkeypatch.setattr(
        sidebar,
        "get_session_macro_suggestions",
        lambda *args, **kwargs: called.append(True),
    )
    sidebar._render_smart_macro_suggestions()
    assert not called


def test_render_smart_macro_suggestions_renders_and_applies(monkeypatch):
    st = FakeStreamlit()
    st.session_state = {
        "session_id": "sess-active-1",
        "messages": [],
        "sessions": [],
    }
    st.buttons["apply_sug_1"] = True
    monkeypatch.setattr(sidebar, "st", st)

    fake_resp = {
        "session_id": "sess-active-1",
        "detected_intent": "maintenance_emergency",
        "suggestions": [
            {
                "macro_id": 1,
                "title": "Emergency Dispatch",
                "shortcut": "/emerg-maint",
                "score": 0.95,
                "match_reasons": ["Matched emergency intent"],
                "suggested_variables": {"unit_id": "Unit 3B"},
                "rendered_preview": "Dispatched for Unit 3B",
            }
        ],
        "total_matches": 1,
    }
    monkeypatch.setattr(
        sidebar,
        "get_session_macro_suggestions",
        lambda sid, **kwargs: fake_resp if sid == "sess-active-1" else None,
    )

    applied_calls = []

    def fake_apply(session_id, macro_id, variables=None, **kwargs):
        applied_calls.append((session_id, macro_id, variables))
        return {
            "session_id": session_id,
            "macro_id": macro_id,
            "rendered_content": "Dispatched for Unit 3B",
        }

    monkeypatch.setattr(sidebar, "apply_macro_to_session", fake_apply)
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [{"session_id": "sess-active-1"}])

    sidebar._render_smart_macro_suggestions()

    expected_messages_len = 2
    assert len(applied_calls) == 1
    assert applied_calls[0] == ("sess-active-1", 1, {"unit_id": "Unit 3B"})
    assert any("Smart suggestion applied!" in s for s in st.successes)
    assert st.reruns == 1
    assert len(st.session_state["messages"]) == expected_messages_len


def test_render_macro_query_tester(monkeypatch):
    st = FakeStreamlit()
    st.values["macro_tester_query"] = "leaking pipe in apt 4B"
    monkeypatch.setattr(sidebar, "st", st)

    fake_suggest_resp = {
        "query": "leaking pipe in apt 4B",
        "detected_intent": "maintenance_emergency",
        "intent_confidence": 0.92,
        "extracted_variables": {"unit_id": "Unit 4B"},
        "suggestions": [
            {
                "macro_id": 1,
                "title": "Emergency Dispatch",
                "shortcut": "/emerg-maint",
                "score": 0.90,
            }
        ],
        "total_matches": 1,
    }
    monkeypatch.setattr(sidebar, "suggest_macros", lambda *args, **kwargs: fake_suggest_resp)

    sidebar._render_macro_query_tester()

    markdowns = [c.args[0] for c in st.calls if c.fn == "markdown"]
    assert any("Emergency Dispatch" in m for m in markdowns)


def test_render_session_metadata_with_priority(monkeypatch):
    st = FakeStreamlit(
        values={
            "session_status_sess-1": "active",
            "session_priority_sess-1": "urgent",
            "session_tags_sess-1": "maintenance, urgent",
            "session_notes_sess-1": "Urgent repair needed",
        },
        buttons={"btn_update_meta_sess-1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    updated_args: dict[str, object] = {}

    def fake_update(session_id, **kwargs):
        updated_args.update(kwargs)
        return True

    monkeypatch.setattr(sidebar, "update_session", fake_update)
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [{"session_id": "sess-1"}])
    monkeypatch.setattr(sidebar, "get_session_sla_status", lambda sid: None)

    sessions = [
        {
            "session_id": "sess-1",
            "status": "active",
            "priority": "urgent",
            "tags": ["maintenance"],
        }
    ]

    sidebar._render_session_metadata("sess-1", sessions)

    assert updated_args.get("priority") == "urgent"
    expected_reruns = 1
    assert st.reruns == expected_reruns


def test_render_session_sla_card(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)

    # 1. Breached session
    breached_info = {
        "session_id": "sess-breached",
        "breach_status": "breached",
        "policy_name": "Emergency Maintenance",
        "minutes_to_response_deadline": -15.0,
        "minutes_to_resolution_deadline": 60.0,
        "response_met": False,
        "resolution_met": False,
    }
    monkeypatch.setattr(sidebar, "get_session_sla_status", lambda sid: breached_info)

    sidebar._render_session_sla_card("sess-breached")

    assert any("SLA Breached" in e for e in st.errors)

    # 2. Approaching breach session
    st2 = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st2)
    approaching_info = {
        "session_id": "sess-approaching",
        "breach_status": "approaching_breach",
        "policy_name": "High Priority",
        "minutes_to_response_deadline": 12.0,
        "minutes_to_resolution_deadline": 180.0,
        "response_met": False,
        "resolution_met": False,
    }
    monkeypatch.setattr(sidebar, "get_session_sla_status", lambda sid: approaching_info)

    sidebar._render_session_sla_card("sess-approaching")

    warnings = [c.args[0] for c in st2.calls if c.fn == "warning"]
    assert any("Approaching Breach" in w for w in warnings)


def test_render_sla_compliance_metrics(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)

    fake_analytics = {
        "total_tracked_sessions": 20,
        "compliance_rate": 95.0,
        "met_sessions": 15,
        "healthy_sessions": 4,
        "approaching_breach_sessions": 0,
        "breached_sessions": 1,
    }
    monkeypatch.setattr(sidebar, "get_sla_compliance_analytics", lambda: fake_analytics)

    sidebar._render_sla_compliance_metrics()

    metric_calls = [c for c in st.calls if c.fn == "metric"]
    assert any(c.args[0] == "Compliance Rate" and c.args[1] == "95.0%" for c in metric_calls)
    expected_breached = 1
    assert any(c.args[0] == "Breached" and c.args[1] == expected_breached for c in metric_calls)


def test_render_sla_alerts_trigger(monkeypatch):
    st = FakeStreamlit(buttons={"btn_eval_sla_alerts": True})
    monkeypatch.setattr(sidebar, "st", st)

    fake_result = {
        "total_sessions_checked": 5,
        "alerts_triggered": 2,
    }
    monkeypatch.setattr(sidebar, "evaluate_sla_alerts", lambda **kwargs: fake_result)

    sidebar._render_sla_alerts_trigger()

    warnings = [c.args[0] for c in st.calls if c.fn == "warning"]
    assert any("Triggered 2 escalation alerts" in w for w in warnings)


def test_render_sla_policy_list_and_delete(monkeypatch):
    st = FakeStreamlit(buttons={"del_policy_1": True})
    monkeypatch.setattr(sidebar, "st", st)

    fake_policies = [
        {
            "id": 1,
            "name": "Urgent Care",
            "priority": "urgent",
            "category": "maintenance",
            "response_time_minutes": 15,
            "resolution_time_minutes": 120,
        }
    ]
    deleted_ids: list[int] = []
    monkeypatch.setattr(sidebar, "list_sla_policies", lambda: fake_policies)
    monkeypatch.setattr(sidebar, "delete_sla_policy", lambda pid: deleted_ids.append(pid) or True)

    sidebar._render_sla_policy_list()

    expected_pid = 1
    assert deleted_ids == [expected_pid]
    expected_reruns = 1
    assert st.reruns == expected_reruns


def test_render_sla_policy_creator(monkeypatch):
    st = FakeStreamlit(
        values={
            "new_sla_name": "VIP Rapid",
            "new_sla_prio": "urgent",
            "new_sla_cat": "vip",
            "new_sla_resp": 20,
            "new_sla_resol": 180,
        },
        buttons={"btn_create_sla_policy": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    created_payloads: list[dict[str, object]] = []

    def fake_create(**kwargs):
        created_payloads.append(kwargs)
        return {"id": 10, **kwargs}

    monkeypatch.setattr(sidebar, "create_sla_policy", fake_create)

    sidebar._render_sla_policy_creator()

    expected_count = 1
    assert len(created_payloads) == expected_count
    assert created_payloads[0]["name"] == "VIP Rapid"
    expected_resp = 20
    assert created_payloads[0]["response_time_minutes"] == expected_resp
    assert st.reruns == expected_count


# --- v0.32.0 Support Agents, Assignment & Business Hours UI tests ---------


def test_render_health_status_with_business_hours(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_health", lambda: {"status": "ok", "version": "0.32.0"})
    monkeypatch.setattr(
        sidebar,
        "get_business_hours_status",
        lambda: {
            "is_open": True,
            "current_time": "2026-10-12T10:00:00",
            "timezone": "UTC",
        },
    )

    sidebar._render_health_status()
    assert any("Support Hours:" in str(call.args) for call in st.calls)


def test_render_health_status_after_hours(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_health", lambda: {"status": "ok", "version": "0.32.0"})
    monkeypatch.setattr(
        sidebar,
        "get_business_hours_status",
        lambda: {
            "is_open": False,
            "next_open_at": "2026-10-12T09:00:00",
            "timezone": "UTC",
        },
    )

    sidebar._render_health_status()
    assert any("Closed / After-Hours" in str(call.args) for call in st.calls)


def test_filter_sessions_queue_view(monkeypatch):
    st = FakeStreamlit(
        values={
            "session_queue_filter": "Unassigned only",
            "session_status_filter": "All statuses",
            "session_priority_filter": "All priorities",
            "session_search_query": "",
        }
    )
    monkeypatch.setattr(sidebar, "st", st)

    sessions = [
        {"session_id": "s1", "assigned_agent": "agent_sarah", "escalation_tier": "tier_1"},
        {"session_id": "s2", "assigned_agent": None, "escalation_tier": "tier_1"},
        {"session_id": "s3", "assigned_agent": None, "escalation_tier": "tier_2"},
    ]

    filtered = sidebar._filter_sessions(sessions)
    expected_unassigned = 2
    assert len(filtered) == expected_unassigned
    assert all(s["assigned_agent"] is None for s in filtered)

    # Test escalated queue filter
    st.values["session_queue_filter"] = "Escalated only (Tier 2/3)"
    filtered_escalated = sidebar._filter_sessions(sessions)
    expected_escalated = 1
    assert len(filtered_escalated) == expected_escalated
    assert filtered_escalated[0]["session_id"] == "s3"


def test_render_session_assignment_controls_manual(monkeypatch):
    st = FakeStreamlit(
        values={
            "assign_agent_select_sess_1": "agent_david",
            "escalation_tier_select_sess_1": "tier_2",
        },
        buttons={"btn_manual_assign_sess_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    fake_agents = [
        {
            "agent_id": "agent_david",
            "name": "David Kim",
            "tier": "tier_2",
            "department": "maintenance",
        }
    ]
    monkeypatch.setattr(sidebar, "list_support_agents", lambda: fake_agents)
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [])
    assigned_calls: list[dict[str, object]] = []

    def fake_assign(sid, **kwargs):
        assigned_calls.append({"sid": sid, **kwargs})
        return {"session_id": sid, "assigned_agent": kwargs.get("agent_id")}

    monkeypatch.setattr(sidebar, "assign_session", fake_assign)

    current_sess = {
        "session_id": "sess_1",
        "assigned_agent": None,
        "escalation_tier": "tier_1",
    }
    sidebar._render_session_assignment_controls("sess_1", current_sess)

    assert len(assigned_calls) == 1
    assert assigned_calls[0]["agent_id"] == "agent_david"
    assert assigned_calls[0]["tier"] == "tier_2"
    assert st.reruns == 1


def test_render_session_assignment_controls_auto(monkeypatch):
    st = FakeStreamlit(
        values={
            "assign_agent_select_sess_1": "(Unassigned)",
            "escalation_tier_select_sess_1": "tier_1",
        },
        buttons={"btn_auto_assign_sess_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(sidebar, "list_support_agents", lambda: [])
    monkeypatch.setattr(sidebar, "list_sessions", lambda: [])
    auto_calls: list[dict[str, object]] = []

    def fake_auto_assign(sid, **kwargs):
        auto_calls.append({"sid": sid, **kwargs})
        return {
            "session_id": sid,
            "assigned_agent": "agent_sarah",
            "escalation_tier": "tier_1",
        }

    monkeypatch.setattr(sidebar, "auto_assign_session", fake_auto_assign)

    current_sess = {"session_id": "sess_1", "assigned_agent": None}
    sidebar._render_session_assignment_controls("sess_1", current_sess)

    assert len(auto_calls) == 1
    assert auto_calls[0]["target_tier"] == "tier_1"
    assert st.reruns == 1


def test_render_session_assignment_history(monkeypatch):
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)

    fake_history = [
        {
            "id": 1,
            "session_id": "s1",
            "from_agent_id": None,
            "to_agent_id": "agent_sarah",
            "escalation_tier": "tier_1",
            "assigned_by": "dispatcher",
            "reason": "initial triage",
            "assigned_at": "2026-10-12T10:00:00",
        }
    ]
    monkeypatch.setattr(sidebar, "get_session_assignment_history", lambda sid: fake_history)

    sidebar._render_session_assignment_history("s1")
    assert any("agent_sarah" in str(c.args) for c in st.calls)


def test_render_support_agents_and_workload_panel(monkeypatch):
    st = FakeStreamlit(
        values={
            "new_agent_id": "agent_tom",
            "new_agent_name": "Tom Clark",
            "new_agent_email": "tom@prop.com",
            "new_agent_tier": "tier_1",
            "new_agent_dept": "Customer Care",
        },
        buttons={"btn_create_support_agent": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    workload_payload = {
        "active_agents": 3,
        "total_assigned_sessions": 5,
        "total_available_capacity": 10,
        "tier_distribution": {"tier_1": 2, "tier_2": 1, "tier_3": 0},
    }
    monkeypatch.setattr(sidebar, "get_agent_workload_analytics", lambda: workload_payload)

    fake_agents = [
        {
            "agent_id": "agent_sarah",
            "name": "Sarah Connor",
            "tier": "tier_1",
            "department": "leasing",
            "is_active": True,
            "max_concurrent_chats": 5,
        }
    ]
    monkeypatch.setattr(sidebar, "list_support_agents", lambda: fake_agents)

    created_agents: list[dict[str, object]] = []

    def fake_create(**kwargs):
        created_agents.append(kwargs)
        return {"agent_id": kwargs["agent_id"], **kwargs}

    monkeypatch.setattr(sidebar, "create_support_agent", fake_create)

    sidebar._render_support_agents_and_workload()

    assert len(created_agents) == 1
    assert created_agents[0]["agent_id"] == "agent_tom"
    assert created_agents[0]["name"] == "Tom Clark"
    assert st.reruns == 1


# --- v0.33.0 Multi-Criteria CSAT Survey & Agent Scorecards UI tests --------


def test_render_csat_survey_widget_submits_and_caches(monkeypatch):
    st = _session_state(messages=[{"role": "human", "content": "q"}])
    survey_key = "csat_sess-99_1"
    st.values[f"{survey_key}_score"] = 5
    st.values[f"{survey_key}_res"] = 4
    st.values[f"{survey_key}_help"] = 5
    st.values[f"{survey_key}_speed"] = 4
    st.values[f"{survey_key}_comment"] = "Fast and accurate!"
    st.buttons[f"{survey_key}_submit"] = True
    monkeypatch.setattr(chat_interface, "st", st)

    submitted_payloads: list[dict[str, object]] = []

    def fake_submit_csat(**kwargs):
        submitted_payloads.append(kwargs)
        return {"id": 100, **kwargs}

    monkeypatch.setattr(chat_interface, "submit_csat_feedback", fake_submit_csat)

    chat_interface._render_csat_survey_widget("sess-99", 1)

    assert len(submitted_payloads) == 1
    expected_score = 5
    assert submitted_payloads[0]["score"] == expected_score
    assert submitted_payloads[0]["comment"] == "Fast and accurate!"
    assert st.session_state["submitted_csat"][survey_key] is True
    assert "CSAT survey submitted!" in st.toasts

    # Second render should show thank-you message instead of re-submitting
    chat_interface._render_csat_survey_widget("sess-99", 1)
    assert len(submitted_payloads) == 1
    assert any("Thank you for submitting" in s for s in st.successes)


def test_render_csat_and_agent_scorecards_panel(monkeypatch):
    st = FakeStreamlit(
        values={
            "csat_queue_status_filter": "All",
            "rev_status_sel_42": "reviewed",
            "rev_notes_in_42": "Followed up with tenant.",
        },
        buttons={"btn_save_rev_42": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(
        sidebar,
        "get_csat_summary",
        lambda: {
            "avg_csat_score": 4.35,
            "pending_review_count": 2,
            "followup_required_count": 1,
            "avg_resolution_score": 4.2,
            "avg_helpfulness_score": 4.6,
            "avg_speed_score": 4.1,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "get_agent_scorecards",
        lambda: {
            "scorecards": [
                {
                    "agent_id": "agent_sarah",
                    "tier": "tier_2",
                    "avg_csat_score": 4.8,
                    "satisfaction_rate": 95.0,
                    "total_ratings": 12,
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_feedback_review_queue",
        lambda **kwargs: {
            "items": [
                {
                    "id": 42,
                    "session_id": "sess-low-csat",
                    "score": 2,
                    "rating": -1,
                    "review_status": "followup_required",
                    "assigned_agent": "agent_sarah",
                    "comment": "Wait time was long",
                    "reviewer_notes": "",
                }
            ],
            "total": 1,
        },
    )

    updated_reviews: list[dict[str, object]] = []

    def fake_update_review(fid, **kwargs):
        updated_reviews.append({"fid": fid, **kwargs})
        return {"id": fid, **kwargs}

    monkeypatch.setattr(sidebar, "update_feedback_review", fake_update_review)

    sidebar._render_csat_and_agent_scorecards()

    assert any("4.35 ★" in str(c.args) for c in st.calls if c.fn == "metric")
    assert any("agent_sarah" in str(c.args) for c in st.calls if c.fn == "markdown")
    assert len(updated_reviews) == 1
    expected_fid = 42
    assert updated_reviews[0]["fid"] == expected_fid
    assert updated_reviews[0]["review_status"] == "reviewed"
    assert updated_reviews[0]["reviewer_notes"] == "Followed up with tenant."
    assert st.reruns == 1


def test_render_session_metadata_actions_draft_article(monkeypatch):
    st = FakeStreamlit(buttons={"btn_draft_kb_sess-kb-1": True})
    monkeypatch.setattr(sidebar, "st", st)

    drafted = []

    def fake_draft(sid):
        drafted.append(sid)
        return {"id": 88, "title": "Draft FAQ"}

    monkeypatch.setattr(sidebar, "draft_article_from_session", fake_draft)

    sidebar._render_session_metadata_actions(
        selected="sess-kb-1",
        new_status="resolved",
        new_priority="high",
        new_tags_str="faq, billing",
        new_notes="Tenant question resolved",
    )

    assert drafted == ["sess-kb-1"]
    assert any("Article #88 drafted!" in s for s in st.successes)
    assert st.reruns == 1


def test_render_knowledge_studio_kpis_and_scanner(monkeypatch):
    st = FakeStreamlit(buttons={"btn_scan_kb_gaps": True})
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(
        sidebar,
        "get_knowledge_analytics",
        lambda: {
            "total_gaps": 5,
            "gap_resolution_rate": 60.0,
            "published_articles_count": 3,
            "estimated_deflected_queries": 12,
        },
    )
    scanned = []

    def fake_scan():
        scanned.append(True)
        return {"total_gaps_identified": 2, "scanned_sessions_count": 10}

    monkeypatch.setattr(sidebar, "scan_knowledge_gaps", fake_scan)
    monkeypatch.setattr(sidebar, "list_knowledge_gaps", lambda **kwargs: ([], 0))
    monkeypatch.setattr(sidebar, "list_knowledge_articles", lambda **kwargs: ([], 0))

    sidebar._render_knowledge_studio()

    assert len(scanned) == 1
    assert any("Total Gaps" in str(c.args) for c in st.calls if c.fn == "metric")
    assert any("Resolution Rate" in str(c.args) for c in st.calls if c.fn == "metric")
    assert any("Scan complete: 2 gaps found across 10 sessions." in s for s in st.successes)
    assert st.reruns == 1


def test_render_knowledge_gaps_queue_dismiss(monkeypatch):
    st = FakeStreamlit(buttons={"btn_dismiss_gap_12": True})
    monkeypatch.setattr(sidebar, "st", st)

    dismissed = []

    def fake_update_gap(gid, **kwargs):
        dismissed.append((gid, kwargs))
        return {"id": gid, **kwargs}

    monkeypatch.setattr(
        sidebar,
        "list_knowledge_gaps",
        lambda **kwargs: (
            [
                {
                    "id": 12,
                    "query": "how to pay rent online",
                    "category": "billing",
                    "priority": "high",
                    "frequency": 3,
                    "status": "open",
                }
            ],
            1,
        ),
    )
    monkeypatch.setattr(sidebar, "update_knowledge_gap", fake_update_gap)

    sidebar._render_knowledge_gaps_queue()

    assert len(dismissed) == 1
    assert dismissed[0] == (12, {"status": "dismissed"})
    assert st.reruns == 1


def test_render_knowledge_articles_publisher(monkeypatch):
    st = FakeStreamlit(
        values={"pub_col_7": "leasing_kb"},
        buttons={"btn_pub_art_7": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    published = []

    def fake_publish(aid, **kwargs):
        published.append((aid, kwargs))
        return {"article_id": aid, "document_id": "art-doc-7", "status": "published"}

    monkeypatch.setattr(
        sidebar,
        "list_knowledge_articles",
        lambda **kwargs: (
            [
                {
                    "id": 7,
                    "title": "Online Rent Payment FAQ",
                    "status": "draft",
                    "category": "billing",
                    "author": "agent_auto",
                }
            ],
            1,
        ),
    )
    monkeypatch.setattr(sidebar, "publish_knowledge_article", fake_publish)

    sidebar._render_knowledge_articles_publisher()

    assert len(published) == 1
    assert published[0] == (7, {"collection": "leasing_kb"})
    assert any("Article #7 published to 'leasing_kb'!" in s for s in st.successes)
    assert st.reruns == 1


def test_render_session_tenant_card_linked(monkeypatch):
    """Test tenant card rendering for a linked session and unlinking."""
    st = FakeStreamlit(buttons={"btn_unlink_tenant_sess_1": True})
    monkeypatch.setattr(sidebar, "st", st)

    mock_ctx = {
        "session_id": "sess_1",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "tenant": {
            "id": "tenant_1",
            "first_name": "Sarah",
            "last_name": "Connor",
            "email": "sarah@example.com",
            "phone": "555-0199",
            "lease_start": "2026-01-01",
            "lease_end": "2026-12-31",
            "monthly_rent": 1450.0,
            "balance_due": 0.0,
            "status": "active",
        },
        "unit": {
            "id": "unit_101",
            "unit_number": "101",
            "property_name": "Sunset Heights",
            "parking_spot": "P-101",
            "gate_code": "#1010",
        },
    }
    unlinked_calls = []

    def fake_link(sid, tenant_id=None, unit_id=None):
        unlinked_calls.append((sid, tenant_id, unit_id))
        return True

    monkeypatch.setattr(sidebar, "get_session_tenant_context", lambda sid: mock_ctx)
    monkeypatch.setattr(sidebar, "link_session_tenant", fake_link)
    monkeypatch.setattr(sidebar, "get_unit_work_orders", lambda uid, open_only=False: {"items": []})

    sidebar._render_session_tenant_card("sess_1")

    markdowns = [c.args[0] for c in st.calls if c.fn == "markdown"]
    assert any("Sarah Connor" in m for m in markdowns)
    assert any("Sunset Heights" in m for m in markdowns)
    expected_unlinks = 1
    assert len(unlinked_calls) == expected_unlinks
    assert unlinked_calls[0] == ("sess_1", None, None)
    assert st.reruns == 1


def test_render_session_tenant_card_unlinked(monkeypatch):
    """Test tenant card rendering for an unlinked session and linking."""
    st = FakeStreamlit(
        values={"select_link_tenant_sess_2": "tenant_2"},
        buttons={"btn_link_tenant_sess_2": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    linked_calls = []

    mock_tenants_payload = {
        "items": [
            {
                "id": "tenant_2",
                "first_name": "Marcus",
                "last_name": "Vance",
                "unit_id": "unit_204",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "get_session_tenant_context", lambda sid: None)
    monkeypatch.setattr(sidebar, "list_tenants", lambda **kwargs: mock_tenants_payload)
    monkeypatch.setattr(
        sidebar,
        "link_session_tenant",
        lambda sid, tenant_id=None, unit_id=None: linked_calls.append((sid, tenant_id)) or True,
    )

    sidebar._render_session_tenant_card("sess_2")

    expected_links = 1
    assert len(linked_calls) == expected_links
    assert linked_calls[0] == ("sess_2", "tenant_2")
    assert st.reruns == 1


def test_render_tenant_and_property_directory_tabs(monkeypatch):
    """Test directory panel tabs (Tenants, Units, Support History)."""
    # 1. Tenants tab with delete
    st_t = FakeStreamlit(buttons={"btn_del_tenant_t1": True})
    monkeypatch.setattr(sidebar, "st", st_t)
    deleted_tenants = []
    monkeypatch.setattr(
        sidebar,
        "list_tenants",
        lambda **kwargs: {
            "items": [{"id": "t1", "first_name": "John", "last_name": "Doe", "monthly_rent": 1200}],
            "total": 1,
        },
    )
    monkeypatch.setattr(sidebar, "delete_tenant", lambda tid: deleted_tenants.append(tid) or True)

    sidebar._render_tenants_tab()
    expected_del_t = 1
    assert len(deleted_tenants) == expected_del_t
    assert deleted_tenants[0] == "t1"
    assert st_t.reruns == 1

    # 2. Units tab with delete
    st_u = FakeStreamlit(buttons={"btn_del_unit_u1": True})
    monkeypatch.setattr(sidebar, "st", st_u)
    deleted_units = []
    monkeypatch.setattr(
        sidebar,
        "list_units",
        lambda **kwargs: {
            "items": [
                {
                    "id": "u1",
                    "unit_number": "201",
                    "property_name": "Park Place",
                    "address": "123 Park St",
                    "city": "Austin",
                    "state": "TX",
                    "zip_code": "78701",
                }
            ],
            "total": 1,
        },
    )
    monkeypatch.setattr(sidebar, "delete_unit", lambda uid: deleted_units.append(uid) or True)

    sidebar._render_units_tab()
    expected_del_u = 1
    assert len(deleted_units) == expected_del_u
    assert deleted_units[0] == "u1"
    assert st_u.reruns == 1

    # 3. Support History tab
    st_h = FakeStreamlit(
        values={"hist_tenant_select": "t1"},
        buttons={"btn_fetch_t_history": True},
    )
    monkeypatch.setattr(sidebar, "st", st_h)
    monkeypatch.setattr(
        sidebar,
        "get_tenant_support_history",
        lambda tid: {
            "tenant": {"id": "t1", "first_name": "John", "last_name": "Doe"},
            "total_sessions": 2,
            "sessions": [
                {
                    "session_id": "s12345678",
                    "status": "resolved",
                    "summary": "AC repair",
                    "rating": 5,
                }
            ],
        },
    )

    sidebar._render_tenant_history_tab()
    markdowns_h = [c.args[0] for c in st_h.calls if c.fn == "markdown"]
    assert any("Total Linked Sessions:" in m for m in markdowns_h)


def test_render_session_work_order_dispatch(monkeypatch):
    """Test 1-click work order dispatch from session card."""
    expected_cost = 250.0
    st = FakeStreamlit(
        values={
            "wo_title_sess_1": "Heater Broken",
            "wo_desc_sess_1": "No heat in apartment",
            "wo_cat_sess_1": "hvac",
            "wo_prio_sess_1": "emergency",
            "wo_perm_sess_1": "permission_granted",
            "wo_est_sess_1": expected_cost,
        },
        buttons={"btn_create_wo_sess_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    dispatched = []

    def fake_create(sid, payload):
        dispatched.append((sid, payload))
        return {"work_order": {"id": "wo_999"}}

    monkeypatch.setattr(sidebar, "create_work_order_from_session", fake_create)

    sidebar._render_session_work_order_dispatch("sess_1")

    expected_calls = 1
    assert len(dispatched) == expected_calls
    sid, payload = dispatched[0]
    assert sid == "sess_1"
    assert payload["title"] == "Heater Broken"
    assert payload["description"] == "No heat in apartment"
    assert payload["category"] == "hvac"
    assert payload["priority"] == "emergency"
    assert payload["estimated_cost"] == expected_cost
    assert st.reruns == 1


def test_render_work_orders_board_tab(monkeypatch):
    """Test work orders board tab listing and status progression."""
    st = FakeStreamlit(
        values={
            "wo_filter_status": "All",
            "wo_filter_prio": "All",
            "wo_search_input": "",
        },
        buttons={"btn_start_wo_wo_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    mock_wos = {
        "items": [
            {
                "id": "wo_1",
                "unit_id": "unit_101",
                "title": "Kitchen faucet leaking",
                "category": "plumbing",
                "priority": "high",
                "status": "submitted",
                "description": "Drips continuously.",
            }
        ],
        "total": 1,
    }
    updated_calls = []

    monkeypatch.setattr(sidebar, "list_work_orders", lambda **kwargs: mock_wos)
    monkeypatch.setattr(
        sidebar,
        "update_work_order",
        lambda woid, payload: updated_calls.append((woid, payload)) or {"id": woid},
    )

    sidebar._render_work_orders_board_tab()

    expected_updates = 1
    assert len(updated_calls) == expected_updates
    assert updated_calls[0] == ("wo_1", {"status": "in_progress"})
    assert st.reruns == 1


def test_render_work_orders_board_tab_inline_dispatch(monkeypatch):
    """Test inline vendor dispatch button on open work orders."""
    expected_agreed = 150.0
    st = FakeStreamlit(
        values={
            "wo_filter_status": "All",
            "wo_filter_prio": "All",
            "wo_search_input": "",
            "dsp_sel_vnd_wo_1": "QuickFix (plumbing) - $80/hr",
            "dsp_agreed_wo_1": expected_agreed,
            "dsp_date_wo_1": "2026-11-10",
        },
        buttons={"btn_dispatch_vnd_wo_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    mock_wos = {
        "items": [
            {
                "id": "wo_1",
                "unit_id": "unit_101",
                "title": "Kitchen faucet leaking",
                "category": "plumbing",
                "priority": "high",
                "status": "submitted",
            }
        ],
        "total": 1,
    }
    mock_vendors = {
        "items": [
            {
                "id": "vnd_qf",
                "name": "QuickFix",
                "trade": "plumbing",
                "hourly_rate": 80.0,
            }
        ]
    }
    dispatched_calls = []

    monkeypatch.setattr(sidebar, "list_work_orders", lambda **kwargs: mock_wos)
    monkeypatch.setattr(sidebar, "list_work_order_dispatches", lambda woid: {"items": []})
    monkeypatch.setattr(sidebar, "list_vendors", lambda **kwargs: mock_vendors)
    monkeypatch.setattr(
        sidebar,
        "dispatch_vendor_to_work_order",
        lambda woid, payload: (
            dispatched_calls.append((woid, payload)) or {"dispatch": {"id": "vdp_1"}}
        ),
    )

    sidebar._render_work_orders_board_tab()

    expected_calls = 1
    assert len(dispatched_calls) == expected_calls
    wo_id, payload = dispatched_calls[0]
    assert wo_id == "wo_1"
    assert payload["vendor_id"] == "vnd_qf"
    assert payload["agreed_cost"] == expected_agreed
    assert payload["scheduled_date"] == "2026-11-10"
    assert st.reruns == 1


def test_render_work_orders_board_tab_complete_dispatch(monkeypatch):
    """Test inline completion and rating of dispatched work order."""
    expected_rating = 5
    expected_final_cost = 140.0
    st = FakeStreamlit(
        values={
            "wo_filter_status": "All",
            "wo_filter_prio": "All",
            "wo_search_input": "",
            "dsp_final_cost_wo_1": expected_final_cost,
            "dsp_rating_wo_1": expected_rating,
            "dsp_res_notes_wo_1": "Replaced washer",
            "dsp_feedback_wo_1": "Excellent work",
        },
        buttons={"btn_comp_dsp_wo_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    mock_wos = {
        "items": [
            {
                "id": "wo_1",
                "unit_id": "unit_101",
                "title": "Kitchen faucet leaking",
                "category": "plumbing",
                "priority": "high",
                "status": "scheduled",
                "assigned_to": "QuickFix",
            }
        ],
        "total": 1,
    }
    mock_dispatches = {
        "items": [
            {
                "id": "vdp_1",
                "work_order_id": "wo_1",
                "vendor_id": "vnd_qf",
                "status": "dispatched",
                "agreed_cost": 150.0,
            }
        ]
    }
    completed_calls = []

    monkeypatch.setattr(sidebar, "list_work_orders", lambda **kwargs: mock_wos)
    monkeypatch.setattr(sidebar, "list_work_order_dispatches", lambda woid: mock_dispatches)
    monkeypatch.setattr(
        sidebar,
        "complete_vendor_dispatch",
        lambda did, payload: completed_calls.append((did, payload)) or {"dispatch": {"id": did}},
    )

    sidebar._render_work_orders_board_tab()

    expected_completed = 1
    assert len(completed_calls) == expected_completed
    dsp_id, payload = completed_calls[0]
    assert dsp_id == "vdp_1"
    assert payload["final_cost"] == expected_final_cost
    assert payload["rating"] == expected_rating
    assert payload["resolution_notes"] == "Replaced washer"
    assert payload["feedback"] == "Excellent work"
    assert st.reruns == 1


def test_render_create_work_order_tab(monkeypatch):
    """Test manual work order creation form."""
    expected_est = 120.0
    st = FakeStreamlit(
        values={
            "new_wo_unit": "unit_101",
            "new_wo_title": "Buzzing outlet",
            "new_wo_desc": "Wall outlet buzzing in bedroom",
            "new_wo_cat": "electrical",
            "new_wo_prio": "high",
            "new_wo_perm": "call_first",
            "new_wo_assigned": "Bob Electrical",
            "new_wo_est": expected_est,
        },
        buttons={"btn_save_new_wo": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    created_wos = []
    mock_units = {"items": [{"id": "unit_101", "unit_number": "101"}]}

    monkeypatch.setattr(sidebar, "list_units", lambda **kwargs: mock_units)
    monkeypatch.setattr(
        sidebar,
        "create_work_order",
        lambda payload: created_wos.append(payload) or {"work_order": {"id": "wo_new_42"}},
    )

    sidebar._render_create_work_order_tab()

    expected_created = 1
    assert len(created_wos) == expected_created
    p = created_wos[0]
    assert p["unit_id"] == "unit_101"
    assert p["title"] == "Buzzing outlet"
    assert p["category"] == "electrical"
    assert p["priority"] == "high"
    assert p["assigned_to"] == "Bob Electrical"
    assert p["estimated_cost"] == expected_est
    assert st.reruns == 1


def test_render_work_order_metrics_and_board(monkeypatch):
    """Test maintenance board and metrics summary display."""
    expected_total = 5
    metrics = {
        "total_work_orders": expected_total,
        "open_work_orders": 3,
        "in_progress_work_orders": 2,
        "emergency_work_orders": 1,
        "total_estimated_cost": 500.0,
        "total_actual_cost": 420.0,
        "by_status": {"submitted": 1, "in_progress": 2, "completed": 2},
        "by_priority": {"high": 2, "emergency": 1, "medium": 2},
    }
    st = FakeStreamlit(values={"wo_board_tab_radio": "Metrics & Costs"})
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_work_order_metrics", lambda: metrics)

    sidebar._render_maintenance_board()

    markdowns = [c.args[0] for c in st.calls if c.fn == "markdown"]
    assert any("Maintenance Costs & Metrics" in m for m in markdowns)
    assert any("Status Breakdown:" in m for m in markdowns)


def test_render_maintenance_board_vendor_navigation(monkeypatch):
    """Test switching tabs to Vendors, Register Vendor, and Vendor KPIs in maintenance board."""
    # Test Vendors tab
    st_v = FakeStreamlit(
        values={
            "wo_board_tab_radio": "Vendors",
            "vnd_filter_trade": "All",
            "vnd_filter_status": "All",
            "vnd_search_input": "",
        }
    )
    monkeypatch.setattr(sidebar, "st", st_v)
    monkeypatch.setattr(sidebar, "get_work_order_metrics", lambda: {})
    monkeypatch.setattr(sidebar, "list_vendors", lambda **kwargs: {"items": [], "total": 0})
    sidebar._render_maintenance_board()
    assert any(
        "Maintenance Vendor Directory" in str(c.args[0]) for c in st_v.calls if c.fn == "markdown"
    )

    # Test Register Vendor tab
    st_reg = FakeStreamlit(values={"wo_board_tab_radio": "Register Vendor"})
    monkeypatch.setattr(sidebar, "st", st_reg)
    sidebar._render_maintenance_board()
    assert any(
        "Register New Contractor" in str(c.args[0]) for c in st_reg.calls if c.fn == "markdown"
    )

    # Test Vendor KPIs tab
    st_kpi = FakeStreamlit(values={"wo_board_tab_radio": "Vendor KPIs"})
    monkeypatch.setattr(sidebar, "st", st_kpi)
    monkeypatch.setattr(
        sidebar,
        "get_vendor_metrics",
        lambda: {"total_vendors": 3, "total_dispatches": 5},
    )
    sidebar._render_maintenance_board()
    assert any(
        "Vendor Performance & Spend" in str(c.args[0]) for c in st_kpi.calls if c.fn == "markdown"
    )


def test_render_vendors_directory_tab(monkeypatch):
    """Test vendor directory tab listing and status toggle."""
    st = FakeStreamlit(
        values={
            "vnd_filter_trade": "All",
            "vnd_filter_status": "All",
            "vnd_search_input": "",
        },
        buttons={"btn_deact_vnd_vnd_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    mock_vendors = {
        "items": [
            {
                "id": "vnd_1",
                "name": "Reliable Pipes",
                "trade": "plumbing",
                "status": "active",
                "hourly_rate": 85.0,
                "contact_name": "Bob",
                "phone": "555-1234",
                "email": "bob@pipes.com",
                "notes": "Fast service",
            }
        ],
        "total": 1,
    }
    updated_calls = []

    monkeypatch.setattr(sidebar, "list_vendors", lambda **kwargs: mock_vendors)
    monkeypatch.setattr(
        sidebar,
        "update_vendor",
        lambda vid, payload: updated_calls.append((vid, payload)) or {"id": vid},
    )

    sidebar._render_vendors_directory_tab()

    assert len(updated_calls) == 1
    assert updated_calls[0] == ("vnd_1", {"status": "inactive"})
    assert st.reruns == 1


def test_render_register_vendor_tab(monkeypatch):
    """Test registering a new vendor with form submission."""
    expected_rate = 90.0
    st = FakeStreamlit(
        values={
            "new_vnd_name": "Pro Electricians",
            "new_vnd_trade": "electrical",
            "new_vnd_contact": "Alice Watts",
            "new_vnd_phone": "555-4321",
            "new_vnd_email": "alice@watts.com",
            "new_vnd_rate": expected_rate,
            "new_vnd_notes": "Commercial & Residential",
        },
        buttons={"btn_register_vendor": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    created_payloads = []
    fake_vendor_res = {
        "vendor": {
            "id": "vnd_new_1",
            "name": "Pro Electricians",
            "trade": "electrical",
            "status": "active",
        }
    }
    monkeypatch.setattr(
        sidebar,
        "create_vendor",
        lambda payload: created_payloads.append(payload) or fake_vendor_res,
    )

    sidebar._render_register_vendor_tab()

    expected_payload_count = 1
    assert len(created_payloads) == expected_payload_count
    assert created_payloads[0]["name"] == "Pro Electricians"
    assert created_payloads[0]["trade"] == "electrical"
    assert created_payloads[0]["hourly_rate"] == expected_rate
    assert st.reruns == 1


def test_render_vendor_performance_tab(monkeypatch):
    """Test vendor performance metrics and contractor scorecards rendering."""
    expected_vendors = 4
    expected_dispatches = 10
    expected_spend = 2450.0
    metrics = {
        "total_vendors": expected_vendors,
        "total_dispatches": expected_dispatches,
        "completion_rate": 0.9,
        "average_rating": 4.8,
        "total_spend": expected_spend,
        "vendors": [
            {
                "vendor_id": "vnd_1",
                "name": "Ace HVAC",
                "trade": "hvac",
                "completed_jobs": 9,
                "average_rating": 4.8,
                "total_spend": expected_spend,
            }
        ],
    }
    st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_vendor_metrics", lambda: metrics)

    sidebar._render_vendor_performance_tab()

    markdowns = [c.args[0] for c in st.calls if c.fn == "markdown"]
    assert any("Vendor Performance & Spend" in m for m in markdowns)
    assert any("Contractor Scorecards:" in m for m in markdowns)
    assert any("Ace HVAC" in m for m in markdowns)
    captions = [c.args[0] for c in st.calls if c.fn == "caption"]
    assert any("$2,450.00" in cap for cap in captions)


def test_render_session_billing_widget(monkeypatch):
    """Test resident financial ledger and 1-click payment widget in sidebar."""
    expected_pay_amount = 1450.0
    st = FakeStreamlit(
        values={
            "pay_amt_sess_1": expected_pay_amount,
            "pay_meth_sess_1": "online_portal",
            "pay_ref_sess_1": "REF-SESSION-PAY",
            "pay_desc_sess_1": "Rent payment from chat session",
        },
        buttons={"btn_pay_sess_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    mock_ledger = {
        "tenant_id": "tenant_1",
        "current_balance": expected_pay_amount,
        "overdue_amount": expected_pay_amount,
        "overdue_count": 1,
        "last_payment": {
            "amount": 1000.0,
            "paid_at": "2026-10-01T12:00:00",
            "payment_method": "ach",
        },
    }
    recorded_payments = []
    monkeypatch.setattr(sidebar, "get_tenant_ledger", lambda tid: mock_ledger)
    monkeypatch.setattr(
        sidebar,
        "record_session_payment",
        lambda sid, payload: recorded_payments.append((sid, payload)) or {"new_balance": 0.0},
    )

    tenant_data = {
        "id": "tenant_1",
        "balance_due": expected_pay_amount,
        "monthly_rent": expected_pay_amount,
    }
    sidebar._render_session_billing_widget("sess_1", tenant_data)

    expected_recorded = 1
    assert len(recorded_payments) == expected_recorded
    sid, payload = recorded_payments[0]
    assert sid == "sess_1"
    assert payload["amount"] == expected_pay_amount
    assert payload["payment_method"] == "online_portal"
    assert payload["reference_number"] == "REF-SESSION-PAY"
    assert st.reruns == 1


def test_render_billing_board_and_tabs(monkeypatch):
    """Test billing board view tabs, post charge, and status transitions."""
    expected_total_billed = 15000.0
    expected_total_collected = 12000.0
    expected_charge_amount = 75.0
    metrics = {
        "total_billed": expected_total_billed,
        "total_collected": expected_total_collected,
        "total_outstanding": 3000.0,
        "collection_rate": 80.0,
        "overdue_transactions_count": 2,
        "overdue_tenants_count": 1,
        "by_type": {"rent": 10, "parking_fee": 2},
        "by_status": {"paid": 8, "overdue": 2},
    }
    st = FakeStreamlit(
        values={
            "billing_board_tab_radio": "Post Charge",
            "charge_board_tenant_select": "tenant_1",
            "charge_board_type": "parking_fee",
            "charge_board_amt": expected_charge_amount,
            "charge_board_desc": "Assigned Parking Spot #12",
            "charge_board_due": "2026-11-01",
        },
        buttons={"btn_board_post_charge": True},
    )
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_billing_metrics", lambda: metrics)

    posted_charges = []
    mock_tenants = {
        "items": [
            {
                "id": "tenant_1",
                "first_name": "Sarah",
                "last_name": "Connor",
                "unit_id": "unit_101",
                "balance_due": 0.0,
            }
        ]
    }
    monkeypatch.setattr(sidebar, "list_tenants", lambda **kwargs: mock_tenants)
    monkeypatch.setattr(
        sidebar,
        "create_billing_transaction",
        lambda payload: posted_charges.append(payload) or {"transaction": {"id": "tx_99"}},
    )

    sidebar._render_billing_board()

    expected_posted = 1
    assert len(posted_charges) == expected_posted
    charge = posted_charges[0]
    assert charge["tenant_id"] == "tenant_1"
    assert charge["unit_id"] == "unit_101"
    assert charge["amount"] == expected_charge_amount
    assert charge["transaction_type"] == "parking_fee"
    assert st.reruns == 1


def test_render_session_lease_renewal_widget_create_and_sign(monkeypatch):  # noqa: PLR0915
    """Test 1-click renewal generation and digital signing in active session card."""
    sid = "sess_renewal_ui"
    expected_prop_rent = 1650.0
    expected_conc = 100.0
    st = FakeStreamlit(
        values={
            f"sess_prop_rent_{sid}": expected_prop_rent,
            f"sess_term_{sid}": 12,
            f"sess_conc_amt_{sid}": expected_conc,
            f"sess_dep_chg_{sid}": 0.0,
            f"sess_conc_notes_{sid}": "Renewal discount",
            f"sess_offer_notes_{sid}": "Generated during chat",
            f"lr_sign_name_{sid}_lr_101": "Sarah Connor",
            f"lr_sign_notes_{sid}_lr_101": "Verified identity via portal",
        },
        buttons={f"btn_create_lr_{sid}": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    created_renewals = []
    signed_renewals = []
    mock_tenant = {
        "id": "tenant_1",
        "first_name": "Sarah",
        "last_name": "Connor",
        "unit_id": "unit_101",
        "monthly_rent": 1500.0,
    }
    mock_active_lr = {
        "id": "lr_101",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "status": "offered",
        "current_rent": 1500.0,
        "proposed_rent": 1600.0,
        "term_months": 12,
        "start_date": "2027-01-01",
        "end_date": "2027-12-31",
        "expires_at": "2026-12-15T00:00:00",
    }

    monkeypatch.setattr(
        sidebar,
        "get_tenant_lease_renewals",
        lambda tid: {"items": [mock_active_lr], "total": 1},
    )
    monkeypatch.setattr(
        sidebar,
        "create_session_lease_renewal",
        lambda s, payload: created_renewals.append((s, payload)) or {"renewal": {"id": "lr_new"}},
    )
    monkeypatch.setattr(
        sidebar,
        "sign_lease_renewal",
        lambda lr_id, payload: (
            signed_renewals.append((lr_id, payload)) or {"renewal": {"id": lr_id}}
        ),
    )

    sidebar._render_session_lease_renewal_widget(sid, mock_tenant)

    expected_created = 1
    assert len(created_renewals) == expected_created
    s, payload = created_renewals[0]
    assert s == sid
    assert payload["tenant_id"] == "tenant_1"
    assert payload["proposed_rent"] == expected_prop_rent
    assert payload["concession_amount"] == expected_conc
    assert st.reruns == 1


def test_render_lease_renewals_board_offers_tab(monkeypatch):  # noqa: PLR0915
    """Test renewal board listing, RAG indexing, signing, and deletion."""
    st = FakeStreamlit(
        values={
            "lr_board_tab_radio": "Offers",
            "lr_status_filter": "All",
            "lr_term_filter": "All",
        },
        buttons={
            "btn_pub_rag_lr_101": True,
            "btn_sign_table_lr_101": True,
            "btn_del_lr_lr_101": True,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    mock_lr = {
        "id": "lr_101",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "status": "offered",
        "current_rent": 1500.0,
        "proposed_rent": 1600.0,
        "term_months": 12,
        "start_date": "2027-01-01",
        "end_date": "2027-12-31",
        "expires_at": "2026-12-15T00:00:00",
    }
    published = []
    signed = []
    deleted = []

    monkeypatch.setattr(
        sidebar,
        "list_lease_renewals",
        lambda **kwargs: {"items": [mock_lr], "total": 1},
    )
    monkeypatch.setattr(
        sidebar,
        "publish_lease_renewal_document",
        lambda lr_id: published.append(lr_id) or {"file_id": 1},
    )
    monkeypatch.setattr(
        sidebar,
        "sign_lease_renewal",
        lambda lr_id, payload: signed.append((lr_id, payload)) or {"renewal": {}},
    )
    monkeypatch.setattr(
        sidebar, "delete_lease_renewal", lambda lr_id: deleted.append(lr_id) or True
    )

    sidebar._render_lease_renewals_board()

    expected_action_count = 1
    assert len(published) == expected_action_count
    assert published[0] == "lr_101"
    assert len(signed) == expected_action_count
    assert signed[0][0] == "lr_101"
    assert len(deleted) == expected_action_count
    assert deleted[0] == "lr_101"


def test_render_lease_renewals_board_new_offer_tab(monkeypatch):  # noqa: PLR0915
    """Test manual renewal offer dispatch via the New Offer tab."""
    expected_manual_rent = 1750.0
    st = FakeStreamlit(
        values={
            "lr_board_tab_radio": "New Offer",
            "manual_lr_tenant": "tenant_1",
            "manual_lr_prop_rent": expected_manual_rent,
            "manual_lr_term": 12,
            "manual_lr_conc": 50.0,
            "manual_lr_dep": 0.0,
            "manual_lr_notes": "Board test notes",
        },
        buttons={
            "btn_dispatch_manual_lr": True,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    created = []
    monkeypatch.setattr(
        sidebar,
        "list_tenants",
        lambda **kwargs: {
            "items": [
                {
                    "id": "tenant_1",
                    "first_name": "Sarah",
                    "last_name": "Connor",
                    "unit_id": "unit_101",
                    "monthly_rent": 1500.0,
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "create_lease_renewal",
        lambda payload: created.append(payload) or {"renewal": {"id": "lr_202"}},
    )

    sidebar._render_lease_renewals_board()

    expected_action_count = 1
    assert len(created) == expected_action_count
    assert created[0]["tenant_id"] == "tenant_1"
    assert created[0]["proposed_rent"] == expected_manual_rent
    assert st.reruns == 1


def test_render_lease_renewals_board_metrics_tab(monkeypatch):
    """Test portfolio conversion metrics tab display."""
    st = FakeStreamlit(
        values={"lr_board_tab_radio": "Portfolio Metrics"},
    )
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(
        sidebar,
        "get_lease_renewal_metrics",
        lambda: {
            "total_renewals": 5,
            "signed_renewals": 3,
            "renewal_rate": 60.0,
            "avg_rent_increase_pct": 5.2,
            "by_status": {"signed": 3, "offered": 2},
            "by_term": {"12 Months": 4, "24 Months": 1},
        },
    )

    sidebar._render_lease_renewals_board()

    metrics_calls = [c for c in st.calls if c.fn == "metric"]
    assert len(metrics_calls) >= 3  # noqa: PLR2004


def test_render_session_inspection_widget(monkeypatch):
    mock_insp = {
        "inspection_id": "insp_101",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "inspection_type": "move_out",
        "status": "scheduled",
        "scheduled_date": "2026-10-25",
        "total_estimated_deductions": 150.0,
    }
    st = FakeStreamlit(
        values={
            "sess_insp_type_sess_1": "move_out",
            "sess_insp_date_sess_1": "2026-10-25",
            "sess_insp_agent_sess_1": "Inspector Gadget",
            "sess_insp_notes_sess_1": "Session inspection notes",
        },
        buttons={"btn_create_insp_sess_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(sidebar, "get_tenant_inspections", lambda tid: {"items": [mock_insp]})
    created = []
    monkeypatch.setattr(
        sidebar,
        "create_session_inspection",
        lambda sid, payload: created.append((sid, payload)) or {"inspection": mock_insp},
    )

    sidebar._render_session_inspection_widget("sess_1", {"id": "tenant_1", "unit_id": "unit_101"})

    expected_action_count = 1
    assert len(created) == expected_action_count
    assert created[0][0] == "sess_1"
    assert created[0][1]["inspection_type"] == "move_out"
    assert st.reruns == 1


def test_render_inspections_board_records_tab(monkeypatch):
    mock_insp = {
        "inspection_id": "insp_101",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
        "inspection_type": "move_out",
        "status": "scheduled",
        "scheduled_date": "2026-10-25",
        "total_estimated_deductions": 200.0,
        "total_actual_deductions": 0.0,
        "net_deposit_refund": 1300.0,
        "items": [
            {
                "id": "item_1",
                "item_name": "Broken blinds",
                "room": "living_room",
                "condition": "damaged",
                "estimated_cost": 75.0,
                "has_damage": True,
            }
        ],
    }
    st = FakeStreamlit(
        values={
            "insp_board_tab_radio": "Inspection Records",
            "filter_insp_status": "All",
            "filter_insp_type": "All",
        },
        buttons={
            "btn_start_insp_insp_101": True,
            "btn_comp_insp_insp_101": True,
            "btn_pub_rag_insp_insp_101": True,
            "btn_wo_insp_101_item_1": True,
            "btn_del_insp_insp_101": True,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    started = []
    completed = []
    published = []
    wo_converted = []
    deleted = []

    monkeypatch.setattr(
        sidebar, "list_inspections", lambda **kwargs: {"items": [mock_insp], "total": 1}
    )
    monkeypatch.setattr(
        sidebar, "update_inspection", lambda iid, p: started.append(iid) or {"inspection": {}}
    )
    monkeypatch.setattr(
        sidebar, "complete_inspection", lambda iid, p: completed.append(iid) or {"inspection": {}}
    )
    monkeypatch.setattr(
        sidebar, "publish_inspection_document", lambda iid: published.append(iid) or {"file_id": 1}
    )
    monkeypatch.setattr(
        sidebar,
        "convert_inspection_item_to_work_order",
        lambda iid, p: wo_converted.append((iid, p)) or {"work_order": {}},
    )
    monkeypatch.setattr(sidebar, "delete_inspection", lambda iid: deleted.append(iid) or True)

    sidebar._render_inspections_board()

    assert started == ["insp_101"]
    assert completed == ["insp_101"]
    assert published == ["insp_101"]
    assert wo_converted == [("insp_101", {"item_id": "item_1"})]
    assert deleted == ["insp_101"]


def test_render_inspections_board_schedule_tab(monkeypatch):
    st = FakeStreamlit(
        values={
            "insp_board_tab_radio": "Schedule Inspection",
            "manual_insp_tenant": "tenant_1",
            "manual_insp_type": "move_out",
            "manual_insp_date": "2026-10-25",
            "manual_insp_agent": "Lead Inspector",
            "manual_insp_dep": 1500.0,
            "manual_insp_notes": "Board test notes",
        },
        buttons={"btn_dispatch_manual_insp": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    created = []
    monkeypatch.setattr(
        sidebar,
        "list_tenants",
        lambda **kwargs: {
            "items": [
                {
                    "id": "tenant_1",
                    "first_name": "Sarah",
                    "last_name": "Connor",
                    "unit_id": "unit_101",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "create_inspection",
        lambda payload: created.append(payload) or {"inspection": {"inspection_id": "insp_202"}},
    )

    sidebar._render_inspections_board()

    expected_action_count = 1
    assert len(created) == expected_action_count
    assert created[0]["tenant_id"] == "tenant_1"
    assert created[0]["inspection_type"] == "move_out"
    assert st.reruns == 1


def test_render_inspections_board_metrics_tab(monkeypatch):
    st = FakeStreamlit(
        values={"insp_board_tab_radio": "Portfolio Turnover Metrics"},
    )
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(
        sidebar,
        "get_inspection_metrics",
        lambda: {
            "total_inspections": 8,
            "status_distribution": {"completed": 5, "scheduled": 3},
            "type_distribution": {"move_in": 4, "move_out": 4},
            "deposit_accounting_summary": {
                "total_estimated_deductions": 600.0,
                "total_refund_amounts": 3400.0,
            },
            "turnover_punchlist_summary": {
                "total_punchlist_items": 12,
                "total_converted_to_work_orders": 4,
                "pending_punchlist_actions": 8,
            },
        },
    )

    sidebar._render_inspections_board()

    metrics_calls = [c for c in st.calls if c.fn == "metric"]
    assert len(metrics_calls) >= 3  # noqa: PLR2004


def test_render_packages_board_deliveries_tab(monkeypatch):
    st = FakeStreamlit(
        values={
            "packages_board_tab_radio": "Deliveries Board",
            "pkg_search_q": "",
            "pkg_filter_status": "All",
            "pkg_filter_carrier": "All",
        }
    )
    monkeypatch.setattr(sidebar, "st", st)

    sample_pkgs = {
        "items": [
            {
                "id": "pkg_1",
                "carrier": "Amazon",
                "tracking_number": "TBA12345",
                "status": "delivered",
                "location": "Locker Bay 1 - Slot 04",
                "pickup_pin": "482019",
                "delivered_at": "2026-10-28T14:30:00Z",
                "tenant_id": "tenant_1",
                "unit_id": "unit_101",
                "notes": "Small parcel",
            },
            {
                "id": "pkg_2",
                "carrier": "FedEx",
                "tracking_number": "FX-998877",
                "status": "picked_up",
                "location": "Locker Bay 2",
                "pickup_pin": "719302",
                "delivered_at": "2026-10-27T10:00:00Z",
                "picked_up_at": "2026-10-27T18:00:00Z",
                "tenant_id": "tenant_2",
                "unit_id": "unit_204",
            },
        ],
        "total": 2,
    }
    monkeypatch.setattr(sidebar, "list_packages_api", lambda **kwargs: sample_pkgs)

    sidebar._render_packages_board()

    expanders = [c for c in st.calls if c.fn == "expander"]
    expected_expander_min = 2
    assert len(expanders) >= expected_expander_min


def test_render_single_delivery_card_pickup_pin_verify(monkeypatch):
    st = FakeStreamlit(
        values={"pin_verify_input_pkg_1": "482019"},
        buttons={"btn_verify_release_pkg_1": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    picked_calls = []
    monkeypatch.setattr(
        sidebar,
        "pickup_package_api",
        lambda pid, pin: picked_calls.append((pid, pin)) or {"package": {"status": "picked_up"}},
    )

    pkg = {
        "id": "pkg_1",
        "carrier": "Amazon",
        "tracking_number": "TBA12345",
        "status": "delivered",
        "location": "Locker A-04",
        "pickup_pin": "482019",
        "delivered_at": "2026-10-28T14:30:00Z",
        "tenant_id": "tenant_1",
        "unit_id": "unit_101",
    }
    sidebar._render_single_delivery_card(pkg)

    expected_call_count = 1
    assert len(picked_calls) == expected_call_count
    assert picked_calls[0] == ("pkg_1", "482019")
    assert st.reruns == 1


def test_render_packages_board_intake_tab(monkeypatch):
    st = FakeStreamlit(
        values={
            "packages_board_tab_radio": "Log Delivery",
            "pkg_intake_tenant": "Sarah Connor (Unit unit_101)",
            "pkg_intake_carrier_select": "UPS",
            "pkg_intake_tracking_text": "1Z99999999",
            "pkg_intake_loc_text": "Locker Bay 1 - Slot 08",
            "pkg_intake_pin_text": "123456",
            "pkg_intake_notes_text": "Overnight parcel",
        },
        buttons={"btn_submit_intake": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    created_pkgs = []
    monkeypatch.setattr(
        sidebar,
        "list_tenants",
        lambda **kwargs: {
            "items": [
                {
                    "id": "tenant_1",
                    "first_name": "Sarah",
                    "last_name": "Connor",
                    "unit_id": "unit_101",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "create_package_api",
        lambda payload: created_pkgs.append(payload) or {"package": {"id": "pkg_new"}},
    )

    sidebar._render_packages_board()

    expected_created = 1
    assert len(created_pkgs) == expected_created
    assert created_pkgs[0]["tenant_id"] == "tenant_1"
    assert created_pkgs[0]["carrier"] == "UPS"
    assert created_pkgs[0]["tracking_number"] == "1Z99999999"
    assert st.reruns == 1


def test_render_packages_board_metrics_tab(monkeypatch):
    st = FakeStreamlit(
        values={"packages_board_tab_radio": "Locker Metrics"},
    )
    monkeypatch.setattr(sidebar, "st", st)
    monkeypatch.setattr(
        sidebar,
        "get_package_metrics_api",
        lambda: {
            "total_packages": 15,
            "delivered_packages": 6,
            "picked_up_packages": 9,
            "average_pickup_hours": 8.4,
            "carrier_breakdown": {"Amazon": 8, "UPS": 4, "FedEx": 3},
        },
    )

    sidebar._render_packages_board()

    metrics_calls = [c for c in st.calls if c.fn == "metric"]
    expected_metric_cards = 3
    assert len(metrics_calls) >= expected_metric_cards


def test_render_session_package_intake_widget(monkeypatch):
    st = FakeStreamlit(
        values={
            "sess_pkg_carrier_sess_42": "DHL",
            "sess_pkg_track_sess_42": "DHL-123456",
            "sess_pkg_loc_sess_42": "Front Desk Shelf A",
            "sess_pkg_pin_sess_42": "654321",
            "sess_pkg_notes_sess_42": "Express international",
        },
        buttons={"btn_sess_intake_pkg_sess_42": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    created_session_pkgs = []
    monkeypatch.setattr(
        sidebar,
        "list_tenant_packages_api",
        lambda tid, **kwargs: {
            "items": [
                {
                    "id": "pkg_seed_01",
                    "carrier": "Amazon",
                    "tracking_number": "TBA001",
                    "location": "Locker 1",
                    "pickup_pin": "112233",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "session_intake_package_api",
        lambda sid, payload: (
            created_session_pkgs.append((sid, payload)) or {"package": {"id": "pkg_sess"}}
        ),
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_package_intake_widget("sess_42", tenant)

    expected_call_count = 1
    assert len(created_session_pkgs) == expected_call_count
    assert created_session_pkgs[0][0] == "sess_42"
    assert created_session_pkgs[0][1]["carrier"] == "DHL"
    assert created_session_pkgs[0][1]["tracking_number"] == "DHL-123456"
    assert st.reruns == 1


def test_render_amenity_reservations_board_ui(monkeypatch):
    """Test _render_amenity_reservations_board renders all amenity views."""
    st = FakeStreamlit(
        values={
            "res_status_filter": "All",
            "book_am_select": "Grand Community Clubhouse ($25.0/hr)",
            "book_am_tenant": "Sarah Jenkins (unit_101)",
        },
        buttons={
            "btn_cancel_res_res_001": False,
            "btn_del_res_res_001": False,
            "btn_submit_am_reservation": False,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(
        sidebar,
        "list_reservations_api",
        lambda **kwargs: {
            "items": [
                {
                    "id": "res_001",
                    "amenity_name": "Grand Community Clubhouse",
                    "tenant_id": "tenant_1",
                    "unit_id": "unit_101",
                    "start_time": "2026-11-20T17:00:00Z",
                    "end_time": "2026-11-20T20:00:00Z",
                    "attendees_count": 10,
                    "status": "confirmed",
                    "total_fee": 75.0,
                    "deposit_paid": 100.0,
                    "notes": "Community night",
                }
            ],
            "total": 1,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_amenities_api",
        lambda **kwargs: {
            "items": [
                {
                    "id": "am_001",
                    "name": "Grand Community Clubhouse",
                    "category": "clubhouse",
                    "capacity": 50,
                    "hourly_rate": 25.0,
                    "deposit_amount": 100.0,
                    "opening_hour": 9,
                    "closing_hour": 23,
                    "is_active": 1,
                    "rules": "No smoking",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "get_amenity_metrics_api",
        lambda: {
            "total_reservations": 10,
            "confirmed_count": 8,
            "total_revenue": 450.0,
            "total_deposits_held": 500.0,
            "amenity_usage_breakdown": {"am_001": 8},
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_tenants",
        lambda **kwargs: [
            {"id": "tenant_1", "first_name": "Sarah", "last_name": "Jenkins", "unit_id": "unit_101"}
        ],
    )

    # 1. Reservations Board view
    st.values["amenity_board_tab_radio"] = "Reservations Board"
    sidebar._render_amenity_reservations_board()

    # 2. Book Amenity view
    st.values["amenity_board_tab_radio"] = "Book Amenity"
    sidebar._render_amenity_reservations_board()

    # 3. Catalog & Rules view
    st.values["amenity_board_tab_radio"] = "Catalog & Rules"
    sidebar._render_amenity_reservations_board()

    # 4. Utilization KPIs view
    st.values["amenity_board_tab_radio"] = "Utilization KPIs"
    sidebar._render_amenity_reservations_board()


def test_render_session_amenity_widget(monkeypatch):
    """Test _render_session_amenity_widget 1-click booking."""
    booked_reservations = []
    st = FakeStreamlit(
        values={
            "sess_am_sess_99": "Grand Community Clubhouse ($25.0/hr)",
            "sess_am_st_sess_99": "2026-11-20T18:00:00Z",
            "sess_am_end_sess_99": "2026-11-20T21:00:00Z",
            "sess_am_att_sess_99": 5,
            "sess_am_notes_sess_99": "Dinner party",
        },
        buttons={"btn_sess_book_am_sess_99": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(
        sidebar,
        "list_tenant_reservations_api",
        lambda tid: {
            "items": [
                {
                    "id": "res_existing",
                    "amenity_name": "Grand Community Clubhouse",
                    "status": "confirmed",
                    "start_time": "2026-11-15T18:00:00Z",
                    "end_time": "2026-11-15T21:00:00Z",
                    "total_fee": 75.0,
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_amenities_api",
        lambda **kwargs: {
            "items": [
                {
                    "id": "am_001",
                    "name": "Grand Community Clubhouse",
                    "hourly_rate": 25.0,
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "session_create_reservation_api",
        lambda sid, payload: (
            booked_reservations.append((sid, payload)) or {"reservation": {"id": "res_new"}}
        ),
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_amenity_widget("sess_99", tenant)

    expected_count = 1
    expected_attendees = 5
    assert len(booked_reservations) == expected_count
    assert booked_reservations[0][0] == "sess_99"
    assert booked_reservations[0][1]["amenity_id"] == "am_001"
    assert booked_reservations[0][1]["attendees_count"] == expected_attendees


def test_render_parking_management_board_ui(monkeypatch):
    """Test _render_parking_management_board renders all parking views."""
    st = FakeStreamlit(
        values={
            "parking_board_tab_radio": "Spots Directory",
            "parking_zone_filter": "All",
            "new_spot_num": "P-201",
            "new_spot_zone": "Garage Level 2",
            "new_spot_type": "assigned_resident",
            "veh_search_input": "7XYZ",
            "new_veh_tid": "tenant_1",
            "new_veh_uid": "unit_101",
            "new_veh_plate": "7XYZ890",
            "new_veh_make": "Toyota",
            "new_veh_model": "RAV4",
            "new_veh_color": "Silver",
            "new_veh_permit": "PERM-101A",
            "new_vp_uid": "unit_101",
            "new_vp_tid": "tenant_1",
            "new_vp_name": "Alice Guest",
            "new_vp_plate": "GUEST123",
            "new_vp_start": "2026-11-02T12:00:00Z",
            "new_vp_end": "2026-11-03T12:00:00Z",
            "new_viol_plate": "BADPARK1",
            "new_viol_type": "unauthorized_spot",
            "new_viol_fine": 50.0,
            "new_viol_notes": "Parked in handicap stall",
        }
    )
    monkeypatch.setattr(sidebar, "st", st)

    # Spots mock
    sample_spots = {
        "items": [
            {
                "id": "spot_101",
                "spot_number": "P-12",
                "zone": "Garage Level 1",
                "spot_type": "assigned_resident",
                "status": "assigned",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_parking_spots_api", lambda **kwargs: sample_spots)
    monkeypatch.setattr(
        sidebar, "create_parking_spot_api", lambda payload: {"spot": {"id": "spot_new"}}
    )

    # Vehicles mock
    sample_vehs = {
        "items": [
            {
                "id": "veh_1",
                "license_plate": "7XYZ890",
                "make": "Toyota",
                "model": "RAV4",
                "color": "Silver",
                "permit_number": "PERM-101A",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_vehicles_api", lambda **kwargs: sample_vehs)
    monkeypatch.setattr(
        sidebar, "register_vehicle_api", lambda payload: {"vehicle": {"id": "veh_new"}}
    )

    # Passes mock
    sample_passes = {
        "items": [
            {
                "id": "vp_1",
                "pass_code": "VP-88219",
                "visitor_name": "Alice Guest",
                "vehicle_plate": "GUEST123",
                "status": "active",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_visitor_passes_api", lambda **kwargs: sample_passes)
    monkeypatch.setattr(
        sidebar, "issue_visitor_pass_api", lambda payload: {"visitor_pass": {"id": "vp_new"}}
    )

    # Violations mock
    sample_viols = {
        "items": [
            {
                "id": "viol_1",
                "license_plate": "BADPARK1",
                "violation_type": "unauthorized_spot",
                "fine_amount": 50.0,
                "status": "issued",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_parking_violations_api", lambda **kwargs: sample_viols)
    monkeypatch.setattr(
        sidebar,
        "record_parking_violation_api",
        lambda payload: {"violation": {"id": "viol_new"}},
    )

    # Metrics mock
    sample_metrics = {
        "total_spots": 20,
        "occupancy_rate_pct": 75.0,
        "visitor_spots": 4,
        "assigned_resident_spots": 12,
        "active_visitor_passes": 2,
        "outstanding_fines": 150.0,
    }
    monkeypatch.setattr(sidebar, "get_parking_metrics_api", lambda: sample_metrics)

    # 1. Spots Directory view
    st.values["parking_board_tab_radio"] = "Spots Directory"
    sidebar._render_parking_management_board()

    # 2. Registered Vehicles view
    st.values["parking_board_tab_radio"] = "Registered Vehicles"
    sidebar._render_parking_management_board()

    # 3. Visitor Passes view
    st.values["parking_board_tab_radio"] = "Visitor Passes"
    sidebar._render_parking_management_board()

    # 4. Violations & Towing view
    st.values["parking_board_tab_radio"] = "Violations & Towing"
    sidebar._render_parking_management_board()

    # 5. Parking KPIs view
    st.values["parking_board_tab_radio"] = "Parking KPIs"
    sidebar._render_parking_management_board()


def test_render_session_parking_widget(monkeypatch):
    """Test _render_session_parking_widget 1-click visitor pass issuance."""
    issued_passes = []
    st = FakeStreamlit(
        values={
            "sess_vp_name_sess_77": "Jane Visitor",
            "sess_vp_plate_sess_77": "9XYZ123",
            "sess_vp_dur_sess_77": 48,
            "sess_vp_notes_sess_77": "Visiting weekend",
        },
        buttons={"btn_sess_issue_vp_sess_77": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(
        sidebar,
        "list_tenant_vehicles_api",
        lambda tid: {
            "items": [
                {
                    "id": "veh_sarah",
                    "license_plate": "7XYZ890",
                    "make": "Toyota",
                    "model": "RAV4",
                    "color": "Silver",
                    "permit_number": "PERM-101A",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "session_issue_visitor_pass_api",
        lambda sid, payload: (
            issued_passes.append((sid, payload))
            or {"visitor_pass": {"id": "vp_new", "pass_code": "VP-77777"}}
        ),
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_parking_widget("sess_77", tenant)

    expected_count = 1
    assert len(issued_passes) == expected_count
    assert issued_passes[0][0] == "sess_77"
    assert issued_passes[0][1]["visitor_name"] == "Jane Visitor"
    assert issued_passes[0][1]["vehicle_plate"] == "9XYZ123"


def test_render_pet_registry_board_ui(monkeypatch):
    """Test _render_pet_registry_board renders all pet registry views."""
    st = FakeStreamlit(
        values={
            "pet_board_tab_radio": "Pets Directory",
            "pet_type_filter": "all",
            "new_pet_name": "Buster",
            "new_pet_tenant": "tenant_1",
            "new_pet_unit": "unit_101",
            "new_pet_type": "dog",
            "new_pet_breed": "Labrador",
            "new_pet_weight": 35.0,
            "new_pet_is_service": False,
            "new_pet_is_esa": False,
            "new_pet_tag": "RAB-2026-9999",
            "new_pet_exp": "2027-01-01",
            "new_pet_notes": "Very friendly",
            "pol_prop_name": "Grand Community Apartments",
            "pol_bldg_name": "Tower B",
            "pol_max_weight": 65.0,
            "pol_max_pets": 2,
            "pol_rent_input": 35.0,
            "pol_dep_input": 300.0,
            "pol_rules_input": "Keep dogs leashed.",
            "new_inc_type": "off_leash",
            "new_inc_date": "2026-11-04",
            "new_inc_pet": "pet_101",
            "new_inc_tenant": "tenant_1",
            "new_inc_fine": 50.0,
            "new_inc_status": "reported",
            "new_inc_notes": "Off leash in lobby.",
        }
    )
    monkeypatch.setattr(sidebar, "st", st)

    # Pets mock
    sample_pets = {
        "items": [
            {
                "id": "pet_101",
                "name": "Barnaby",
                "pet_type": "dog",
                "breed": "Golden Retriever Mix",
                "weight_lbs": 38.0,
                "unit_id": "unit_PH1",
                "status": "active",
                "is_service_animal": 0,
                "is_esa": 0,
                "vaccination_expires": "2027-02-15",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_pets_api", lambda **kwargs: sample_pets)
    monkeypatch.setattr(sidebar, "create_pet_api", lambda payload: {"pet": {"id": "pet_new"}})

    # Policies mock
    sample_policies = {
        "items": [
            {
                "id": "policy_default",
                "property_name": "Grand Community Apartments",
                "max_weight_lbs": 65.0,
                "max_pets_per_unit": 2,
                "monthly_pet_rent": 35.0,
                "one_time_deposit": 300.0,
                "restricted_breeds": ["Pit Bull"],
            }
        ]
    }
    monkeypatch.setattr(sidebar, "list_pet_policies_api", lambda **kwargs: sample_policies)
    monkeypatch.setattr(
        sidebar, "create_pet_policy_api", lambda payload: {"policy": {"id": "pol_new"}}
    )

    # Incidents mock
    sample_incidents = {
        "items": [
            {
                "id": "inc_1",
                "incident_type": "off_leash",
                "incident_date": "2026-11-04",
                "fine_amount": 50.0,
                "status": "reported",
            }
        ]
    }
    monkeypatch.setattr(sidebar, "list_pet_incidents_api", lambda **kwargs: sample_incidents)
    monkeypatch.setattr(
        sidebar, "record_pet_incident_api", lambda payload: {"incident": {"id": "inc_new"}}
    )

    # Metrics mock
    sample_metrics = {
        "total_active_pets": 12,
        "total_dogs": 8,
        "total_cats": 4,
        "total_service_animals": 2,
        "expiring_vaccinations": 1,
        "active_incidents": 1,
        "monthly_pet_revenue": 350.0,
    }
    monkeypatch.setattr(sidebar, "get_pet_metrics_api", lambda: sample_metrics)

    # 1. Pets Directory view
    st.values["pet_board_tab_radio"] = "Pets Directory"
    sidebar._render_pet_registry_board()

    # 2. Community Policies view
    st.values["pet_board_tab_radio"] = "Community Policies"
    sidebar._render_pet_registry_board()

    # 3. Incidents & Complaints view
    st.values["pet_board_tab_radio"] = "Incidents & Complaints"
    sidebar._render_pet_registry_board()

    # 4. Pet KPIs view
    st.values["pet_board_tab_radio"] = "Pet KPIs"
    sidebar._render_pet_registry_board()


def test_render_session_pet_widget(monkeypatch):
    """Test _render_session_pet_widget 1-click resident pet registration."""
    registered_pets = []
    st = FakeStreamlit(
        values={
            "sess_pet_name_sess_88": "Charlie",
            "sess_pet_type_sess_88": "dog",
            "sess_pet_breed_sess_88": "Beagle",
            "sess_pet_wt_sess_88": 25.0,
            "sess_pet_sa_sess_88": False,
            "sess_pet_esa_sess_88": False,
            "sess_pet_tag_sess_88": "RAB-2026-5555",
            "sess_pet_exp_sess_88": "2027-01-01",
        },
        buttons={"btn_sess_reg_pet_sess_88": True},
    )
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(
        sidebar,
        "list_tenant_pets_api",
        lambda tid: {
            "items": [
                {
                    "id": "pet_existing",
                    "name": "Barnaby",
                    "pet_type": "dog",
                    "breed": "Golden Retriever Mix",
                    "weight_lbs": 38.0,
                    "rabies_tag": "RAB-2026-8812",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "session_register_pet_api",
        lambda sid, payload: (
            registered_pets.append((sid, payload)) or {"pet": {"id": "pet_new", "name": "Charlie"}}
        ),
    )

    tenant = {"id": "tenant_3", "first_name": "Elena", "unit_id": "unit_PH1"}
    sidebar._render_session_pet_widget("sess_88", tenant)

    expected_count = 1
    assert len(registered_pets) == expected_count
    assert registered_pets[0][0] == "sess_88"
    assert registered_pets[0][1]["name"] == "Charlie"
    assert registered_pets[0][1]["breed"] == "Beagle"


def test_render_access_control_board(monkeypatch):
    """Test _render_access_control_board across all tabs and creation flows."""
    st = FakeStreamlit(
        values={
            "new_cred_tenant": "tenant_1",
            "new_cred_unit": "unit_101",
            "new_cred_type": "key_fob",
            "new_cred_num": "FOB-9999",
            "new_cred_level": "standard",
            "new_cred_name": "Test Resident",
            "new_cred_fee": 50.0,
            "man_gp_tenant": "tenant_1",
            "man_gp_unit": "unit_101",
            "man_gp_guest": "Courier Person",
            "man_gp_type": "delivery",
            "man_gp_uses": 2,
            "new_dir_tenant": "tenant_1",
            "new_dir_unit": "unit_101",
            "new_dir_name": "Test Resident",
            "new_dir_code": "101",
            "new_dir_phone": "+1-555-0199",
            "new_dir_buzzer": True,
        },
        buttons={
            "btn_create_cred": True,
            "btn_man_create_gp": True,
            "btn_save_dir_entry": True,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    # 1. Credentials mock
    sample_creds = {
        "items": [
            {
                "id": "cred_1",
                "credential_number": "FOB-1001",
                "credential_type": "key_fob",
                "status": "active",
                "assigned_to_name": "Sarah Chen",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_access_credentials_api", lambda **kwargs: sample_creds)
    monkeypatch.setattr(
        sidebar,
        "create_access_credential_api",
        lambda payload: {"credential": {"id": "cred_new", "credential_number": "FOB-9999"}},
    )

    # 2. Passes mock
    sample_passes = {
        "items": [
            {
                "id": "pass_1",
                "guest_name": "Delivery Guy",
                "access_code": "123456",
                "pass_type": "delivery",
                "status": "active",
                "uses_count": 0,
                "max_uses": 1,
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_guest_passes_api", lambda **kwargs: sample_passes)
    monkeypatch.setattr(
        sidebar,
        "create_guest_pass_api",
        lambda payload: {"guest_pass": {"id": "pass_new", "access_code": "987654"}},
    )

    # 3. Intercom mock
    sample_dir = {
        "items": [
            {
                "id": "dir_1",
                "directory_code": "101",
                "display_name": "Chen, S.",
                "forwarding_phone": "+1-555-0101",
                "buzzer_enabled": True,
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_intercom_entries_api", lambda **kwargs: sample_dir)
    monkeypatch.setattr(
        sidebar,
        "create_intercom_entry_api",
        lambda payload: {"entry": {"id": "dir_new"}},
    )

    # 4. Metrics mock
    sample_metrics = {
        "total_credentials": 15,
        "active_credentials": 14,
        "lost_credentials": 1,
        "replacement_fees_assessed": 50.0,
        "active_guest_passes": 3,
        "total_guest_entries": 12,
        "intercom_directory_count": 8,
        "mobile_keys_count": 5,
    }
    monkeypatch.setattr(sidebar, "get_access_control_metrics_api", lambda: sample_metrics)

    # Credentials tab
    st.values["access_board_tab_radio"] = "Credentials & Fobs"
    sidebar._render_access_control_board()

    # Guest Passes tab
    st.values["access_board_tab_radio"] = "Guest Passes"
    sidebar._render_access_control_board()

    # Intercom Directory tab
    st.values["access_board_tab_radio"] = "Intercom Directory"
    sidebar._render_access_control_board()

    # Access KPIs tab
    st.values["access_board_tab_radio"] = "Access KPIs"
    sidebar._render_access_control_board()


def test_render_session_access_widget(monkeypatch):
    """Test _render_session_access_widget 1-click guest pass and lost fob actions."""
    gen_passes = []
    lost_fobs = []

    st = FakeStreamlit(
        values={
            "sess_gp_name_sess_99": "Courier Bob",
            "sess_gp_type_sess_99": "delivery",
            "sess_gp_hrs_sess_99": 24,
            "sess_gp_notes_sess_99": "Leave with concierge",
            "sess_lost_fob_select_sess_99": "cred_active_1",
            "sess_lost_reason_sess_99": "Lost at gym",
            "sess_lost_fee_cb_sess_99": True,
        },
        buttons={
            "btn_sess_gen_pass_sess_99": True,
            "btn_sess_report_lost_sess_99": True,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(
        sidebar,
        "list_tenant_credentials_api",
        lambda tid: {
            "items": [
                {
                    "id": "cred_active_1",
                    "credential_number": "FOB-9042",
                    "credential_type": "key_fob",
                    "access_level": "all_access",
                    "status": "active",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_tenant_guest_passes_api",
        lambda tid: {
            "items": [
                {
                    "id": "pass_active_1",
                    "guest_name": "Dog Walker",
                    "access_code": "618902",
                    "valid_until": "2026-12-31T23:59:59",
                    "status": "active",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "session_generate_guest_pass_api",
        lambda sid, payload: (
            gen_passes.append((sid, payload))
            or {"guest_pass": {"id": "pass_new_2", "access_code": "771122"}}
        ),
    )
    monkeypatch.setattr(
        sidebar,
        "session_report_lost_fob_api",
        lambda sid, payload: (
            lost_fobs.append((sid, payload))
            or {"credential": {"id": "cred_active_1", "status": "lost"}}
        ),
    )

    tenant = {"id": "tenant_3", "first_name": "Elena", "unit_id": "unit_PH1"}
    sidebar._render_session_access_widget("sess_99", tenant)

    expected_count = 1
    assert len(gen_passes) == expected_count
    assert gen_passes[0][0] == "sess_99"
    assert gen_passes[0][1]["guest_name"] == "Courier Bob"

    assert len(lost_fobs) == expected_count
    assert lost_fobs[0][0] == "sess_99"
    assert lost_fobs[0][1]["credential_id"] == "cred_active_1"
    assert lost_fobs[0][1]["charge_replacement_fee"] is True


def test_render_incidents_violations_board(monkeypatch):
    """Test _render_incidents_violations_board across all tabs."""
    st = FakeStreamlit(
        values={
            "new_inc_type": "noise_complaint",
            "new_inc_sev": "medium",
            "new_inc_unit": "unit_101",
            "new_inc_tenant": "tenant_1",
            "new_inc_loc": "Courtyard",
            "new_inc_desc": "Loud music after hours",
            "man_vn_tenant": "tenant_1",
            "man_vn_unit": "unit_101",
            "man_vn_type": "noise_complaint",
            "man_vn_noticetype": "first_notice_to_cure",
            "man_vn_remedy": "Cease loud noise past 10 PM",
            "man_vn_days": 7,
            "man_vn_fine": 50.0,
            "adj_appeal_id": "appeal_1",
            "adj_decision": "waived",
            "adj_reviewer": "Lead Manager",
            "adj_fine": 0.0,
            "adj_notes": "First time offense",
        },
        buttons={
            "btn_create_incident": True,
            "btn_man_issue_vn": True,
            "btn_save_appeal_decision": True,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    # 1. Incidents mock
    sample_incidents = {
        "items": [
            {
                "id": "inc_1",
                "incident_number": "INC-2026-001",
                "incident_type": "noise_complaint",
                "severity": "medium",
                "status": "investigating",
                "description": "Loud music reported",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_incidents_api", lambda **kwargs: sample_incidents)
    monkeypatch.setattr(
        sidebar,
        "create_incident_api",
        lambda payload: {"incident": {"id": "inc_new", "incident_number": "INC-2026-099"}},
    )

    # 2. Violation notices mock
    sample_notices = {
        "items": [
            {
                "id": "vn_1",
                "notice_number": "VN-2026-001",
                "violation_type": "noise_complaint",
                "notice_type": "first_notice_to_cure",
                "fine_amount": 50.0,
                "cure_deadline": "2026-11-20T00:00:00",
                "status": "issued",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_violation_notices_api", lambda **kwargs: sample_notices)
    monkeypatch.setattr(
        sidebar,
        "create_violation_notice_api",
        lambda payload: {"notice": {"id": "vn_new", "notice_number": "VN-2026-099"}},
    )

    # 3. Violation appeals mock
    sample_appeals = {
        "items": [
            {
                "id": "appeal_1",
                "appeal_number": "APL-2026-001",
                "notice_id": "vn_1",
                "status": "submitted",
                "reason": "Was not in town when noise occurred",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_violation_appeals_api", lambda **kwargs: sample_appeals)
    monkeypatch.setattr(
        sidebar,
        "update_violation_appeal_api",
        lambda aid, payload: {"appeal": {"id": aid, "status": payload.get("status")}},
    )

    # 4. Metrics mock
    sample_metrics = {
        "total_incidents": 5,
        "active_incidents": 2,
        "total_violations": 8,
        "open_violations": 3,
        "cured_violations": 4,
        "total_fines_assessed": 250.0,
        "total_appeals": 2,
        "pending_appeals": 1,
    }
    monkeypatch.setattr(sidebar, "get_incident_metrics_api", lambda: sample_metrics)

    # Tab 1: Incidents Directory
    st.values["incidents_board_tab_radio"] = "Incidents Directory"
    sidebar._render_incidents_violations_board()

    # Tab 2: Violation Notices
    st.values["incidents_board_tab_radio"] = "Violation Notices"
    sidebar._render_incidents_violations_board()

    # Tab 3: Resident Appeals
    st.values["incidents_board_tab_radio"] = "Resident Appeals"
    sidebar._render_incidents_violations_board()

    # Tab 4: Compliance KPIs
    st.values["incidents_board_tab_radio"] = "Compliance KPIs"
    sidebar._render_incidents_violations_board()


def test_render_session_incident_widget(monkeypatch):
    """Test _render_session_incident_widget 1-click violation notice & appeal submission."""
    issued_notices = []
    submitted_appeals = []

    st = FakeStreamlit(
        values={
            "sess_vn_type_sess_42": "noise_complaint",
            "sess_vn_noticetype_sess_42": "courtesy_warning",
            "sess_vn_remedy_sess_42": "Keep volume down during quiet hours",
            "sess_vn_days_sess_42": 3,
            "sess_vn_fine_sess_42": 0.0,
            "sess_appeal_select_sess_42": "vn_existing_1",
            "sess_appeal_reason_sess_42": "Was attending building association meeting",
        },
        buttons={
            "btn_sess_issue_vn_sess_42": True,
            "btn_sess_sub_appeal_sess_42": True,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(
        sidebar,
        "list_tenant_violation_notices_api",
        lambda tid: {
            "items": [
                {
                    "id": "vn_existing_1",
                    "notice_number": "VN-2026-088",
                    "notice_type": "courtesy_warning",
                    "violation_type": "noise_complaint",
                    "cure_deadline": "2026-11-15T00:00:00",
                    "status": "issued",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "session_issue_violation_notice_api",
        lambda sid, payload: (
            issued_notices.append((sid, payload))
            or {"notice": {"id": "vn_new_1", "notice_number": "VN-2026-099"}}
        ),
    )
    monkeypatch.setattr(
        sidebar,
        "session_submit_violation_appeal_api",
        lambda sid, payload: (
            submitted_appeals.append((sid, payload))
            or {"appeal": {"id": "apl_new_1", "appeal_number": "APL-2026-099"}}
        ),
    )

    tenant = {"id": "tenant_3", "first_name": "Elena", "unit_id": "unit_PH1"}
    sidebar._render_session_incident_widget("sess_42", tenant)

    expected_count = 1
    assert len(issued_notices) == expected_count
    assert issued_notices[0][0] == "sess_42"
    assert issued_notices[0][1]["violation_type"] == "noise_complaint"

    assert len(submitted_appeals) == expected_count
    assert submitted_appeals[0][0] == "sess_42"
    assert submitted_appeals[0][1]["notice_id"] == "vn_existing_1"


def test_render_announcements_board(monkeypatch):
    """Test _render_announcements_board across all tabs (Notices, Publish, Concierge, KPIs)."""
    created_announcements = []
    updated_announcements = []
    deleted_announcements = []
    updated_concierge = []
    deleted_concierge = []

    st = FakeStreamlit(
        values={
            "ann_pub_title": "Annual Fire Alarm Testing",
            "ann_pub_cat": "maintenance_advisory",
            "ann_pub_prio": "standard",
            "ann_pub_scope": "portfolio_wide",
            "ann_pub_building": "Sunset Heights",
            "ann_pub_floor": "5",
            "ann_pub_unit": "",
            "ann_pub_req_ack": False,
            "ann_pub_content": "Testing alarms from 10am to 12pm.",
            "ann_pub_instr": "No action needed.",
        },
        buttons={
            "btn_broadcast_announcement": True,
            "btn_arch_ann_ann_1": True,
            "btn_del_ann_ann_1": True,
            "btn_done_concierge_con_1": True,
            "btn_cancel_concierge_con_1": True,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    # Mock announcements
    sample_announcements = {
        "items": [
            {
                "id": "ann_1",
                "title": "Annual Fire Alarm Testing",
                "category": "maintenance_advisory",
                "priority": "standard",
                "target_scope": "portfolio_wide",
                "status": "published",
                "content": "Testing alarms from 10am to 12pm.",
                "action_instructions": "No action needed.",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_announcements_api", lambda **kwargs: sample_announcements)
    monkeypatch.setattr(
        sidebar,
        "create_announcement_api",
        lambda payload: (
            created_announcements.append(payload)
            or {"announcement": {"id": "ann_new", "title": payload.get("title")}}
        ),
    )
    monkeypatch.setattr(
        sidebar,
        "update_announcement_api",
        lambda aid, payload: (
            updated_announcements.append((aid, payload))
            or {"announcement": {"id": aid, "status": payload.get("status")}}
        ),
    )
    monkeypatch.setattr(
        sidebar,
        "delete_announcement_api",
        lambda aid: deleted_announcements.append(aid) or True,
    )

    # Mock concierge
    sample_concierge = {
        "items": [
            {
                "id": "con_1",
                "request_type": "dry_cleaning",
                "priority": "standard",
                "status": "pending",
                "description": "Drop off suit at concierge desk",
                "instructions": "Leave on rack",
                "tenant_id": "tenant_1",
            }
        ],
        "total": 1,
    }
    monkeypatch.setattr(sidebar, "list_concierge_requests_api", lambda **kwargs: sample_concierge)
    monkeypatch.setattr(
        sidebar,
        "update_concierge_request_api",
        lambda cid, payload: (
            updated_concierge.append((cid, payload))
            or {"concierge_request": {"id": cid, "status": payload.get("status")}}
        ),
    )
    monkeypatch.setattr(
        sidebar,
        "delete_concierge_request_api",
        lambda cid: deleted_concierge.append(cid) or True,
    )

    # Mock metrics
    sample_metrics = {
        "metrics": {
            "total_announcements": 10,
            "active_announcements": 4,
            "active_emergency_alerts": 1,
            "total_acknowledgments": 15,
            "total_concierge_requests": 8,
            "pending_concierge_requests": 2,
        }
    }
    monkeypatch.setattr(sidebar, "get_announcements_metrics_api", lambda: sample_metrics)

    # Tab 1: Active Notices
    st.values["announcements_board_tab_radio"] = "Active Notices"
    sidebar._render_announcements_board()

    # Tab 2: Publish Announcement
    st.values["announcements_board_tab_radio"] = "Publish Announcement"
    sidebar._render_announcements_board()

    # Tab 3: Concierge Desk
    st.values["announcements_board_tab_radio"] = "Concierge Desk"
    sidebar._render_announcements_board()

    # Tab 4: Broadcast KPIs
    st.values["announcements_board_tab_radio"] = "Broadcast KPIs"
    sidebar._render_announcements_board()

    assert len(created_announcements) == 1
    assert created_announcements[0]["title"] == "Annual Fire Alarm Testing"
    assert len(updated_announcements) == 1
    assert updated_announcements[0][0] == "ann_1"
    assert len(deleted_announcements) == 1
    assert len(updated_concierge) == 1
    assert updated_concierge[0][0] == "con_1"
    assert len(deleted_concierge) == 1


def test_render_session_announcement_widget(monkeypatch):
    """Test _render_session_announcement_widget 1-click alert acknowledgment & concierge request."""
    acked_alerts = []
    created_concierge = []

    st = FakeStreamlit(
        values={
            "c_type_sel_sess_42": "package_hold",
            "c_prio_sel_sess_42": "urgent",
            "c_desc_sess_42": "Hold oversized package arriving via FedEx",
            "c_instr_sess_42": "Keep behind front desk",
            "c_sched_sess_42": "2026-11-20",
        },
        buttons={
            "ack_alert_sess_42_emg_1": True,
            "btn_sub_concierge_sess_42": True,
        },
    )
    monkeypatch.setattr(sidebar, "st", st)

    monkeypatch.setattr(
        sidebar,
        "list_tenant_announcements_api",
        lambda tid: {
            "items": [
                {
                    "id": "emg_1",
                    "title": "Severe Freeze Warning",
                    "category": "emergency_alert",
                    "priority": "emergency",
                    "require_acknowledgment": True,
                    "status": "published",
                }
            ]
        },
    )
    monkeypatch.setattr(
        sidebar,
        "session_acknowledge_alert_api",
        lambda sid, payload: (
            acked_alerts.append((sid, payload))
            or {
                "acknowledgment": {
                    "id": "ack_new",
                    "announcement_id": payload.get("announcement_id"),
                }
            }
        ),
    )
    monkeypatch.setattr(
        sidebar,
        "session_request_concierge_api",
        lambda sid, payload: (
            created_concierge.append((sid, payload))
            or {"concierge_request": {"id": "con_new", "request_type": payload.get("request_type")}}
        ),
    )

    tenant = {"id": "tenant_3", "first_name": "Elena", "unit_id": "unit_PH1"}
    sidebar._render_session_announcement_widget("sess_42", tenant)

    expected_count = 1
    assert len(acked_alerts) == expected_count
    assert acked_alerts[0][0] == "sess_42"
    assert acked_alerts[0][1]["announcement_id"] == "emg_1"

    assert len(created_concierge) == expected_count
    assert created_concierge[0][0] == "sess_42"
    assert created_concierge[0][1]["request_type"] == "package_hold"



def test_move_logistics_board_ui(monkeypatch):
    """Test rendering the Move Logistics & Elevators operations board tabs."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    moves_data = {
        "items": [
            {
                "id": "move_1",
                "move_number": "MOV-100",
                "tenant_name": "Elena Rostova",
                "move_type": "move_in",
                "status": "scheduled",
                "scheduled_date": "2026-11-20",
                "checklist_progress_pct": 50.0,
                "checklist_items": [{"id": "coi", "label": "COI", "completed": False}],
            }
        ],
        "total": 1,
    }
    elev_data = {
        "items": [
            {
                "id": "elv_1",
                "booking_number": "ELV-100",
                "tenant_name": "Elena Rostova",
                "booking_date": "2026-11-20",
                "time_slot": "08:00-12:00",
                "status": "confirmed",
                "deposit_collected": True,
            }
        ],
        "total": 1,
    }
    kpis_data = {
        "total_moves": 2,
        "scheduled_moves": 1,
        "active_elevator_bookings": 1,
        "pending_cois": 1,
        "verified_cois": 1,
        "avg_checklist_progress_pct": 50.0,
    }

    monkeypatch.setattr(sidebar, "list_move_events_api", lambda **kw: moves_data)
    monkeypatch.setattr(sidebar, "list_freight_elevator_bookings_api", lambda **kw: elev_data)
    monkeypatch.setattr(sidebar, "get_move_logistics_metrics_api", lambda: kpis_data)

    sidebar._render_move_logistics_moves_tab()
    sidebar._render_move_logistics_elevators_tab()
    sidebar._render_move_logistics_kpis_tab()
    sidebar._render_move_logistics_board()


def test_session_move_logistics_widget_ui(monkeypatch):
    """Test resident move logistics and elevator action widget in active support session."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    moves_data = {
        "items": [
            {
                "id": "move_1",
                "move_number": "MOV-100",
                "move_type": "move_in",
                "scheduled_date": "2026-11-20",
                "status": "scheduled",
                "checklist_progress_pct": 40.0,
            }
        ]
    }
    scheduled_moves = []
    reserved_elevators = []

    monkeypatch.setattr(sidebar, "list_move_events_api", lambda **kw: moves_data)
    monkeypatch.setattr(
        sidebar,
        "session_schedule_move_api",
        lambda sid, p: scheduled_moves.append((sid, p)) or {"move_event": {"id": "m_new"}},
    )
    monkeypatch.setattr(
        sidebar,
        "session_reserve_elevator_api",
        lambda sid, p: reserved_elevators.append((sid, p)) or {"booking": {"id": "e_new"}},
    )

    tenant = {"id": "tenant_3", "first_name": "Elena", "unit_id": "unit_PH1"}
    sidebar._render_session_move_logistics_widget("sess_test_1", tenant)


def test_utilities_board_ui(monkeypatch):
    """Test utility submetering board tabs, logs, invoices, anomalies, and KPI rendering."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    readings_data = {
        "items": [
            {
                "id": "rd_1",
                "meter_type": "electricity",
                "reading_value": 310.5,
                "unit_of_measure": "kWh",
                "reading_date": "2026-11-01",
                "is_anomaly": False,
                "unit_number": "101",
            }
        ],
        "total": 1,
    }
    invoices_data = {
        "items": [
            {
                "id": "inv_1",
                "invoice_number": "INV-202611-001",
                "total_amount": 95.50,
                "status": "draft",
                "unit_number": "101",
            }
        ],
        "total": 1,
    }
    anomalies_data = {
        "items": [
            {
                "id": "rd_2",
                "meter_type": "water",
                "consumption": 850.0,
                "unit_of_measure": "gallons",
                "reading_date": "2026-11-10",
                "is_anomaly": True,
                "anomaly_notes": "Continuous flow detected",
                "unit_number": "101",
            }
        ],
        "total": 1,
    }
    kpis_data = {
        "total_meters": 4,
        "total_invoiced_amount": 1250.0,
        "active_anomalies": 1,
        "total_consumption": 4500.0,
        "paid_invoices_count": 3,
        "collection_rate_pct": 85.0,
    }

    monkeypatch.setattr(
        sidebar,
        "list_meter_readings_api",
        lambda **kw: anomalies_data if kw.get("anomalies_only") else readings_data,
    )
    monkeypatch.setattr(sidebar, "list_utility_invoices_api", lambda **kw: invoices_data)
    monkeypatch.setattr(sidebar, "get_utility_metrics_api", lambda: kpis_data)
    monkeypatch.setattr(
        sidebar, "post_utility_invoice_to_ledger_api", lambda iid: {"status": "posted"}
    )
    monkeypatch.setattr(
        sidebar, "record_meter_reading_api", lambda p: {"reading": {"id": "rd_new"}}
    )
    monkeypatch.setattr(
        sidebar, "create_utility_invoice_api", lambda p: {"invoice": {"id": "inv_new"}}
    )

    sidebar._render_utilities_readings_tab()
    sidebar._render_utilities_invoices_tab()
    sidebar._render_utilities_anomalies_tab()
    sidebar._render_utilities_kpis_tab()
    sidebar._render_utilities_board()


def test_session_utilities_widget_ui(monkeypatch):
    """Test resident utility telemetry, readings, and leak reporting in active support session."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    summary_data = {
        "unit_id": "unit_101",
        "meters": [{"id": "mtr_1", "meter_type": "electricity"}],
        "has_anomaly": True,
        "anomalies": [
            {
                "consumption": 500.0,
                "unit_of_measure": "kWh",
                "reading_date": "2026-11-12",
            }
        ],
        "latest_electricity_kwh": 310.0,
        "latest_water_gallons": 1200.0,
        "latest_invoice": {
            "invoice_number": "INV-101",
            "status": "draft",
            "total_amount": 110.0,
        },
    }

    recorded_readings = []
    reported_leaks = []

    monkeypatch.setattr(sidebar, "get_tenant_utilities_summary_api", lambda tid: summary_data)
    monkeypatch.setattr(sidebar, "get_unit_utilities_summary_api", lambda uid: summary_data)
    monkeypatch.setattr(
        sidebar,
        "session_record_meter_reading_api",
        lambda sid, p: recorded_readings.append((sid, p)) or {"reading": {"id": "rd_new"}},
    )
    monkeypatch.setattr(
        sidebar,
        "session_report_utility_leak_api",
        lambda sid, p: reported_leaks.append((sid, p)) or {"work_order": {"id": "wo_leak_new"}},
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_utilities_widget("sess_test_1", tenant)


def test_insurance_compliance_board_ui(monkeypatch):
    """Test renters insurance operations board tabs rendering in sidebar."""
    fake_st = FakeStreamlit(
        values={
            "insurance_board_tab_radio": "Active Policies & COIs",
            "reg_ins_uid": "unit_101",
            "reg_ins_tid": "tenant_1",
            "reg_ins_carrier": "State Farm",
            "reg_ins_pnum": "SF-991122",
            "reg_ins_cov": 100000.0,
            "reg_ins_exp": "2027-12-31",
            "file_clm_uid": "unit_101",
            "file_clm_tid": "tenant_1",
            "file_clm_type": "water_damage",
            "file_clm_loss": 850.0,
            "file_clm_desc": "Bathroom leak damaged floor rug",
        }
    )
    monkeypatch.setattr(sidebar, "st", fake_st)

    policies_data = {
        "items": [
            {
                "id": "pol_1",
                "carrier_name": "Lemonade",
                "policy_number": "LEM-101",
                "status": "active",
                "liability_coverage_amount": 100000.0,
                "expiration_date": "2027-12-31",
                "unit_number": "101",
            },
            {
                "id": "pol_2",
                "carrier_name": "Unknown",
                "policy_number": "EXP-99",
                "status": "expired",
                "liability_coverage_amount": 50000.0,
                "expiration_date": "2024-01-01",
                "unit_number": "102",
            },
        ],
        "total": 2,
    }
    pending_data = {
        "items": [
            {
                "id": "pol_pending_1",
                "carrier_name": "Geico",
                "policy_number": "GEC-555",
                "liability_coverage_amount": 100000.0,
                "unit_number": "103",
                "tenant_name": "John Connor",
            }
        ],
        "total": 1,
    }
    claims_data = {
        "items": [
            {
                "id": "clm_1",
                "claim_number": "CLM-001",
                "claim_type": "water_damage",
                "status": "submitted",
                "estimated_loss": 500.0,
                "settled_amount": 0.0,
                "unit_number": "101",
            }
        ],
        "total": 1,
    }
    kpis_data = {
        "total_policies": 15,
        "active_policies": 12,
        "non_compliant_policies": 3,
        "compliance_rate_pct": 80.0,
        "total_claims": 4,
        "pending_claims": 2,
        "total_claimed_loss": 4500.0,
        "total_approved_amount": 3200.0,
    }

    monkeypatch.setattr(
        sidebar,
        "list_insurance_policies_api",
        lambda **kw: pending_data if kw.get("status") == "pending_verification" else policies_data,
    )
    monkeypatch.setattr(sidebar, "list_insurance_claims_api", lambda **kw: claims_data)
    monkeypatch.setattr(sidebar, "get_insurance_metrics_api", lambda: kpis_data)
    monkeypatch.setattr(
        sidebar, "verify_insurance_policy_api", lambda pid, p: {"policy": {"id": pid}}
    )
    monkeypatch.setattr(
        sidebar, "assess_insurance_fee_api", lambda pid, **kw: {"transaction_id": "tx_fee_1"}
    )
    monkeypatch.setattr(
        sidebar, "update_insurance_claim_api", lambda cid, p: {"claim": {"id": cid}}
    )
    monkeypatch.setattr(
        sidebar, "create_insurance_policy_api", lambda p: {"policy": {"id": "pol_new"}}
    )
    monkeypatch.setattr(
        sidebar, "create_insurance_claim_api", lambda p: {"claim": {"id": "clm_new"}}
    )

    sidebar._render_insurance_policies_tab()
    sidebar._render_insurance_verification_tab()
    sidebar._render_insurance_claims_tab()
    sidebar._render_insurance_kpis_tab()
    sidebar._render_insurance_compliance_board()


def test_session_insurance_widget_ui(monkeypatch):
    """Test resident renters insurance proof submission and claim filing in active session."""
    fake_st = FakeStreamlit(
        values={
            "sess_ins_carrier_sess_test_1": "Lemonade",
            "sess_ins_pol_num_sess_test_1": "POL-998877",
            "sess_ins_cov_sess_test_1": 100000.0,
            "sess_ins_exp_sess_test_1": "2027-12-31",
            "sess_ins_claim_type_sess_test_1": "water_damage",
            "sess_ins_claim_loss_sess_test_1": 500.0,
            "sess_ins_claim_desc_sess_test_1": "Water leak from unit above",
        }
    )
    monkeypatch.setattr(sidebar, "st", fake_st)

    summary_data = {
        "unit_id": "unit_101",
        "tenant_id": "tenant_1",
        "is_compliant": True,
        "policies_count": 1,
        "claims_count": 1,
        "primary_policy": {
            "id": "pol_101",
            "carrier_name": "Lemonade",
            "policy_number": "POL-LEM-101",
            "liability_coverage_amount": 100000.0,
            "expiration_date": "2027-12-31",
            "status": "active",
        },
    }

    submitted_policies = []
    filed_claims = []

    monkeypatch.setattr(sidebar, "get_tenant_insurance_summary_api", lambda tid: summary_data)
    monkeypatch.setattr(sidebar, "get_unit_insurance_summary_api", lambda uid: summary_data)
    monkeypatch.setattr(
        sidebar,
        "session_submit_insurance_api",
        lambda sid, p: submitted_policies.append((sid, p)) or {"policy": {"id": "pol_sub_1"}},
    )
    monkeypatch.setattr(
        sidebar,
        "session_file_insurance_claim_api",
        lambda sid, p: filed_claims.append((sid, p)) or {"claim": {"claim_number": "CLM-SUB-1"}},
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_insurance_widget("sess_test_1", tenant)



def test_subletting_board_ui(monkeypatch):
    """Test resident subletting operations board tabs rendering in sidebar."""
    fake_st = FakeStreamlit(
        values={
            "sublet_board_tab_radio": "Sublet Requests",
            "sublet_filter_status": "all",
            "occupant_type_filter": "all",
        }
    )
    monkeypatch.setattr(sidebar, "st", fake_st)

    sublets_data = [
        {
            "id": "sub_1",
            "subtenant_name": "Marcus Aurelius",
            "sublet_type": "full_unit",
            "status": "pending",
            "monthly_rent": 1650.0,
            "fee_paid": 0,
            "start_date": "2026-12-01",
            "end_date": "2027-02-28",
            "unit_number": "101",
        }
    ]
    occupants_data = [
        {
            "id": "occ_1",
            "full_name": "Octavia Minor",
            "occupant_type": "temporary_guest",
            "unit_number": "101",
            "check_in_date": "2026-11-20",
            "id_verified": 1,
            "status": "active",
        }
    ]
    alerts_data = [
        {
            "id": "ura_1",
            "platform": "airbnb",
            "unit_number": "101",
            "status": "suspected",
            "evidence_summary": "Active listing with balcony view",
            "penalty_fee": 0.0,
        }
    ]
    metrics_data = {
        "total_sublet_requests": 5,
        "active_sublets": 2,
        "total_registered_occupants": 3,
        "pending_requests": 1,
        "total_rental_alerts": 1,
        "total_administrative_fees_collected": 300.0,
    }

    monkeypatch.setattr(sidebar, "list_sublet_requests_api", lambda **kw: sublets_data)
    monkeypatch.setattr(sidebar, "list_occupants_api", lambda **kw: occupants_data)
    monkeypatch.setattr(sidebar, "list_unauthorized_rental_alerts_api", lambda **kw: alerts_data)
    monkeypatch.setattr(sidebar, "get_sublet_metrics_api", lambda: metrics_data)

    # Test all 4 tabs
    sidebar._render_sublet_requests_tab()
    sidebar._render_sublet_occupants_tab()
    sidebar._render_sublet_alerts_tab()
    sidebar._render_sublet_kpis_tab()
    sidebar._render_subletting_board()


def test_session_sublets_widget_ui(monkeypatch):
    """Test 1-click sublet submission and rental reporting in resident session card."""
    fake_st = FakeStreamlit(
        values={
            "sess_sub_name_sess_test_1": "Marcus Aurelius",
            "sess_sub_email_sess_test_1": "marcus@rome.example",
            "sess_sub_phone_sess_test_1": "555-1234",
            "sess_sub_start_sess_test_1": "2026-12-01",
            "sess_sub_end_sess_test_1": "2027-02-01",
            "sess_sub_type_sess_test_1": "full_unit",
            "sess_sub_rent_sess_test_1": 1650.0,
            "sess_sub_reason_sess_test_1": "Research assignment",
            "sess_ura_platform_sess_test_1": "airbnb",
            "sess_ura_url_sess_test_1": "https://airbnb.com/rooms/101",
            "sess_ura_evidence_sess_test_1": "Guests observed at keypad",
        }
    )
    monkeypatch.setattr(sidebar, "st", fake_st)

    summary_data = {
        "tenant_id": "tenant_1",
        "active_sublet": {
            "id": "sub_101",
            "subtenant_name": "Marcus Aurelius",
            "status": "approved",
            "start_date": "2026-12-01",
            "end_date": "2027-02-01",
        },
    }

    submitted = []
    reported = []

    monkeypatch.setattr(sidebar, "get_tenant_sublet_summary_api", lambda tid: summary_data)
    monkeypatch.setattr(
        sidebar,
        "session_submit_sublet_api",
        lambda sid, p: submitted.append((sid, p)) or {"sublet": {"id": "sub_new_1"}},
    )
    monkeypatch.setattr(
        sidebar,
        "session_report_unauthorized_rental_api",
        lambda sid, p: reported.append((sid, p)) or {"alert": {"id": "ura_new_1"}},
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_sublets_widget("sess_test_1", tenant)


def test_pm_board_ui(monkeypatch):
    """Verify rendering of Preventative Maintenance & Safety sidebar board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "list_pm_schedules_api",
        lambda **kw: [
            {
                "id": "pms_1",
                "title": "Quarterly HVAC Filter",
                "category": "hvac_filter",
                "frequency": "quarterly",
                "is_active": True,
                "next_run_date": "2027-01-15",
                "assigned_vendor": "Apex HVAC",
            }
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "list_pm_tasks_api",
        lambda **kw: [
            {
                "id": "pmt_1",
                "unit_id": "unit_101",
                "unit_number": "101",
                "category": "hvac_filter",
                "status": "scheduled",
                "scheduled_date": "2027-01-15",
                "assigned_technician": "Carlos",
                "entry_notice_sent": False,
            }
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "get_pm_metrics_api",
        lambda: {
            "active_schedules": 2,
            "total_tasks": 5,
            "overdue_tasks": 0,
            "pass_rate_pct": 100.0,
            "scheduled_tasks": 3,
            "notice_sent_tasks": 1,
            "passed_tasks": 1,
            "failed_tasks": 0,
        },
    )

    sidebar._render_pm_board()
    assert fake_st.errors == []


def test_session_pm_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session PM widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_tenant_pm_summary_api",
        lambda tid: {
            "tenant_id": tid,
            "compliance_status": "scheduled",
            "overdue_count": 0,
            "next_scheduled_task": {
                "id": "pmt_101",
                "category": "hvac_filter",
                "scheduled_date": "2027-02-01",
                "entry_notice_sent": False,
            },
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_pm_schedules_api",
        lambda **kw: [{"id": "pms_1", "title": "Quarterly HVAC Filter"}],
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_pm_widget("sess_pm_ui", tenant)
    assert fake_st.errors == []


def test_security_deposits_board_ui(monkeypatch):
    """Verify rendering of Security Deposits & Refunds sidebar board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_deposit_metrics_api",
        lambda: {
            "total_escrow_principal": 4200.0,
            "statutory_compliance_rate": 100.0,
            "open_disputes_count": 1,
            "overdue_deadlines_count": 0,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_deposits_api",
        lambda **kw: [
            {
                "id": "dep_101",
                "unit_id": "unit_101",
                "status": "itemized_pending",
                "principal_amount": 2400.0,
                "total_deductions": 185.0,
                "net_refundable": 2215.0,
                "deductions": [
                    {
                        "id": "ded_1",
                        "category": "cleaning",
                        "description": "Oven cleaning",
                        "amount": 185.0,
                    }
                ],
            }
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "list_deposit_disputes_api",
        lambda **kw: [
            {
                "id": "dsp_1",
                "deposit_id": "dep_101",
                "status": "open",
                "disputed_amount": 185.0,
                "reason": "Oven was clean at move-out",
            }
        ],
    )

    sidebar._render_security_deposits_board()
    assert fake_st.errors == []


def test_session_deposit_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session security deposit widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_tenant_deposit_summary_api",
        lambda tid: {
            "tenant_id": tid,
            "total_principal": 2400.0,
            "total_net_refundable": 2400.0,
            "primary_deposit": {
                "id": "dep_101",
                "status": "held",
            },
        },
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_deposit_widget("sess_dep_ui", tenant)
    assert fake_st.errors == []


def test_leasing_crm_board_ui(monkeypatch):
    """Verify rendering of Leasing CRM & Applications sidebar board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_leasing_metrics_api",
        lambda: {
            "total_prospects": 3,
            "approval_rate_pct": 100.0,
            "scheduled_tours": 1,
            "pending_screening": 1,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_leasing_prospects_api",
        lambda **kw: [
            {
                "id": "prs_1",
                "full_name": "Maya Lin",
                "stage": "tour_scheduled",
                "lead_source": "zillow",
                "max_budget": 2800.0,
            }
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "list_leasing_tours_api",
        lambda **kw: [
            {
                "id": "tur_1",
                "unit_id": "unit_101",
                "status": "scheduled",
                "scheduled_date": "2099-07-01",
                "scheduled_time": "14:00",
                "tour_type": "in_person",
            }
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "list_rental_applications_api",
        lambda **kw: [
            {
                "id": "app_1",
                "unit_id": "unit_101",
                "status": "submitted",
                "income_to_rent_ratio": 3.5,
                "credit_score": 730,
                "recommended_decision": "approved",
            }
        ],
    )

    sidebar._render_leasing_crm_board()
    assert fake_st.errors == []


def test_session_leasing_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session leasing pipeline widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_unit_leasing_summary_api",
        lambda uid: {
            "unit_id": uid,
            "demand_status": "high_demand",
            "prospect_count": 2,
            "active_applications_count": 1,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_leasing_prospects_api",
        lambda **kw: [{"id": "prs_1", "full_name": "Maya Lin"}],
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_leasing_widget("sess_lease_ui", tenant)
    assert fake_st.errors == []


def test_owner_portal_board_ui(monkeypatch):
    """Verify rendering of Owner Portal & Disbursements sidebar board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_owner_portal_metrics_api",
        lambda: {
            "total_reserve_balance": 19300.0,
            "total_net_disbursed": 14784.0,
            "pending_capex_exposure": 4850.0,
            "approval_rate_pct": 100.0,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_property_owners_api",
        lambda **kw: [
            {
                "id": "own_1",
                "full_name": "Elena Rostova",
                "management_fee_pct": 8.0,
                "reserve_balance": 12500.0,
                "reserve_target": 15000.0,
                "reserve_funded_pct": 83.33,
            }
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "list_owner_statements_api",
        lambda **kw: [
            {
                "id": "stm_1",
                "period_month": "2099-05",
                "status": "issued",
                "gross_rent_collected": 18500.0,
                "net_disbursement": 14784.0,
            }
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "list_owner_approvals_api",
        lambda **kw: [
            {
                "id": "apr_1",
                "title": "Heat Pump Replacement",
                "status": "pending",
                "estimated_cost": 4850.0,
                "category": "capex",
            }
        ],
    )

    sidebar._render_owner_portal_board()
    assert fake_st.errors == []


def test_session_owner_approval_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session owner CapEx approval widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_unit_owner_approvals_summary_api",
        lambda uid: {
            "unit_id": uid,
            "capex_status": "awaiting_owner_approval",
            "pending_count": 1,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "list_property_owners_api",
        lambda **kw: [{"id": "own_1", "full_name": "Elena Rostova"}],
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_owner_approval_widget("sess_own_ui", tenant)
    assert fake_st.errors == []


def test_evictions_board_ui(monkeypatch):
    """Verify rendering of Evictions & Payment Plans sidebar board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "list_eviction_cases_api",
        lambda **kw: [
            {
                "id": "evc_1",
                "unit_id": "unit_101",
                "status": "cure_window_active",
                "notice_type": "pay_or_quit",
                "arrears_amount": 1800.0,
                "cure_deadline_date": "2099-06-15",
            }
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "list_payment_plans_api",
        lambda **kw: [
            {
                "id": "ppl_1",
                "tenant_id": "tenant_1",
                "status": "active",
                "amount_paid": 600.0,
                "total_arrears": 1800.0,
                "installment_amount": 600.0,
                "installments_paid": 1,
                "installment_count": 3,
                "next_due_date": "2099-07-01",
            }
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "get_eviction_metrics_api",
        lambda: {
            "active_cases": 2,
            "cure_rate_pct": 100.0,
            "total_arrears_at_risk": 1800.0,
            "total_recovered_via_plans": 600.0,
            "court_filed_cases": 0,
            "expired_cure_windows": 0,
            "active_payment_plans": 1,
        },
    )

    sidebar._render_evictions_board()
    assert fake_st.errors == []


def test_session_eviction_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session delinquency/payment plan widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_tenant_eviction_summary_api",
        lambda tid: {
            "tenant_id": tid,
            "active_cases_count": 1,
            "active_payment_plans_count": 1,
            "total_active_arrears": 1800.0,
        },
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_eviction_widget("sess_evc_ui", tenant)
    assert fake_st.errors == []


def test_accommodations_board_ui(monkeypatch):
    """Verify rendering of Fair Housing & ADA sidebar board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "list_accommodation_requests_api",
        lambda **kw: [
            {
                "id": "acc_1",
                "unit_id": "unit_101",
                "title": "Reserved Accessible Parking",
                "status": "interactive_process",
                "verification_status": "verified",
                "response_due_date": "2099-06-20",
                "is_response_overdue": False,
            },
            {
                "id": "acc_2",
                "unit_id": "unit_102",
                "title": "Bathroom Grab Bars",
                "status": "approved",
                "verification_status": "not_required",
                "response_due_date": "2099-06-25",
                "is_response_overdue": False,
            },
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "get_accommodation_metrics_api",
        lambda: {
            "total_requests": 2,
            "open_requests": 1,
            "overdue_slas": 0,
            "pending_verifications": 0,
            "approved_requests": 1,
            "completed_requests": 0,
            "approval_rate_pct": 100.0,
            "sla_compliance_rate_pct": 100.0,
        },
    )

    sidebar._render_accommodations_board()
    assert fake_st.errors == []


def test_session_accommodation_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session Fair Housing & ADA quick request widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_tenant_accommodations_summary_api",
        lambda tid: {
            "tenant_id": tid,
            "total_requests": 1,
            "active_requests": 1,
            "overdue_requests": 0,
        },
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_accommodation_widget("sess_acc_ui", tenant)
    assert fake_st.errors == []


def test_transfers_board_ui(monkeypatch):
    """Verify rendering of Unit Transfers & Waitlist sidebar board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "list_transfer_requests_api",
        lambda **kw: [
            {
                "id": "xfr_1",
                "current_unit_id": "unit_101",
                "target_unit_id": None,
                "status": "waitlisted",
                "transfer_reason": "upgrade",
                "waitlist_position": 1,
                "pre_transfer_inspection_status": "not_scheduled",
            },
            {
                "id": "xfr_2",
                "current_unit_id": "unit_102",
                "target_unit_id": "unit_101",
                "status": "unit_offered",
                "transfer_reason": "accessibility",
                "waitlist_position": None,
                "pre_transfer_inspection_status": "not_scheduled",
            },
            {
                "id": "xfr_3",
                "current_unit_id": "unit_101",
                "target_unit_id": "unit_102",
                "status": "approved",
                "transfer_reason": "upgrade",
                "waitlist_position": None,
                "pre_transfer_inspection_status": "passed",
            },
        ],
    )
    monkeypatch.setattr(
        sidebar,
        "get_transfer_metrics_api",
        lambda: {
            "total_requests": 3,
            "active_requests": 3,
            "waitlisted_requests": 1,
            "offered_requests": 1,
            "approved_requests": 1,
            "completed_requests": 0,
            "conversion_rate_pct": 100.0,
            "avg_rent_delta": 450.0,
            "total_transfer_fees_collected": 350.0,
        },
    )

    sidebar._render_transfers_board()
    assert fake_st.errors == []


def test_session_transfer_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session unit transfer quick request widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_tenant_transfers_summary_api",
        lambda tid: {
            "tenant_id": tid,
            "total_requests": 1,
            "active_requests": 1,
            "waitlisted_requests": 1,
            "completed_requests": 0,
        },
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_transfer_widget("sess_xfr_ui", tenant)
    assert fake_st.errors == []


def test_turnovers_board_ui(monkeypatch):
    """Verify rendering of 3-tab Unit Turnovers & Make-Ready sidebar board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "list_turnovers_api",
        lambda: {
            "turnovers": [
                {
                    "id": "trn_1",
                    "unit_id": "unit_101",
                    "status": "in_make_ready",
                    "target_ready_date": "2026-12-12",
                    "tasks_completed": 2,
                    "tasks_total": 5,
                    "estimated_cost": 840.0,
                    "actual_cost": 250.0,
                    "is_overdue": False,
                },
                {
                    "id": "trn_2",
                    "unit_id": "unit_102",
                    "status": "rent_ready",
                    "target_ready_date": "2026-12-01",
                    "tasks_completed": 5,
                    "tasks_total": 5,
                    "estimated_cost": 345.0,
                    "actual_cost": 340.0,
                    "is_overdue": False,
                },
            ],
            "total": 2,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "get_turnover_metrics_api",
        lambda: {
            "total_turnovers": 2,
            "active_turnovers": 1,
            "rent_ready_count": 1,
            "occupied_count": 0,
            "overdue_count": 0,
            "avg_turnaround_days": 5.0,
            "on_time_readiness_rate_pct": 100.0,
            "total_estimated_cost": 1185.0,
            "total_actual_cost": 590.0,
        },
    )

    sidebar._render_turnovers_board()
    assert fake_st.errors == []


def test_session_turnover_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session unit turnover widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_unit_turnovers_summary_api",
        lambda uid: {
            "unit_id": uid,
            "total_turnovers": 1,
            "active_turnovers": 1,
            "latest_status": "in_make_ready",
            "latest_tasks_completed": "2/5",
            "latest_qc_status": "pending",
        },
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_turnover_widget("sess_trn_ui", tenant)
    assert fake_st.errors == []


def test_assets_board_ui(monkeypatch):
    """Verify rendering of Assets & Warranties sidebar board across all 3 tabs."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "list_assets_api",
        lambda **kwargs: {
            "assets": [
                {
                    "id": "ast_1",
                    "unit_id": "unit_4b",
                    "name": "HVAC Pump",
                    "condition": "good",
                    "warranty_status": "expiring_soon",
                    "recommend_replace": False,
                },
                {
                    "id": "ast_2",
                    "unit_id": "unit_2a",
                    "name": "Washer/Dryer",
                    "condition": "needs_repair",
                    "warranty_status": "expired",
                    "recommend_replace": True,
                },
            ],
            "total": 2,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "get_asset_metrics_api",
        lambda: {
            "active_assets": 2,
            "warranty_expiring_count": 1,
            "replacement_candidates": 1,
            "total_repair_cost": 1000.0,
        },
    )

    sidebar._render_assets_board()
    assert fake_st.errors == []


def test_session_asset_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session quick asset/warranty widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "get_unit_assets_summary_api",
        lambda uid: {
            "unit_id": uid,
            "active_assets": 2,
            "warranty_expiring_count": 1,
            "replacement_candidates": 0,
        },
    )

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_4b"}
    sidebar._render_session_asset_widget("sess_ast_ui", tenant)
    assert fake_st.errors == []


def test_pest_board_ui(monkeypatch):
    """Verify rendering of 3-tab Pest Control sidebar operations board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "list_pest_reports_api",
        lambda: {
            "reports": [
                {
                    "id": "pst_1",
                    "unit_id": "unit_101",
                    "pest_type": "ants",
                    "severity": "medium",
                    "status": "scheduled",
                    "is_follow_up_overdue": False,
                },
                {
                    "id": "pst_2",
                    "unit_id": "unit_102",
                    "pest_type": "roaches",
                    "severity": "high",
                    "status": "follow_up_needed",
                    "is_follow_up_overdue": True,
                },
            ],
            "total": 2,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "get_pest_metrics_api",
        lambda: {
            "open_reports": 2,
            "critical_open_count": 1,
            "overdue_follow_ups": 1,
            "pending_entry_notices": 0,
            "total_treatment_cost": 185.0,
        },
    )

    sidebar._render_pest_board()
    assert fake_st.errors == []


def test_session_pest_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session quick pest report widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_pest_widget("sess_pest_ui", tenant)
    assert fake_st.errors == []


def test_keys_board_ui(monkeypatch):
    """Verify rendering of 3-tab Keys & Lockboxes sidebar operations board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "list_keys_api",
        lambda: {
            "keys": [
                {
                    "id": "key_1",
                    "unit_id": "unit_102",
                    "key_tag": "K-102-M",
                    "key_type": "master",
                    "status": "checked_out",
                    "has_overdue_checkout": True,
                },
                {
                    "id": "key_2",
                    "unit_id": "unit_201",
                    "key_tag": "K-201-S",
                    "key_type": "storage",
                    "status": "rekey_pending",
                    "has_overdue_checkout": False,
                },
            ],
            "total": 2,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "get_key_metrics_api",
        lambda: {
            "total_keys": 3,
            "master_keys_count": 1,
            "checked_out_count": 1,
            "overdue_checkouts": 1,
            "rekey_pending_count": 1,
            "total_rekey_cost": 125.0,
        },
    )

    sidebar._render_keys_board()
    assert fake_st.errors == []


def test_session_key_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session quick lost-key widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_key_widget("sess_key_ui", tenant)
    assert fake_st.errors == []


def test_waste_board_ui(monkeypatch):
    """Verify rendering of 3-tab Waste & Recycling sidebar operations board."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    monkeypatch.setattr(
        sidebar,
        "list_waste_requests_api",
        lambda: {
            "requests": [
                {
                    "id": "wst_1",
                    "unit_id": "unit_101",
                    "category": "bulk_pickup",
                    "status": "scheduled",
                    "is_pickup_overdue": False,
                },
                {
                    "id": "wst_2",
                    "unit_id": "unit_102",
                    "category": "contamination",
                    "status": "fined",
                    "is_pickup_overdue": True,
                },
            ],
            "total": 2,
        },
    )
    monkeypatch.setattr(
        sidebar,
        "get_waste_metrics_api",
        lambda: {
            "open_requests": 2,
            "active_violations": 1,
            "overdue_pickups": 1,
            "total_disposal_fees": 80.0,
            "total_fines": 50.0,
        },
    )

    sidebar._render_waste_board()
    assert fake_st.errors == []


def test_session_waste_widget_ui(monkeypatch):
    """Verify rendering of 1-click resident session quick waste/bulk pickup widget."""
    fake_st = FakeStreamlit()
    monkeypatch.setattr(sidebar, "st", fake_st)

    tenant = {"id": "tenant_1", "first_name": "Sarah", "unit_id": "unit_101"}
    sidebar._render_session_waste_widget("sess_waste_ui", tenant)
    assert fake_st.errors == []
