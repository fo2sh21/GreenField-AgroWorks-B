"""
Human-readable console formatting for state graph CLIs.
Used by runner and human decision providers for all graphs.
"""

import re
import textwrap
import json

WIDTH = 78

def _rule(char: str = "-") -> str:
    return char * WIDTH

def _wrapped(text: str, indent: str = "  ") -> str:
    return textwrap.fill(" ".join(str(text).split()), width=WIDTH, initial_indent=indent, subsequent_indent=indent)

def _section_title(text: str) -> str:
    return f"\n  {text.upper()}\n  {_rule('~')}"

def _excerpt(chunk: str, max_lines: int = 5) -> str:
    match = re.match(r"\[(.*?)\]\s*(.*)", chunk, re.DOTALL)
    title = match.group(1) if match else "Handbook excerpt"
    body = match.group(2) if match else chunk
    lines = [line for line in (" ".join(body.split())).split(". ") if line.strip()]
    teaser = ". ".join(lines[:3]).strip()
    if len(lines) > 3:
        teaser += "..."
    return _wrapped(teaser) + "\n" + _wrapped(f"[source: {title}]")

def print_banner(title: str, char: str = "=") -> None:
    print(f"\n{_rule(char)}")
    print(f"  {title}")
    print(_rule(char))

def format_crop(crop: dict) -> str:
    last = crop.get("last_treatment_date") or "never"
    chem = crop.get("last_treatment_chemical_id")
    last_chem = f" (chem {chem})" if chem else ""
    return f"{crop.get('field_id', '?')} - {crop.get('site_name', '?')} | {crop.get('crop', '?')} ({crop.get('crop_stage', '?')}) | last treatment: {last}{last_chem}"

def format_recommendation(rec: dict) -> str:
    text = rec.get("recommendation") or rec.get("rationale") or ""
    out = [_wrapped(text)]
    out.append("")
    out.append(f"  Chemical : {rec.get('chemical_id', '?')}      Quantity to apply: {rec.get('quantity_to_use', '?')}")
    if rec.get("field_id"):
        out.append(f"  Field    : {rec.get('field_id')}")
    if rec.get("rationale") and rec.get("rationale") != text:
        out.append(f"  Rationale: {rec.get('rationale')}")
    grounding = rec.get("grounding")
    if grounding:
        out.append("  Grounding:")
        out.append(_wrapped(grounding))
    return "\n".join(out)

def format_inventory(update: dict) -> str:
    return f"{update.get('chemical_id', '?')}: {update.get('previous_quantity', '?')} -> {update.get('new_quantity', '?')} {update.get('unit', '')} (worker {update.get('worker_id', '?')})".strip()

def print_decision_panel(context: dict) -> None:
    rec = context.get("recommendation") or {}
    crop = context.get("crop_history") or {}
    literature = context.get("rag_knowledge") or []
    loop = context.get("loop_count", 0)
    print_banner(f"HUMAN DECISION REQUIRED - review round {loop + 1}", char="=")
    print(_section_title("Recommendation"))
    print(format_recommendation(rec))
    if crop:
        print(_section_title("Field status"))
        print("  " + format_crop(crop))
    if literature:
        label = "excerpt" if len(literature) == 1 else "excerpts"
        print(_section_title(f"Safety handbook ({len(literature)} {label})"))
        for i, chunk in enumerate(literature, 1):
            print(f"\n  [{i}]")
            print(_excerpt(chunk))
    print()
    print(_rule("-"))

def print_audit_panel(context: dict) -> None:
    summary = context.get("audit_summary") or {}
    quality = context.get("quality_check") or {}
    print_banner("HUMAN APPROVAL REQUIRED - Audit Review", char="=")
    print(_section_title("Overall status"))
    print(_wrapped(f"{summary.get('overall_status', 'unknown')}"))
    print(_section_title("Per-field verdicts"))
    for fid, verdict in summary.get("per_field", {}).items():
        print(f"\n  Field {fid}: {verdict.get('verdict','?').upper()}")
        for ev in verdict.get("evidence", [])[:2]:
            if isinstance(ev, dict):
                ev = ev.get("description", str(ev))
            print(_wrapped(ev, indent="    - "))
        acts = verdict.get("actions", [])
        if acts:
            print(_wrapped(f"Actions: {'; '.join(acts[:2])}", indent="    * "))
    if quality:
        print(_section_title("Quality check"))
        print(_wrapped(f"Passed: {quality.get('passed')} Issues: {quality.get('issues')}"))
    print()
    print(_rule("-"))

def print_emergency_panel(context: dict) -> None:
    pending = context.get("pending_fields", [])
    recs = context.get("field_recommendations", {})
    statuses = context.get("field_statuses", {})
    print_banner(f"HUMAN REVIEW REQUIRED - Emergency ({len(pending)} pending fields)", char="=")
    print(_section_title("Pending field recommendations"))
    for fid in pending:
        rec = recs.get(fid, {})
        st = statuses.get(fid, {})
        crop = st.get("crop", "?")
        print(f"\n  Field f{fid} ({crop})")
        print(_wrapped(f"Action: {rec.get('action_type','?')} | Urgency: {rec.get('urgency','?')} | Chemical: {rec.get('chemical_id','-')} x{rec.get('quantity','-')}", indent="    "))
        print(_wrapped(f"Rationale: {rec.get('rationale','')}", indent="    "))
    print()
    print(_rule("-"))

def print_audit_trail(result: dict) -> None:
    trace = result.get("trace", [])
    entries = []
    for entry in trace:
        name, _, detail = entry.partition(":")
        entries.append((name.strip(), detail.strip()))
    if not entries:
        print_banner("AUDIT TRAIL")
        print("  (no trace)")
        return
    name_width = max(len(n) for n, _ in entries)
    print_banner("AUDIT TRAIL")
    for i, (name, detail) in enumerate(entries, 1):
        print(f"  {i:>2}. {name.ljust(name_width)} | ", end="")
        print(textwrap.fill(detail, width=WIDTH, initial_indent="", subsequent_indent=" " * (7 + name_width)))
    # outcome per graph type
    if "audit_summary" in result:
        print_banner("OUTCOME - AUDIT", char="=")
        summary = result.get("audit_summary", {})
        print(_wrapped(f"Overall: {summary.get('overall_status')}"))
        print(_wrapped(f"Field reports: {len(result.get('field_reports', {}))} episodic={result.get('episodic_stored')} semantic={result.get('semantic_stored')}"))
    elif "execution_results" in result or "incident_reports" in result:
        print_banner("OUTCOME - EMERGENCY", char="=")
        print(_wrapped(f"Approved fields: {result.get('approved_fields')} Executed: {result.get('executed_fields')} Pending: {result.get('pending_fields')}"))
        print(_wrapped(f"Reports: {len(result.get('incident_reports', {}))}"))
    else:
        update = result.get("inventory_update") or {}
        loops = result.get("loop_count", 0)
        decision = result.get("human_decision", "")
        print_banner("OUTCOME", char="=")
        if decision == "approve" and update:
            print(f"  APPROVED & APPLIED after {loops} rejection(s)")
            print(f"  Inventory change : {format_inventory(update)}")
            rec = result.get("recommendation") or {}
            print(f"  Treatment        : {rec.get('chemical_id', '?')} x{rec.get('quantity_to_use', '?')} on {rec.get('field_id','?')}")
            summary = rec.get("recommendation") or rec.get("rationale") or ""
            print("  Summary          :", end=" ")
            print(textwrap.fill(summary, width=WIDTH - 21, subsequent_indent=" " * 21).strip())
            if rec.get("rationale") and rec.get("rationale") != summary:
                print("  Rationale        :", end=" ")
                print(textwrap.fill(rec.get("rationale",""), width=WIDTH - 21, subsequent_indent=" " * 21).strip())
        elif decision == "approve":
            print("  APPROVED but no inventory write was recorded")
        else:
            print(f"  NOT APPROVED after {loops} round(s) -- no changes were made")
    print()
