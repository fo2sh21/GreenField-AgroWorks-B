"""
Human-readable console formatting for Graph 2 CLI.

Isolated from state_graph/display.py (Graph 1) — duplication is intentional
so the two graphs remain separately maintainable.
"""

import json
import textwrap

WIDTH = 78


def _rule(char: str = "-") -> str:
    return char * WIDTH


def _wrapped(text: str, indent: str = "  ") -> str:
    return textwrap.fill(" ".join(str(text).split()), width=WIDTH, initial_indent=indent, subsequent_indent=indent)


def _section_title(text: str) -> str:
    return f"\n  {text.upper()}\n  {_rule('~')}"


def print_banner(title: str, char: str = "=") -> None:
    print(f"\n{_rule(char)}")
    print(f"  {title}")
    print(_rule(char))


def print_decision_panel_g2(context: dict) -> None:
    prompt = context.get("user_prompt", "?")
    analysis = context.get("analysis", {})
    cmp_out = context.get("compare_results", {})
    decision = context.get("decision", {})
    mcp_res = context.get("mcp_agent_result", {})

    print_banner(f"HUMAN DECISION REQUIRED — Graph 2 gate", char="=")
    print(_section_title("User prompt"))
    print(_wrapped(prompt))
    print(_section_title("Analyze Request"))
    print(_wrapped(f"type={analysis.get('query_type','?')} confidence={analysis.get('confidence','?')} reasoning={analysis.get('reasoning','')}"))
    print(_section_title("Compare Results"))
    print(_wrapped(f"best_path={cmp_out.get('best_path','?')} quality={cmp_out.get('quality','?')} summary={cmp_out.get('summary','')}"))
    if cmp_out.get("reasoning"):
        print(_wrapped(f"reasoning: {cmp_out['reasoning']}"))
    print(_section_title("Decision Node"))
    print(_wrapped(f"needs_human={decision.get('needs_human','?')} reasoning={decision.get('reasoning','')}"))
    if mcp_res:
        print(_section_title("MCP Agent context"))
        fs = mcp_res.get("field_status", {})
        if fs:
            print(_wrapped(f"field={fs.get('field_id','?')} crop={fs.get('crop','?')} stage={fs.get('crop_stage','?')}"))
        inv = mcp_res.get("inventory", [])
        if inv:
            summary = ", ".join(f"{t.get('chemical_id')}:{t.get('quantity_on_hand')}{t.get('unit','')}" for t in inv[:4])
            print(_wrapped(f"inventory: {summary}"))
    print()
    print(_rule("-"))


def print_audit_trail_g2(result: dict) -> None:
    trace = result.get("trace", [])
    entries = []
    for entry in trace:
        name, _, detail = entry.partition(":")
        entries.append((name.strip(), detail.strip()))
    if not entries:
        print("  (no trace)")
        return
    name_width = max(len(n) for n, _ in entries)
    print_banner("AUDIT TRAIL — Graph 2")
    for i, (name, detail) in enumerate(entries, 1):
        print(f"  {i:>2}. {name.ljust(name_width)} | ", end="")
        print(textwrap.fill(detail, width=WIDTH, initial_indent="", subsequent_indent=" " * (7 + name_width)))
    # outcome
    print_banner("OUTCOME — Graph 2", char="=")
    payload = result.get("display_payload", {})
    analysis = result.get("analysis", {})
    cmp_out = result.get("compare_results", {})
    dec = result.get("decision", {})
    print(f"  Analysis       : {analysis.get('query_type','?')} ({analysis.get('reasoning','')})")
    print(f"  Best path      : {cmp_out.get('best_path','?')} quality={cmp_out.get('quality','?')}")
    print(f"  Needs human    : {dec.get('needs_human','?')}")
    print(f"  Human decision : {result.get('human_decision','(none)')} approved={result.get('approved','')}")
    if payload.get("answer"):
        print(f"  Answer         : ", end="")
        print(textwrap.fill(payload["answer"], width=WIDTH - 18, subsequent_indent=" " * 18).strip())
    if payload.get("warning"):
        print(f"  Warning        : {payload['warning']}")
    if payload.get("grounding"):
        print(f"  Grounding      : ", end="")
        print(textwrap.fill(payload["grounding"], width=WIDTH - 18, subsequent_indent=" " * 18).strip())
    print()
