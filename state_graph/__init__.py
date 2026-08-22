r"""
GreenField AgroWorks -- State Graph (LangGraph)
===============================================

Implements the approved design flow (state_graph/graph_1_design.png.jpg):

    Farmer reports problem
            |
      Planning Agent   <-----------------+
            |                            |
    RAG -> Agricultural knowledge        |
            |                            |
    MCP -> Check crop history            |
            |                            |
    MCP -> Check available treatment     |
            |                            |
    AI generates recommendation          |
            |                            |
      Human Decision                    |
       /         \                     /
   Approve      Reject                /
      |           \                  /
 Update Inventory  Request another --+
      |             solution
     END

Every tool-touching node makes REAL MCP calls over stdio to
mcp_server/server.py; every reasoning node makes REAL Mistral calls via
agent/mistral_client.py. The Human Decision node is a real
human-in-the-loop gate: the decision comes from an injected
``decision_provider`` (CLI input by default), never from the model.
"""

from state_graph.graph import build_agro_graph

__all__ = ["build_agro_graph", "run_farmer_report"]


def __getattr__(name):
    # Lazy: keep run_farmer_report importable but don't pull runner in at
    # package-import time, or `python -m state_graph.runner` double-imports.
    if name == "run_farmer_report":
        from state_graph.runner import run_farmer_report
        return run_farmer_report
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
