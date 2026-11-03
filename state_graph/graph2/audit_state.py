"""
Graph 2 State — End-of-Season Audit & Compliance Supervisor
Rubric: Task Decomposition (supervisor) + RAG (compliance_worker)
"""
import operator
from typing import Annotated, TypedDict


class Graph2State(TypedDict, total=False):
    # ── Entry ──
    audit_request: str

    # ── Supervisor (Task Decomposition) ──
    audit_plan: dict
    # {
    #   "scope": {"fields": ["f1","f2","f3"], "date_range": ["2026-05-01","2026-08-01"]},
    #   "sub_tasks": [
    #     {"task_id": "t1", "type": "field_inspection", "field_id": "f1", "checklist": [...]},
    #     {"task_id": "t2", "type": "compliance_check", "field_id": "f1", "regulations": [...]},
    #   ]
    # }

    # ── Worker outputs ──
    field_inspections: dict
    compliance_findings: dict
    memory_insights: dict

    # ── Aggregation ──
    audit_summary: dict
    quality_check: dict

    # ── HITL ──
    human_decision: str
    decision_note: str

    # ── Reports ──
    field_reports: dict
    consolidated_report: dict

    # ── Memory ──
    episodic_stored: bool
    semantic_stored: bool

    # ── Loop ──
    loop_count: int
    max_loops: int
    rejection_feedback: Annotated[list[str], operator.add]

    # ── Audit ──
    trace: Annotated[list[str], operator.add]


def initial_state2(audit_request: str) -> dict:
    return {
        "audit_request": audit_request,
        "audit_plan": {},
        "field_inspections": {},
        "compliance_findings": {},
        "memory_insights": {},
        "audit_summary": {},
        "quality_check": {},
        "human_decision": "",
        "decision_note": "",
        "field_reports": {},
        "consolidated_report": {},
        "episodic_stored": False,
        "semantic_stored": False,
        "loop_count": 0,
        "max_loops": 3,
        "rejection_feedback": [],
        "trace": [],
    }


def node_sequence2(trace: list[str]) -> list[str]:
    out: list[str] = []
    for entry in trace:
        name = entry.split(":", 1)[0].strip()
        if not out or out[-1] != name:
            out.append(name)
    return out
