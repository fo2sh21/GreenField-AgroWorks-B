"""
Runnable entry point for the GreenField AgroWorks state graph.

Starts a real MCPClient against mcp_server/server.py (stdio), compiles
the graph, runs one farmer report through it, prints the audit trail,
and tears the server down. Used by the CLI demo; tests build their own
client so they can point GREENFIELD_DB_PATH at a scratch database.
"""

import asyncio
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agent.mcp_client import MCPClient
from state_graph.graph import build_agro_graph
from state_graph.state import initial_state


async def run_farmer_report(
    farmer_problem: str,
    field_hint: str = "",
    decision_provider=None,
    approver_worker_id: str = "w2",
    max_loops: int = 3,
) -> dict:
    """Run one full farmer-report flow against a live MCP server."""
    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
    await client.start()
    try:
        graph = build_agro_graph()
        state = initial_state(
            f"{farmer_problem}{f' (field {field_hint})' if field_hint else ''}"
        )
        config = {
            "configurable": {
                "mcp_client": client,
                "decision_provider": decision_provider,
                "approver_worker_id": approver_worker_id,
                "max_loops": max_loops,
            }
        }
        return await graph.ainvoke(state, config)
    finally:
        await client.stop()


async def _cli():
    problem = input("Describe the problem: ").strip() or \
        "Weeds are taking over my field and I need a treatment"
    result = await run_farmer_report(problem)

    from state_graph.display import print_audit_trail
    print_audit_trail(result)


if __name__ == "__main__":
    asyncio.run(_cli())
