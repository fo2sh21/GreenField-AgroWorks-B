"""
Shared state for the GreenField AgroWorks state graph.

Each key maps to one box in state_graph/graph_1_design.png.jpg.
``trace`` and ``rejection_feedback`` accumulate across the
Request-another-solution loop (Annotated reducer) instead of being
overwritten, so a full run's audit trail survives retries.
"""

import operator
from typing import Annotated, Any, TypedDict


class AgroGraphState(TypedDict):
    # Farmer reports problem (entry)
    farmer_problem: str

    # Planning Agent output (LLM-generated, JSON):
    # {"field_id": "f1", "plan": [steps], "rag_query": "..."}
    plan: dict

    # RAG -> Agricultural knowledge (search_knowledge_base over handbook)
    rag_knowledge: list[str]

    # MCP -> Check crop history (check_field_status)
    crop_history: dict

    # MCP -> Check available treatment (get_inventory)
    available_treatments: list[dict]

    # AI generates recommendation:
    # {"recommendation": str, "chemical_id": str, "quantity_to_use": int}
    recommendation: dict

    # Human Decision ("approve" | "reject") + free-text note
    human_decision: str
    decision_note: str

    # Reject branch: feedback fed back into the Planning Agent.
    # Accumulates across loops so every rejection reason is retained.
    rejection_feedback: Annotated[list[str], operator.add]

    # Approve branch: update_inventory tool result
    inventory_update: dict

    # Request-another-solution loop counter (guards infinite loops)
    loop_count: int

    # Append-only audit trail of everything the graph actually did
    trace: Annotated[list[str], operator.add]


def initial_state(farmer_problem: str) -> dict:
    """Fresh state for a run. Everything else is filled in by nodes."""
    return {
        "farmer_problem": farmer_problem,
        "plan": {},
        "rag_knowledge": [],
        "crop_history": {},
        "available_treatments": [],
        "recommendation": {},
        "human_decision": "",
        "decision_note": "",
        "rejection_feedback": [],
        "inventory_update": {},
        "loop_count": 0,
        "trace": [],
    }


def node_sequence(trace: list[str]) -> list[str]:
    """Extract the ordered node names from an accumulated trace.

    Trace entries are formatted '<node>: <detail>'; this returns just the
    node names in execution order -- used by tests to assert the exact
    diagram flow was followed.
    """
    out = []
    for entry in trace:
        name = entry.split(":", 1)[0].strip()
        if not out or out[-1] != name:
            out.append(name)
    return out
