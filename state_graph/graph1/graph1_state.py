"""
Graph 1 State — Agricultural Problem Reporter
RAG + Constrained ReAct
"""
import operator
from typing import Annotated, TypedDict

class Graph1State(TypedDict, total=False):
    # Entry
    farmer_problem: str

    # Assessment
    severity: str  # low|medium|high
    entities: dict

    # RAG
    rag_knowledge: list[str]

    # Constrained ReAct
    investigation: dict
    react_iterations: int

    # Recommendation
    recommendation: dict

    # Human gate
    human_decision: str
    decision_note: str

    # Execution
    treatment_result: dict
    inventory_update: dict

    # Memory
    episodic_stored: bool

    # Report
    compliance_report: dict

    # Loop control
    loop_count: int
    rejection_feedback: Annotated[list[str], operator.add]

    # Audit
    trace: Annotated[list[str], operator.add]


def initial_state1(farmer_problem: str) -> dict:
    return {
        "farmer_problem": farmer_problem,
        "severity": "",
        "entities": {},
        "rag_knowledge": [],
        "investigation": {},
        "react_iterations": 0,
        "recommendation": {},
        "human_decision": "",
        "decision_note": "",
        "treatment_result": {},
        "inventory_update": {},
        "episodic_stored": False,
        "compliance_report": {},
        "loop_count": 0,
        "rejection_feedback": [],
        "trace": [],
    }
