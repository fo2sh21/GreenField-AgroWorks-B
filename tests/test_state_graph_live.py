"""
Live integration tests for the GreenField AgroWorks state graph.

These tests exercise the REAL system end to end -- no mocks:
- REAL Mistral LLM calls (Planning Agent + Recommendation nodes) via
  agent/mistral_client.py, using MISTRAL_API_KEY from .env.
- REAL MCP server (mcp_server/server.py) as a stdio subprocess with a
  scratch SQLite DB (GREENFIELD_DB_PATH), so seed data is pristine per
  test and the developer's greenfield.db is never touched.
- REAL human-in-the-loop gate, driven by scripted decision providers.

Each case runs inside ONE asyncio.run() scope because MCPClient's
subprocess pipes and pending-future map are bound to a single event
loop. No pytest-asyncio required.

Skipped automatically if MISTRAL_API_KEY is not configured.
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
# NOTE: do NOT add <root>/agent to sys.path -- agent/agent.py would shadow
# the agent namespace package and break `from agent.mcp_client import ...`.

from config import MISTRAL_API_KEY  # noqa: E402
from agent.mcp_client import MCPClient  # noqa: E402
from state_graph.graph import build_agro_graph  # noqa: E402
from state_graph.nodes import route_after_human_decision, route_after_retry  # noqa: E402
from state_graph.state import initial_state, node_sequence  # noqa: E402

pytestmark = pytest.mark.skipif(
    not MISTRAL_API_KEY,
    reason="MISTRAL_API_KEY not configured; state-graph tests use real LLM calls",
)

EXPECTED_HAPPY_PATH = [
    "report_problem",
    "planning_agent",
    "rag_knowledge",
    "check_crop_history",
    "check_available_treatments",
    "generate_recommendation",
    "human_decision",
    "update_inventory",
]


# ----------------------------------------------------------------------
# live-case driver (one event loop per case: server + graph together)
# ----------------------------------------------------------------------

class GraphHarness:
    """One live MCP server + compiled graph against one scratch DB."""

    def __init__(self):
        self.db_path = os.path.join(
            tempfile.gettempdir(), f"gf_stategraph_{os.getpid()}_{id(self)}.db"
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

        self.client = MCPClient([
            sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")
        ])
        await self.client.start()
        self.graph = build_agro_graph()
        return self

    async def __aexit__(self, *exc):
        await self.client.stop()
        try:
            os.remove(self.db_path)
        except OSError:
            pass

    def inventory_snapshot(self) -> dict:
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute("SELECT chemical_id, quantity_on_hand FROM Inventory").fetchall()
        conn.close()
        return {f"chem{r[0]}": r[1] for r in rows}


def scripted_provider(decisions: list, calls: list):
    """
    decisions: list of {"decision": ..., "note": ...} dicts popped in order.
    calls:     list recording what the human gate saw on each visit.
    """
    async def provider(context: dict) -> dict:
        calls.append(context)
        d = decisions.pop(0)
        return {"decision": d["decision"], "note": d.get("note", "")}
    return provider


async def _live_case(problem: str, provider, max_loops: int = 3) -> tuple[dict, dict]:
    """
    Start server, run the graph once, stop server.
    Returns (final_state, inventory_snapshot) -- the snapshot is taken
    inside the live scope, before the scratch DB is torn down.
    """
    async with GraphHarness() as h:
        state = initial_state(problem)
        config = {
            "configurable": {
                "mcp_client": h.client,
                "decision_provider": provider,
                "approver_worker_id": "w2",
                "max_loops": max_loops,
            }
        }
        result = await h.graph.ainvoke(state, config)
        snapshot = h.inventory_snapshot()
    return result, snapshot


def run_live(problem: str, provider, max_loops: int = 3) -> tuple[dict, dict]:
    return asyncio.run(_live_case(problem, provider, max_loops))


# ----------------------------------------------------------------------
# 1. Approve path — exact diagram flow, real writes, real grounding
# ----------------------------------------------------------------------

def test_approve_flow_follows_diagram_and_updates_inventory():
    calls = []
    provider = scripted_provider([{"decision": "approve", "note": "ok"}], calls)

    result, inventory_after = run_live(
        "Weeds are spreading across my corn field and I need it treated "
        "before harvest prep",
        provider,
    )

    # Exact node order as drawn in graph_1_design.png.jpg
    assert node_sequence(result["trace"]) == EXPECTED_HAPPY_PATH

    # Real RAG retrieval happened (handbook chunks came back over MCP)
    assert len(result["rag_knowledge"]) > 0
    assert any("rei" in c.lower() or "re-entry" in c.lower() or "interval" in c.lower()
               for c in result["rag_knowledge"])

    # Real crop history from the seeded database via check_field_status.
    # The planner picks f1/f2/f3 from the problem text; assert whichever
    # field it chose actually exists in seed data.
    crop = result["crop_history"]
    assert crop.get("field_id") in ("f1", "f2", "f3")
    assert crop.get("crop") in ("Corn", "Wheat", "Tomatoes")

    # Real inventory snapshot from get_inventory (3 seeded chemicals)
    assert {t["chemical_id"] for t in result["available_treatments"]} == \
        {"chem1", "chem2", "chem3"}

    # Grounded recommendation: an in-stock chemical, sane quantity
    rec = result["recommendation"]
    assert rec["chemical_id"] in {"chem1", "chem2", "chem3"}
    assert 1 <= rec["quantity_to_use"] <= 500
    assert isinstance(rec["recommendation"], str) and len(rec["recommendation"]) > 20

    # Human gate saw exactly what the graph had gathered
    assert len(calls) == 1
    assert calls[0]["recommendation"] == rec
    assert calls[0]["crop_history"] == crop

    # Approve branch executed the real certified write tool
    upd = result["inventory_update"]
    assert upd["updated"] is True
    assert upd["chemical_id"] == rec["chemical_id"]
    assert upd["quantity_delta"] == -rec["quantity_to_use"]
    assert upd["new_quantity"] == upd["previous_quantity"] - rec["quantity_to_use"]

    # Persisted in the scratch DB, not just returned
    assert inventory_after[rec["chemical_id"]] == upd["new_quantity"]

    # Single pass: no reject-loop artifacts
    assert result["loop_count"] == 0
    assert result["rejection_feedback"] == []


# ----------------------------------------------------------------------
# 2. Reject -> Request another solution -> revised plan -> approve
# ----------------------------------------------------------------------

def test_reject_then_revised_solution_approved():
    calls = []
    provider = scripted_provider(
        [
            {"decision": "reject",
             "note": "That chemical has a long re-entry interval. "
                     "Propose an unrestricted alternative instead."},
            {"decision": "approve", "note": "better"},
        ],
        calls,
    )

    result, inventory_after = run_live("My wheat field is infested with aphids", provider)

    names = node_sequence(result["trace"])
    # Loop back through planning_agent exactly once before final approval
    assert names.count("planning_agent") == 2
    assert names.count("human_decision") == 2
    assert "request_another_solution" in names
    assert names[-1] == "update_inventory"          # ends on the approved write
    assert names[0] == "report_problem"             # entry runs exactly once

    # Rejection feedback accumulated and reached round 2's planner
    assert len(result["rejection_feedback"]) == 1
    assert "re-entry" in result["rejection_feedback"][0]
    replan_entries = [t for t in result["trace"] if t.startswith("planning_agent")]
    assert any("revising" in e.lower() for e in replan_entries)

    # Gate visited twice, second time with a fresh recommendation
    assert len(calls) == 2

    # Final approve wrote real stock movement
    upd = result["inventory_update"]
    assert upd["updated"] is True
    assert inventory_after[upd["chemical_id"]] == upd["new_quantity"]
    assert result["human_decision"] == "approve"
    assert result["loop_count"] == 1


# ----------------------------------------------------------------------
# 3. Reject forever — retry budget stops the loop, nothing is written
# ----------------------------------------------------------------------

def test_reject_exhausts_retry_budget_without_write():
    calls = []
    decisions = [{"decision": "reject", "note": f"still not good enough v{i}"}
                 for i in range(10)]
    provider = scripted_provider(decisions, calls)

    result, _ = run_live("Tomatoes in field 3 look diseased", provider, max_loops=2)

    names = node_sequence(result["trace"])
    assert "update_inventory" not in names          # nothing was ever written
    assert names[-1] == "request_another_solution"  # ended on the reject branch
    assert result["loop_count"] == 2                # budget respected exactly
    assert len(result["rejection_feedback"]) == 2   # every rejection retained
    assert len(calls) == 2                          # gate visited once per round


# ----------------------------------------------------------------------
# 4. Router logic — pure unit checks, no LLM, no server
# ----------------------------------------------------------------------

def test_router_logic():
    s = initial_state("x")

    s.update({"human_decision": "approve"})
    assert route_after_human_decision(s) == "update_inventory"
    s.update({"human_decision": "reject"})
    assert route_after_human_decision(s) == "request_another_solution"

    s.update({"loop_count": 3})
    default_cfg = {"configurable": {}}
    assert route_after_retry(s, default_cfg) == "end_max_loops"       # default 3
    assert route_after_retry({**s, "loop_count": 2}, default_cfg) == "planning_agent"
    tight_cfg = {"configurable": {"max_loops": 5}}
    assert route_after_retry({**s, "loop_count": 4}, tight_cfg) == "planning_agent"
    assert route_after_retry({**s, "loop_count": 5}, tight_cfg) == "end_max_loops"
