"""
GreenField AgroWorks — State Graphs package
Graphs:
  Graph 2: Audit Supervisor (Task Decomposition + RAG)
  Graph 3: Emergency Response (RAG + Task Decomposition)
Graph 1 legacy removed — rebuild per new RAG + Constrained ReAct spec when needed.
"""

__all__ = [
    "build_graph1",
    "build_graph2",
    "build_graph3",
    "initial_state1",
    "initial_state2",
    "initial_state3",
]

def __getattr__(name):
    if name == "build_graph1":
        from state_graph.graph1.graph1_graph import build_graph1
        return build_graph1
    if name == "build_graph2":
        from state_graph.graph2.audit_graph import build_graph2
        return build_graph2
    if name == "build_graph3":
        from state_graph.graph3.emergency_graph import build_graph3
        return build_graph3
    if name == "initial_state1":
        from state_graph.graph1.graph1_state import initial_state1
        return initial_state1
    if name == "initial_state2":
        from state_graph.graph2.audit_state import initial_state2
        return initial_state2
    if name == "initial_state3":
        from state_graph.graph3.emergency_state import initial_state3
        return initial_state3
    if name == "run_graph1":
        from state_graph.runner import run_graph1
        return run_graph1
    if name == "run_graph2":
        from state_graph.runner import run_graph2
        return run_graph2
    if name == "run_graph3":
        from state_graph.runner import run_graph3
        return run_graph3
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
