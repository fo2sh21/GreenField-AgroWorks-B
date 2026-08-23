"""
Graph 3 wiring — Emergency Incident Response
RAG (retrieve_emergency_procedures) + Task Decomposition (generate_recommendations per pending field)
"""
from langgraph.graph import StateGraph, START, END
from state_graph.graph3.emergency_state import Graph3State
from state_graph.graph3.emergency_nodes import (
    intake,
    assess_severity,
    extract_entities,
    check_affected_fields,
    check_chemical_exposure,
    retrieve_emergency_procedures,
    initialize_tracking,
    generate_recommendations,
    human_review,
    process_decisions,
    force_resolve,
    execute_approved,
    generate_reports,
)

def route_after_process(state: dict) -> str:
    pending = state.get("pending_fields", [])
    loops = state.get("loop_count", 0)
    if not pending:
        return "execute_approved"
    if loops >= 3:
        return "force_resolve"
    return "generate_recommendations"

def build_graph3(checkpointer=None):
    """Build Graph 3 — checkpointer is created *inside* the graph if not supplied."""
    if checkpointer is None:
        try:
            from state_graph.checkpointer import get_sync_checkpointer
            checkpointer = get_sync_checkpointer()
        except Exception:
            checkpointer = None
    g = StateGraph(Graph3State)
    for name, fn in [
        ("intake", intake),
        ("assess_severity", assess_severity),
        ("extract_entities", extract_entities),
        ("check_affected_fields", check_affected_fields),
        ("check_chemical_exposure", check_chemical_exposure),
        ("retrieve_emergency_procedures", retrieve_emergency_procedures),
        ("initialize_tracking", initialize_tracking),
        ("generate_recommendations", generate_recommendations),
        ("human_review", human_review),
        ("process_decisions", process_decisions),
        ("force_resolve", force_resolve),
        ("execute_approved", execute_approved),
        ("generate_reports", generate_reports),
    ]:
        g.add_node(name, fn)

    g.add_edge(START, "intake")
    g.add_edge("intake", "assess_severity")
    g.add_edge("assess_severity", "extract_entities")
    g.add_edge("extract_entities", "check_affected_fields")
    g.add_edge("check_affected_fields", "check_chemical_exposure")
    g.add_edge("check_chemical_exposure", "retrieve_emergency_procedures")
    g.add_edge("retrieve_emergency_procedures", "initialize_tracking")
    g.add_edge("initialize_tracking", "generate_recommendations")
    g.add_edge("generate_recommendations", "human_review")
    g.add_edge("human_review", "process_decisions")
    g.add_conditional_edges("process_decisions", route_after_process, {
        "generate_recommendations": "generate_recommendations",
        "force_resolve": "force_resolve",
        "execute_approved": "execute_approved",
    })
    g.add_edge("force_resolve", "execute_approved")
    g.add_edge("execute_approved", "generate_reports")
    g.add_edge("generate_reports", END)
    if checkpointer is not None:
        return g.compile(checkpointer=checkpointer, interrupt_before=["human_review"])
    try:
        from state_graph.checkpointer import get_sync_checkpointer
        return g.compile(checkpointer=get_sync_checkpointer(), interrupt_before=["human_review"])
    except Exception:
        return g.compile()

build_emergency_graph = build_graph3
