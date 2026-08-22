"""
Graph 2 dedicated state — isolated from Graph 1.

Topology mirrors state_graph/graph_2_design.png.png exactly:

    USER PROMPT
        -> Planning Agent
        -> Analyze Request -[router]-> Simple Query -> Standard RAG
                                      Complex Query -> Agentic RAG
                                      Action Required -> MCP Agent  (conditional, one branch runs)
        -> Compare Results
        -> Decision Node -[router]-> Best Agent Output -> Display to User
                                      Need Human? -> Human Decision -> Approve -> Display Output
                                                                    -> Reject  -> Display Warning

``trace`` is Annotated reducer so audit trail survives. Graph 1 state (state.py / AgroGraphState)
is untouched — this file is standalone so the two graphs can coexist.
"""

import operator
from typing import Annotated, Any, TypedDict


class Graph2State(TypedDict, total=False):
    # Entry — raw user text
    user_prompt: str

    # Planning Agent output (LLM): {"field_id": "f1", "plan": [...], "rag_query": "..."}
    plan: dict

    # Analyze Request output (LLM classifier): {"query_type": "simple_query|complex_query|action_required",
    #                                            "reasoning": str, "confidence": float}
    analysis: dict

    # Branch outputs — only ONE is populated per run (router chooses one)
    standard_rag_result: dict   # {results: [...], architecture_used: str}
    agentic_rag_result: dict    # {results: [...], architecture_used: str}
    mcp_agent_result: dict      # {field_status: dict, inventory: list, reasoning: str}

    # Downstream synthesis
    compare_results: dict       # {summary: str, best_path: str, reasoning: str}
    decision: dict              # {needs_human: bool, reasoning: str}

    # Best Agent Output path
    best_output: dict           # {answer: str, grounding: str}

    # Human gate
    human_decision: str         # "approve" | "reject" | ""
    decision_note: str
    approved: bool              # final boolean after Human Decision

    # Display payloads
    display_payload: dict       # what Display nodes will render

    # Audit
    trace: Annotated[list[str], operator.add]

    # Optional loop counter if reject->retry is added later
    loop_count: int


def initial_state2(user_prompt: str) -> dict:
    """Fresh state for a Graph 2 run. Everything else is filled by nodes."""
    return {
        "user_prompt": user_prompt,
        "plan": {},
        "analysis": {},
        "standard_rag_result": {},
        "agentic_rag_result": {},
        "mcp_agent_result": {},
        "compare_results": {},
        "decision": {},
        "best_output": {},
        "human_decision": "",
        "decision_note": "",
        "approved": False,
        "display_payload": {},
        "trace": [],
        "loop_count": 0,
    }


def node_sequence2(trace: list[str]) -> list[str]:
    """Extract ordered node names from trace — mirrors state.py:node_sequence for Graph 2."""
    out: list[str] = []
    for entry in trace:
        name = entry.split(":", 1)[0].strip()
        if not out or out[-1] != name:
            out.append(name)
    return out
