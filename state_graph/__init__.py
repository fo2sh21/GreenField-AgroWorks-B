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

__all__ = [
    "build_agro_graph",
    "run_farmer_report",
    "build_graph2",
    "run_graph2",
    "Graph2State",
    "initial_state2",
]


def __getattr__(name):
    # Lazy: keep run_* importable but don't pull runner in at
    # package-import time, or `python -m state_graph.runner` double-imports.
    if name == "run_farmer_report":
        from state_graph.runner import run_farmer_report
        return run_farmer_report
    if name == "run_graph2":
        from state_graph.runner2 import run_graph2
        return run_graph2
    if name == "build_graph2":
        from state_graph.graph2 import build_graph2
        return build_graph2
    if name == "Graph2State":
        from state_graph.state2 import Graph2State
        return Graph2State
    if name == "initial_state2":
        from state_graph.state2 import initial_state2
        return initial_state2
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
