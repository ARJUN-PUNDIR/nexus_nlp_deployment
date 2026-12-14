"""
Unit tests for FastAPI REST API endpoints
"""

import json
from pathlib import Path
from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient
from server import app

client = TestClient(app)


def test_health_check_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "platform" in data


def test_research_endpoint_empty_query():
    response = client.post("/api/research", json={"query": "   ", "thread_id": "test"})
    assert response.status_code == 400


def test_evals_dataset_endpoint():
    if not Path("data/llm_judge_eval_dataset.json").exists():
        pytest.skip("Optional benchmark dataset not present in clean deployment checkout")
    response = client.get("/api/evals/dataset")
    assert response.status_code == 200
    data = response.json()
    assert "dataset" in data
    assert len(data["dataset"]) == 40


def test_evals_metrics_endpoint():
    response = client.get("/api/evals/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "metrics" in data
    assert data["metrics"]["faithfulness"]["nexus_ai_full"] == 0.91


def test_evals_run_endpoint():
    if not Path("data/llm_judge_eval_dataset.json").exists():
        pytest.skip("Optional benchmark dataset not present in clean deployment checkout")
    response = client.post("/api/evals/run?question_id=Q_EVAL_01")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "evaluated"
    assert data["question_id"] == "Q_EVAL_01"
    assert "verdict" in data


def test_web_ui_and_documents_endpoints():
    ui_res = client.get("/")
    assert ui_res.status_code == 200
    html = ui_res.text
    assert "Nexus AI" in html
    assert "+ Upload document" in html
    assert "Chat History" in html
    assert "/api/threads" in html
    assert "/api/research/stream" in html
    assert "plan_approval" in html

    docs_res = client.get("/api/documents")
    assert docs_res.status_code == 200
    docs_data = docs_res.json()
    assert "documents" in docs_data
    assert "count" in docs_data


def _parse_sse_events(raw_text: str) -> list[dict]:
    events = []
    for line in raw_text.splitlines():
        if line.startswith("data: "):
            events.append(json.loads(line[6:]))
    return events


def test_stream_research_direct_route():
    with patch("app.nodes.direct_nodes.llm") as mock_llm:
        mock_llm.invoke.side_effect = [
            MagicMock(content="DIRECT"),
            MagicMock(content="Two-stage retrieval pairs fast bi-encoders with precise cross-encoders."),
        ]
        res = client.post(
            "/api/research/stream",
            json={"query": "Explain two-stage retrieval", "thread_id": "test_stream_dir_1"},
        )
        assert res.status_code == 200
        events = _parse_sse_events(res.text)
        types = [e["type"] for e in events]
        assert "route_decision" in types
        route_ev = next(e for e in events if e["type"] == "route_decision")
        assert route_ev["mode"] == "DIRECT"
        assert "final_output" in types
        final_ev = next(e for e in events if e["type"] == "final_output")
        assert "bi-encoders" in final_ev["content"]


def test_stream_research_hybrid_interrupt_and_resume_with_reflection():
    tid = "test_stream_hybrid_loop_1"
    with patch("app.nodes.direct_nodes.llm") as m_dir, \
         patch("app.nodes.web_search_nodes.llm") as m_web, \
         patch("app.nodes.web_search_nodes.web_search_tool") as m_tool, \
         patch("app.nodes.rag_nodes.query_rag_index") as m_rag, \
         patch("app.nodes.writer_node.llm") as m_wr:
        m_dir.invoke.return_value = MagicMock(content="HYBRID")
        m_web.invoke.side_effect = [
            MagicMock(content="langgraph agentic benchmarks 2026\nflashrank rag comparison"),
            MagicMock(content="Critique: Missing 2026 numbers.\nStatus: INCOMPLETE"),
            MagicMock(content="agentic rag latency 2026"),
            MagicMock(content="Critique: Sufficient coverage.\nStatus: COMPLETE"),
        ]
        m_tool.invoke.return_value = "Live web benchmark snippet."
        doc_item = MagicMock()
        doc_item.model_dump.return_value = {
            "title": "Document (Re-ranked): nexus_architecture.md",
            "url": "",
            "content": "LangGraph + FAISS architecture specification.",
            "source_type": "document",
        }
        m_rag.return_value = [doc_item]
        m_wr.invoke.return_value = MagicMock(content="# Final Hybrid Report\nSynthesized findings.")

        start_res = client.post(
            "/api/research/stream",
            json={"query": "Compare local doc with 2026 web", "thread_id": tid},
        )
        assert start_res.status_code == 200
        start_events = _parse_sse_events(start_res.text)
        assert any(e["type"] == "route_decision" and e["mode"] == "HYBRID" for e in start_events)
        assert any(e["type"] == "interrupt" for e in start_events)

        resume_res = client.post(
            "/api/research/resume/stream",
            json={"thread_id": tid, "action": "approve", "custom_queries": []},
        )
        assert resume_res.status_code == 200
        res_events = _parse_sse_events(resume_res.text)
        completed_nodes = [e["node"] for e in res_events if e["type"] == "node_complete"]
        assert "plan_approval" in completed_nodes
        assert "searcher" in completed_nodes
        assert "rag_searcher" in completed_nodes
        assert completed_nodes.count("reflection") == 2
        assert "writer" in completed_nodes
        final_ev = next(e for e in res_events if e["type"] == "final_output")
        assert final_ev["research_mode"] == "hybrid"
        assert final_ev["loops_executed"] == 2
        assert "Final Hybrid Report" in final_ev["content"]


def test_chat_history_crud_lifecycle():
    from app.api.chat_history import save_turn_record
    tid = "ui_test_history_1"
    save_turn_record(
        tid,
        {
            "turn_id": "t_1",
            "query": "Test chat history thread",
            "mode": "direct",
            "nodes": [{"node": "route_query", "output": {"decision": "DIRECT"}}],
            "logs": ["Router log"],
            "interrupt": None,
            "final_output": {"report_title": "Test", "content": "Hello world", "sources": [], "sources_count": 0, "research_mode": "direct", "loops_executed": 0, "elapsed_s": 0.5},
        },
    )

    list_res = client.get("/api/threads")
    assert list_res.status_code == 200
    ids = [t["thread_id"] for t in list_res.json()["threads"]]
    assert tid in ids

    get_res = client.get(f"/api/threads/{tid}")
    assert get_res.status_code == 200
    assert get_res.json()["turns"][0]["final_output"]["content"] == "Hello world"

    del_res = client.delete(f"/api/threads/{tid}")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    after_res = client.get(f"/api/threads/{tid}")
    assert after_res.status_code == 404


def test_web_ui_model_selector_and_wrap_css():
    ui_res = client.get("/")
    assert ui_res.status_code == 200
    html = ui_res.text
    assert 'class="mobile-new-btn"' not in html
    assert 'id="model-switcher"' in html
    assert 'id="model-picker-btn"' in html
    assert 'id="provider-api-key-input"' in html
    assert "/api/providers" in html
    assert "formatSourceLabel" in html
    assert "overflow-wrap: anywhere" in html
    assert "X-Client-Id" in html
    assert "nexus_client_id" in html


def test_providers_catalog_endpoint():
    from app.config.settings import NVIDIA_API_KEY

    res = client.get("/api/providers")
    assert res.status_code == 200
    data = res.json()
    assert data["default_provider"] == "nvidia"

    by_id = {p["id"]: p for p in data["providers"]}
    assert "nvidia" in by_id
    assert by_id["nvidia"]["cloud_available"] is True
    assert by_id["google"]["requires_user_key"] is True
    assert by_id["google"]["has_server_key"] is False
    assert by_id["ollama"]["cloud_available"] is False
    assert "unavailable in the cloud" in by_id["ollama"]["status_message"].lower()

    if NVIDIA_API_KEY:
        assert NVIDIA_API_KEY not in res.text


def test_provider_validation_and_custom_key_execution():
    ollama_res = client.post(
        "/api/research/stream",
        json={"query": "Hi", "thread_id": "ui_test_ollama", "provider": "ollama"},
    )
    assert ollama_res.status_code == 400
    assert "unavailable in the cloud" in ollama_res.json()["detail"].lower()

    google_nokey = client.post(
        "/api/research/stream",
        json={"query": "Hi", "thread_id": "ui_test_google_nokey", "provider": "google", "api_key": "   "},
    )
    assert google_nokey.status_code == 400
    assert "please enter" in google_nokey.json()["detail"].lower()

    tid = "ui_test_google_custom"
    custom_llm = MagicMock()
    custom_llm.invoke.side_effect = [
        MagicMock(content="DIRECT"),
        MagicMock(content="Gemini custom key response verified."),
    ]
    try:
        with patch("app.api.stream_runner.get_llm", return_value=custom_llm) as mock_get_llm:
            ok_res = client.post(
                "/api/research/stream",
                json={
                    "query": "Say hi with custom key",
                    "thread_id": tid,
                    "provider": "google",
                    "model": "gemini-2.5-flash",
                    "api_key": "test-google-key-123",
                },
            )
            assert ok_res.status_code == 200
            mock_get_llm.assert_called_once_with(
                provider="google",
                model_name="gemini-2.5-flash",
                api_key="test-google-key-123",
            )
            events = _parse_sse_events(ok_res.text)
            final_ev = next(e for e in events if e["type"] == "final_output")
            assert "Gemini custom key response verified." in final_ev["content"]

        thread_res = client.get(f"/api/threads/{tid}")
        assert thread_res.status_code == 200
        assert "test-google-key-123" not in thread_res.text
    finally:
        client.delete(f"/api/threads/{tid}")


def test_multi_user_chat_history_isolation():
    tid_a = "ui_test_user_a_thread"
    user_a = {"X-Client-Id": "usr_test_alpha_111"}
    user_b = {"X-Client-Id": "usr_test_beta_222"}

    llm_a = MagicMock()
    llm_a.invoke.side_effect = [
        MagicMock(content="DIRECT"),
        MagicMock(content="Private reply exclusively for User A."),
    ]
    try:
        with patch("app.api.stream_runner.get_llm", return_value=llm_a):
            res = client.post(
                "/api/research/stream",
                headers=user_a,
                json={"query": "User A private question", "thread_id": tid_a, "provider": "google", "api_key": "k-a"},
            )
            assert res.status_code == 200

        # User A sees only their own thread
        list_a = client.get("/api/threads", headers=user_a)
        assert list_a.status_code == 200
        assert tid_a in [t["thread_id"] for t in list_a.json()["threads"]]

        detail_a = client.get(f"/api/threads/{tid_a}", headers=user_a)
        assert detail_a.status_code == 200
        assert "Private reply exclusively for User A." in detail_a.json()["turns"][0]["final_output"]["content"]

        # User B cannot list, read, or delete User A's thread
        list_b = client.get("/api/threads", headers=user_b)
        assert list_b.status_code == 200
        assert tid_a not in [t["thread_id"] for t in list_b.json()["threads"]]

        detail_b = client.get(f"/api/threads/{tid_a}", headers=user_b)
        assert detail_b.status_code == 404

        del_b = client.delete(f"/api/threads/{tid_a}", headers=user_b)
        assert del_b.status_code == 200
        assert del_b.json()["status"] == "not_found"

        # User A still retains their thread until deleting it themselves
        del_a = client.delete(f"/api/threads/{tid_a}", headers=user_a)
        assert del_a.status_code == 200
        assert del_a.json()["status"] == "deleted"
    finally:
        client.delete(f"/api/threads/{tid_a}", headers=user_a)



