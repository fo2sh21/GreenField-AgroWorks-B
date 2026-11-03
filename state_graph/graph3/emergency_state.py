"""
Graph 3 State — Emergency Incident Response
Rubric: RAG (retrieve_emergency_procedures) + Task Decomposition (generate_recommendations per pending field)
"""
import operator
from typing import Annotated, TypedDict

class Graph3State(TypedDict, total=False):
    # ── Entry ──
    emergency_report: str

    # ── Assessment ──
    severity_level: int
    incident_type: str

    # ── Entities ──
    affected_fields: list[int]
    affected_farms: list[int]
    affected_crops: list[str]
    affected_workers: list[int]
    involved_chemicals: list[dict]

    # ── Investigation ──
    field_statuses: dict
    inventory_status: list[dict]
    emergency_procedures: list[str]
    past_incidents: list[dict]

    # ── Per-field Task Decomposition cycle ──
    field_recommendations: dict
    field_decisions: dict
    field_feedback: dict
    field_approvals: dict[int, bool]  # Track approval status per field

    # ── Tracking ──
    pending_fields: list[int]
    approved_fields: list[int]
    executed_fields: list[int]
    loop_count: int
    max_loops: int

    # ── Execution ──
    execution_results: dict

    # ── Memory ──
    episodic_stored: bool
    semantic_stored: bool

    # ── Reports ──
    incident_reports: dict

    # ── Audit ──
    trace: Annotated[list[str], operator.add]

def initial_state3(emergency_report: str) -> dict:
    return {
        "emergency_report": emergency_report,
        "severity_level": 0,
        "incident_type": "",
        "affected_fields": [],
        "affected_farms": [],
        "affected_crops": [],
        "affected_workers": [],
        "involved_chemicals": [],
        "field_statuses": {},
        "inventory_status": [],
        "emergency_procedures": [],
        "past_incidents": [],
        "field_recommendations": {},
        "field_decisions": {},
        "field_feedback": {},
        "field_approvals": {},
        "pending_fields": [],
        "approved_fields": [],
        "executed_fields": [],
        "loop_count": 0,
        "max_loops": 3,
        "execution_results": {},
        "episodic_stored": False,
        "semantic_stored": False,
        "incident_reports": {},
        "trace": [],
    }

def node_sequence3(trace: list[str]) -> list[str]:
    out: list[str] = []
    for entry in trace:
        name = entry.split(":", 1)[0].strip()
        if not out or out[-1] != name:
            out.append(name)
    return out
