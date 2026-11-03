"""
Graph 1: Agricultural Problem Reporter

Node implementations for Graph 1. Each node corresponds to a box in the design.
"""

import asyncio
import json
import os
import sys
from typing import Any, Dict, List, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from state_graph.tools import get_llm, mcp_call

# Max iterations for Constrained ReAct loop in investigate node
MAX_REACT_ITERATIONS = 5

# Max loops for reject/replan cycle
MAX_LOOPS = 3

# Default worker for pesticide applications (Sara Ali, Certified Agronomist)
DEFAULT_APPROVER_WORKER_ID = "w2"

# ----------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------

def _trace(state: dict, message: str) -> dict:
    """Append a message to the trace (non-destructive).

    If the state already contains a trace list, append to it. Otherwise create
    a new list. This returns a dict suitable for merging into state updates.
    """
    existing = state.get("trace", [])
    if not isinstance(existing, list):
        existing = [str(existing)]
    return {"trace": existing + [message]}


# ----------------------------------------------------------------------
# Node 1: assess_problem
# ----------------------------------------------------------------------

async def assess_problem(state: dict, config: RunnableConfig) -> dict:
    """Classify severity and extract structured entities from the raw farmer problem."""
    llm = get_llm(config)
    problem = state.get("farmer_problem", "").strip()
    if not problem:
        raise ValueError("farmer_problem must not be empty")

    system = (
        "You are an agricultural problem classifier. A farmer reported:\n"
        f'"{problem}"\n'
        "\n"
        "Classify severity:\n"
        "- low: cosmetic or maintenance issue, no crop damage risk\n"
        "- medium: active pest/disease/nutrient issue, crop at risk\n"
        "- high: chemical exposure, contamination, regulatory violation, worker safety\n"
        "\n"
        "Extract entities:\n"
        "- field_id: which field (f1, f2, f3) — if ambiguous, pick the most likely\n"
        "- crop: what crop is affected\n"
        "- keywords: 3-5 search terms for the safety handbook\n"
        "\n"
        'Respond with ONLY a JSON object, no prose:\n'
        '{"severity": "...", "entities": {"field_id": "f1", "crop": "...", "keywords": [...]}}'
    )
    
    messages = [
        SystemMessage(content=system),
        HumanMessage(content=problem),
    ]
    response = await llm.ainvoke(messages)
    try:
        result = json.loads(response.content)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"LLM did not return valid JSON: {response.content}") from e

    updates = {
        "severity": result["severity"],
        "entities": result["entities"],
        **_trace(state, f"assess_problem: severity={result['severity']}, field={result['entities']['field_id']}")
    }
    return updates


# ----------------------------------------------------------------------
# Node 2: retrieve_knowledge (RAG technique)
# ----------------------------------------------------------------------

async def retrieve_knowledge(state: dict, config: RunnableConfig) -> dict:
    """Search the chemical safety handbook for compliance knowledge."""
    keywords = state["entities"]["keywords"]
    severity = state["severity"]
    
    # Always do a hybrid search
    results = await mcp_call(config, "search_knowledge_base", {
        "query": " ".join(keywords),
        "top_k": 5,
    })
    rag_knowledge = [
        f"[{r.get('section', '?')}] {r.get('text', r.get('payload', str(r)))[:400]}"
        for r in results.get("results", [])
    ]
    
    # Escalate to agentic RAG if high severity or thin results
    if severity == "high" or len(results.get("results", [])) < 2:
        deep_results = await mcp_call(config, "deep_research_knowledge_base", {
            "query": state["farmer_problem"],
        })
        rag_knowledge.extend([
            f"[DEEP] {r.get('text', r.get('payload', str(r)))[:400]}"
            for r in deep_results.get("results", [])
        ])
    
    return {
        "rag_knowledge": rag_knowledge,
        **_trace(state, f"retrieve_knowledge: {len(rag_knowledge)} handbook excerpts"),
    }


# ----------------------------------------------------------------------
# Node 3: investigate (Constrained ReAct technique)
# ----------------------------------------------------------------------

async def investigate(state: dict, config: RunnableConfig) -> dict:
    """LLM reasons about what data it needs and calls tools in a structured loop.
    
    The LLM is constrained to exactly 2 tools:
    - check_field_status(field_id)
    - get_inventory()
    
    It must output strict JSON schemas for each call.  Max 5 iterations.
    """
    llm = get_llm(config)
    field_id = state["entities"]["field_id"]
    severity = state["severity"]
    
    # Build observation history for ReAct
    observations = []
    investigation = {}
    react_iterations = 0
    
    while react_iterations < MAX_REACT_ITERATIONS:
        react_iterations += 1
        
        # System prompt for this iteration
        system = (
            "You are an investigative agent. You have access to exactly 2 tools:\n"
            "1. check_field_status(field_id: str) → returns crop, stage, last treatment, site\n"
            "2. get_inventory() → returns all chemicals with stock levels\n"
            "\n"
            "You must follow the ReAct pattern: Thought → Action → Observation.\n"
            "Each ACTION must be valid JSON matching one of the tool schemas below:\n"
            "- {\"tool\": \"check_field_status\", \"args\": {\"field_id\": \"f1\"}}\n"
            "- {\"tool\": \"get_inventory\", \"args\": {}}\n"
            "- {\"tool\": \"DONE\", \"args\": {\"summary\": \"...\"}}\n"
            "\n"
            "Observation history:\n"
            f"{json.dumps(observations, indent=2)}\n"
            "\n"
            f"You may call each tool at most once.  This is iteration {react_iterations} of {MAX_REACT_ITERATIONS}.\n"
            "If you have enough information, call {\"tool\": \"DONE\", \"args\": {\"summary\": \"...\"}}\n"
        )
        
        messages = [
            SystemMessage(content=system),
            HumanMessage(content=f"Field: {field_id}, Severity: {severity}"),
        ]
        response = await llm.ainvoke(messages)
        
        try:
            action = json.loads(response.content)
        except json.JSONDecodeError as e:
            observations.append({
                "error": f"Invalid JSON: {response.content}"
            })
            continue
        
        # Validate action schema
        if not isinstance(action, dict) or "tool" not in action:
            observations.append({
                "error": f"Action must have 'tool' key: {action}"
            })
            continue
        
        tool = action["tool"]
        args = action.get("args", {})
        
        if tool == "DONE":
            if not args.get("summary"):
                observations.append({
                    "error": "DONE action requires 'summary' in args"
                })
                continue
            investigation["summary"] = args["summary"]
            break
        
        elif tool == "check_field_status":
            if not args.get("field_id") or not str(args["field_id"]).startswith("f"):
                observations.append({
                    "error": f"check_field_status requires field_id (e.g. 'f1'): {args}"
                })
                continue
            try:
                result = await mcp_call(config, "check_field_status", args)
                investigation["field_status"] = result
                observations.append({
                    "tool": tool,
                    "args": args,
                    "result": result,
                })
            except Exception as e:
                observations.append({
                    "tool": tool,
                    "args": args,
                    "error": str(e),
                })
        
        elif tool == "get_inventory":
            try:
                result = await mcp_call(config, "get_inventory", {})
                # result expected format {"inventory": [...]}
                investigation["inventory"] = result.get("inventory") if isinstance(result, dict) else result
                observations.append({
                    "tool": tool,
                    "args": {},
                    "result": result,
                })
            except Exception as e:
                observations.append({
                    "tool": tool,
                    "args": {},
                    "error": str(e),
                })
        
        else:
            observations.append({
                "error": f"Unknown tool: {tool}. Valid tools: check_field_status, get_inventory, DONE"
            })
    else:
        # Max iterations reached
        last_obs = observations[-1] if observations else "None"
        investigation["summary"] = (
            f"Max iterations ({MAX_REACT_ITERATIONS}) reached. Last observation: {last_obs}"
        )
    
    return {
        "investigation": investigation,
        "react_iterations": react_iterations,
        **_trace(state, f"investigate: {react_iterations} ReAct iterations"),
    }


# ----------------------------------------------------------------------
# Node 4: generate_recommendation
# ----------------------------------------------------------------------

async def generate_recommendation(state: dict, config: RunnableConfig) -> dict:
    """LLM produces a grounded treatment recommendation."""
    llm = get_llm(config)
    
    system = (
        "You are an agronomy advisor. Using ONLY the provided data, recommend a treatment.\n"
        "\n"
        f"Farmer problem: {state.get('farmer_problem')}\n"
        f"Severity: {state.get('severity')}\n"
        f"Investigation: {state.get('investigation', {}).get('summary', 'No investigation summary')}\n"
        f"Safety handbook: {'; '.join(state.get('rag_knowledge', []))[:500]}...\n"
        f"Rejection feedback: {state.get('rejection_feedback', [])}\n"
        "\n"
        "Rules:\n"
        "- chemical_id MUST be one of the chemicals listed in inventory\n"
        "- quantity_to_use must be >= 1 and within available stock\n"
        "- Respect REI, restricted-use approval, PHI from handbook\n"
        "- If restricted chemical, note that certified applicator approval is required\n"
        "\n"
        "Respond with ONLY a JSON object, no prose:\n"
        '{"chemical_id": "chem...", "quantity_to_use": N, "rationale": "...", "field_id": "f..."}'
    )
    
    messages = [
        SystemMessage(content=system),
        HumanMessage(content="Produce a treatment recommendation."),
    ]
    response = await llm.ainvoke(messages)
    try:
        result = json.loads(response.content)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"LLM did not return valid JSON: {response.content}") from e

    return {
        "recommendation": result,
        **_trace(state, f"generate_recommendation: {result.get('chemical_id')} x {result.get('quantity_to_use')}")
    }


# ----------------------------------------------------------------------
# Node 5: human_approval (HITL gate)
# ----------------------------------------------------------------------

async def human_approval(state: dict, config: RunnableConfig) -> dict:
    """Human-in-the-loop gate.  This node uses ``interrupt_before`` in the compiled graph."""
    # The graph pauses here.  The platform reads the state and presents the recommendation
    # to the human.  The human submits a decision via Command(resume=...).
    # This node just returns the human's decision to the state.
    # In a real run, this node is never "executed" — the graph pauses before it.
    # So we just return an empty update; the human's decision comes from the resume command.
    return {}


def route_after_human_decision(state: dict) -> str:
    """Route after human_approval based on the human's decision."""
    decision = state.get("human_decision", "")
    loop_count = state.get("loop_count", 0)
    
    if decision == "approve":
        return "execute_treatment"
    elif decision == "reject":
        if loop_count < MAX_LOOPS:
            return "replan"
        else:
            return "end_max_loops"
    elif decision == "modify":
        return "generate_recommendation"
    else:
        return "end_max_loops"  # safety net


# ----------------------------------------------------------------------
# Node 6: replan
# ----------------------------------------------------------------------

async def replan(state: dict, config: RunnableConfig) -> dict:
    """Log the rejection, increment loop counter, and route back to generate_recommendation."""
    note = state.get("decision_note", "")
    loop_count = state.get("loop_count", 0)
    
    updates = {
        "rejection_feedback": [note],
        "loop_count": loop_count + 1,
        **_trace(state, f"replan: rejection #{loop_count + 1} - {note}"),
    }
    
    # If this is the 3rd rejection, create a ticket
    if loop_count + 1 >= MAX_LOOPS:
        from state_graph.tools import create_ticket
        try:
            create_ticket(
                config,
                graph_id="graph1",
                run_id=(config.get("configurable") or {}).get("thread_id", "unknown"),
                title=f"Unresolved problem in field {state.get('entities', {}).get('field_id')}",
                description=f"Farmer problem: {state.get('farmer_problem')}\nRejected {MAX_LOOPS} times. Last note: {note}",
                priority="high",
            )
        except Exception:
            pass
    
    return updates


# ----------------------------------------------------------------------
# Node 7: execute_treatment
# ----------------------------------------------------------------------

async def execute_treatment(state: dict, config: RunnableConfig) -> dict:
    """Execute the approved treatment."""
    rec = state["recommendation"]
    
    # Request pesticide application
    treatment_result = await mcp_call(config, "request_pesticide_application", {
        "field_id": rec["field_id"],
        "chemical_id": rec["chemical_id"],
        "worker_id": DEFAULT_APPROVER_WORKER_ID,
    })
    
    # Update inventory
    inventory_update = await mcp_call(config, "update_inventory", {
        "chemical_id": rec["chemical_id"],
        "quantity_change": -rec["quantity_to_use"],
        "reason": f"approved treatment for {rec['field_id']}",
    })
    
    return {
        "treatment_result": treatment_result,
        "inventory_update": inventory_update,
        **_trace(state, f"execute_treatment: applied {rec['chemical_id']} to {rec['field_id']}")
    }


# ----------------------------------------------------------------------
# Node 8: store_outcome
# ----------------------------------------------------------------------

async def store_outcome(state: dict, config: RunnableConfig) -> dict:
    """Persist the outcome in episodic memory.  Trigger consolidation."""
    problem = state.get("farmer_problem", "")
    rec = state.get("recommendation", {})
    severity = state.get("severity", "")
    
    # Store in episodic memory
    try:
        await mcp_call(config, "store_episodic_memory", {
            "session_id": f"graph1_{problem[:50]}",
            "role": "assistant",
            "content": f"Approved {rec.get('chemical_id')} x {rec.get('quantity_to_use')} for {rec.get('field_id')}: {rec.get('rationale')}",
            "source": "graph1_outcome",
        })
    except Exception:
        pass
    
    # Optionally store in semantic memory if high severity or restricted chemical
    try:
        if severity == "high" or str(rec.get("chemical_id", "")).startswith("chem"):
            await mcp_call(config, "store_semantic_memory", {
                "key": f"treatment:{rec.get('field_id')}:{rec.get('chemical_id')}",
                "value": f"Applied {rec.get('quantity_to_use')} {rec.get('chemical_id')} for {problem[:100]}",
                "source": "graph1_outcome",
            })
    except Exception:
        pass
    
    # Always run consolidation
    try:
        await mcp_call(config, "run_consolidation", {"max_age_days": 90})
    except Exception:
        pass
    
    return {
        "episodic_stored": True,
        **_trace(state, "store_outcome: persisted in memory"),
    }


# ----------------------------------------------------------------------
# Node 9: generate_report
# ----------------------------------------------------------------------

async def generate_report(state: dict, config: RunnableConfig) -> dict:
    """Generate a compliance report for this treatment event."""
    rec = state.get("recommendation", {})
    
    report = await mcp_call(config, "generate_compliance_report", {
        "buyer_name": "GreenField AgroWorks",
        "start_date": "2026-01-01",
        "end_date": "2026-12-31",
    })
    
    return {
        "compliance_report": report,
        **_trace(state, "generate_report: compliance report generated"),
    }
