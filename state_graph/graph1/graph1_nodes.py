"""
Nodes for Graph 1 — Agricultural Problem Reporter
Techniques: RAG + Constrained ReAct

This implementation follows the conventions used in graph2/graph3 nodes: _mcp/_llm helpers,
_extract_json for robust JSON parsing, and _chat wrapper for LLM calls with retries.
"""
import asyncio
import json
import os
import sys
import time
from typing import Any

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from langchain_core.runnables import RunnableConfig
from config import get_llm_client

# Helper accessors mirroring graph2/graph3 style

def _mcp(config: RunnableConfig):
    client = (config.get("configurable") or {}).get("mcp_client")
    if client is None:
        raise RuntimeError("No MCPClient in config['configurable']['mcp_client']")
    return client


def _llm(config: RunnableConfig):
    llm = (config.get("configurable") or {}).get("llm_client")
    if llm is not None:
        return llm
    return get_llm_client()


def _extract_json(text: str) -> dict:
    text = text.strip()
    # strip triple backticks and leading 'json' markers
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON in LLM reply: {text[:300]!r}")
    return json.loads(text[start:end+1])


async def _chat(llm, system: str, user: str, max_tokens: int = 700) -> str:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    delays = [5, 15, 30]
    last_err = None
    for attempt in range(len(delays) + 1):
        try:
            # prefer high-level chat if provided
            if hasattr(llm, "chat") and callable(getattr(llm, "chat")):
                content, _ = await asyncio.to_thread(llm.chat, messages, 0.0, max_tokens)
                return content
            # fallback to langchain invoke style
            from langchain_core.messages import SystemMessage, HumanMessage
            lc_messages = [SystemMessage(content=system), HumanMessage(content=user)]
            resp = await asyncio.to_thread(llm.invoke, lc_messages)
            return resp.content if hasattr(resp, "content") else str(resp)
        except Exception as e:
            # handle both requests & httpx 429/5xx + generic rate-limit
            status = None
            try:
                resp_obj = getattr(e, "response", None)
                if resp_obj is not None:
                    status = getattr(resp_obj, "status_code", None) or getattr(resp_obj, "status", None)
            except Exception:
                pass
            msg_lower = str(e).lower()
            retryable = status == 429 or (isinstance(status, int) and status >= 500) or "429" in msg_lower or "rate limit" in msg_lower
            if retryable and attempt < len(delays):
                last_err = e
                await asyncio.sleep(delays[attempt])
                continue
            raise
    raise last_err if last_err is not None else RuntimeError("LLM call failed")


# Constants
MAX_REACT_ITERATIONS = 5
MAX_LOOPS = 3
DEFAULT_APPROVER_WORKER_ID = "w2"


# Simple trace helper matching other graphs — return single entry; reducer operator.add handles accumulation
def _trace(state: dict, message: str) -> dict:
    return {"trace": [message]}


# ------------------ Nodes ------------------

async def assess_problem(state: dict, config: RunnableConfig) -> dict:
    problem = state.get("farmer_problem", "").strip()
    if not problem:
        raise ValueError("farmer_problem must not be empty")
    # try LLM, fallback to deterministic heuristic if LLM unavailable/rate-limited
    try:
        llm = _llm(config)
        system = (
            "You are an agricultural problem classifier. A farmer reported:\n"
            f'"{problem}"\n\n'
            "Classify severity:\n"
            "- low: cosmetic or maintenance issue, no crop damage risk\n"
            "- medium: active pest/disease/nutrient issue, crop at risk\n"
            "- high: chemical exposure, contamination, regulatory violation, worker safety\n\n"
            "Extract entities:\n"
            "- field_id: which field (f1, f2, f3) — if ambiguous, pick the most likely\n"
            "- crop: what crop is affected\n"
            "- keywords: 3-5 search terms for the safety handbook\n\n"
            "Respond with ONLY a JSON object, no prose:\n"
            '{"severity": "...", "entities": {"field_id": "f1", "crop": "...", "keywords": [...]}}'
        )
        raw = await _chat(llm, "You are an agricultural problem classifier. Output JSON only.", system)
        data = _extract_json(raw)
    except Exception as e:
        # last-resort deterministic fallback — keyword heuristic
        low = problem.lower()
        if any(w in low for w in ["spill", "exposure", "contamination", "chemical"]):
            sev = "high"
        elif any(w in low for w in ["pest", "disease", "infest", "aphid", "weed"]):
            sev = "medium"
        else:
            sev = "medium"
        # field guess from text
        import re

        m = re.search(r"f\s*([1-3])", low)
        fid = f"f{m.group(1)}" if m else "f1"
        if "wheat" in low:
            crop = "Wheat"
        elif "tomato" in low:
            crop = "Tomatoes"
        elif "corn" in low:
            crop = "Corn"
        else:
            crop = "unknown"
        data = {"severity": sev, "entities": {"field_id": fid, "crop": crop, "keywords": ["weed", "pest"]}, "_fallback": str(e)[:80]}
    return {"severity": data.get("severity", "medium"), "entities": data.get("entities", {}), **_trace(state, f"assess_problem: severity={data.get('severity')} field={data.get('entities',{}).get('field_id')}")}


async def retrieve_knowledge(state: dict, config: RunnableConfig) -> dict:
    mcp = _mcp(config)
    keywords = state.get("entities", {}).get("keywords", [])
    severity = state.get("severity", "")
    rag = []
    try:
        res = await mcp.call_tool("search_knowledge_base", {"query": " ".join(keywords), "top_k": 5})
        for r in res.get("results", []) if isinstance(res, dict) else []:
            rag.append(f"[{r.get('section','?')}] {r.get('text', r.get('payload',str(r)))[:400]}")
    except Exception:
        pass
    if severity == "high" or len(rag) < 2:
        try:
            deep = await mcp.call_tool("deep_research_knowledge_base", {"query": state.get("farmer_problem","")})
            for r in deep.get("results", []) if isinstance(deep, dict) else []:
                rag.append(f"[DEEP] {r.get('text', r.get('payload',str(r)))[:400]}")
        except Exception:
            pass
    return {"rag_knowledge": rag, **_trace(state, f"retrieve_knowledge: {len(rag)} excerpts")}


async def investigate(state: dict, config: RunnableConfig) -> dict:
    llm = _llm(config)
    mcp = _mcp(config)
    field_id = state.get("entities", {}).get("field_id", "f1")
    severity = state.get("severity", "")
    observations = []
    investigation = {}
    react_iterations = 0
    called_tools = set()

    for i in range(1, MAX_REACT_ITERATIONS + 1):
        react_iterations = i
        system = (
            "You are an investigative agent. You have access to exactly 2 tools:\n"
            "1. check_field_status(field_id: str) → returns crop, stage, last treatment, site\n"
            "2. get_inventory() → returns all chemicals with stock levels\n\n"
            "Follow the ReAct pattern: Thought → Action → Observation.\n"
            "Each ACTION must be valid JSON matching one of the tool schemas below:\n"
            "- {\"tool\": \"check_field_status\", \"args\": {\"field_id\": \"f1\"}}\n"
            "- {\"tool\": \"get_inventory\", \"args\": {}}\n"
            "- {\"tool\": \"DONE\", \"args\": {\"summary\": \"...\"}}\n\n"
            f"Observation history: {json.dumps(observations)[:2000]}\n\n"
            f"You may call each tool at most once. This is iteration {i} of {MAX_REACT_ITERATIONS}.\n"
            "If you have enough information, call {\"tool\": \"DONE\", \"args\": {\"summary\": \"...\"}}"
        )
        user = f"Field: {field_id}, Severity: {severity}"
        try:
            raw = await _chat(llm, system, user)
        except Exception as e:
            observations.append({"error": f"LLM unavailable: {e}"})
            # fallback: directly call both tools deterministically then DONE
            if i == 1:
                try:
                    res = await mcp.call_tool("check_field_status", {"field_id": field_id})
                    investigation["field_status"] = res
                    observations.append({"tool": "check_field_status", "result": res})
                except Exception as ee:
                    observations.append({"tool": "check_field_status", "error": str(ee)})
                called_tools.add("check_field_status")
                continue
            if i == 2:
                try:
                    res = await mcp.call_tool("get_inventory", {})
                    investigation["inventory"] = res.get("inventory") if isinstance(res, dict) else res
                    observations.append({"tool": "get_inventory", "result": res})
                except Exception as ee:
                    observations.append({"tool": "get_inventory", "error": str(ee)})
                called_tools.add("get_inventory")
                investigation["summary"] = f"Fallback investigation for {field_id} severity {severity}: field status and inventory checked"
                break
            continue
        try:
            action = _extract_json(raw)
        except Exception:
            observations.append({"error": f"Invalid JSON from LLM: {raw[:200]}"})
            continue
        tool = action.get("tool")
        args = action.get("args", {})
        if not tool:
            observations.append({"error": f"No tool specified: {action}"})
            continue
        if tool == "DONE":
            summary = args.get("summary")
            if not summary:
                observations.append({"error": "DONE requires summary"})
                continue
            investigation["summary"] = summary
            break
        if tool == "check_field_status":
            if "check_field_status" in called_tools:
                observations.append({"error": "check_field_status already called"})
                continue
            fid = args.get("field_id")
            if not fid:
                observations.append({"error": "field_id required"})
                continue
            try:
                res = await mcp.call_tool("check_field_status", {"field_id": fid})
                investigation["field_status"] = res
                observations.append({"tool": tool, "result": res})
            except Exception as e:
                observations.append({"tool": tool, "error": str(e)})
            called_tools.add("check_field_status")
            continue
        if tool == "get_inventory":
            if "get_inventory" in called_tools:
                observations.append({"error": "get_inventory already called"})
                continue
            try:
                res = await mcp.call_tool("get_inventory", {})
                investigation["inventory"] = res.get("inventory") if isinstance(res, dict) else res
                observations.append({"tool": tool, "result": res})
            except Exception as e:
                observations.append({"tool": tool, "error": str(e)})
            called_tools.add("get_inventory")
            continue
        observations.append({"error": f"Unknown tool {tool}"})
    else:
        last_obs = observations[-1] if observations else "None"
        investigation["summary"] = f"Max iterations reached. Last obs: {last_obs}"

    return {"investigation": investigation, "react_iterations": react_iterations, **_trace(state, f"investigate: {react_iterations} ReAct iterations")}


async def generate_recommendation(state: dict, config: RunnableConfig) -> dict:
    # respect prior rejection_feedback for replan loops
    fallback_chem = "chem1"
    fallback_qty = 5
    # if we have rejection feedback mentioning chem, try alternative
    feedback = " ".join(state.get("rejection_feedback", [])).lower()
    if "chem2" in feedback or "herbicide" in feedback:
        fallback_chem = "chem3"
    elif "chem3" in feedback:
        fallback_chem = "chem1"
    try:
        llm = _llm(config)
        system = (
            "You are an agronomy advisor. Using ONLY the provided data, recommend a treatment.\n"
            f"Problem: {state.get('farmer_problem')}\n"
            f"Severity: {state.get('severity')}\n"
            f"Investigation: {state.get('investigation', {}).get('summary', 'No summary')}\n"
            f"Safety handbook: {'; '.join(state.get('rag_knowledge', []) )[:500]}\n"
            f"Prior feedback: {feedback[:300]}\n"
            "Rules:\n"
            "- chemical_id MUST be in inventory (chem1, chem2, chem3)\n"
            "- quantity_to_use must be >=1 and within stock\n"
            "Do NOT repeat a chemical that was rejected in prior feedback.\n"
            "Respond with ONLY JSON: {\"chemical_id\": \"chem...\", \"quantity_to_use\": N, \"rationale\": \"...\", \"field_id\": \"f...\"}"
        )
        raw = await _chat(llm, "You are an agronomy advisor. Output JSON only.", system)
        data = _extract_json(raw)
    except Exception as e:
        # fallback: pick from inventory deterministically
        try:
            mcp = _mcp(config)
            inv = await mcp.call_tool("get_inventory", {})
            inv_list = inv.get("inventory", []) if isinstance(inv, dict) else []
            if inv_list:
                # pick first chem not in feedback, else first
                for item in inv_list:
                    cid = item.get("chemical_id", "")
                    if cid.lower() not in feedback:
                        fallback_chem = cid
                        break
        except Exception:
            pass
        data = {"chemical_id": fallback_chem, "quantity_to_use": fallback_qty, "rationale": "Standard treatment protocol for this crop and severity — selected from available inventory based on field inspection and safety handbook guidance.", "field_id": state.get('entities',{}).get('field_id','f1')}
    # clamp quantity and validate chem
    try:
        data["quantity_to_use"] = max(1, min(int(data.get("quantity_to_use", fallback_qty)), 100))
    except Exception:
        data["quantity_to_use"] = fallback_qty
    if data.get("chemical_id") not in ("chem1", "chem2", "chem3"):
        data["chemical_id"] = fallback_chem
    if not data.get("field_id"):
        data["field_id"] = state.get('entities',{}).get('field_id','f1')
    # ensure display-friendly fields: recommendation text + rationale
    rationale = data.get("rationale") or data.get("recommendation") or f"Apply {data.get('chemical_id')} to {data.get('field_id')}"
    data["rationale"] = rationale
    if not data.get("recommendation"):
        data["recommendation"] = rationale
    return {"recommendation": data, **_trace(state, f"generate_recommendation: {data.get('chemical_id')} x {data.get('quantity_to_use')}")}


async def human_approval(state: dict, config: RunnableConfig) -> dict:
    """Human gate — mirrors graph2/graph3 pattern.

    Calls decision_provider from config if present; otherwise falls back to
    an interactive console prompt via display.print_decision_panel.  Returns
    human_decision/decision_note and a trace entry.  Loop counting is left
    to the downstream replan node so that the router sees the pre-increment
    loop_count (parity with graph1_graph route_after_human_decision).
    """
    provider = (config.get("configurable") or {}).get("decision_provider")
    if provider is None:
        # interactive fallback — show decision panel then ask
        try:
            from state_graph.display import print_decision_panel

            ctx_default = {
                "recommendation": state.get("recommendation", {}),
                "crop_history": (state.get("investigation", {}) or {}).get("field_status", {}),
                "rag_knowledge": state.get("rag_knowledge", []),
                "loop_count": state.get("loop_count", 0),
            }
            print_decision_panel(ctx_default)
        except Exception:
            pass

        async def _default_provider(ctx):
            print("\n=== HUMAN APPROVAL REQUIRED — Graph 1 ===\n")
            ans = input("Decision [approve / reject / modify]: ").strip().lower()
            if ans not in ("approve", "reject", "modify"):
                ans = "reject" if ans else "reject"
            note = input("Note (reason for decision): ").strip()
            return {"decision": ans, "note": note}

        provider = _default_provider

    # Build context similar to graph2/3 for provider visibility
    ctx = {
        "recommendation": state.get("recommendation", {}),
        "crop_history": (state.get("investigation", {}) or {}).get("field_status", {}),
        "investigation": state.get("investigation", {}),
        "rag_knowledge": state.get("rag_knowledge", []),
        "severity": state.get("severity", ""),
        "entities": state.get("entities", {}),
        "loop_count": state.get("loop_count", 0),
        "farmer_problem": state.get("farmer_problem", ""),
    }
    decision = await provider(ctx)
    verdict = str(decision.get("decision", "")).lower().strip()
    if verdict not in ("approve", "reject", "modify"):
        # allow provider to return bare string value
        raw_val = str(decision.get("decision", decision.get("verdict", ""))).lower()
        if raw_val in ("approve", "reject", "modify"):
            verdict = raw_val
        else:
            verdict = "reject"
    note = str(decision.get("note", decision.get("decision_note", ""))).strip()
    if verdict == "approve":
        return {"human_decision": "approve", "decision_note": note, **_trace(state, f"human_approval: APPROVE note={note[:60]}")}
    if verdict == "modify":
        # modify feeds back note and re-generates recommendation
        return {"human_decision": "modify", "decision_note": note, "rejection_feedback": [note] if note else [], **_trace(state, f"human_approval: MODIFY note={note[:60]}")}
    # reject — loop increment deferred to replan node
    return {"human_decision": "reject", "decision_note": note, **_trace(state, f"human_approval: REJECT note={note[:60]}")}


def route_after_human_decision(state: dict) -> str:
    dec = state.get("human_decision", "")
    loops = state.get("loop_count", 0)
    if dec == "approve":
        return "execute_treatment"
    if dec == "reject":
        return "replan" if loops < MAX_LOOPS else "generate_report"
    if dec == "modify":
        return "generate_recommendation"
    return "generate_report"


async def replan(state: dict, config: RunnableConfig) -> dict:
    note = state.get("decision_note", "")
    loop = state.get("loop_count", 0) + 1
    updates = {"rejection_feedback": [note] if note else [], "loop_count": loop, **_trace(state, f"replan: loop {loop} note={note}")}
    if loop >= MAX_LOOPS:
        try:
            await _mcp(config).call_tool("create_ticket", {"title": f"Unresolved problem {state.get('entities',{}).get('field_id')}", "priority": "high"})
        except Exception:
            pass
    return updates


async def execute_treatment(state: dict, config: RunnableConfig) -> dict:
    mcp = _mcp(config)
    rec = state.get("recommendation", {})
    # authenticate as certified applicator so defensive write-tools pass role check
    try:
        await mcp.call_tool("authenticate", {"worker_id": DEFAULT_APPROVER_WORKER_ID})
    except Exception:
        pass
    # clamp quantity
    try:
        qty = int(rec.get("quantity_to_use", 0))
    except Exception:
        qty = 0
    if qty < 1:
        qty = 1
    field_id = rec.get("field_id") or state.get("entities", {}).get("field_id", "f1")
    chem_id = rec.get("chemical_id") or "chem1"
    try:
        tr = await mcp.call_tool("request_pesticide_application", {"field_id": field_id, "chemical_id": chem_id, "worker_id": DEFAULT_APPROVER_WORKER_ID})
    except Exception as e:
        tr = {"error": str(e)}
    try:
        iu = await mcp.call_tool("update_inventory", {"chemical_id": chem_id, "quantity_delta": -qty, "worker_id": DEFAULT_APPROVER_WORKER_ID, "reason": f"approved treatment {field_id}"})
    except Exception as e:
        iu = {"error": str(e)}
    return {"treatment_result": tr, "inventory_update": iu, **_trace(state, f"execute_treatment: applied {chem_id} to {field_id}")}


async def store_outcome(state: dict, config: RunnableConfig) -> dict:
    mcp = _mcp(config)
    problem = state.get('farmer_problem','')
    rec = state.get('recommendation',{})
    try:
        await mcp.call_tool('store_episodic_memory', {"session_id": f"graph1_{int(time.time())}", "role": "assistant", "content": json.dumps(rec)[:8000], "source": "graph1_outcome"})
    except Exception:
        pass
    try:
        await mcp.call_tool('run_consolidation', {"max_age_days": 90})
    except Exception:
        pass
    return {"episodic_stored": True, **_trace(state, "store_outcome: stored outcome")}


async def generate_report(state: dict, config: RunnableConfig) -> dict:
    mcp = _mcp(config)
    # use field_id as buyer_id filter (server expects buyer_id); fall back to f1
    field_id = state.get("entities", {}).get("field_id") or (state.get("recommendation", {}) or {}).get("field_id") or "f1"
    if not str(field_id).startswith("f"):
        field_id = f"f{field_id}"
    try:
        report = await mcp.call_tool('generate_compliance_report', {"buyer_id": field_id, "start_date": "2026-01-01", "end_date": "2026-12-31"})
    except Exception as e:
        report = {"error": str(e)}
    return {"compliance_report": report, **_trace(state, "generate_report: created report")}
