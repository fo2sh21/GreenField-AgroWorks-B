"""
Live integration tests for GreenField AgroWorks — Graph 2.

Mirrors tests/test_state_graph_live.py (Graph 1) but targets
state_graph/graph_2_design.png.png:

    USER PROMPT -> Planning Agent -> Analyze Request -[router]-> Standard RAG / Agentic RAG / MCP Agent
                -> Compare Results -> Decision Node -[router]-> Best Agent Output -> Display to User
                                                      Need Human? -> Human Decision -> Approve/Reject

Uses REAL LLM (Mistral via agent/mistral_client.py or LLM_BASE_URL via
config.get_llm_client()) and REAL MCP server (mcp_server/server.py) with a
scratch DB (GREENFIELD_DB_PATH). Skipped if no LLM credentials.

Each case runs inside ONE asyncio.run() scope — MCPClient pipes + LangGraph are bound to one loop.
"""

import asyncio
import os
import sqlite3
import sys
import tempfile

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import MISTRAL_API_KEY, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL_NAME, get_llm_client  # noqa: E402
from agent.mcp_client import MCPClient  # noqa: E402
from state_graph.graph2 import build_graph2  # noqa: E402
from state_graph.nodes2 import (  # noqa: E402
    route_after_analyze,
    route_after_decision,
    route_after_human_decision,
)
from state_graph.state2 import initial_state2, node_sequence2  # noqa: E402

_HAS_LLM = bool(MISTRAL_API_KEY) or bool(LLM_BASE_URL and LLM_API_KEY and LLM_MODEL_NAME)

requires_llm = pytest.mark.skipif(
    not _HAS_LLM,
    reason="No LLM configured (MISTRAL_API_KEY or LLM_BASE_URL/LLM_API_KEY/LLM_MODEL_NAME); Graph 2 live tests use real LLM via config.get_llm_client() placeholder",
)


# ----------------------------------------------------------------------
# harness
# ----------------------------------------------------------------------
class Graph2Harness:
    """One live MCP server + compiled Graph 2 against one scratch DB."""

    def __init__(self):
        self.db_path = os.path.join(
            tempfile.gettempdir(), f"gf_graph2_{os.getpid()}_{id(self)}.db"
        )
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        os.environ["GREENFIELD_DB_PATH"] = self.db_path

    async def __aenter__(self):
        conn = sqlite3.connect(self.db_path)
        conn.executescript(open(os.path.join(PROJECT_ROOT, "db", "schema.sql")).read())
        conn.executescript(open(os.path.join(PROJECT_ROOT, "db", "seed.sql")).read())
        conn.commit()
        conn.close()

        self.client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
        await self.client.start()
        self.graph = build_graph2()
        return self

    async def __aexit__(self, *exc):
        await self.client.stop()
        try:
            os.remove(self.db_path)
        except OSError:
            pass


def scripted_provider(decisions: list, calls: list):
    async def provider(context: dict) -> dict:
        calls.append(context)
        d = decisions.pop(0)
        return {"decision": d["decision"], "note": d.get("note", "")}
    return provider


async def _live_case(user_prompt: str, provider, max_loops: int = 3) -> dict:
    async with Graph2Harness() as h:
        state = initial_state2(user_prompt)
        # placeholder via config.get_llm_client() — only when _HAS_LLM true, otherwise fallback heuristics in nodes2.py:152
        configurable: dict = {
            "mcp_client": h.client,
            "decision_provider": provider,
            "max_loops": max_loops,
        }
        if _HAS_LLM:
            try:
                configurable["llm_client"] = get_llm_client()
            except Exception:
                pass
        config = {"configurable": configurable}
        result = await h.graph.ainvoke(state, config)
        return result


def run_live(user_prompt: str, provider, max_loops: int = 3) -> dict:
    return asyncio.run(_live_case(user_prompt, provider, max_loops))


# ----------------------------------------------------------------------
# 1. Simple query -> Standard RAG -> Compare -> Decision -> Best Output -> Display to User
#    (no HITL when low-risk factual)
# ----------------------------------------------------------------------
@requires_llm
def test_simple_query_standard_rag_to_display():
    calls = []
    # approval provider should NOT be called for no-human path, but provide fallback
    provider = scripted_provider([{"decision": "approve", "note": "ok"}], calls)

    result = run_live("What is the re-entry interval for Herbicide X?", provider)

    seq = node_sequence2(result["trace"])
    # Must traverse the Graph 2 spine; branch must be standard_rag
    assert seq[0] == "user_prompt"
    assert "planning_agent" in seq
    assert "analyze_request" in seq
    assert "standard_rag" in seq, f"expected Standard RAG branch for simple query, got {seq}"
    assert "agentic_rag" not in seq
    assert "mcp_agent" not in seq
    assert "compare_results" in seq
    assert "decision_node" in seq

    # Analysis classified as simple
    assert result["analysis"]["query_type"] == "simple_query"

    # Real RAG came back over MCP (hybrid search)
    assert result["standard_rag_result"]
    assert len(result["standard_rag_result"].get("results", [])) > 0

    # Decision: low-risk factual => no human
    assert result["decision"]["needs_human"] is False
    assert "best_agent_output" in seq
    assert "display_to_user" in seq
    assert "human_decision" not in seq
    assert len(calls) == 0  # HITL not visited

    # Display payload delivered
    assert result["display_payload"].get("answer")


# ----------------------------------------------------------------------
# 2. Complex query -> Agentic RAG (fallback to hybrid if no Agentic LLM)
# ----------------------------------------------------------------------
@requires_llm
def test_complex_query_agentic_rag():
    calls = []
    provider = scripted_provider([{"decision": "approve", "note": "ok"}], calls)

    result = run_live(
        "Compare PHI vs REI for field f1 and advise if harvest tomorrow is safe. "
        "Cross-reference restricted-use rules and give a verified recommendation.",
        provider,
    )

    seq = node_sequence2(result["trace"])
    assert "agentic_rag" in seq, f"expected Agentic RAG branch for complex query, got {seq}"
    assert "standard_rag" not in seq
    assert "mcp_agent" not in seq
    assert result["analysis"]["query_type"] == "complex_query"
    # Agentic result exists (real Agentic or fallback standard inside agentic node)
    assert result["agentic_rag_result"]
    assert "compare_results" in seq
    assert "decision_node" in seq
    # Complex but verified => may still go to best output (no write) — allow either but trace must contain one terminal
    assert "display_to_user" in seq or "human_decision" in seq


# ----------------------------------------------------------------------
# 3. Action required -> MCP Agent -> needs Human -> Approve -> Display Output
# ----------------------------------------------------------------------
@requires_llm
def test_action_required_mcp_agent_approve():
    calls = []
    provider = scripted_provider([{"decision": "approve", "note": "looks compliant"}], calls)

    result = run_live("Check field f1 status, inventory and prepare for pesticide treatment", provider)

    seq = node_sequence2(result["trace"])
    assert "mcp_agent" in seq, f"expected MCP Agent branch for action, got {seq}"
    assert result["analysis"]["query_type"] == "action_required"
    assert result["mcp_agent_result"]
    # MCP agent pulls real inventory (3 seeded chems) and field
    assert len(result["mcp_agent_result"].get("inventory", [])) == 3
    assert result["mcp_agent_result"].get("field_status", {}).get("field_id") in ("f1", "f2", "f3")

    assert "compare_results" in seq
    assert "decision_node" in seq
    # Action with field/inventory + gated verbs => needs_human true (safety override in nodes2.py:372)
    assert result["decision"]["needs_human"] is True
    assert "human_decision" in seq
    assert result["human_decision"] == "approve"
    assert "display_output" in seq
    assert result["approved"] is True
    assert result["display_payload"].get("approved") is True
    assert len(calls) == 1
    # human gate saw the compare/decision context
    assert "compare_results" in calls[0]
    assert "analysis" in calls[0]


# ----------------------------------------------------------------------
# 4. Action required -> Reject -> Display Warning
# ----------------------------------------------------------------------
@requires_llm
def test_action_required_reject_displays_warning():
    calls = []
    provider = scripted_provider([{"decision": "reject", "note": "not safe - 48h REI not met"}], calls)

    result = run_live("Request pesticide application for field f1 with Herbicide X", provider)

    seq = node_sequence2(result["trace"])
    assert "mcp_agent" in seq
    assert "decision_node" in seq
    assert "human_decision" in seq
    assert result["human_decision"] == "reject"
    assert "display_warning" in seq
    assert "display_output" not in seq
    assert result["approved"] is False
    assert "rejected" in result["display_payload"].get("warning", "").lower()
    assert result["decision_note"] == "not safe - 48h REI not met"


# ----------------------------------------------------------------------
# 5. Router unit tests — no LLM, no server
# ----------------------------------------------------------------------
def test_graph2_router_logic():
    assert route_after_analyze({"analysis": {"query_type": "simple_query"}}) == "standard_rag"
    assert route_after_analyze({"analysis": {"query_type": "complex_query"}}) == "agentic_rag"
    assert route_after_analyze({"analysis": {"query_type": "action_required"}}) == "mcp_agent"
    # default
    assert route_after_analyze({"analysis": {}}) == "standard_rag"

    assert route_after_decision({"decision": {"needs_human": False}}) == "best_agent_output"
    assert route_after_decision({"decision": {"needs_human": True}}) == "human_decision"

    assert route_after_human_decision({"human_decision": "approve"}) == "display_output"
    assert route_after_human_decision({"human_decision": "reject"}) == "display_warning"
