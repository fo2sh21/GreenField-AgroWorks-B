"""
Wire-up of the GreenField AgroWorks — Graph 2 (LangGraph).

Topology mirrors state_graph/graph_2_design.png.png exactly:

    START
      -> user_prompt
      -> planning_agent
      -> analyze_request -[router]-> standard_rag       (Simple Query)
                                      agentic_rag         (Complex Query)
                                      mcp_agent           (Action Required)  (exactly one branch)
      -> compare_results
      -> decision_node -[router]-> best_agent_output -> display_to_user -> END
                                   human_decision -[router]-> display_output  (Approve) -> END
                                                              display_warning (Reject)  -> END

This module is isolated from state_graph/graph.py (Graph 1). Both graphs can be imported
simultaneously — neither mutates the other's state type or node registry.
"""

from langgraph.graph import StateGraph, START, END

from state_graph.nodes2 import (
    user_prompt_node,
    planning_agent,
    analyze_request,
    standard_rag,
    agentic_rag,
    mcp_agent,
    compare_results,
    decision_node,
    best_agent_output,
    display_to_user,
    human_decision,
    display_output,
    display_warning,
    route_after_analyze,
    route_after_decision,
    route_after_human_decision,
)
from state_graph.state2 import Graph2State


def build_graph2():
    """Compile Graph 2. Callers invoke with ``await graph.ainvoke(state, config)``."""
    g = StateGraph(Graph2State)

    for name, fn in [
        ("user_prompt", user_prompt_node),
        ("planning_agent", planning_agent),
        ("analyze_request", analyze_request),
        ("standard_rag", standard_rag),
        ("agentic_rag", agentic_rag),
        ("mcp_agent", mcp_agent),
        ("compare_results", compare_results),
        ("decision_node", decision_node),
        ("best_agent_output", best_agent_output),
        ("display_to_user", display_to_user),
        ("human_decision", human_decision),
        ("display_output", display_output),
        ("display_warning", display_warning),
    ]:
        g.add_node(name, fn)

    # Linear head
    g.add_edge(START, "user_prompt")
    g.add_edge("user_prompt", "planning_agent")
    g.add_edge("planning_agent", "analyze_request")

    # Analyze Request diamond -> exactly one branch (conditional)
    g.add_conditional_edges(
        "analyze_request",
        route_after_analyze,
        {
            "standard_rag": "standard_rag",
            "agentic_rag": "agentic_rag",
            "mcp_agent": "mcp_agent",
        },
    )

    # All three branches converge into Compare Results (fan-in)
    g.add_edge("standard_rag", "compare_results")
    g.add_edge("agentic_rag", "compare_results")
    g.add_edge("mcp_agent", "compare_results")

    g.add_edge("compare_results", "decision_node")

    # Decision Node diamond -> Best Agent Output vs Need Human?
    g.add_conditional_edges(
        "decision_node",
        route_after_decision,
        {
            "best_agent_output": "best_agent_output",
            "human_decision": "human_decision",
        },
    )

    g.add_edge("best_agent_output", "display_to_user")
    g.add_edge("display_to_user", END)

    # Human Decision -> Approve vs Reject
    g.add_conditional_edges(
        "human_decision",
        route_after_human_decision,
        {
            "display_output": "display_output",
            "display_warning": "display_warning",
        },
    )

    g.add_edge("display_output", END)
    g.add_edge("display_warning", END)

    return g.compile()


# Backward-compatible alias for callers that expect `build_agro_graph`
build_agro_graph2 = build_graph2
