"""
Unit tests for Reflection Quality Control Node and Re-Search Loop Router
"""

from unittest.mock import patch, MagicMock
from app.nodes.web_search_nodes import reflection_node, route_reflection


@patch("app.nodes.web_search_nodes.llm")
def test_reflection_node_audit(mock_llm):
    mock_llm.invoke.return_value = MagicMock(
        content="Critique: Context provides comprehensive coverage of quantum computing principles.\nStatus: COMPLETE"
    )

    state = {
        "research_query": "Quantum Computing 2026",
        "search_results": [{"title": "Source 1", "content": "Quantum principles and superposition details."}],
    }

    res = reflection_node(state)

    assert "reflection" in res
    assert res["reflection"]["is_sufficient"] is True


def test_route_reflection_complete():
    state = {
        "reflection": {"is_sufficient": True},
        "search_loop_count": 1,
    }
    assert route_reflection(state) == "writer"


def test_route_reflection_incomplete_triggers_research():
    state = {
        "reflection": {"is_sufficient": False},
        "search_loop_count": 1,
    }
    assert route_reflection(state) == "searcher"


def test_route_reflection_max_loops():
    state = {
        "reflection": {"is_sufficient": False},
        "search_loop_count": 2,
    }
    assert route_reflection(state) == "writer"


@patch("app.nodes.web_search_nodes.llm")
def test_reflection_node_sees_tail_pass2_sources_and_parses_status_line(mock_llm):
    mock_llm.invoke.return_value = MagicMock(
        content="Critique: Pass 1 was incomplete, but the newly added 2026 sources fully answer the query.\nStatus: COMPLETE"
    )

    state = {
        "research_query": "EV battery breakthroughs 2026",
        "search_loop_count": 1,
        "search_results": [
            {"title": "Old 1", "content": "2024 overview", "source_type": "web"},
            {"title": "Old 2", "content": "2025 overview", "source_type": "web"},
            {"title": "Old 3", "content": "General battery basics", "source_type": "web"},
            {"title": "New 2026 Source", "content": "2026 Toyota and Samsung SDI solid-state battery roadmap details.", "source_type": "web"},
        ],
    }

    res = reflection_node(state)
    prompt_sent = mock_llm.invoke.call_args[0][0]
    assert "New 2026 Source" in prompt_sent
    assert res["reflection"]["is_sufficient"] is True
    assert res["search_loop_count"] == 2
