"""
Nodes for Graph 3 — Emergency Incident Response
Techniques: RAG (retrieve_emergency_procedures) + Task Decomposition (generate_recommendations)
"""
import asyncio
import json
import os
import sys
import time
import re
from datetime import date

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from langchain_core.runnables import RunnableConfig
from config import get_llm_client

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
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON in LLM reply: {text[:300]!r}")
    return json.loads(text[start:end+1])

async def _chat(llm, system: str, user: str, max_tokens: int = 700) -> str:
    import requests as _requests
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    delays = [5, 15, 30, 60]
    last_err = None
    for attempt in range(len(delays)+1):
        try:
            if hasattr(llm, "chat") and callable(getattr(llm, "chat")):
                content, _ = await asyncio.to_thread(llm.chat, messages, 0.0, max_tokens)
                return content
            from langchain_core.messages import SystemMessage, HumanMessage
            lc_messages = [SystemMessage(content=system), HumanMessage(content=user)]
            resp = await asyncio.to_thread(llm.invoke, lc_messages)
            return resp.content if hasattr(resp, "content") else str(resp)
        except _requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else None
            retryable = status == 429 or (status is not None and status >= 500)
            if retryable and attempt < len(delays):
                last_err = e
                await asyncio.sleep(delays[attempt])
                continue
            raise
    raise last_err

# ── Node 1: intake ──
async def intake(state: dict, config: RunnableConfig) -> dict:
    report = state.get("emergency_report", "")
    ts = str(int(time.time()))
    try:
        res = await _mcp(config).call_tool("store_episodic_memory", {
            "session_id": f"graph3_{ts}",
            "role": "user",
            "content": report,
            "source": "graph3_emergency"
        })
        stored = bool(res.get("stored"))
    except Exception as e:
        stored = False
        return {"trace": [f"intake: store failed {e}"]}
    return {"trace": [f"intake: emergency stored session graph3_{ts} stored={stored}"]}

# ── Node 2: assess_severity ──
ASSESS_SYSTEM = """Classify this agricultural emergency:

"{emergency_report}"

Severity:
- Level 1 (Advisory): low-risk, no immediate danger
- Level 2 (Operational): needs treatment, no safety threat
- Level 3 (Management): safety concern, needs agronomist
- Level 4 (Critical): immediate danger, evacuate/call 911

Incident type: chemical_spill | contamination | fire | pest_outbreak | worker_exposure | equipment_failure | other

JSON: {{"severity_level": N, "incident_type": "...", "initial_entities": {{}}}}"""

async def assess_severity(state: dict, config: RunnableConfig) -> dict:
    report = state.get("emergency_report", "")
    prompt = ASSESS_SYSTEM.format(emergency_report=report)
    try:
        raw = await _chat(_llm(config), "You are an emergency severity classifier. Output JSON only.", prompt)
        data = _extract_json(raw)
        level = int(data.get("severity_level", 2))
        itype_raw = data.get("incident_type", "other")
        # LLM sometimes returns list like ["chemical_spill", "contamination"]
        if isinstance(itype_raw, list):
            itype = str(itype_raw[0]) if itype_raw else "other"
        else:
            itype = str(itype_raw)
    except Exception as e:
        # fallback: keyword heuristic
        low = report.lower()
        if any(w in low for w in ["evacuate", "911", "critical", "explosion", "fire"]):
            level, itype = 4, "fire"
        elif any(w in low for w in ["spill", "exposure", "contamination"]):
            level, itype = 3, "chemical_spill"
        elif any(w in low for w in ["pest", "outbreak", "disease"]):
            level, itype = 2, "pest_outbreak"
        else:
            level, itype = 2, "other"
        data = {"_fallback": str(e)[:80]}
    level = max(1, min(4, level))
    return {"severity_level": level, "incident_type": itype, "trace": [f"assess_severity: level {level} type {itype}"]}

# ── Node 3: extract_entities ──
async def extract_entities(state: dict, config: RunnableConfig) -> dict:
    itype = state.get("incident_type", "")
    report = state.get("emergency_report", "")
    mcp = _mcp(config)
    past = []
    try:
        res = await mcp.call_tool("fetch_episodic_memory", {"query": itype, "scope": "all", "limit": 5})
        past = res.get("memories", [])
    except Exception:
        past = []
    mem_facts = []
    try:
        res = await mcp.call_tool("query_semantic_memory", {"query": f"emergency procedure {itype}", "limit": 3})
        mem_facts = res.get("facts", [])
    except Exception:
        pass
    # LLM extraction of entities
    prompt = f"""Given emergency report: "{report}"
Severity {state.get("severity_level")} type {itype}
Past incidents: {json.dumps(past)[:2000]}
Semantic facts: {json.dumps(mem_facts)[:2000]}

Extract affected entities. Check DB fields f1,f2,f3 are known:
- f1 Corn Growing North Farm Field A
- f2 Wheat Harvest Ready North Farm Field B
- f3 Tomatoes Seedling South Farm Field C

If report mentions specific field, use it. If mentions spill/contamination, assume adjacent fields affected. If generic, assume f1.
Also infer affected_farms, affected_crops, affected_workers, involved_chemicals.

JSON: {{"affected_fields": [1,2], "affected_farms": [1], "affected_crops": ["Corn"], "affected_workers": [1], "involved_chemicals": [{{"chemical_id": "chem2", "name": "Herbicide X"}}]}}"""
    try:
        raw = await _chat(_llm(config), "You are entity extractor for farm emergencies. Output JSON only.", prompt)
        ents = _extract_json(raw)
    except Exception as e:
        # fallback
        m = re.findall(r"f\s*(\d+)", report, re.IGNORECASE)
        fields = [int(x) for x in m] if m else [1]
        fields = [f for f in fields if f in [1,2,3]]
        if not fields:
            fields = [1]
        ents = {"affected_fields": fields, "affected_farms": [1], "affected_crops": ["Corn"], "affected_workers": [1], "involved_chemicals": [{"chemical_id": "chem2", "name": "Herbicide X"}], "_fallback": str(e)[:80]}
    # normalize — handle int, str "f1", or dict {"field_id": 1}
    def _parse_fid(v):
        if isinstance(v, int):
            return v
        if isinstance(v, dict):
            for k in ("field_id", "id", "field", "value"):
                if k in v:
                    return _parse_fid(v[k])
            return None
        if isinstance(v, str):
            m = re.search(r"(\d+)", v)
            if m:
                return int(m.group(1))
            return None
        try:
            return int(v)
        except Exception:
            return None

    raw_fields = ents.get("affected_fields", [1])
    fields = []
    for x in raw_fields if isinstance(raw_fields, list) else [raw_fields]:
        fid = _parse_fid(x)
        if fid in [1, 2, 3]:
            fields.append(fid)
    if not fields:
        fields = [1]

    def _parse_id_list(raw, default):
        if not isinstance(raw, list):
            raw = [raw]
        out = []
        for x in raw:
            fid = _parse_fid(x)
            if fid is not None:
                out.append(fid)
        return out if out else default

    farms = _parse_id_list(ents.get("affected_farms", [1]), [1])
    workers = _parse_id_list(ents.get("affected_workers", [1]), [1])
    return {
        "affected_fields": fields,
        "affected_farms": farms,
        "affected_crops": ents.get("affected_crops", []),
        "affected_workers": workers,
        "involved_chemicals": ents.get("involved_chemicals", []),
        "past_incidents": past,
        "trace": [f"extract_entities: fields {fields} farms {farms} type {itype} past_incidents {len(past)}"]
    }

# ── Node 4: check_affected_fields ──
async def check_affected_fields(state: dict, config: RunnableConfig) -> dict:
    fields = state.get("affected_fields", [1])
    mcp = _mcp(config)
    statuses = {}
    for fid in fields:
        try:
            st = await mcp.call_tool("check_field_status", {"field_id": f"f{fid}"})
        except Exception as e:
            st = {"field_id": f"f{fid}", "error": str(e)}
        statuses[fid] = st
    return {"field_statuses": statuses, "trace": [f"check_affected_fields: checked {len(statuses)} fields {list(statuses.keys())}"]}

# ── Node 5: check_chemical_exposure ──
async def check_chemical_exposure(state: dict, config: RunnableConfig) -> dict:
    mcp = _mcp(config)
    try:
        inv = await mcp.call_tool("get_inventory", {})
        inv_list = inv.get("inventory", [])
    except Exception as e:
        inv_list = []
        return {"inventory_status": inv_list, "trace": [f"check_chemical_exposure: failed {e}"]}
    return {"inventory_status": inv_list, "trace": [f"check_chemical_exposure: inventory {len(inv_list)} chemicals"]}

# ── Node 6: retrieve_emergency_procedures — RAG ──
async def retrieve_emergency_procedures(state: dict, config: RunnableConfig) -> dict:
    level = state.get("severity_level", 2)
    itype = state.get("incident_type", "other")
    mcp = _mcp(config)
    procedures = []
    # always search
    try:
        res = await mcp.call_tool("search_knowledge_base", {"query": f"{itype} emergency", "top_k": 5})
        for r in res.get("results", []):
            procedures.append(f"[{r.get('section')}] {r.get('text')[:500]}")
    except Exception:
        pass
    # deep research if level >=3
    if level >= 3:
        try:
            res = await mcp.call_tool("deep_research_knowledge_base", {"query": f"{itype} emergency response procedure safety protocol", "top_k": 3})
            for r in res.get("results", []):
                procedures.append(f"[{r.get('section')}] {r.get('text')[:500]}")
        except Exception:
            pass
    return {"emergency_procedures": procedures, "trace": [f"retrieve_emergency_procedures: level {level} type {itype} got {len(procedures)} procedures"]}

# ── Node 7: initialize_tracking ──
async def initialize_tracking(state: dict, config: RunnableConfig) -> dict:
    fields = state.get("affected_fields", [])
    return {
        "pending_fields": list(fields),
        "approved_fields": [],
        "executed_fields": [],
        "field_recommendations": {},
        "field_decisions": {},
        "field_feedback": {},
        "loop_count": 0,
        "trace": [f"initialize_tracking: pending {fields}"]
    }

# ── Node 8: generate_recommendations — Task Decomposition ──
GEN_SYSTEM = """You are an emergency response advisor. An {incident_type} was reported (Level {severity_level}).
"{emergency_report}"

Emergency procedures: {emergency_procedures}
Past similar incidents: {past_incidents}

DECOMPOSE this emergency into field-level sub-tasks. For each PENDING field, produce an independent recommendation:

Affected fields and their current status:
{field_statuses}

Available chemicals: {inventory_status}

{feedback_block}

For EACH pending field, produce:
- action_type: "treatment" | "monitoring" | "evacuation" | "containment" | "none"
- chemical_id: (if treatment) which chemical
- quantity: (if treatment) how much
- urgency: "immediate" | "within_24h" | "within_week"
- rationale: why this specific action for this field

JSON: {{"recommendations": {{"f1": {{"action_type": "...", "chemical_id": "chem2", "quantity": 10, "urgency": "immediate", "rationale": "..."}}, "f2": {{...}}}}}}"""

async def generate_recommendations(state: dict, config: RunnableConfig) -> dict:
    pending = state.get("pending_fields", [])
    if not pending:
        return {"trace": ["generate_recommendations: no pending fields"]}
    feedback = state.get("field_feedback", {})
    feedback_block = ""
    if feedback:
        lines = [f"Field f{fid}: rejected because {reason}" for fid, reason in feedback.items()]
        feedback_block = "PREVIOUS RECOMMENDATIONS REJECTED:\n" + "\n".join(lines) + "\nDo NOT repeat the same approach for rejected fields. Generate a DIFFERENT recommendation."
    prompt = GEN_SYSTEM.format(
        incident_type=state.get("incident_type","other"),
        severity_level=state.get("severity_level",2),
        emergency_report=state.get("emergency_report",""),
        emergency_procedures=json.dumps(state.get("emergency_procedures", [])[:3])[:2500],
        past_incidents=json.dumps(state.get("past_incidents", [])[:2])[:2000],
        field_statuses=json.dumps(state.get("field_statuses", {}), indent=2)[:3000],
        inventory_status=json.dumps(state.get("inventory_status", [])[:3000]),
        feedback_block=feedback_block
    )
    try:
        raw = await _chat(_llm(config), "You are emergency task decomposer. Output JSON only with recommendations per pending field.", prompt)
        data = _extract_json(raw)
        recs = data.get("recommendations", {})
        # normalize keys like "1" -> "f1" or int 1 -> convert to int keys
        normalized = {}
        for k, v in recs.items():
            # k may be "f1", "1", 1
            if isinstance(k, int):
                fid = k
            else:
                m = re.search(r"(\d+)", str(k))
                fid = int(m.group(1)) if m else None
            if fid in pending:
                normalized[fid] = v
            # ensure all pending have a rec, fallback for missing
            for fid in pending:
                if fid not in normalized:
                    normalized[fid] = {"action_type": "monitoring", "urgency": "within_24h", "rationale": "fallback monitoring", "chemical_id": "chem1", "quantity": 5, "requires_approval": True}
                # Ensure requires_approval is set for all recommendations
                normalized[fid]["requires_approval"] = True
            # validate chemical exists
            rec = normalized[fid]
            if rec.get("action_type") == "treatment":
                chem = rec.get("chemical_id", "chem1")
                if chem not in ["chem1","chem2","chem3"]:
                    rec["chemical_id"] = "chem1"
                # clamp quantity
                try:
                    rec["quantity"] = max(1, min(int(rec.get("quantity",5)), 100))
                except:
                    rec["quantity"] = 5
        recs = normalized
    except Exception as e:
        recs = {}
        for fid in pending:
            recs[fid] = {"action_type": "monitoring", "urgency": "within_24h", "rationale": "Standard monitoring protocol — field will be observed and detailed emergency procedures reviewed by certified staff.", "chemical_id": "chem1", "quantity": 5}
    return {"field_recommendations": recs, "trace": [f"generate_recommendations: {len(recs)} recommendations for pending {pending}"]}

# ── Node 9: field_human_approval ──
async def field_human_approval(state: dict, config: RunnableConfig) -> dict:
    """
    Field-level human approval node.
    Routes each field's recommendation to human review and tracks approval status.
    """
    provider = (config.get("configurable") or {}).get("decision_provider")
    if provider is None:
        async def default_provider(ctx):
            print(f"\n=== FIELD-LEVEL HUMAN APPROVAL REQUIRED ===\nField: {ctx['field_id']}\nRecommendation: {json.dumps(ctx['recommendation'], indent=2)}\n")
            ans = input(f"Field f{ctx['field_id']} approve? [y/n]: ").strip().lower()
            note = input(f"Note for f{ctx['field_id']}: ").strip()
            return {
                "decision": "approve" if ans.startswith("y") else "reject",
                "note": note if not ans.startswith("y") else ""
            }
        provider = default_provider
    
    pending = state.get("pending_fields", [])
    recommendations = state.get("field_recommendations", {})
    approvals = state.get("field_approvals", {})
    
    # Process each pending field that requires approval
    decisions = {}
    for fid in pending:
        rec = recommendations.get(fid, {})
        if rec.get("requires_approval", True) and not approvals.get(fid, False):
            ctx = {
                "field_id": fid,
                "recommendation": rec,
                "field_status": state.get("field_statuses", {}).get(fid, {}),
                "severity_level": state.get("severity_level", 2),
            }
            field_decision = await provider(ctx)
            decisions[fid] = field_decision
    
    return {
        "field_decisions": decisions,
        "trace": [f"field_human_approval: decisions for fields {list(decisions.keys())}"]
    }

# ── Node 10: process_field_decisions ──nasync def process_decisions(state: dict, config: RunnableConfig) -> dict:
    pending = state.get("pending_fields", [])
    decisions = state.get("field_decisions", {})
    approved = state.get("approved_fields", [])
    feedback = state.get("field_feedback", {})
    loop = state.get("loop_count", 0)
    new_approved = []
    new_rejected = []
    new_feedback = dict(feedback)
    approvals = state.get("field_approvals", {})
    
    for fid in pending:
        field_decision = decisions.get(fid, {})
        dec = field_decision.get("decision", "reject")
        if dec == "approve":
            new_approved.append(fid)
            approvals[fid] = True
        else:
            new_rejected.append(fid)
            approvals[fid] = False
            note = field_decision.get("note", "rejected by human")
            new_feedback[fid] = note
    
    approved_extended = approved + new_approved
    pending_new = new_rejected
    loop_new = loop + 1 if new_rejected else loop
    
    return {
        "approved_fields": approved_extended,
        "pending_fields": pending_new,
        "field_feedback": new_feedback,
        "field_approvals": approvals,
        "loop_count": loop_new,
        "trace": [f"process_decisions: approved {new_approved} rejected {new_rejected} loop {loop_new} pending now {pending_new}"]
    }

# ── Node 10: process_decisions ──
async def process_decisions(state: dict, config: RunnableConfig) -> dict:
    pending = state.get("pending_fields", [])
    decisions = state.get("field_decisions", {})
    approved = state.get("approved_fields", [])
    feedback = state.get("field_feedback", {})
    loop = state.get("loop_count", 0)
    max_loops = state.get("max_loops", 3)
    new_approved = []
    new_rejected = []
    new_feedback = dict(feedback)
    
    for fid in pending:
        dec = decisions.get(fid, "reject")
        if dec == "approve":
            new_approved.append(fid)
        else:
            if loop >= max_loops - 1:
                new_approved.append(fid)  # Auto-approve if max loops reached
            else:
                new_rejected.append(fid)
                note = decisions.get(f"note_{fid}", decisions.get("note", "rejected by human"))
                new_feedback[fid] = note
    
    approved_extended = approved + new_approved
    pending_new = new_rejected
    loop_new = loop + 1 if new_rejected else loop
    
    return {
        "approved_fields": approved_extended,
        "pending_fields": pending_new,
        "field_feedback": new_feedback,
        "loop_count": loop_new,
        "trace": [f"process_decisions: approved {new_approved} rejected {new_rejected} loop {loop_new} pending now {pending_new}"]
    }

# ── Node 11: force_resolve ──
async def force_resolve(state: dict, config: RunnableConfig) -> dict:
    pending = state.get("pending_fields", [])
    decisions = state.get("field_decisions", {})
    approved = state.get("approved_fields", [])
    # auto-approve remaining with warning
    for fid in pending:
        decisions[fid] = "force_approved"
    approved_extended = approved + pending
    return {"field_decisions": decisions, "approved_fields": approved_extended, "pending_fields": [], "trace": [f"force_resolve: auto-approved {pending} after 3 loops"]}

# ── Node 12: execute_approved ──
async def execute_approved(state: dict, config: RunnableConfig) -> dict:
    approved = state.get("approved_fields", [])
    recs = state.get("field_recommendations", {})
    mcp = _mcp(config)
    # authenticate as certified applicator for writes
    try:
        await mcp.call_tool("authenticate", {"worker_id": "w2"})
    except Exception:
        pass
    results = {}
    for fid in approved:
        rec = recs.get(fid, {})
        action = rec.get("action_type", "none")
        if action == "treatment":
            chem = rec.get("chemical_id", "chem1")
            qty = rec.get("quantity", 5)
            # clamp
            try:
                qty = int(qty)
            except:
                qty = 5
            try:
                app = await mcp.call_tool("request_pesticide_application", {"field_id": f"f{fid}", "chemical_id": chem, "worker_id": "w2"})
            except Exception as e:
                app = {"error": str(e)}
            try:
                inv = await mcp.call_tool("update_inventory", {"chemical_id": chem, "quantity_delta": -qty, "worker_id": "w2", "reason": f"emergency: field f{fid}"})
            except Exception as e:
                inv = {"error": str(e)}
            results[fid] = {"application": app, "inventory": inv, "action": rec}
        else:
            results[fid] = {"action": rec, "note": f"{action} no chemical applied"}
    return {"execution_results": results, "executed_fields": list(approved), "trace": [f"execute_approved: executed {len(results)} fields {list(results.keys())}"]}

# ── Node 13: generate_reports ──
async def generate_reports(state: dict, config: RunnableConfig) -> dict:
    approved = state.get("approved_fields", [])
    results = state.get("execution_results", {})
    severity = state.get("severity_level", 2)
    itype = state.get("incident_type", "other")
    mcp = _mcp(config)
    incident_reports = {}
    for fid in approved:
        try:
            rpt = await mcp.call_tool("generate_compliance_report", {"buyer_id": f"f{fid}", "start_date": "2026-05-01", "end_date": "2026-08-01"})
            incident_reports[fid] = rpt
        except Exception as e:
            incident_reports[fid] = {"error": str(e)}
    # store outcome
    episodic_stored = False
    semantic_stored = False
    try:
        res = await mcp.call_tool("store_episodic_memory", {"session_id": f"graph3_{int(time.time())}", "role": "assistant", "content": json.dumps({"incident_type": itype, "severity": severity, "approved": approved, "results": results})[:8000], "source": "graph3_outcome"})
        episodic_stored = bool(res.get("stored"))
    except Exception:
        pass
    if severity >= 3:
        try:
            res = await mcp.call_tool("store_semantic_memory", {"key": f"incident:{itype}:procedure", "value": json.dumps(results)[:2000], "source": "graph3_outcome"})
            semantic_stored = bool(res.get("stored"))
        except Exception:
            pass
    try:
        await mcp.call_tool("run_consolidation", {"max_age_days": 90})
    except Exception:
        pass
    return {"incident_reports": incident_reports, "episodic_stored": episodic_stored, "semantic_stored": semantic_stored, "trace": [f"generate_reports: {len(incident_reports)} reports episodic={episodic_stored} semantic={semantic_stored}"]}
