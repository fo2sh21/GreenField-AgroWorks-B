"""
Node implementations for GreenField AgroWorks — Graph 2.

Every node corresponds to a box in state_graph/graph_2_design.png.png.
Graph 1 (state_graph/nodes.py) is untouched — this module is standalone.

Grounding rules (same as Graph 1):
- MCP-touching nodes make REAL MCP calls via config["configurable"]["mcp_client"].
- Reasoning nodes make REAL Mistral calls via agent/mistral_client.py.
- Human decision is NEVER from the LLM — injected async decision_provider.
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

# placeholder via config.get_llm_client() so .env is respected and no key is embedded
from config import get_llm_client

DEFAULT_MAX_LOOPS = 3

# ----------------------------------------------------------------------
# helpers (isolated from nodes.py — duplication is intentional for separation)
# ----------------------------------------------------------------------

def _mcp(config: RunnableConfig) -> object:
    client = (config.get("configurable") or {}).get("mcp_client")
    if client is None:
        raise RuntimeError(
            "No MCPClient provided. Pass it via "
            'config={"configurable": {"mcp_client": client}}.'
        )
    return client


def _llm(config: RunnableConfig):
    """Placeholder via config.get_llm_client() — respects .env, no embedded key."""
    llm = (config.get("configurable") or {}).get("llm_client")
    if llm is not None:
        return llm
    # raises RuntimeError if no LLM configured → callers' fallback heuristics in nodes2.py:152
    return get_llm_client()


def _extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON object found in LLM reply: {text[:300]!r}")
    return json.loads(text[start:end + 1])


async def _chat(llm, system: str, user: str, max_tokens: int = 700) -> str:
    import requests as _requests

    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    delays = [5, 15, 30, 60]
    last_err: Exception | None = None
    for attempt in range(len(delays) + 1):
        try:
            # LangChain client from config.get_llm_client() uses .invoke, MistralClient uses .chat
            if hasattr(llm, "chat") and callable(getattr(llm, "chat")):
                # MistralClient path
                content, _tokens = await asyncio.to_thread(llm.chat, messages, 0.0, max_tokens)
                return content
            # LangChain ChatMistralAI / ChatOpenAI path
            from langchain_core.messages import SystemMessage, HumanMessage

            lc_messages = [SystemMessage(content=system), HumanMessage(content=user)]
            resp = await asyncio.to_thread(llm.invoke, lc_messages)
            # resp.content is str
            if isinstance(resp, str):
                return resp
            return getattr(resp, "content", str(resp))
        except _requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else None
            retryable = status == 429 or (status is not None and status >= 500)
            if retryable and attempt < len(delays):
                last_err = e
                await asyncio.sleep(delays[attempt])
                continue
            raise
    raise last_err  # pragma: no cover


def _fmt_chunks(results: list[dict] | list[str]) -> str:
    if not results:
        return "(nothing retrieved)"
    lines = []
    for r in results:
        if isinstance(r, str):
            lines.append(f"- {r}")
        else:
            text = r.get("text", r.get("payload", str(r)))
            sec = r.get("section", r.get("metadata", {}).get("section", "?"))
            lines.append(f"- [{sec}] {text[:400]}")
    return "\n".join(lines)

# ----------------------------------------------------------------------
# Node: USER PROMPT (entry) — validates input, seeds trace
# ----------------------------------------------------------------------

async def user_prompt_node(state: dict, config: RunnableConfig) -> dict:
    prompt = (state.get("user_prompt") or "").strip()
    if not prompt:
        raise ValueError("user_prompt must not be empty")
    return {"trace": [f"user_prompt: {prompt[:120]!r}"]}


# ----------------------------------------------------------------------
# Node: Planning Agent (LLM) — mirrors nodes.py:planning_agent but for Graph 2
# ----------------------------------------------------------------------
PLANNER_SYSTEM_G2 = (
    "You are the Planning Agent for GreenField AgroWorks. A USER PROMPT was received. "
    "Produce a short ordered plan of checks before any action and identify the single field_id.\n"
    "Respond with ONLY a JSON object, no prose:\n"
    '{"field_id": "f<digit>", "plan": ["step 1", "step 2", ...], '
    '"rag_query": "<keywords to search the chemical safety handbook>"}\n'
    'The rag_query should target compliance knowledge relevant to the prompt '
    "(e.g. re-entry intervals, restricted-use approval, PHI, buffer zones)."
)

async def planning_agent(state: dict, config: RunnableConfig) -> dict:
    prompt = state.get("user_prompt", "")
    try:
        raw = await _chat(_llm(config), PLANNER_SYSTEM_G2, f"USER PROMPT: {prompt}")
        plan = _extract_json(raw)
    except Exception as e:
        # fallback: no LLM key — deterministic extraction so DB test still works
        m = re.search(r"f\s*(\d+)", prompt, re.IGNORECASE)
        field_id = f"f{m.group(1)}" if m else ""
        # Simple heuristic: rag_query = prompt, plan steps inferred from keywords
        steps = []
        low = prompt.lower()
        if "rei" in low or "herbicide" in low:
            steps = ["lookup REI in handbook", "verify restricted status"]
        elif "phi" in low:
            steps = ["lookup PHI", "check harvest date"]
        elif "field" in low or "inventory" in low:
            steps = ["check field status", "check inventory", "cross-check handbook"]
        else:
            steps = ["analyze request", "retrieve knowledge"]
        plan = {"field_id": field_id, "plan": steps, "rag_query": prompt, "_fallback": str(e)[:120]}
    plan.setdefault("plan", [])
    plan.setdefault("rag_query", prompt)
    plan.setdefault("field_id", "")
    m = re.search(r"f\s*(\d+)", str(plan.get("field_id", "")), re.IGNORECASE)
    plan["field_id"] = f"f{m.group(1)}" if m else ""
    return {
        "plan": plan,
        "trace": [
            f"planning_agent: field={plan['field_id'] or '?'} steps={len(plan['plan'])} rag_query={plan['rag_query']!r}",
            f"planning_agent: plan -> {'; '.join(plan['plan'])}",
        ],
    }

# ----------------------------------------------------------------------
# Node: Analyze Request (LLM classifier) — the diamond router in the diagram
# ----------------------------------------------------------------------
ANALYZE_SYSTEM = (
    "You are the Analyze Request router for GreenField AgroWorks. Classify the USER PROMPT + PLAN into exactly one type:\n"
    '- "simple_query" — factual lookup answerable by a single handbook search (e.g. "what is REI for chem X?", "is worker w2 certified?")\n'
    '- "complex_query" — multi-hop / ambiguous / needs cross-referencing or verification (e.g. "compare PHI vs REI for field f1 and advise harvest")\n'
    '- "action_required" — user wants a state-changing action (check status, inventory, request pesticide, update inventory, compliance report)\n'
    "Respond with ONLY a JSON object:\n"
    '{"query_type": "simple_query|complex_query|action_required", "reasoning": "<one sentence why>", "confidence": <0.0-1.0>}'
)

_SIMPLE_KW = ["what is", "what's", "is ", "are ", "tell me", "explain", "define"]
_ACTION_KW = ["check", "request", "apply", "update", "generate", "create", "schedule", "inventory", "field status", "compliance report", "treat", "spray"]

async def analyze_request(state: dict, config: RunnableConfig) -> dict:
    user_prompt = state.get("user_prompt", "")
    plan = state.get("plan", {})
    # Try LLM classifier first; fallback to keyword heuristic if LLM unavailable (no API key in tests)
    try:
        raw = await _chat(_llm(config), ANALYZE_SYSTEM, f"USER PROMPT: {user_prompt}\nPLAN: {json.dumps(plan)}")
        analysis = _extract_json(raw)
    except Exception:
        # deterministic fallback — keeps graph testable without Mistral
        # Priority: action verbs > complex keywords > simple question
        low = user_prompt.lower()
        has_action = any(k in low for k in _ACTION_KW)
        has_complex = any(x in low for x in ["compare", "multi", "cross", "versus", "vs", "ambiguous", "which is better", "advise", "recommendation across"])
        is_question = "?" in user_prompt
        # Do NOT treat plan.field_id alone as action — planner often hallucinates f1 for simple lookups
        if has_action:
            if has_complex:
                analysis = {"query_type": "complex_query", "reasoning": "fallback: complex + action keywords", "confidence": 0.6}
            else:
                analysis = {"query_type": "action_required", "reasoning": "fallback: action keywords", "confidence": 0.7}
        elif has_complex:
            analysis = {"query_type": "complex_query", "reasoning": "fallback: complex keywords", "confidence": 0.6}
        elif is_question and len(user_prompt.split()) < 20:
            analysis = {"query_type": "simple_query", "reasoning": "fallback: factual question", "confidence": 0.6}
        else:
            analysis = {"query_type": "simple_query", "reasoning": "fallback: default simple", "confidence": 0.5}

    qt = str(analysis.get("query_type", "")).strip().lower()
    # normalize variants the LLM might return
    alias = {
        "simple": "simple_query", "simple query": "simple_query",
        "complex": "complex_query", "complex query": "complex_query",
        "action": "action_required", "action required": "action_required",
        "mcp": "action_required", "tool": "action_required",
    }
    qt = alias.get(qt, qt)
    if qt not in ("simple_query", "complex_query", "action_required"):
        qt = "simple_query"
    analysis["query_type"] = qt
    analysis.setdefault("reasoning", "")
    analysis.setdefault("confidence", 0.5)
    return {
        "analysis": analysis,
        "trace": [f"analyze_request: classified as {qt} ({analysis.get('reasoning','')})"],
    }

# ----------------------------------------------------------------------
# Branch: Simple Query -> Standard RAG (Hybrid Search)
# ----------------------------------------------------------------------
async def standard_rag(state: dict, config: RunnableConfig) -> dict:
    query = (state.get("plan") or {}).get("rag_query") or state.get("user_prompt", "")
    result = await _mcp(config).call_tool("search_knowledge_base", {"query": query, "top_k": 3})
    # Keep full dict for compare phase; also trace summary
    n = len(result.get("results", []))
    arch = result.get("architecture_used", "Hybrid Search")
    return {
        "standard_rag_result": result,
        "trace": [f"standard_rag: {arch} for {query!r} returned {n} chunk(s)"],
    }

# ----------------------------------------------------------------------
# Branch: Complex Query -> Agentic RAG (Self-verified)
# ----------------------------------------------------------------------
async def agentic_rag(state: dict, config: RunnableConfig) -> dict:
    query = (state.get("plan") or {}).get("rag_query") or state.get("user_prompt", "")
    try:
        result = await _mcp(config).call_tool("deep_research_knowledge_base", {"query": query, "top_k": 3})
    except Exception as e:
        # fallback to standard RAG if Agentic path has no LLM (smoke tests / no API key)
        try:
            result = await _mcp(config).call_tool("search_knowledge_base", {"query": query, "top_k": 3})
            result["architecture_used"] = f"Agentic RAG (fallback: Standard) — {e}"
        except Exception as e2:
            return {"agentic_rag_result": {"results": [], "error": str(e2), "architecture_used": "Agentic RAG (failed)"}, "trace": [f"agentic_rag: FAILED {e2} (orig {e})"]}
    n = len(result.get("results", []))
    arch = result.get("architecture_used", "Agentic RAG")
    return {
        "agentic_rag_result": result,
        "trace": [f"agentic_rag: {arch} for {query!r} returned {n} chunk(s)"],
    }

# ----------------------------------------------------------------------
# Branch: Action Required -> MCP Agent (field + inventory, optionally RAG for context)
# ----------------------------------------------------------------------
async def mcp_agent(state: dict, config: RunnableConfig) -> dict:
    mcp = _mcp(config)
    plan = state.get("plan") or {}
    field_id = plan.get("field_id")
    query = plan.get("rag_query") or state.get("user_prompt", "")

    field_status: dict = {}
    inventory_payload: dict = {}
    rag_ctx: list = []
    errors: list[str] = []

    # Optional: pull handbook context for grounding (does not change branch type)
    try:
        rag_res = await mcp.call_tool("search_knowledge_base", {"query": query, "top_k": 2})
        rag_ctx = rag_res.get("results", [])
    except Exception as e:
        errors.append(f"rag:{e}")

    if field_id:
        try:
            field_status = await mcp.call_tool("check_field_status", {"field_id": field_id})
        except Exception as e:
            errors.append(f"check_field_status:{e}")
            field_status = {"error": str(e), "field_id": field_id}

    try:
        inventory_payload = await mcp.call_tool("get_inventory", {})
    except Exception as e:
        errors.append(f"get_inventory:{e}")
        inventory_payload = {"inventory": [], "error": str(e)}

    result = {
        "field_status": field_status,
        "inventory": inventory_payload.get("inventory", []),
        "rag_context": rag_ctx,
        "errors": errors,
        "query": query,
    }
    summary = f"field={field_status.get('field_id', field_id or '?')} inv={len(result['inventory'])} rag_ctx={len(rag_ctx)}"
    if errors:
        summary += f" errors={errors}"
    return {
        "mcp_agent_result": result,
        "trace": [f"mcp_agent: {summary}"],
    }

# ----------------------------------------------------------------------
# Node: Compare Results (LLM synthesis)
# ----------------------------------------------------------------------
COMPARE_SYSTEM = (
    "You are Compare Results for GreenField AgroWorks. You received the output of ONE execution branch "
    "(Standard RAG, Agentic RAG, or MCP Agent). Summarize what was retrieved/executed, note grounding, "
    "and flag if the result is insufficient or risky.\n"
    "Respond with ONLY a JSON object:\n"
    '{"summary": "<2-3 sentence synthesis>", "best_path": "<standard_rag|agentic_rag|mcp_agent>", '
    '"quality": "<high|medium|low>", "reasoning": "<why this path fits the request>"}'
)

async def compare_results(state: dict, config: RunnableConfig) -> dict:
    analysis = state.get("analysis", {})
    qtype = analysis.get("query_type", "")
    # Pick whichever branch actually ran
    branch_payload: dict = {}
    best_path = "unknown"
    if state.get("standard_rag_result"):
        branch_payload = state["standard_rag_result"]
        best_path = "standard_rag"
    elif state.get("agentic_rag_result"):
        branch_payload = state["agentic_rag_result"]
        best_path = "agentic_rag"
    elif state.get("mcp_agent_result"):
        branch_payload = state["mcp_agent_result"]
        best_path = "mcp_agent"

    try:
        raw = await _chat(_llm(config), COMPARE_SYSTEM,
                          f"QUERY_TYPE: {qtype}\nANALYSIS: {json.dumps(analysis)}\n"
                          f"BRANCH ({best_path}): {json.dumps(branch_payload)[:3000]}")
        cmp_out = _extract_json(raw)
    except Exception:
        # fallback deterministic
        cmp_out = {
            "summary": f"{best_path} returned {len(str(branch_payload))} chars for {qtype}",
            "best_path": best_path,
            "quality": "medium",
            "reasoning": "fallback: no LLM, using branch that ran",
        }
    # Normalize — keep only expected keys
    clean = {
        "summary": str(cmp_out.get("summary", "")),
        "best_path": str(cmp_out.get("best_path", best_path)),
        "quality": str(cmp_out.get("quality", "medium")),
        "reasoning": str(cmp_out.get("reasoning", "")),
    }
    return {
        "compare_results": clean,
        "trace": [f"compare_results: {best_path} quality={clean['quality']} summary={clean['summary'][:100]!r}"],
    }

# ----------------------------------------------------------------------
# Node: Decision Node (LLM gate) — Best Agent Output vs Need Human?
# ----------------------------------------------------------------------
DECISION_SYSTEM = (
    "You are the Decision Node for GreenField AgroWorks. Given USER PROMPT, ANALYSIS, and COMPARE RESULTS, "
    "decide if the answer can be delivered directly or needs a human agronomist to approve.\n"
    "Rules: needs_human=true if: restricted chemical, pesticide application, inventory write, high-risk, or low quality/complexity.\n"
    "Otherwise needs_human=false.\n"
    "Respond with ONLY a JSON object:\n"
    '{"needs_human": <true|false>, "reasoning": "<one sentence>"}'
)

async def decision_node(state: dict, config: RunnableConfig) -> dict:
    user_prompt = state.get("user_prompt", "")
    analysis = state.get("analysis", {})
    cmp_out = state.get("compare_results", {})
    mcp_res = state.get("mcp_agent_result") or {}
    # Check for restricted chemical hint in inventory/field context
    has_restricted_hint = False
    inv = mcp_res.get("inventory", [])
    # heuristic: if any handling involves write-like verbs, force human
    low = user_prompt.lower()
    write_verbs = ["apply", "request", "pesticide", "spray", "update inventory", "restricted"]

    try:
        raw = await _chat(_llm(config), DECISION_SYSTEM,
                          f"USER PROMPT: {user_prompt}\nANALYSIS: {json.dumps(analysis)}\n"
                          f"COMPARE: {json.dumps(cmp_out)}\nMCP_HINT: {json.dumps(mcp_res)[:1000]}")
        dec = _extract_json(raw)
    except Exception:
        # fallback: action_required or low quality -> needs human
        qtype = analysis.get("query_type", "")
        quality = cmp_out.get("quality", "medium")
        needs = qtype == "action_required" or quality == "low" or any(v in low for v in write_verbs)
        dec = {"needs_human": bool(needs), "reasoning": "fallback: heuristic"}

    # Safety override: any action_required that touched MCP with field/inventory -> human if verb suggests write
    if analysis.get("query_type") == "action_required" and any(v in low for v in ["apply", "request", "pesticide", "update"]):
        dec["needs_human"] = True
        dec["reasoning"] = (dec.get("reasoning", "") + " | override: write action requires human").strip(" |")

    # Normalize to strict shape — ignore any hallucinated extra keys (e.g. summary from a wayward LLM)
    clean = {
        "needs_human": bool(dec.get("needs_human", False)),
        "reasoning": str(dec.get("reasoning", "")),
    }
    return {
        "decision": clean,
        "trace": [f"decision_node: needs_human={clean['needs_human']} ({clean['reasoning']})"],
    }

# ----------------------------------------------------------------------
# Node: Best Agent Output -> Display to User (no HITL)
# ----------------------------------------------------------------------
BEST_OUTPUT_SYSTEM = (
    "You are Best Agent Output for GreenField AgroWorks. Produce the final user-facing answer "
    "using ONLY the provided branch results and compare summary. Be concise (3-5 sentences), "
    "cite grounding (REI/PHI section or field/inventory fact), and do not invent chemicals.\n"
    'Respond with ONLY a JSON object: {"answer": "<final answer>", "grounding": "<source>"}'
)

async def best_agent_output(state: dict, config: RunnableConfig) -> dict:
    branch_payload = state.get("standard_rag_result") or state.get("agentic_rag_result") or state.get("mcp_agent_result") or {}
    cmp_out = state.get("compare_results", {})
    user_prompt = state.get("user_prompt", "")
    try:
        raw = await _chat(_llm(config), BEST_OUTPUT_SYSTEM,
                          f"USER PROMPT: {user_prompt}\nCOMPARE: {json.dumps(cmp_out)}\nBRANCH: {json.dumps(branch_payload)[:3500]}")
        out = _extract_json(raw)
    except Exception:
        # fallback: render branch payload as answer
        results = branch_payload.get("results") or branch_payload.get("inventory") or branch_payload
        out = {"answer": f"Result for '{user_prompt}': {json.dumps(results)[:800]}", "grounding": cmp_out.get("reasoning", "fallback")}
    out.setdefault("answer", "")
    out.setdefault("grounding", "")
    payload = {"answer": out["answer"], "grounding": out["grounding"], "via": cmp_out.get("best_path", "?")}
    return {
        "best_output": out,
        "display_payload": payload,
        "trace": [f"best_agent_output: {out['answer'][:120]!r}"],
    }

async def display_to_user(state: dict, config: RunnableConfig) -> dict:
    payload = state.get("display_payload") or state.get("best_output") or {}
    # enrich with compare/decision for display
    full = {
        "answer": payload.get("answer", ""),
        "grounding": payload.get("grounding", ""),
        "path": state.get("compare_results", {}).get("best_path", "?"),
        "analysis": state.get("analysis", {}),
    }
    return {
        "display_payload": full,
        "trace": [f"display_to_user: delivered via {full['path']}"],
    }

# ----------------------------------------------------------------------
# Node: Human Decision (HITL) — same contract as Graph 1, different context shape
# ----------------------------------------------------------------------
async def cli_decision_provider_g2(context: dict) -> dict:
    from state_graph.display2 import print_decision_panel_g2
    print_decision_panel_g2(context)
    answer = input("  >>> Approve this output? [y/n]: ").strip().lower()
    note = input("  >>> Note (optional): ").strip()
    if answer.startswith("y"):
        return {"decision": "approve", "note": note}
    return {"decision": "reject", "note": note or "rejected without note"}

async def human_decision(state: dict, config: RunnableConfig) -> dict:
    provider = (config.get("configurable") or {}).get("decision_provider")
    provider = provider or cli_decision_provider_g2
    context = {
        "user_prompt": state.get("user_prompt", ""),
        "analysis": state.get("analysis", {}),
        "compare_results": state.get("compare_results", {}),
        "decision": state.get("decision", {}),
        "mcp_agent_result": state.get("mcp_agent_result", {}),
        "standard_rag_result": state.get("standard_rag_result", {}),
        "agentic_rag_result": state.get("agentic_rag_result", {}),
        "loop_count": state.get("loop_count", 0),
    }
    decision = await provider(context)
    verdict = str(decision.get("decision", "reject")).lower()
    if verdict not in ("approve", "reject"):
        raise ValueError(f"decision_provider returned invalid decision: {verdict!r}")
    approved = verdict == "approve"
    return {
        "human_decision": verdict,
        "decision_note": decision.get("note", ""),
        "approved": approved,
        "trace": [f"human_decision: {verdict.upper()} (note: {decision.get('note','') or '-'})"],
    }

# ----------------------------------------------------------------------
# Terminal Displays
# ----------------------------------------------------------------------
async def display_output(state: dict, config: RunnableConfig) -> dict:
    # approved path — deliver the best output with approval note
    best = state.get("best_output") or {}
    # if best_output wasn't generated (action path had no best_output yet), synthesize one
    if not best:
        branch = state.get("mcp_agent_result") or state.get("standard_rag_result") or state.get("agentic_rag_result") or {}
        best = {"answer": json.dumps(branch)[:1000], "grounding": state.get("compare_results", {}).get("reasoning", "")}
    payload = {
        "answer": best.get("answer", ""),
        "grounding": best.get("grounding", ""),
        "approved": True,
        "note": state.get("decision_note", ""),
        "path": state.get("compare_results", {}).get("best_path", "?"),
    }
    return {"display_payload": payload, "trace": [f"display_output: APPROVED via {payload['path']}"]}

async def display_warning(state: dict, config: RunnableConfig) -> dict:
    payload = {
        "answer": "",
        "warning": f"Request rejected: {state.get('decision_note', 'no reason given')}",
        "approved": False,
        "path": state.get("compare_results", {}).get("best_path", "?"),
    }
    return {"display_payload": payload, "trace": [f"display_warning: REJECTED ({payload['warning'][:80]})"]}

# ----------------------------------------------------------------------
# Routers (conditional edges) — pure functions for graph wiring
# ----------------------------------------------------------------------
def route_after_analyze(state: dict) -> str:
    qt = (state.get("analysis") or {}).get("query_type", "simple_query")
    if qt == "complex_query":
        return "agentic_rag"
    if qt == "action_required":
        return "mcp_agent"
    return "standard_rag"

def route_after_decision(state: dict) -> str:
    needs = (state.get("decision") or {}).get("needs_human", False)
    return "human_decision" if needs else "best_agent_output"

def route_after_human_decision(state: dict) -> str:
    return "display_output" if state.get("human_decision") == "approve" else "display_warning"
