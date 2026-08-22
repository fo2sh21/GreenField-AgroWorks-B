"""
DB-grounded test for Graph 2 — copy of what you should run exactly.

Seed DB (db/seed.sql):
  f1 = Field A, North Farm - Field A, 40 acres, Corn/Growing, last_treatment 2026-07-28 chem2 (Herbicide X, restricted, 48h REI)
  f2 = Field B, North Farm - Field B, 25 acres, Wheat/Harvest Ready, no treatment
  f3 = Field C, South Farm - Field C, 35 acres, Tomatoes/Seedling
  chem1 Nitrogen Fertilizer unrestricted 0h 500 liters
  chem2 Herbicide X restricted 48h 150 liters
  chem3 Pesticide B unrestricted 24h 300 liters
  w2 Sara Ali = only certified

Run:
  py mcp_server/create_db.py    # if greenfield.db missing
  py run_graph2_db_test.py      # no API key needed — uses fallback heuristics + real MCP

With real LLM (optional):
  set MISTRAL_API_KEY=...  (or LLM_BASE_URL/LLM_API_KEY/LLM_MODEL_NAME in .env)
  py -m pytest tests/test_graph2_live.py -q
"""
import asyncio, os, sys, tempfile, sqlite3
sys.path.insert(0, ".")
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

from state_graph.graph2 import build_graph2
from state_graph.state2 import initial_state2, node_sequence2
from agent.mcp_client import MCPClient

async def run_one(prompt, decisions):
    db_path = os.path.join(tempfile.gettempdir(), f"gf_g2_dbtest_{os.getpid()}.db")
    if os.path.exists(db_path): os.remove(db_path)
    os.environ["GREENFIELD_DB_PATH"] = db_path
    conn = sqlite3.connect(db_path)
    conn.executescript(open(os.path.join(PROJECT_ROOT, "db/schema.sql")).read())
    conn.executescript(open(os.path.join(PROJECT_ROOT, "db/seed.sql")).read())
    conn.commit(); conn.close()

    async def provider(ctx):
        d = decisions.pop(0) if decisions else {"decision":"approve","note":"ok"}
        return {"decision": d["decision"], "note": d.get("note","")}

    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server/server.py")])
    await client.start()
    try:
        g = build_graph2()
        res = await g.ainvoke(initial_state2(prompt), {"configurable":{"mcp_client": client, "decision_provider": provider}})
        return res, node_sequence2(res["trace"])
    finally:
        await client.stop()
        try: os.remove(db_path)
        except: pass

async def main():
    print("=== TEST 1: Simple Query (DB handbook) -> Standard RAG ===")
    print('Prompt: "What is the REI for Herbicide X?"')
    print("Expected DB grounding: Herbicide X chem2 is_restricted=1 reentry_hours=48 (seed.sql:16), handbook says 48h REI")
    r1, seq1 = await run_one("What is the REI for Herbicide X?", [])
    print("Trace:", seq1)
    print("analysis:", r1["analysis"])
    print("standard_rag_results:", len(r1["standard_rag_result"].get("results",[])), "chunks,", r1["standard_rag_result"].get("architecture_used"))
    print("decision:", r1["decision"])
    print("answer:", r1["display_payload"].get("answer","")[:200])
    assert "standard_rag" in seq1, "Simple should go to Standard RAG"
    assert r1["standard_rag_result"].get("results"), "Should retrieve handbook chunk"
    assert any("48" in c.get("text","") for c in r1["standard_rag_result"]["results"]), "REI 48h not found"
    assert r1["decision"]["needs_human"] is False
    print("✓ TEST 1 PASSED\n")

    print("=== TEST 2: Complex Query -> Agentic RAG ===")
    print('Prompt: "Compare PHI vs REI for Tomatoes in field f3 and Corn in f1 — is harvest safe tomorrow?"')
    print("Expected DB: f3 Tomatoes/Seedling, f1 Corn/Growing, PHI Tomatoes 14d / Corn 21d (handbook)")
    r2, seq2 = await run_one("Compare PHI vs REI for Tomatoes in field f3 and Corn in f1 — is harvest safe tomorrow?", [])
    print("Trace:", seq2)
    print("analysis:", r2["analysis"])
    print("agentic_rag_results:", len(r2["agentic_rag_result"].get("results",[])))
    assert "agentic_rag" in seq2
    assert r2["analysis"]["query_type"] == "complex_query"
    print("✓ TEST 2 PASSED\n")

    print("=== TEST 3: Action Required (DB fields+inventory) -> MCP Agent -> Human Approve ===")
    print('Prompt: "Check field f1 status and inventory before spraying"')
    print("Expected DB: f1 Field A 40 acres Corn/Growing last_treatment 2026-07-28 chem2, inventory chem1 500 chem2 150 chem3 300")
    r3, seq3 = await run_one("Check field f1 status and inventory before spraying", [{"decision":"approve","note":"looks compliant"}])
    print("Trace:", seq3)
    print("mcp_agent_result:", r3["mcp_agent_result"])
    print("decision:", r3["decision"], "human:", r3["human_decision"])
    inv = {x["chemical_id"]: x["quantity_on_hand"] for x in r3["mcp_agent_result"]["inventory"]}
    print("inventory snapshot:", inv)
    assert r3["mcp_agent_result"]["field_status"]["field_id"] == "f1"
    assert r3["mcp_agent_result"]["field_status"]["crop"] == "Corn"
    assert r3["mcp_agent_result"]["field_status"]["site_name"] == "North Farm - Field A"
    assert inv == {"chem1":500,"chem2":150,"chem3":300}, f"inventory mismatch {inv}"
    assert "display_output" in seq3 and r3["approved"] is True
    print("✓ TEST 3 PASSED\n")

    print("=== TEST 4: Action Required -> Reject -> Display Warning ===")
    r4, seq4 = await run_one("Request pesticide application for field f1 with Herbicide X", [{"decision":"reject","note":"48h REI not met — need certified w2"}])
    print("Trace:", seq4)
    print("warning:", r4["display_payload"].get("warning"))
    assert "display_warning" in seq4
    assert "rejected" in r4["display_payload"]["warning"].lower()
    print("✓ TEST 4 PASSED\n")

    print("ALL 4 DB-GROUNDED TESTS PASSED — Graph 2 works against your seed DB.")

asyncio.run(main())
