"""
Human-readable console formatting for the state graph CLI.

Used by nodes.cli_decision_provider (the approval panel a human reviews)
and runner._cli (the end-of-run audit trail). Pure stdlib textwrap.
"""

import re
import textwrap

WIDTH = 78


def _rule(char: str = "-") -> str:
    return char * WIDTH


def _block(title: str) -> list[str]:
    return ["", title]


def _wrapped(text: str, indent: str = "  ") -> str:
    return textwrap.fill(
        " ".join(str(text).split()), width=WIDTH,
        initial_indent=indent, subsequent_indent=indent,
    )


def _section_title(text: str) -> str:
    return f"\n  {text.upper()}\n  {_rule('~')}"


def _excerpt(chunk: str, max_lines: int = 5) -> str:
    """'[Section Title] body ...' -> short wrapped excerpt of the body."""
    match = re.match(r"\[(.*?)\]\s*(.*)", chunk, re.DOTALL)
    title = match.group(1) if match else "Handbook excerpt"
    body = match.group(2) if match else chunk
    lines = [
        line for line in
        (" ".join(body.split())).split(". ")
        if line.strip()
    ]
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
    return (
        f"{crop.get('field_id', '?')} - {crop.get('site_name', '?')} | "
        f"{crop.get('crop', '?')} ({crop.get('crop_stage', '?')}) | "
        f"last treatment: {last}{last_chem}"
    )


def format_recommendation(rec: dict) -> str:
    out = [_wrapped(rec.get("recommendation", ""))]
    out.append("")
    out.append(f"  Chemical : {rec.get('chemical_id', '?')}"
               f"      Quantity to apply: {rec.get('quantity_to_use', '?')}")
    grounding = rec.get("grounding")
    if grounding:
        out.append("  Grounding:")
        out.append(_wrapped(grounding))
    return "\n".join(out)


def format_inventory(update: dict) -> str:
    return (
        f"{update.get('chemical_id', '?')}: "
        f"{update.get('previous_quantity', '?')} -> "
        f"{update.get('new_quantity', '?')} {update.get('unit', '')} "
        f"(worker {update.get('worker_id', '?')})"
    ).strip()


def print_decision_panel(context: dict) -> None:
    rec = context.get("recommendation") or {}
    crop = context.get("crop_history") or {}
    literature = context.get("rag_knowledge") or []
    loop = context.get("loop_count", 0)

    print_banner(
        f"HUMAN DECISION REQUIRED - review round {loop + 1}", char="=")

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


def print_audit_trail(result: dict) -> None:
    trace = result.get("trace", [])
    entries = []
    for entry in trace:
        name, _, detail = entry.partition(":")
        entries.append((name.strip(), detail.strip()))

    name_width = max(len(n) for n, _ in entries)
    print_banner("AUDIT TRAIL")
    for i, (name, detail) in enumerate(entries, 1):
        print(f"  {i:>2}. {name.ljust(name_width)} | ", end="")
        print(textwrap.fill(detail, width=WIDTH,
                            initial_indent="", subsequent_indent=" " * (7 + name_width)))

    update = result.get("inventory_update") or {}
    loops = result.get("loop_count", 0)
    decision = result.get("human_decision", "")

    print_banner("OUTCOME", char="=")
    if decision == "approve" and update:
        print(f"  APPROVED & APPLIED after {loops} rejection(s)")
        print(f"  Inventory change : {format_inventory(update)}")
        rec = result.get("recommendation") or {}
        print(f"  Treatment        : "
              f"{rec.get('chemical_id', '?')} x{rec.get('quantity_to_use', '?')}")
        print("  Summary          :", end=" ")
        print(textwrap.fill(rec.get("recommendation", ""), width=WIDTH - 21,
                            subsequent_indent=" " * 21).strip())
    elif decision == "approve":
        print("  APPROVED but no inventory write was recorded")
    else:
        print(f"  NOT APPROVED after {loops} round(s) -- no changes were made")
    print()
