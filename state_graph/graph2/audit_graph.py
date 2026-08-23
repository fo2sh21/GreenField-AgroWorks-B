"""
Graph 2 wiring — End-of-Season Audit & Compliance Supervisor
Task Decomposition (supervisor) + RAG (compliance_worker)
Edge map from spec:
START → intake → supervisor → route_to_workers
                 ↙              ↘
       field_inspector    compliance_worker
                ↘              ↙
               aggregate_findings
                      ↓
                quality_check
               ↙      ↓       ↘
            pass   pass+issues  fail
              ↓       ↓          ↓
      generate   human_approval  supervisor (loop)
      _reports   ↙        ↘
              approve   reject → supervisor
                ↓
           store_outcomes? actually generate_reports → store_outcomes → END
Spec edge: human_approval approve→generate_reports, reject+loops<3→supervisor, reject+loops>=3→generate_reports
quality_check passed/no issues→generate_reports, passed+issues→human_approval, failed→supervisor
"""
from langgraph.graph import StateGraph, START, END
from state_graph.checkpointer import get_sync_checkpointer
from state_graph.graph2.audit_state import Graph2State
from state_graph.graph2.audit_nodes import (
    intake,
    supervisor,
    route_to_workers,
    field_inspector,
    compliance_worker,
    aggregate_findings,
    quality_check,
    human_approval,
    generate_reports,
    store_outcomes,
    route_after_quality_check,
    route_after_human_approval,
)

def build_graph2(checkpointer=None):
    """Build Graph 2 — checkpointer is created *inside* the graph if not supplied."""
    if checkpointer is None:
        try:
            checkpointer = get_sync_checkpointer()
        except Exception:
            checkpointer = None
    g = StateGraph(Graph2State)
    for name, fn in [
        ("intake", intake),
        ("supervisor", supervisor),
        ("route_to_workers", route_to_workers),
        ("field_inspector", field_inspector),
        ("compliance_worker", compliance_worker),
        ("aggregate_findings", aggregate_findings),
        ("quality_check", quality_check),
        ("human_approval", human_approval),
        ("generate_reports", generate_reports),
        ("store_outcomes", store_outcomes),
    ]:
        g.add_node(name, fn)

    g.add_edge(START, "intake")
    g.add_edge("intake", "supervisor")
    g.add_edge("supervisor", "route_to_workers")
    # sequential fan-out (spec shows parallel, but sequential is deterministic and avoids double-trigger of aggregate):
    g.add_edge("route_to_workers", "field_inspector")
    g.add_edge("field_inspector", "compliance_worker")
    g.add_edge("compliance_worker", "aggregate_findings")
    g.add_edge("aggregate_findings", "quality_check")

    g.add_conditional_edges("quality_check", route_after_quality_check, {
        "supervisor": "supervisor",
        "human_approval": "human_approval",
        "generate_reports": "generate_reports",
    })

    g.add_conditional_edges("human_approval", route_after_human_approval, {
        "supervisor": "supervisor",
        "generate_reports": "generate_reports",
    })

    g.add_edge("generate_reports", "store_outcomes")
    g.add_edge("store_outcomes", END)

    if checkpointer is not None:
        return g.compile(checkpointer=checkpointer, interrupt_before=["human_approval"])
    # fallback: still checkpoint inside if possible
    try:
        from state_graph.checkpointer import get_sync_checkpointer
        return g.compile(checkpointer=get_sync_checkpointer(), interrupt_before=["human_approval"])
    except Exception:
        return g.compile()

build_audit_graph = build_graph2
