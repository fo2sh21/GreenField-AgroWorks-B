"""
Runnable entry points for GreenField state graphs (2 & 3) with optional checkpointing.

Graph 2: End-of-Season Audit & Compliance Supervisor (Task Decomposition + RAG)
Graph 3: Emergency Incident Response (RAG + Task Decomposition)

Each runner starts a real MCPClient against mcp_server/server.py (stdio),
optionally wraps the graph in AsyncSqliteSaver for persistence, and
handles the HITL interrupt (human approval/review).

Used by CLI demo; tests build their own client so they can point
GREENFIELD_DB_PATH at a scratch database.
"""

import asyncio
import os
import sys
import uuid

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agent.mcp_client import MCPClient


async def run_graph2(
    audit_request: str,
    decision_provider=None,
    thread_id: str | None = None,
) -> dict:
    """Run Graph 2 (Audit) — checkpointer is created *inside* the graph."""
    from state_graph.graph2.audit_graph import build_graph2
    from state_graph.graph2.audit_state import initial_state2

    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
    await client.start()
    try:
        state = initial_state2(audit_request)
        graph = build_graph2()  # inside: get_sync_checkpointer() + interrupt_before human_approval
        return await graph.ainvoke(
            state,
            {"configurable": {"mcp_client": client, "decision_provider": decision_provider, "thread_id": thread_id or f"graph2-{uuid.uuid4().hex[:8]}"}},
        )
    finally:
        await client.stop()


async def run_graph3(
    emergency_report: str,
    decision_provider=None,
    thread_id: str | None = None,
) -> dict:
    """Run Graph 3 (Emergency) — checkpointer is created *inside* the graph."""
    from state_graph.graph3.emergency_graph import build_graph3
    from state_graph.graph3.emergency_state import initial_state3

    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
    await client.start()
    try:
        state = initial_state3(emergency_report)
        graph = build_graph3()  # inside: get_sync_checkpointer() + interrupt_before human_review
        return await graph.ainvoke(
            state,
            {"configurable": {"mcp_client": client, "decision_provider": decision_provider, "thread_id": thread_id or f"graph3-{uuid.uuid4().hex[:8]}"}},
        )
    finally:
        await client.stop()


# ── Legacy alias for Graph 1 (kept for backward compat, now no-op) ──
async def run_farmer_report(*args, **kwargs):
    raise RuntimeError("Graph 1 legacy runner removed — use run_graph2/run_graph3 or rebuild graph1 per new spec")


async def _cli():
    print("\nGreenField AgroWorks — State Graphs Runner")
    print("  [2] Graph 2: End-of-Season Audit & Compliance Supervisor")
    print("  [3] Graph 3: Emergency Incident Response")
    choice = input("Select graph [2/3]: ").strip()
    if choice == "3":
        report = input("Emergency report: ").strip() or "Chemical spill in field f1, worker exposure suspected"
        # default provider approves all pending fields
        async def approve_all(ctx):
            return {fid: "approve" for fid in ctx.get("pending_fields", [])}
        result = await run_graph3(report, decision_provider=approve_all)
    else:
        audit = input("Audit request: ").strip() or "End-of-season audit for all fields 2026-05-01 to 2026-08-01"
        async def approve(ctx):
            return {"decision": "approve", "note": "ok"}
        result = await run_graph2(audit, decision_provider=approve)

    # pretty print
    try:
        from state_graph.display import print_audit_trail
        print_audit_trail(result)
    except Exception:
        import json
        print(json.dumps(result, indent=2, default=str)[:4000])

if __name__ == "__main__":
    asyncio.run(_cli())
