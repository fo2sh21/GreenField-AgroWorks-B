"""
Wire-up of the GreenField AgroWorks state graph (LangGraph).

Topology mirrors state_graph/graph_1_design.png.jpg exactly:

    START
      -> report_problem                (Farmer reports problem)
      -> planning_agent                (Planning Agent)  <-.
      -> rag_knowledge                 (RAG -> Agricultural knowledge)
      -> check_crop_history            (MCP -> Check crop history)
      -> check_available_treatments    (MCP -> Check available treatment)
      -> generate_recommendation       (AI generates recommendation)
      -> human_decision                (Human Decision gate)
           approve -> update_inventory -> END          (Approve branch)
           reject  -> request_another_solution         (Reject branch)
                       -> end_max_loops  when retry budget exhausted
                       -> planning_agent otherwise --'
"""

from langgraph.graph import StateGraph, START, END

from state_graph.nodes import (
    report_problem,
    planning_agent,
    rag_knowledge,
    check_crop_history,
    check_available_treatments,
    generate_recommendation,
    human_decision,
    update_inventory,
    request_another_solution,
    route_after_human_decision,
    route_after_retry,
)
from state_graph.state import AgroGraphState


def build_agro_graph():
    """Compile the graph. Callers invoke it with ``await graph.ainvoke(state, config)``."""
    g = StateGraph(AgroGraphState)

    for name, fn in [
        ("report_problem", report_problem),
        ("planning_agent", planning_agent),
        ("rag_knowledge", rag_knowledge),
        ("check_crop_history", check_crop_history),
        ("check_available_treatments", check_available_treatments),
        ("generate_recommendation", generate_recommendation),
        ("human_decision", human_decision),
        ("update_inventory", update_inventory),
        ("request_another_solution", request_another_solution),
    ]:
        g.add_node(name, fn)

    # Linear spine, exactly as drawn top-to-bottom in the diagram
    g.add_edge(START, "report_problem")
    g.add_edge("report_problem", "planning_agent")
    g.add_edge("planning_agent", "rag_knowledge")
    g.add_edge("rag_knowledge", "check_crop_history")
    g.add_edge("check_crop_history", "check_available_treatments")
    g.add_edge("check_available_treatments", "generate_recommendation")
    g.add_edge("generate_recommendation", "human_decision")

    # Human Decision fork. Routers return node names; the maps below
    # translate those names to destinations (identity mapping).
    g.add_conditional_edges(
        "human_decision",
        route_after_human_decision,
        {
            "update_inventory": "update_inventory",
            "request_another_solution": "request_another_solution",
        },
    )

    # Approve path ends after the real inventory write
    g.add_edge("update_inventory", END)

    # Reject path: loop back to the Planning Agent until retries exhausted
    g.add_conditional_edges(
        "request_another_solution",
        route_after_retry,
        {"planning_agent": "planning_agent", "end_max_loops": END},
    )

    return g.compile()
