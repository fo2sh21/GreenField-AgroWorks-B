"""Graph 1 wiring — Agricultural Problem Reporter

Builds the StateGraph using the provided node implementations in state_graph.nodes.
"""
from langgraph.graph import StateGraph, START, END
from state_graph.checkpointer import get_sync_checkpointer
from state_graph.graph1.graph1_state import Graph1State

# import node implementations from the legacy module
from state_graph.graph1.graph1_nodes import (
    assess_problem,
    retrieve_knowledge,
    investigate,
    generate_recommendation,
    human_approval,
    replan,
    execute_treatment,
    store_outcome,
    generate_report,
    route_after_human_decision,
)


def build_graph1(checkpointer=None):
    """Build Graph 1 — Agricultural Problem Reporter.

    If checkpointer is None, attempt to create a sync checkpointer, otherwise compile without.
    """
    if checkpointer is None:
        try:
            checkpointer = get_sync_checkpointer()
        except Exception:
            checkpointer = None
    g = StateGraph(Graph1State)

    for name, fn in [
        ("assess_problem", assess_problem),
        ("retrieve_knowledge", retrieve_knowledge),
        ("investigate", investigate),
        ("generate_recommendation", generate_recommendation),
        ("human_approval", human_approval),
        ("replan", replan),
        ("execute_treatment", execute_treatment),
        ("store_outcome", store_outcome),
        ("generate_report", generate_report),
    ]:
        g.add_node(name, fn)

    g.add_edge(START, "assess_problem")
    g.add_edge("assess_problem", "retrieve_knowledge")
    g.add_edge("retrieve_knowledge", "investigate")
    g.add_edge("investigate", "generate_recommendation")

    # human approval branching
    g.add_edge("generate_recommendation", "human_approval")
    g.add_conditional_edges("human_approval", route_after_human_decision, {
        "execute_treatment": "execute_treatment",
        "replan": "replan",
        "generate_recommendation": "generate_recommendation",
        "generate_report": "generate_report",
    })

    g.add_edge("execute_treatment", "store_outcome")
    g.add_edge("store_outcome", "generate_report")
    g.add_edge("generate_report", END)
    # replan loops back to generate a fresh recommendation with feedback
    g.add_edge("replan", "generate_recommendation")

    if checkpointer is not None:
        return g.compile(checkpointer=checkpointer, interrupt_before=["human_approval"])
    try:
        cp = get_sync_checkpointer()
        if cp is not None:
            return g.compile(checkpointer=cp, interrupt_before=["human_approval"])
    except Exception:
        pass
    return g.compile()


build_agricultural_problem_reporter = build_graph1
