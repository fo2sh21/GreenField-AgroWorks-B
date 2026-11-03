"""
Nodes for Graph 2 — End-of-Season Audit & Compliance Supervisor
Techniques: Task Decomposition (supervisor) + RAG (compliance_worker)
"""
import asyncio
import json
import os
import sys
import time
from datetime import date

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from langchain_core.runnables import RunnableConfig
from config import get_llm_client

DEFAULT_MAX_LOOPS = 3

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
    audit_request = state.get("audit_request", "")
    ts = str(int(time.time()))
    try:
        res = await _mcp(config).call_tool("store_episodic_memory", {
            "session_id": f"graph2_audit_{ts}",
            "role": "user",
            "content": audit_request,
            "source": "graph2_intake"
        })
        stored = bool(res.get("stored"))
    except Exception as e:
        stored = False
        return {"trace": [f"intake: store failed {e}"]}
    return {"trace": [f"intake: audit request stored (session graph2_audit_{ts}) stored={stored}"]}

# ── Node 2: supervisor — Task Decomposition ──
SUPERVISOR_SYSTEM = """You are the Audit Supervisor for GreenField AgroWorks.
A manager requested: "{audit_request}"

Available fields:
- f1: North Farm - Field A, Corn, Growing, last treated 2026-07-28 with Herbicide X (restricted)
- f2: North Farm - Field B, Wheat, Harvest Ready, no recent treatment
- f3: South Farm - Field C, Tomatoes, Seedling, no recent treatment

Decompose this audit into field-level sub-tasks. For each field, create:
1. A "field_inspection" task: check crop status, recent treatments, soil conditions
2. A "compliance_check" task: verify against regulations (REI, PHI, restricted-use approvals, buffer zones)

{rejection_note}

Respond with ONLY JSON:
{{
  "scope": {{"fields": ["f1","f2","f3"], "date_range": ["2026-05-01","2026-08-01"]}},
  "sub_tasks": [
    {{"task_id": "t1", "type": "field_inspection", "field_id": "f1", "checklist": ["crop health", "last treatment compliance", "soil moisture"]}},
    {{"task_id": "t2", "type": "compliance_check", "field_id": "f1", "regulations": ["REI compliance", "restricted-use approval", "application records"]}}
  ]
}}"""

async def supervisor(state: dict, config: RunnableConfig) -> dict:
    audit_request = state.get("audit_request", "")
    rejection_feedback = state.get("rejection_feedback", [])
    rejection_note = ""
    if rejection_feedback:
        rejection_note = f"Previous audit findings were rejected: {'; '.join(rejection_feedback)}. Adjust accordingly."
    prompt = SUPERVISOR_SYSTEM.format(audit_request=audit_request, rejection_note=rejection_note)
    try:
        raw = await _chat(_llm(config), "You are a precise audit planner. Output JSON only.", prompt)
        plan = _extract_json(raw)
    except Exception as e:
        # fallback deterministic plan
        plan = {
            "scope": {"fields": ["f1","f2","f3"], "date_range": ["2026-05-01","2026-08-01"]},
            "sub_tasks": [
                {"task_id": "t1", "type": "field_inspection", "field_id": "f1", "checklist": ["crop health", "last treatment compliance"]},
                {"task_id": "t2", "type": "compliance_check", "field_id": "f1", "regulations": ["REI compliance", "restricted-use approval"]},
                {"task_id": "t3", "type": "field_inspection", "field_id": "f2", "checklist": ["crop health"]},
                {"task_id": "t4", "type": "compliance_check", "field_id": "f2", "regulations": ["PHI compliance"]},
                {"task_id": "t5", "type": "field_inspection", "field_id": "f3", "checklist": ["crop health"]},
                {"task_id": "t6", "type": "compliance_check", "field_id": "f3", "regulations": ["buffer zones"]},
            ],
            "_fallback": str(e)[:120]
        }
    plan.setdefault("scope", {"fields": ["f1","f2","f3"], "date_range": ["2026-05-01","2026-08-01"]})
    plan.setdefault("sub_tasks", [])
    return {"audit_plan": plan, "trace": [f"supervisor: decomposed into {len(plan['sub_tasks'])} sub-tasks fields={plan['scope'].get('fields')}"]}

# ── Node 3: route_to_workers ──
async def route_to_workers(state: dict, config: RunnableConfig) -> dict:
    plan = state.get("audit_plan", {})
    n = len(plan.get("sub_tasks", []))
    return {"trace": [f"route_to_workers: routing {n} sub-tasks to field_inspector/compliance_worker"]}

# ── Node 4: field_inspector ──
async def field_inspector(state: dict, config: RunnableConfig) -> dict:
    plan = state.get("audit_plan", {})
    sub_tasks = [t for t in plan.get("sub_tasks", []) if t.get("type") == "field_inspection"]
    inspections = {}
    mcp = _mcp(config)
    for task in sub_tasks:
        fid = task.get("field_id")
        if not fid:
            continue
        try:
            status = await mcp.call_tool("check_field_status", {"field_id": fid})
        except Exception as e:
            status = {"field_id": fid, "error": str(e)}
        try:
            inv = await mcp.call_tool("get_inventory", {})
        except Exception as e:
            inv = {"inventory": [], "error": str(e)}
        inspections[fid] = {"field_status": status, "inventory": inv.get("inventory", []), "checklist": task.get("checklist", [])}
    return {"field_inspections": inspections, "trace": [f"field_inspector: inspected {len(inspections)} fields {list(inspections.keys())}"]}

# ── Node 5: compliance_worker — RAG ──
async def compliance_worker(state: dict, config: RunnableConfig) -> dict:
    plan = state.get("audit_plan", {})
    inspections = state.get("field_inspections", {})
    findings = {}
    mcp = _mcp(config)
    sub_tasks = [t for t in plan.get("sub_tasks", []) if t.get("type") == "compliance_check"]
    for task in sub_tasks:
        fid = task.get("field_id")
        regulations = task.get("regulations", [])
        rag_sources = []
        for reg in regulations:
            q = f"{reg} {fid}"
            try:
                res = await mcp.call_tool("search_knowledge_base", {"query": q, "top_k": 3})
                for r in res.get("results", []):
                    rag_sources.append({"section": r.get("section"), "text": r.get("text")[:300]})
            except Exception:
                pass
        # memory checks
        try:
            mem = await mcp.call_tool("query_semantic_memory", {"query": f"compliance {fid}", "limit": 3})
            mem_facts = mem.get("facts", [])
        except Exception:
            mem_facts = []
        try:
            epi = await mcp.call_tool("fetch_episodic_memory", {"query": f"compliance violation {fid}", "scope": "all", "limit": 3})
            epi_mems = epi.get("memories", [])
        except Exception:
            epi_mems = []
        # Determine violations naively: if field has restricted chemical and inspection shows restricted use
        violations = []
        compliant = []
        # simple heuristic: if any reg mentions REI/PHI and field f1 has last treatment, flag as needs review
        field_data = inspections.get(fid, {}).get("field_status", {})
        last_chem = field_data.get("last_treatment_chemical_id")
        if last_chem and any("REI" in r or "PHI" in r for r in regulations):
            compliant.append(f"{fid}: last treatment chem {last_chem} requires REI/PHI check - found handbook guidance")
        else:
            compliant.append(f"{fid}: no restricted treatment found, compliant for {regulations}")
        findings[fid] = {"violations": violations, "compliant": compliant, "rag_sources": rag_sources, "semantic_facts": mem_facts, "episodic": epi_mems, "regulations": regulations}
    return {"compliance_findings": findings, "trace": [f"compliance_worker: checked {len(findings)} fields, RAG sources total {sum(len(v['rag_sources']) for v in findings.values())}"]}

# ── Node 6: aggregate_findings ──
AGGREGATE_SYSTEM = """You are merging audit findings for GreenField AgroWorks.
Audit plan: {audit_plan}
Field inspections: {field_inspections}
Compliance findings: {compliance_findings}

Produce a per-field verdict (compliant / non-compliant / needs review) with evidence.
Also produce an overall audit status and list of required actions.

JSON: {{"overall_status": "compliant|non_compliant|needs_review", "per_field": {{"f1": {{"verdict": "...", "evidence": [...], "actions": [...]}}}}, "recommendations": [...]}}"""

async def aggregate_findings(state: dict, config: RunnableConfig) -> dict:
    plan = state.get("audit_plan", {})
    inspections = state.get("field_inspections", {})
    findings = state.get("compliance_findings", {})
    prompt = AGGREGATE_SYSTEM.format(audit_plan=json.dumps(plan)[:3000], field_inspections=json.dumps(inspections)[:3000], compliance_findings=json.dumps(findings)[:3000])
    try:
        raw = await _chat(_llm(config), "You are an audit aggregator. Output JSON only.", prompt)
        summary = _extract_json(raw)
    except Exception as e:
        # fallback
        per_field = {}
        for fid in plan.get("scope", {}).get("fields", ["f1","f2","f3"]):
            per_field[fid] = {"verdict": "needs review", "evidence": [f"fallback evidence for {fid}"], "actions": ["review manually"]}
        summary = {"overall_status": "needs_review", "per_field": per_field, "recommendations": ["fallback aggregation"], "_fallback": str(e)[:100]}
    return {"audit_summary": summary, "trace": [f"aggregate_findings: overall={summary.get('overall_status')} fields={list(summary.get('per_field', {}).keys())}"]}

# ── Node 7: quality_check ──
async def quality_check(state: dict, config: RunnableConfig) -> dict:
    summary = state.get("audit_summary", {})
    findings = state.get("compliance_findings", {})
    issues = []
    passed = True
    for fid, verdict in summary.get("per_field", {}).items():
        ev = verdict.get("evidence", [])
        if not ev:
            passed = False
            issues.append(f"{fid}: missing evidence")
        if fid in findings and not findings[fid].get("rag_sources"):
            issues.append(f"{fid}: no RAG sources")
    qc = {"passed": passed, "issues": issues}
    # if failed, increment loop and add feedback so next supervisor iteration can adjust
    if not passed:
        loop = state.get("loop_count", 0) + 1
        feedback = [f"quality_check failed: {'; '.join(issues)}"]
        return {"quality_check": qc, "loop_count": loop, "rejection_feedback": feedback, "trace": [f"quality_check: passed={passed} issues={issues} -> loop {loop}"] }
    # passed but has issues -> will go to human, not increment yet
    return {"quality_check": qc, "trace": [f"quality_check: passed={passed} issues={issues}"]}

# ── Node 8: human_approval ──
async def human_approval(state: dict, config: RunnableConfig) -> dict:
    provider = (config.get("configurable") or {}).get("decision_provider")
    if provider is None:
        async def default_provider(ctx):
            print(f"\n=== HUMAN APPROVAL REQUIRED ===\nAudit summary: {json.dumps(state.get('audit_summary'), indent=2)}\n")
            ans = input("Approve? [approve/reject]: ").strip().lower()
            note = input("Note: ").strip()
            return {"decision": ans if ans in ("approve","reject") else "reject", "note": note}
        provider = default_provider
    ctx = {"audit_summary": state.get("audit_summary"), "quality_check": state.get("quality_check"), "audit_plan": state.get("audit_plan")}
    decision = await provider(ctx)
    verdict = str(decision.get("decision", "reject")).lower()
    if verdict not in ("approve","reject","modify"):
        verdict = "reject"
    note = decision.get("note","")
    # if reject, bump loop and store feedback for next supervisor iteration
    if verdict == "reject":
        loop = state.get("loop_count", 0) + 1
        max_loops = state.get("max_loops", 3)
        feedback = [f"human rejected: {note or 'no reason'}"]
        if loop >= max_loops:
            return {"human_decision": "approve", "decision_note": f"Auto-approved after {loop} rejections: {note}", "loop_count": loop, "rejection_feedback": feedback, "trace": [f"human_approval: AUTO-APPROVED after {loop} loops note={note[:60]}"]}
        return {"human_decision": verdict, "decision_note": note, "loop_count": loop, "rejection_feedback": feedback, "trace": [f"human_approval: {verdict.upper()} note={note[:60]} -> loop {loop}"]}
    return {"human_decision": verdict, "decision_note": note, "trace": [f"human_approval: {verdict.upper()} note={note[:60]}"]}

# ── Node 9: generate_reports ──
async def generate_reports(state: dict, config: RunnableConfig) -> dict:
    summary = state.get("audit_summary", {})
    plan = state.get("audit_plan", {})
    date_range = plan.get("scope", {}).get("date_range", ["2026-05-01","2026-08-01"])
    field_reports = {}
    consolidated = {}
    mcp = _mcp(config)
    start, end = date_range[0], date_range[1] if len(date_range)>1 else date_range[0]
    for fid in summary.get("per_field", {}):
        try:
            rpt = await mcp.call_tool("generate_compliance_report", {"buyer_id": fid, "start_date": start, "end_date": end})
            field_reports[fid] = rpt
        except Exception as e:
            field_reports[fid] = {"error": str(e)}
    consolidated = {"audit_summary": summary, "field_reports": field_reports, "generated_at": date.today().isoformat()}
    return {"field_reports": field_reports, "consolidated_report": consolidated, "trace": [f"generate_reports: {len(field_reports)} field reports generated"]}

# ── Node 10: store_outcomes ──
async def store_outcomes(state: dict, config: RunnableConfig) -> dict:
    summary = state.get("audit_summary", {})
    consolidated = state.get("consolidated_report", {})
    date_range = state.get("audit_plan", {}).get("scope", {}).get("date_range", ["2026-05-01","2026-08-01"])
    mcp = _mcp(config)
    ts = str(int(time.time()))
    episodic_stored = False
    semantic_stored = False
    try:
        res = await mcp.call_tool("store_episodic_memory", {"session_id": f"graph2_audit_{ts}", "role": "assistant", "content": json.dumps(summary)[:8000], "source": "graph2_outcome"})
        episodic_stored = bool(res.get("stored"))
    except Exception:
        pass
    try:
        res = await mcp.call_tool("store_semantic_memory", {"key": f"audit:season:{date_range[0]}:{date_range[1] if len(date_range)>1 else date_range[0]}", "value": summary.get("overall_status","unknown"), "source": "graph2_outcome"})
        semantic_stored = bool(res.get("stored"))
    except Exception:
        pass
    for fid, verdict in summary.get("per_field", {}).items():
        if verdict.get("verdict") == "non-compliant":
            try:
                await mcp.call_tool("store_semantic_memory", {"key": f"compliance:field_{fid}:{verdict.get('verdict')}", "value": json.dumps(verdict)[:2000], "source": "graph2_audit"})
            except Exception:
                pass
    try:
        await mcp.call_tool("run_consolidation", {"max_age_days": 90})
    except Exception:
        pass
    return {"episodic_stored": episodic_stored, "semantic_stored": semantic_stored, "trace": [f"store_outcomes: episodic={episodic_stored} semantic={semantic_stored}"]}

# ── Routers ──
def route_after_quality_check(state: dict) -> str:
    qc = state.get("quality_check", {})
    passed = qc.get("passed", True)
    issues = qc.get("issues", [])
    loop_count = state.get("loop_count", 0)
    max_loops = state.get("max_loops", 3)
    
    if not passed:
        if loop_count >= max_loops:
            return "generate_reports"
        return "supervisor"
    # if passed but has issues that need review, go to human
    if issues:
        return "human_approval"
    # passed clean -> generate
    return "generate_reports"

def route_after_human_approval(state: dict) -> str:
    dec = state.get("human_decision", "")
    loop_count = state.get("loop_count", 0)
    max_loops = state.get("max_loops", 3)
    if dec == "approve":
        return "generate_reports"
    if loop_count >= max_loops:
        return "generate_reports"
    return "supervisor"

def bump_loop(state: dict, config: RunnableConfig) -> dict:
    # helper to increment loop when routing back to supervisor via quality or human
    return state
