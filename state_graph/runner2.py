"""
Runnable entry point for GreenField AgroWorks — Graph 2.

Isolated from state_graph/runner.py (Graph 1). Starts a real MCPClient against
mcp_server/server.py (stdio), compiles Graph 2, runs one USER PROMPT through it,
prints the audit trail, tears the server down.

Usage:
    python -m state_graph.runner2
    # or programmatically:
    from state_graph.runner2 import run_graph2
    result = await run_graph2("What is the REI for the restricted herbicide?")
"""

import asyncio
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agent.mcp_client import MCPClient  # noqa: E402
from state_graph.graph2 import build_graph2  # noqa: E402
from state_graph.state2 import initial_state2  # noqa: E402
from config import MISTRAL_API_KEY, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL_NAME, get_llm_client  # noqa: E402

_HAS_LLM = bool(MISTRAL_API_KEY) or bool(LLM_BASE_URL and LLM_API_KEY and LLM_MODEL_NAME)


async def run_graph2(
    user_prompt: str,
    decision_provider=None,
    llm_client=None,
    max_loops: int = 3,
) -> dict:
    """Run one full USER PROMPT flow through Graph 2 against a live MCP server."""
    # placeholder via config.get_llm_client() — only inject when _HAS_LLM true, otherwise fallback heuristics in nodes2.py:152
    if llm_client is None and _HAS_LLM:
        try:
            llm_client = get_llm_client()
        except Exception:
            llm_client = None

    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
    await client.start()
    try:
        graph = build_graph2()
        state = initial_state2(user_prompt)
        configurable: dict = {
            "mcp_client": client,
            "decision_provider": decision_provider,
            "max_loops": max_loops,
        }
        if llm_client is not None:
            configurable["llm_client"] = llm_client
        config = {"configurable": configurable}
        return await graph.ainvoke(state, config)
    finally:
        await client.stop()


async def _cli():
    prompt = input("USER PROMPT: ").strip() or "What is the re-entry interval for the restricted herbicide?"
    result = await run_graph2(prompt)
    from state_graph.display2 import print_audit_trail_g2
    print_audit_trail_g2(result)


if __name__ == "__main__":
    asyncio.run(_cli())
