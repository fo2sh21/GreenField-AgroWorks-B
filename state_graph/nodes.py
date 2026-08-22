"""
Node implementations for the GreenField AgroWorks state graph.

Every node corresponds to one box in state_graph/graph_1_design.png.jpg.

Grounding rules (mirrors the repo's existing agent conventions):
- Nodes touching farm data make REAL MCP calls via the shared MCPClient
  (passed through LangGraph ``config["configurable"]["mcp_client"]``).
- Reasoning nodes make REAL Mistral calls via agent/mistral_client.py.
- The human decision is NEVER produced by the model -- it comes from an
  injected async ``decision_provider`` callable (CLI input by default).
"""

import asyncio
import json
import os
import re
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from langchain_core.runnables import RunnableConfig

from agent.mistral_client import MistralClient
from state_graph.state import initial_state  # noqa: F401  (re-exported convenience)

DEFAULT_MAX_LOOPS = 3
DEFAULT_APPROVER_WORKER_ID = "w2"  # seed data: Sara Ali, Certified Agronomist


# ----------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------

def _mcp(config: RunnableConfig) -> object:
    client = (config.get("configurable") or {}).get("mcp_client")
    if client is None:
        raise RuntimeError(
            "No MCPClient provided. Pass it via "
            'config={"configurable": {"mcp_client": client}}.'
        )
    return client


def _llm(config: RunnableConfig) -> MistralClient:
    llm = (config.get("configurable") or {}).get("llm_client")
    if llm is not None:
        return llm
    return MistralClient()


def _max_loops(config: RunnableConfig) -> int:
    return int((config.get("configurable") or {}).get("max_loops", DEFAULT_MAX_LOOPS))


def _extract_json(text: str) -> dict:
    """Best-effort JSON extraction from an LLM reply (tolerates code fences)."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON object found in LLM reply: {text[:200]!r}")
    return json.loads(text[start:end + 1])


async def _chat(llm: MistralClient, system: str, user: str, max_tokens: int = 600) -> str:
    import requests as _requests

    messages = [{"role": "system", "content": system},
                {"role": "user", "content": user}]
    # Free-tier rate limits (429) are routine -- back off and retry.
    delays = [5, 15, 30, 60]
    last_err: Exception | None = None
    for attempt in range(len(delays) + 1):
        try:
            content, _tokens = await asyncio.to_thread(
                llm.chat, messages, 0.0, max_tokens,
            )
            return content
        except _requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else None
            retryable = status == 429 or (status is not None and status >= 500)
            if retryable and attempt < len(delays):
                last_err = e
                await asyncio.sleep(delays[attempt])
                continue
            raise
    raise last_err  # pragma: no cover


def _fmt_rag(chunks: list[str]) -> str:
    return "\n".join(f"- {c}" for c in chunks) if chunks else "(nothing retrieved)"


# ----------------------------------------------------------------------
# Node 1 — Farmer reports problem (entry point)
# ----------------------------------------------------------------------

async def report_problem(state: dict, config: RunnableConfig) -> dict:
    problem = state["farmer_problem"].strip()
    if not problem:
        raise ValueError("farmer_problem must not be empty")
    updates = {
        "loop_count": 0,
        "trace": [f"report_problem: farmer reported {problem!r}"],
    }
    feedback = state.get("rejection_feedback") or []
    if feedback:
        # Re-entry after a reject loop: keep accumulated feedback, log resume.
        updates["trace"] = [
            f"report_problem: resuming with {len(feedback)} prior rejection(s)"
        ]
    return updates


# ----------------------------------------------------------------------
# Node 2 — Planning Agent (real Mistral call)
# ----------------------------------------------------------------------

PLANNER_SYSTEM = (
    "You are the planning agent for GreenField AgroWorks. A farmer reported a "
    "field problem. Produce a short ordered plan of the checks required before "
    "any chemical treatment, and pick the single field_id involved.\n"
    "Respond with ONLY a JSON object, no prose:\n"
    '{"field_id": "f<digit>", "plan": ["step 1", "step 2", ...], '
    '"rag_query": "<keywords to search the chemical safety handbook>"}\n'
    'The rag_query should target compliance knowledge relevant to the problem '
    '(e.g. re-entry intervals, restricted-use approval rules, pre-harvest intervals).'
)


async def planning_agent(state: dict, config: RunnableConfig) -> dict:
    problem = state["farmer_problem"]
    feedback = state.get("rejection_feedback") or []
    loop = state.get("loop_count", 0)

    user_prompt = f"Farmer report: {problem}"
    if feedback:
        user_prompt += (
            "\n\nA previous recommendation was REJECTED by the human decision maker."
            "\nRejection reasons (address every one of them):"
            + "".join(f"\n- {f}" for f in feedback)
            + "\nProduce a revised plan and rag_query that avoids these objections."
        )

    raw = await _chat(_llm(config), PLANNER_SYSTEM, user_prompt)
    plan = _extract_json(raw)
    plan.setdefault("plan", [])
    plan.setdefault("rag_query", problem)
    plan.setdefault("field_id", "")
    # Normalize to the strict "f<digit>" contract of check_field_status
    match = re.search(r"f\s*(\d+)", str(plan.get("field_id", "")), re.IGNORECASE)
    plan["field_id"] = f"f{match.group(1)}" if match else ""

    trace = [
        f"planning_agent: loop {loop} planned {len(plan['plan'])} step(s); "
        f"field={plan['field_id'] or '?'}; rag_query={plan['rag_query']!r}",
        f"planning_agent: plan -> {'; '.join(plan['plan'])}",
    ]
    if feedback:
        trace.insert(1, f"planning_agent: revising after rejections {feedback}")
    return {"plan": plan, "trace": trace}


# ----------------------------------------------------------------------
# Node 3 — RAG -> Agricultural knowledge (real MCP call)
# ----------------------------------------------------------------------

async def rag_knowledge(state: dict, config: RunnableConfig) -> dict:
    query = (state.get("plan") or {}).get("rag_query") or state["farmer_problem"]
    result = await _mcp(config).call_tool(
        "search_knowledge_base", {"query": query, "top_k": 3}
    )
    chunks = [f"[{r.get('section', '?')}] {r.get('text', '')}".strip()
              for r in result.get("results", [])]
    arch = result.get("architecture_used", "?")
    return {
        "rag_knowledge": chunks,
        "trace": [f"rag_knowledge: {arch} for {query!r} returned {len(chunks)} chunk(s)"],
    }


# ----------------------------------------------------------------------
# Node 4 — MCP -> Check crop history (real MCP call)
# ----------------------------------------------------------------------

async def check_crop_history(state: dict, config: RunnableConfig) -> dict:
    field_id = (state.get("plan") or {}).get("field_id")
    if not field_id:
        raise ValueError("Planning Agent did not produce a field_id")
    history = await _mcp(config).call_tool("check_field_status", {"field_id": field_id})
    return {
        "crop_history": history,
        "trace": [
            f"check_crop_history: {field_id} crop={history.get('crop')} "
            f"stage={history.get('crop_stage')} last_treatment="
            f"{history.get('last_treatment_date')} "
            f"(chem={history.get('last_treatment_chemical_id')})"
        ],
    }


# ----------------------------------------------------------------------
# Node 5 — MCP -> Check available treatment (real MCP call)
# ----------------------------------------------------------------------

async def check_available_treatments(state: dict, config: RunnableConfig) -> dict:
    inventory = await _mcp(config).call_tool("get_inventory", {})
    treatments = inventory.get("inventory", [])
    summary = ", ".join(
        f"{t['chemical_id']}:{t['quantity_on_hand']}{t['unit']}" for t in treatments
    )
    return {
        "available_treatments": treatments,
        "trace": [f"check_available_treatments: stock on hand -> {summary}"],
    }


# ----------------------------------------------------------------------
# Node 6 — AI generates recommendation (real Mistral call, grounded)
# ----------------------------------------------------------------------

RECOMMENDER_SYSTEM = (
    "You are an agronomy advisor for GreenField AgroWorks. Using ONLY the "
    "provided field status, inventory, and safety-handbook excerpts, recommend "
    "a treatment for the farmer's problem.\n"
    "Rules:\n"
    "- chemical_id MUST be one of the chemicals listed in INVENTORY.\n"
    "- quantity_to_use must be >= 1 and within the available stock of that chemical.\n"
    "- Respect handbook constraints (re-entry intervals, restricted-use approval).\n"
    "Respond with ONLY a JSON object, no prose:\n"
    '{"recommendation": "<2-4 sentence actionable recommendation>", '
    '"chemical_id": "chem<digit>", "quantity_to_use": <integer>, '
    '"grounding": "<which handbook rule / field fact drove this choice>"}'
)


async def generate_recommendation(state: dict, config: RunnableConfig) -> dict:
    problem = state["farmer_problem"]
    crop = state.get("crop_history") or {}
    treatments = state.get("available_treatments") or []
    rag = state.get("rag_knowledge") or []

    user_prompt = (
        f"FARMER PROBLEM: {problem}\n\n"
        f"FIELD STATUS:\n{json.dumps(crop, indent=2)}\n\n"
        f"INVENTORY (the only chemicals you may pick from):\n"
        f"{json.dumps(treatments, indent=2)}\n\n"
        f"SAFETY HANDBOOK EXCERPTS:\n{_fmt_rag(rag)}"
    )

    raw = await _chat(_llm(config), RECOMMENDER_SYSTEM, user_prompt)
    rec = _extract_json(raw)

    valid_ids = {t["chemical_id"] for t in treatments}
    stock_by_id = {t["chemical_id"]: t["quantity_on_hand"] for t in treatments}
    chem = rec.get("chemical_id", "")
    if chem not in valid_ids:
        fallback = treatments[0]["chemical_id"]
        rec["chemical_id"] = fallback
        rec["recommendation"] += (
            f" (Note: model suggested unavailable chemical {chem!r}; "
            f"corrected to in-stock {fallback}.)"
        )
        chem = fallback
    try:
        qty = max(1, min(int(rec.get("quantity_to_use", 1)), stock_by_id[chem]))
    except (TypeError, ValueError):
        qty = 1
    rec["quantity_to_use"] = qty

    return {
        "recommendation": rec,
        "trace": [
            f"generate_recommendation: {rec['recommendation']}",
            f"generate_recommendation: grounded on {rec.get('grounding', '')}",
            f"generate_recommendation: chose {chem} qty={qty}",
        ],
    }


# ----------------------------------------------------------------------
# Node 7 — Human Decision (real HITL gate, never the LLM)
# ----------------------------------------------------------------------

async def cli_decision_provider(context: dict) -> dict:
    """Interactive default. Blocks on terminal input."""
    from state_graph.display import print_decision_panel

    print_decision_panel(context)
    answer = input("  >>> Approve this recommendation? [y/n]: ").strip().lower()
    note = input("  >>> Note (optional): ").strip()
    if answer.startswith("y"):
        return {"decision": "approve", "note": note}
    return {"decision": "reject", "note": note or "rejected without note"}


async def human_decision(state: dict, config: RunnableConfig) -> dict:
    provider = (config.get("configurable") or {}).get("decision_provider")
    provider = provider or cli_decision_provider

    context = {
        "recommendation": state.get("recommendation", {}),
        "crop_history": state.get("crop_history", {}),
        "available_treatments": state.get("available_treatments", []),
        "rag_knowledge": state.get("rag_knowledge", []),
        "loop_count": state.get("loop_count", 0),
    }
    decision = await provider(context)
    verdict = str(decision.get("decision", "reject")).lower()
    if verdict not in ("approve", "reject"):
        raise ValueError(f"decision_provider returned invalid decision: {verdict!r}")

    return {
        "human_decision": verdict,
        "decision_note": decision.get("note", ""),
        "trace": [
            f"human_decision: {verdict.upper()} (note: {decision.get('note', '') or '-'})",
        ],
    }


# ----------------------------------------------------------------------
# Node 8a — Approve branch: Update Inventory (real MCP write)
# ----------------------------------------------------------------------

async def update_inventory(state: dict, config: RunnableConfig) -> dict:
    mcp = _mcp(config)
    approver = (config.get("configurable") or {}).get(
        "approver_worker_id", DEFAULT_APPROVER_WORKER_ID
    )
    rec = state["recommendation"]

    # The write tool is certified-applicator-only; authenticate the session
    # as the approving certified worker before calling it (role flip fires
    # notifications/tools/list_changed server-side).
    auth = await mcp.call_tool("authenticate", {"worker_id": approver})
    role = auth.get("role")

    delta = -int(rec["quantity_to_use"])
    result = await mcp.call_tool("update_inventory", {
        "chemical_id": rec["chemical_id"],
        "quantity_delta": delta,
        "worker_id": approver,
        "reason": f"approved application for: {state['farmer_problem'][:80]}",
    })

    return {
        "inventory_update": result,
        "trace": [
            f"update_inventory: authenticated worker {approver} as {role}",
            f"update_inventory: {result['message']}",
        ],
    }


# ----------------------------------------------------------------------
# Node 8b — Reject branch: Request another solution (loops back)
# ----------------------------------------------------------------------

async def request_another_solution(state: dict, config: RunnableConfig) -> dict:
    loop = state.get("loop_count", 0) + 1
    note = state.get("decision_note") or "no reason given"
    rec = state.get("recommendation") or {}
    return {
        "loop_count": loop,
        "rejection_feedback": [
            f"round {loop}: rejected {rec.get('chemical_id', '?')} because: {note}"
        ],
        "recommendation": {},   # force a fresh recommendation next loop
        "human_decision": "",   # reset for the next gate
        "decision_note": "",
        "trace": [
            f"request_another_solution: loop {loop}/{_max_loops(config)}; "
            f"asking Planning Agent for another solution ({note!r})",
        ],
    }


# ----------------------------------------------------------------------
# Routers (conditional edges)
# ----------------------------------------------------------------------

def route_after_human_decision(state: dict) -> str:
    return "update_inventory" if state["human_decision"] == "approve" \
        else "request_another_solution"


def route_after_retry(state: dict, config: RunnableConfig) -> str:
    """Stop instead of looping forever once the retry budget is exhausted."""
    if state.get("loop_count", 0) >= _max_loops(config):
        return "end_max_loops"
    return "planning_agent"
