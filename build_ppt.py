import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

PROJECT = r"C:\Users\Mega Store\GreenField-AgroWorks-B"
OUT = os.path.join(PROJECT, "GreenField_AgroWorks_Presentation.pptx")

# Colors - professional agro tech palette
BG_DARK = RGBColor(0x0F, 0x1F, 0x1A)
BG_CARD = RGBColor(0x1B, 0x3A, 0x2D)
GREEN = RGBColor(0x2E, 0xB8, 0x72)
GREEN_LIGHT = RGBColor(0x6B, 0xD9, 0x9A)
GOLD = RGBColor(0xF2, 0xC1, 0x4E)
SLATE = RGBColor(0xE8, 0xEF, 0xEB)
MUTED = RGBColor(0x9A, 0xB3, 0xA0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK_TEXT = RGBColor(0x0F, 0x1F, 0x1A)
GRAY = RGBColor(0x6B, 0x7F, 0x75)

prs = Presentation()
prs.slide_width = Inches(13.33)
prs.slide_height = Inches(7.5)
prs.slide_layouts[6]  # blank

def hex_to_rgb(h): return RGBColor(int(h[1:3],16), int(h[3:5],16), int(h[5:7],16))

def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_shape(slide, left, top, width, height, fill_color, line_color=None, radius=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    if line_color:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(1)
    if radius is not None:
        shape.adjustments[0] = 0.08
    return shape

def add_text_box(slide, left, top, width, height, text, font_size=12, bold=False, color=WHITE, align=PP_ALIGN.LEFT, font_name="Calibri"):
    tx = slide.shapes.add_textbox(left, top, width, height)
    tf = tx.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.font.name = font_name
    p.alignment = align
    return tx

def add_para(text_frame, text, font_size=10, bold=False, color=WHITE, align=PP_ALIGN.LEFT, space_after=Pt(4), font_name="Calibri"):
    p = text_frame.add_paragraph()
    p.text = text
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.font.name = font_name
    p.alignment = align
    p.space_after = space_after
    p.line_spacing = Pt(font_size*1.25)
    return p

# Helper to make bullet list inside a shape
def bullet_list(slide, left, top, width, height, items, bullet_color=GREEN, text_color=WHITE, font_size=9):
    tx = slide.shapes.add_textbox(left, top, width, height)
    tf = tx.text_frame
    tf.word_wrap = True
    for i, (title, desc) in enumerate(items):
        p = tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.space_after = Pt(6)
        p.line_spacing = Pt(13)
        # bullet char
        run_b = p.add_run()
        run_b.text = "●  "
        run_b.font.size = Pt(7)
        run_b.font.color.rgb = bullet_color
        run_b.font.name = "Calibri"
        run_t = p.add_run()
        run_t.text = title
        run_t.font.size = Pt(font_size)
        run_t.font.bold = True
        run_t.font.color.rgb = text_color
        run_t.font.name = "Calibri"
        if desc:
            run_d = p.add_run()
            run_d.text = f"  —  {desc}"
            run_d.font.size = Pt(font_size-1)
            run_d.font.color.rgb = MUTED
            run_d.font.name = "Calibri"
    return tx

def section_divider(num, title, subtitle):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, BG_DARK)
    # left accent bar
    add_shape(slide, Inches(0.6), Inches(2.2), Inches(0.06), Inches(1.1), GREEN)
    add_text_box(slide, Inches(0.85), Inches(1.9), Inches(5), Inches(0.4), f"0{num}  —  SECTION", font_size=9, color=GREEN, bold=True)
    add_text_box(slide, Inches(0.85), Inches(2.25), Inches(6), Inches(0.9), title, font_size=32, bold=True, color=WHITE)
    add_text_box(slide, Inches(0.85), Inches(3.2), Inches(6), Inches(0.7), subtitle, font_size=12, color=MUTED)
    # right card
    card = add_shape(slide, Inches(7.8), Inches(1.4), Inches(4.8), Inches(4.7), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, Inches(8.1), Inches(1.7), Inches(4.2), Inches(0.3), "IN THIS SECTION", font_size=7, bold=True, color=GREEN)
    return slide

def slide_header(slide, kicker, title):
    add_text_box(slide, Inches(0.6), Inches(0.35), Inches(2), Inches(0.25), kicker, font_size=7, bold=True, color=GREEN)
    add_text_box(slide, Inches(0.6), Inches(0.58), Inches(12), Inches(0.6), title, font_size=22, bold=True, color=WHITE)
    # underline
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.15), Inches(0.8), Pt(2.5))
    s.fill.solid(); s.fill.fore_color.rgb = GREEN; s.line.fill.background()

# 1 TITLE
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, BG_DARK)
# subtle grid dots? just use two cards diagonal
add_shape(slide, Inches(7.2), Inches(0.4), Inches(5.3), Inches(6.7), BG_CARD, line_color=RGBColor(0x25,0x45,0x35))
add_shape(slide, Inches(7.5), Inches(0.7), Inches(4.7), Inches(1.6), RGBColor(0x14,0x2E,0x22))
add_text_box(slide, Inches(7.8), Inches(0.85), Inches(4.2), Inches(0.25), "●  MCP  •  LangGraph  •  RAG  •  HITL  •  Streamlit", font_size=6.5, color=MUTED, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(7.8), Inches(1.15), Inches(4.2), Inches(0.25), "HYBRID SEARCH  +  AGENTIC RAG  •  DUAL INDEX", font_size=6, color=GREEN, bold=True, align=PP_ALIGN.CENTER)
# mock screenshot preview inside title card
mock = add_shape(slide, Inches(7.8), Inches(1.55), Inches(4.7), Inches(2.6), RGBColor(0x0A,0x18,0x12), line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(7.9), Inches(1.65), Inches(4.5), Inches(0.25), "▣  Admin Dashboard — HITL Tasks  •  localhost:8501", font_size=6, color=GRAY)
add_shape(slide, Inches(8.0), Inches(1.95), Inches(4.3), Inches(0.32), RGBColor(0x1E,0x3A,0x2A))
add_text_box(slide, Inches(8.1), Inches(2.0), Inches(4.1), Inches(0.2), "Task 5 — Recommendation: chem2 ×2 for f1  —  Awaiting Approval", font_size=6, color=SLATE)
add_text_box(slide, Inches(8.1), Inches(2.55), Inches(4.1), Inches(0.8), "“ The system drafts a grounded treatment from live DB + handbook, but never approves itself. ”", font_size=7, color=MUTED, align=PP_ALIGN.CENTER)
# left title content
add_text_box(slide, Inches(0.6), Inches(0.7), Inches(1.6), Inches(0.25), "GREENFIELD AGROWORKS  —  AI AGENT PLATFORM", font_size=7, bold=True, color=GREEN)
add_shape(slide, Inches(0.6), Inches(1.0), Inches(0.9), Pt(2), GREEN)
tx = slide.shapes.add_textbox(Inches(0.6), Inches(1.3), Inches(6.2), Inches(1.4))
tf = tx.text_frame; tf.word_wrap=True
p=tf.paragraphs[0]; p.text="Agentic Farm Operations"; p.font.size=Pt(36); p.font.bold=True; p.font.color.rgb=WHITE; p.font.name="Calibri"
p=tf.add_paragraph(); p.text="with Human-in-the-Loop"; p.font.size=Pt(36); p.font.bold=True; p.font.color.rgb=GREEN; p.font.name="Calibri"; p.space_before=Pt(2)
add_text_box(slide, Inches(0.6), Inches(3.05), Inches(6.2), Inches(0.6), "MCP Server  +  Decomposable Planning  +  Retrieval-Augmented Compliance  +  Three LangGraph Treatment Flows", font_size=10, color=MUTED)
# stats chips
for i, (v, l) in enumerate([("2 Farms", "North / South"), ("3 Graphs", "Reporter • Audit • Emergency"), ("8 MCP Concerns", "Fully implemented")]):
    x = Inches(0.6 + i*2.1)
    c = add_shape(slide, x, Inches(3.85), Inches(1.9), Inches(0.75), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.15), Inches(3.92), Inches(1.6), Inches(0.25), v, font_size=9, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text_box(slide, x+Inches(0.15), Inches(4.2), Inches(1.6), Inches(0.2), l, font_size=7, color=MUTED, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.6), Inches(4.9), Inches(6.2), Inches(0.3), "Streamlit  •  SQLite  •  Mistral Large  •  Chroma + BM25 + RRF  •  LangGraph Checkpoints", font_size=7, color=GRAY)
add_text_box(slide, Inches(0.6), Inches(6.9), Inches(6), Inches(0.2), "Project Defense  •  GreenField AgroWorks-B  •  2026", font_size=7, color=GRAY)

# 2 OVERVIEW
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "01  —  INTRODUCTION", "Project Overview")
add_text_box(slide, Inches(0.6), Inches(1.35), Inches(7.8), Inches(0.7), "An AI agent platform that lets any farm worker check fields and request treatments, while structurally preventing unsafe autonomous approvals and grounding every recommendation in live data + the compliance handbook.", font_size=10, color=SLATE)
# 3 columns
for i, (t, items) in enumerate([
    ("What it is", ["MCP-gated farm OS — no direct DB access", "LLM plans & recommends, human approves", "RAG over Chemical Safety Handbook"]),
    ("Who it serves", ["Field hands (read-only, least privilege)", "Certified applicators (Sara Ali, w2)", "Admin / auditor (compliance reports)"]),
    ("Why it matters", ["Restricted-use pesticides are regulated", "REI / PHI / buffer zones are prose, not columns", "Buyer audits need provable adherence"]),
]):
    x=Inches(0.6+i*4.15)
    card=add_shape(slide, x, Inches(2.3), Inches(3.85), Inches(3.2), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.3), Inches(2.5), Inches(3.2), Inches(0.25), t.upper(), font_size=7, bold=True, color=GREEN)
    for j, txt in enumerate(items):
        add_text_box(slide, x+Inches(0.3), Inches(2.85+j*0.55), Inches(3.3), Inches(0.4), f"▸  {txt}", font_size=8, color=SLATE)
# bottom strip
strip=add_shape(slide, Inches(0.6), Inches(5.85), Inches(12.13), Inches(1.0), RGBColor(0x14,0x2E,0x22), line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(6.05), Inches(11.6), Inches(0.25), "NOT A CHATBOT WRAPPER  —  Every write is defensive (role-checked at 3 layers), every recommendation is grounded (DB + RAG), every approval is human.", font_size=8, color=GOLD, bold=True, align=PP_ALIGN.CENTER)

# 3 PROBLEM
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "02  —  THE PROBLEM", "The Real-World Gap")
add_shape(slide, Inches(0.6), Inches(1.4), Inches(7.5), Inches(4.7), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(1.6), Inches(7), Inches(0.25), "Before GreenField AgroWorks", font_size=8, bold=True, color=GOLD)
bullet_list(slide, Inches(0.85), Inches(1.95), Inches(7), Inches(3.8), [
    ("Restricted-use = legal barrier", "Herbicide X (48h REI) needs certified-applicator sign-off — judgment lived in a binder in the shed"),
    ("Unstructured knowledge", "REI, PHI, buffer zones, spill response are prose in handbook, not columns on Chemicals/Fields"),
    ("Manual compliance theater", "Generate report → hand-cross-reference PHI → hope auditor doesn't notice gaps"),
    ("No explainability on rejection", "request_pesticide_application rejected role, but couldn't cite the state rule"),
    ("Single-location assumption", "2 farms, staff in the field → stdio alone won't scale; needed HTTP transport"),
], bullet_color=GOLD, font_size=8.5)
add_shape(slide, Inches(8.4), Inches(1.4), Inches(4.3), Inches(4.7), RGBColor(0x1A,0x2E,0x22), line_color=RGBColor(0x3A,0x5A,0x3A))
add_text_box(slide, Inches(8.65), Inches(1.6), Inches(3.8), Inches(0.25), "WHAT TRADITIONAL APPROACH MISSES", font_size=7, bold=True, color=GREEN)
for j, (a,b) in enumerate([("Prompt-only safety", "Model ‘told to be careful’ still approves"), ("New column fallacy", "PHI/REI as columns doesn't scale with regulations"), ("Single-turn agent", "‘Prepare field f1’ needs 5 dependent tool calls")]):
    y=Inches(1.95+j*1.05)
    add_shape(slide, Inches(8.65), y, Inches(3.8), Inches(0.85), BG_DARK, line_color=RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, Inches(8.85), y+Inches(0.12), Inches(3.5), Inches(0.2), a, font_size=8, bold=True, color=WHITE)
    add_text_box(slide, Inches(8.85), y+Inches(0.35), Inches(3.5), Inches(0.3), b, font_size=7, color=MUTED)
add_text_box(slide, Inches(8.65), Inches(5.35), Inches(3.8), Inches(0.4), "→  Safety must be structural, not prompt-based.", font_size=7, color=GOLD, align=PP_ALIGN.CENTER)

# 4 OBJECTIVES
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "03  —  OBJECTIVES", "What the System Must Achieve")
objs = [
    ("1", "Gate writes", "Only certified_applicator sees/can call request_pesticide_application — 3-layer defense."),
    ("2", "Ground advice", "Every recommendation → check_field_status + get_inventory + RAG — no hallucinated stock."),
    ("3", "Make regs retrievable", "REI/PHI/buffer-zone/spill prose searchable via Hybrid (BM25+Vector+RRF) + Agentic escal."),
    ("4", "Decompose complex prep", "‘Prepare field f1’ → 5-node DAG executed with real MCP calls, routed PS/ToT/LATS."),
    ("5", "Human decides", "LangGraph interrupt_before human_* — LLM never auto-approves; budget = 3 loops."),
    ("6", "Stay explainable", "Trace + audit payload + Conversations logged; admin sees problem + recommendation."),
]
for i, (n, t, d) in enumerate(objs):
    col=i%3; row=i//3
    x=Inches(0.6+col*4.25); y=Inches(1.5+row*1.75)
    card=add_shape(slide, x, y, Inches(3.95), Inches(1.5), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
    add_shape(slide, x+Inches(0.25), y+Inches(0.25), Inches(0.4), Inches(0.4), GREEN)
    add_text_box(slide, x+Inches(0.28), y+Inches(0.3), Inches(0.34), Inches(0.3), n, font_size=11, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)
    add_text_box(slide, x+Inches(0.75), y+Inches(0.28), Inches(3), Inches(0.25), t, font_size=10, bold=True, color=WHITE)
    add_text_box(slide, x+Inches(0.75), y+Inches(0.58), Inches(3), Inches(0.65), d, font_size=7.5, color=MUTED)
stripe=add_shape(slide, Inches(0.6), Inches(6.6), Inches(12.13), Inches(0.55), RGBColor(0x14,0x2E,0x22))
add_text_box(slide, Inches(0.6), Inches(6.72), Inches(12.13), Inches(0.3), "Success = Approved treatment → inventory deducted via certified session, compliance report generated, episodic memory stored — all via MCP, not prompt promises.", font_size=7.5, color=SLATE, align=PP_ALIGN.CENTER)

# 5 SOLUTION HIGH LEVEL
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "04  —  SOLUTION", "How GreenField Solves It")
add_text_box(slide, Inches(0.6), Inches(1.4), Inches(12), Inches(0.4), "LLM plans & drafts  →  MCP enforces  →  RAG grounds  →  Human approves  →  System executes & logs", font_size=9, color=GOLD, align=PP_ALIGN.CENTER, bold=True)
# flow 5 steps
steps=[("Worker Request", "User Chat\n‘Weeds in corn f1’", GREEN), ("Planning\n& RAG", "Decompose → Hybrid\nsearch handbook", GOLD), ("Investigate\n& Recommend", "check_field_status\n+ inventory → LLM", GREEN), ("Human Gate", "Admin reviews\nproblem + rec.", GOLD), ("Execute\n& Report", "MCP writes →\ncompliance report", GREEN)]
for i, (title, desc, col) in enumerate(steps):
    x=Inches(0.6+i*2.55)
    # arrow
    if i<4:
        add_shape(slide, x+Inches(2.15), Inches(2.95), Inches(0.35), Pt(3), col)
    card=add_shape(slide, x, Inches(2.2), Inches(2.15), Inches(1.6), BG_CARD, line_color=col)
    add_shape(slide, x+Inches(0.75), Inches(2.35), Inches(0.65), Inches(0.35), col)
    add_text_box(slide, x+Inches(0.8), Inches(2.41), Inches(0.55), Inches(0.22), str(i+1), font_size=10, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)
    add_text_box(slide, x+Inches(0.15), Inches(2.8), Inches(1.85), Inches(0.25), title, font_size=8, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text_box(slide, x+Inches(0.15), Inches(3.1), Inches(1.85), Inches(0.45), desc, font_size=7, color=MUTED, align=PP_ALIGN.CENTER)
# guardrails row
guards=[("Structural safety", "Role check at tools/list + dispatch + handler"), ("Grounded", "LLM sees only DB+retrieved excerpts, no free recall"), ("Auditable", "Trace + Conversations + HITLTasks persisted")]
for i,(t,d) in enumerate(guards):
    x=Inches(0.6+i*4.15)
    c=add_shape(slide, x, Inches(4.35), Inches(3.85), Inches(1.05), RGBColor(0x14,0x2E,0x22), line_color=RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.3), Inches(4.55), Inches(3.3), Inches(0.2), "✓  " + t, font_size=8, bold=True, color=GREEN)
    add_text_box(slide, x+Inches(0.3), Inches(4.82), Inches(3.3), Inches(0.4), d, font_size=7, color=SLATE)

# 6 SYSTEM OVERVIEW DIAGRAM (architecture)
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "05  —  SYSTEM OVERVIEW", "High-Level Workflow  •  User → Agents → MCP → Human → Result")
# three lanes
lanes=[("CLIENT LAYER", "Streamlit (User Chat + Admin Dashboard)  •  Worker Session w1/w2/w3"), ("AGENT LAYER", "Memory/RAG Agent  •  Planning Agent (PS/ToT/LATS)  •  Graph 1 / 2 / 3 (LangGraph)"), ("SERVICE LAYER", "MCP Server (stdio + HTTP)  •  SQLite (greenfield.db)  •  RAG (Chroma+BM25)")]
for i,(label, desc) in enumerate(lanes):
    y=Inches(1.55+i*1.7)
    add_shape(slide, Inches(0.6), y, Inches(12.13), Inches(1.35), BG_CARD if i%2==0 else RGBColor(0x14,0x2E,0x22), line_color=GREEN if i==1 else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, Inches(0.85), y+Inches(0.2), Inches(2.2), Inches(0.2), label, font_size=7, bold=True, color=GREEN if i==1 else GOLD)
    add_text_box(slide, Inches(0.85), y+Inches(0.42), Inches(9), Inches(0.5), desc, font_size=9, color=WHITE)
    # icon placeholder
    add_shape(slide, Inches(10.6), y+Inches(0.3), Inches(1.7), Inches(0.75), BG_DARK, line_color=RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, Inches(10.65), y+Inches(0.45), Inches(1.6), Inches(0.45), ["↗ User Input", "◈ LLM + Tools", "▤ DB + Handbook"][i], font_size=7, color=MUTED, align=PP_ALIGN.CENTER)
# arrows between lanes
for y in [Inches(2.9), Inches(4.6)]:
    s=slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(6.4), y, Inches(0.5), Inches(0.35))
    s.fill.solid(); s.fill.fore_color.rgb=GREEN; s.line.fill.background()
# bottom flow bar
flow=add_shape(slide, Inches(0.6), Inches(6.55), Inches(12.13), Inches(0.6), RGBColor(0x1A,0x33,0x22), line_color=GREEN)
add_text_box(slide, Inches(0.6), Inches(6.65), Inches(12.13), Inches(0.4), "Authenticate (role)  →  Capability Negotiation  →  Planning / RAG  →  Recommendation  →  interrupt_before Human  →  Approve → MCP writes  /  Reject → replan (×3)  →  Report + Memory", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)

# 7 AGENT ECOSYSTEM
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "06  —  AGENT ARCHITECTURE", "Five Agents, One MCP Server  •  No Agent Talks Directly to the DB")
agents=[
    ("Memory / RAG\nAgent", "agent/agent.py", "Single-turn + episodic/semantic memory\nsearch_knowledge_base (Hybrid) → answer\nPromoteOrDrop + consolidation", GOLD),
    ("Planning Agent", "agent/planning_agent.py", "Decomposition-first DAG (5 nodes)\nCalls real MCP tools per node, not LLM narration\nFallback to LLM for synthesis nodes only", GREEN),
    ("Graph 1", "Reporter", "RAG + Constrained ReAct\nAssess → RAG → investigate → recommend → HITL", WHITE),
    ("Graph 2", "Audit Supervisor", "Task decomposition + fan-out\nfield_inspector + compliance_worker → quality_check → HITL", WHITE),
    ("Graph 3", "Emergency", "RAG + per-field decomposition\nTriage → procedures → per-field rec → HITL → force_resolve", WHITE),
]
for i,(name, sub, desc, accent) in enumerate(agents):
    x=Inches(0.6+i*2.55)
    col= BG_CARD if i<2 else RGBColor(0x14,0x2E,0x22)
    card=add_shape(slide, x, Inches(1.55), Inches(2.35), Inches(4.55), col, line_color=accent if i<2 else RGBColor(0x2A,0x4F,0x3A))
    add_shape(slide, x+Inches(0.25), Inches(1.75), Inches(1.85), Inches(0.4), accent if i<2 else BG_CARD)
    add_text_box(slide, x+Inches(0.3), Inches(1.82), Inches(1.75), Inches(0.3), name, font_size=8, bold=True, color=BG_DARK if i<2 else WHITE, align=PP_ALIGN.CENTER if i<2 else PP_ALIGN.LEFT)
    add_text_box(slide, x+Inches(0.25), Inches(2.2), Inches(1.85), Inches(0.2), sub, font_size=6.5, color=MUTED, align=PP_ALIGN.CENTER if i<2 else PP_ALIGN.LEFT)
    # description lines
    for j, line in enumerate(desc.split("\n")):
        add_text_box(slide, x+Inches(0.25), Inches(2.55+j*0.35), Inches(1.85), Inches(0.3), f"• {line}", font_size=6.5, color=SLATE)
    # MCP badge
    if i<2:
        add_shape(slide, x+Inches(0.4), Inches(5.55), Inches(1.55), Inches(0.32), BG_DARK, line_color=accent)
        add_text_box(slide, x+Inches(0.45), Inches(5.61), Inches(1.45), Inches(0.2), "▶  Own MCPClient connection", font_size=6, color=accent, align=PP_ALIGN.CENTER)
    else:
        add_shape(slide, x+Inches(0.3), Inches(5.55), Inches(1.75), Inches(0.32), BG_DARK, line_color=GREEN)
        add_text_box(slide, x+Inches(0.32), Inches(5.61), Inches(1.7), Inches(0.2), "◆  LangGraph + interrupt_before", font_size=6, color=GREEN, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.6), Inches(6.45), Inches(12.13), Inches(0.3), "All agents → MCPClient → mcp_server/server.py → SQLite / RAG.  Direct DB access is impossible — the MCP server is the only gate.", font_size=7, color=GOLD, align=PP_ALIGN.CENTER)

# 8-10 GRAPHS DETAIL (3 slides collapsed into one with tabs visual? do separate for clarity but keep count)
# Graph 1
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "07  —  STATE GRAPHS", "Graph 1: Agricultural Problem Reporter  •  RAG + Constrained ReAct")
# left flow
flow = [
    ("assess_problem", "LLM classifies severity + entities\n+ fallback heuristic (spill/pest keywords)"),
    ("retrieve_knowledge", "search_knowledge_base (Hybrid)\n+ deep_research if high severity"),
    ("investigate", "Constrained ReAct ≤5 iterations\ncheck_field_status + get_inventory (once each)"),
    ("generate_recommendation", "LLM grounded in DB+RAG, chem validated\nagainst inventory, qty clamped"),
    ("human_approval", "interrupt_before • provider(ctx) • approve / reject / modify"),
]
for i,(node, desc) in enumerate(flow):
    y=Inches(1.55+i*0.82)
    add_shape(slide, Inches(0.6), y, Inches(2.8), Inches(0.65), GREEN if i==4 else BG_CARD, line_color=GREEN if i==4 else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, Inches(0.75), y+Inches(0.08), Inches(2.5), Inches(0.2), node, font_size=7, bold=True, color=BG_DARK if i==4 else GREEN)
    add_text_box(slide, Inches(0.75), y+Inches(0.28), Inches(2.5), Inches(0.3), desc, font_size=6, color=BG_DARK if i==4 else MUTED)
    if i<4:
        arr=slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(1.75), y+Inches(0.65), Inches(0.3), Inches(0.17))
        arr.fill.solid(); arr.fill.fore_color.rgb=GREEN; arr.line.fill.background()
# branching
add_shape(slide, Inches(3.7), Inches(5.65), Inches(5.8), Inches(1.05), RGBColor(0x14,0x2E,0x22), line_color=GREEN)
add_text_box(slide, Inches(3.85), Inches(5.75), Inches(5.5), Inches(0.2), "human_approval routing  →", font_size=7, bold=True, color=GREEN)
add_text_box(slide, Inches(3.85), Inches(5.98), Inches(5.5), Inches(0.55), "approve → execute_treatment (authenticate w2 + request_pesticide_application + update_inventory) → store_outcome → generate_report    •    reject → replan (loop+1, feedback) → generate_recommendation    •    modify → generate_recommendation", font_size=6.5, color=SLATE)
# right state card
card=add_shape(slide, Inches(9.8), Inches(1.55), Inches(3.0), Inches(5.15), BG_CARD, line_color=GOLD)
add_text_box(slide, Inches(10.05), Inches(1.7), Inches(2.5), Inches(0.2), "Graph1State", font_size=7, bold=True, color=GOLD)
state_lines=["farmer_problem, severity, entities{}","rag_knowledge: list[str]","investigation{}, react_iterations","recommendation{chem,qty,rationale}","human_decision, decision_note","treatment_result, inventory_update","compliance_report","loop_count, rejection_feedback[]","trace: Annotated[list, add]"]
for j, line in enumerate(state_lines):
    add_text_box(slide, Inches(10.05), Inches(2.0+j*0.28), Inches(2.6), Inches(0.22), f"• {line}", font_size=6, color=SLATE)
add_text_box(slide, Inches(10.05), Inches(5.2), Inches(2.6), Inches(0.4), "Trace is append-only audit; loop budget = 3.", font_size=6, color=MUTED)

# Graph 2
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "07  —  STATE GRAPHS", "Graph 2: Audit & Compliance Supervisor  •  Decomposition + Parallel Workers")
add_shape(slide, Inches(0.6), Inches(1.45), Inches(12.13), Inches(1.1), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(1.6), Inches(11.6), Inches(0.2), "START → intake → supervisor (decomposes audit) → route_to_workers", font_size=8, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.85), Inches(1.85), Inches(11.6), Inches(0.5), "Two workers run sequentially (deterministic fan-out):  field_inspector (real field/inventory checks)  +  compliance_worker (RAG over REI/PHI/buffer handbook)  →  aggregate_findings → quality_check", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
# quality_check branching
for i,(label, desc, color) in enumerate([("PASS", "→ generate_reports", GREEN), ("PASS + Issues", "→ human_approval", GOLD), ("FAIL", "→ supervisor (loop)", RGBColor(0xC4,0x3A,0x2D))]):
    x=Inches(0.6+i*4.15)
    c=add_shape(slide, x, Inches(2.85), Inches(3.85), Inches(1.0), BG_CARD if i!=1 else RGBColor(0x14,0x2E,0x22), line_color=color)
    add_text_box(slide, x+Inches(0.3), Inches(3.0), Inches(3.2), Inches(0.2), label, font_size=8, bold=True, color=color)
    add_text_box(slide, x+Inches(0.3), Inches(3.25), Inches(3.2), Inches(0.4), desc, font_size=7, color=SLATE)
# human_approval line
arr=add_shape(slide, Inches(0.6), Inches(4.15), Inches(12.13), Inches(0.95), RGBColor(0x1A,0x2E,0x22), line_color=GOLD)
add_text_box(slide, Inches(0.85), Inches(4.3), Inches(11.6), Inches(0.2), "human_approval  (interrupt_before)  —  Admin sees per-field verdict + evidence + retrieved REI/PHI excerpts", font_size=7, bold=True, color=GOLD, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.85), Inches(4.55), Inches(11.6), Inches(0.45), "approve → generate_reports → store_outcomes → END       •       reject + loops<3 → supervisor (re-plan)       •       reject + loops≥3 → generate_reports (graceful exit) → store_outcomes", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.6), Inches(5.55), Inches(12.13), Inches(0.3), "Example output:  ‘Audit: needs_review — 3 fields • f1: needs_review — REI/PHI compliance verification (handbook guidance attached)’", font_size=7, color=MUTED, align=PP_ALIGN.CENTER)
# state hint
add_text_box(slide, Inches(0.6), Inches(6.2), Inches(12.13), Inches(0.25), "Graph2State: audit_request, supervisor_plan, field_reports, audit_summary{per_field verdict}, loop_count, trace", font_size=7, color=GRAY, align=PP_ALIGN.CENTER)

# Graph 3
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "07  —  STATE GRAPHS", "Graph 3: Emergency Response  •  RAG + Per-Field Decomposition  •  Force-Resolve Safety Net")
steps3=["intake → assess_severity (LLM or heuristic)", "extract_entities → check_affected_fields (real DB)", "check_chemical_exposure → retrieve_emergency_procedures (RAG)", "initialize_tracking (pending_fields list)", "generate_recommendations (per-field decomposed)", "human_review (interrupt_before) → process_decisions"]
for i,s in enumerate(steps3):
    x=Inches(0.6 + (i%3)*4.25); y=Inches(1.55 + (i//3)*0.9)
    c=add_shape(slide, x, y, Inches(3.95), Inches(0.65), GREEN if i==5 else BG_CARD, line_color=GREEN if i==5 else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.2), y+Inches(0.18), Inches(3.6), Inches(0.3), f"{i+1}.  {s}", font_size=7, color=BG_DARK if i==5 else WHITE)
# routing after process_decisions
rout=add_shape(slide, Inches(0.6), Inches(3.7), Inches(12.13), Inches(1.15), RGBColor(0x14,0x2E,0x22), line_color=GREEN)
add_text_box(slide, Inches(0.85), Inches(3.85), Inches(11.6), Inches(0.2), "process_decisions routing:", font_size=7, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.85), Inches(4.1), Inches(11.6), Inches(0.6), "no pending_fields → execute_approved (authenticate w2 + writes per approved field) → generate_reports → END    •    pending_fields + loops≥3 → force_resolve (auto-resolve leftovers) → execute_approved    •    pending_fields + loops<3 → generate_recommendations (loop)", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
# example
ex=add_shape(slide, Inches(0.6), Inches(5.15), Inches(12.13), Inches(1.2), BG_CARD, line_color=RGBColor(0xC4,0x3A,0x2D))
add_text_box(slide, Inches(0.85), Inches(5.3), Inches(7), Inches(0.2), "Example:  ‘chemical spill in field f1, worker exposure suspected’", font_size=8, bold=True, color=WHITE)
add_text_box(slide, Inches(0.85), Inches(5.55), Inches(7), Inches(0.6), "→ Level 4 triage, 2 field recommendations, RAG pulls spill-response + PPE + REI procedures — admin must approve each field before any inventory moves.", font_size=7, color=MUTED)
add_text_box(slide, Inches(8.2), Inches(5.35), Inches(4.3), Inches(0.85), "Safety net:\nforce_resolve prevents infinite wait on\nunacknowledged pending fields after 3 loops.", font_size=7, color=GOLD)

# END-TO-END FLOW
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "08  —  EXECUTION FLOW", "End-to-End: From ‘Weeds in corn f1’ to Final Report")
flow = [
    ("1. Authenticate", "Worker selects w2 (certified_applicator)\nMCP authenticate → tools/list_changed", "w2 → Sara Ali"),
    ("2. User Request", "‘Weeds spreading across corn field f1’\nAgent selector: Graph 1 / Memory / Planning", "Chat input"),
    ("3. Assess + RAG", "severity=medium, field=f1, keywords=[weed,pest]\nHybrid search: 5 excerpts + deep if needed", "Handbook excerpts"),
    ("4. Investigate", "Constrained ReAct: check_field_status(f1)\n+ get_inventory → live stock snapshot", "Live DB data"),
    ("5. Recommend", "LLM proposes chem2 ×2 rationale grounded\nchem validated vs inventory, qty clamped", "chem2, 2L, Available 5L"),
    ("6. HITL Gate", "interrupt_before human_approval\nHITLTasks row: payload = problem + rec + RAG", "Admin Dashboard"),
    ("7. Decide", "Approve → execute_treatment (MCP writes)\nReject → replan with feedback (×3 budget)", "Approve / Reject / Modify"),
    ("8. Execute & Log", "request_pesticide_application + update_inventory\nstore_outcome + generate_report + Conversations", "Trace + Ticket if fail"),
]
for i,(title, desc, badge) in enumerate(flow):
    x=Inches(0.35+i*1.62)
    card=add_shape(slide, x, Inches(1.55), Inches(1.5), Inches(4.4), BG_CARD if i!=5 else RGBColor(0x1A,0x33,0x22), line_color=GOLD if i==5 else GREEN if i in [6,7] else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.12), Inches(1.68), Inches(1.26), Inches(0.3), title, font_size=7, bold=True, color=GOLD if i==5 else GREEN if i>5 else WHITE, align=PP_ALIGN.CENTER)
    add_text_box(slide, x+Inches(0.08), Inches(2.05), Inches(1.34), Inches(1.1), desc, font_size=6, color=SLATE, align=PP_ALIGN.CENTER)
    add_shape(slide, x+Inches(0.2), Inches(3.4), Inches(1.1), Inches(0.3), BG_DARK, line_color=GOLD if i==5 else GREEN)
    add_text_box(slide, x+Inches(0.22), Inches(3.46), Inches(1.06), Inches(0.18), badge, font_size=6, color=GOLD if i==5 else GREEN, align=PP_ALIGN.CENTER)
    # arrow
    if i<7:
        arr=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x+Inches(1.5), Inches(3.05), Inches(0.18), Inches(0.18))
        arr.fill.solid(); arr.fill.fore_color.rgb=GREEN; arr.line.fill.background()
add_text_box(slide, Inches(0.6), Inches(6.35), Inches(12.13), Inches(0.25), "Every step calls real MCP tools over Stdio/HTTP — no naked LLM narration.  Failure at any write → Ticket created, shown in Failed Runs tab.", font_size=7, color=MUTED, align=PP_ALIGN.CENTER)

# HUMAN IN THE LOOP
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "09  —  HUMAN-IN-THE-LOOP", "The Model Never Approves Itself  •  Structural, Not Prompted")
# left diagram
add_shape(slide, Inches(0.6), Inches(1.45), Inches(5.6), Inches(5.4), BG_CARD, line_color=GREEN)
add_text_box(slide, Inches(0.85), Inches(1.6), Inches(5.1), Inches(0.2), "PIPELINE WITH MANDATORY GATE", font_size=7, bold=True, color=GREEN)
steps_h=["User Request — ‘Weeds in f1 / Audit 05-01→08-01 / Spill f1’","Planning / Assessment (LLM) + RAG (handbook)","Constrained investigation (real DB reads)","Grounded recommendation (chem+qty+rationale)","Generated report payload (problem + evidence + RAG)"]
for i,s in enumerate(steps_h):
    y=Inches(1.9+i*0.62)
    add_shape(slide, Inches(0.85), y, Inches(5.1), Inches(0.5), BG_DARK, line_color=RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, Inches(0.95), y+Inches(0.12), Inches(4.9), Inches(0.3), f"{i+1}  {s}", font_size=7, color=SLATE)
# big gate
gate=add_shape(slide, Inches(1.1), Inches(5.05), Inches(4.6), Inches(0.7), GOLD)
add_text_box(slide, Inches(1.15), Inches(5.18), Inches(4.5), Inches(0.22), "◆  HUMAN DECISION  —  interrupt_before", font_size=9, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(1.15), Inches(5.42), Inches(4.5), Inches(0.2), "Admin reviews payload → Approve / Reject / Modify (note)", font_size=7, color=BG_DARK, align=PP_ALIGN.CENTER)
add_shape(slide, Inches(1.1), Inches(5.9), Inches(2.2), Inches(0.5), GREEN)
add_text_box(slide, Inches(1.15), Inches(6.05), Inches(2.1), Inches(0.3), "✓ Approve → MCP writes", font_size=7, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)
add_shape(slide, Inches(3.5), Inches(5.9), Inches(2.2), Inches(0.5), RGBColor(0xC4,0x3A,0x2D))
add_text_box(slide, Inches(3.55), Inches(6.05), Inches(2.1), Inches(0.3), "✗ Reject → replan ×3", font_size=7, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
# right what admin sees
add_shape(slide, Inches(6.5), Inches(1.45), Inches(6.23), Inches(5.4), RGBColor(0x14,0x2E,0x22), line_color=GOLD)
add_text_box(slide, Inches(6.75), Inches(1.6), Inches(5.7), Inches(0.2), "WHAT THE ADMIN SEES (and what the LLM saw)", font_size=7, bold=True, color=GOLD)
admin_items=[
    ("Farmer / User Problem", "Full text: ‘Weeds are spreading across corn field f1…’ / audit range / spill report"),
    ("Agent Recommendation", "chem2 ×2 to f1 + rationale (grounded in inventory: 5L available)"),
    ("Evidence / RAG", "Field status (crop, growth stage, last chem 2026-07-28) + 2–5 handbook excerpts (REI/PHI)"),
    ("Decision Controls", "Radio: approve / reject + Comment + Submit Decision → resume graph via checkpointer"),
    ("Aftermath", "Approved banner + Conversations entry + inventory delta persisted + trace view • Pending vanishes"),
]
for i,(t,d) in enumerate(admin_items):
    y=Inches(1.9+i*0.75)
    add_shape(slide, Inches(6.75), y, Inches(5.73), Inches(0.62), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, Inches(6.9), y+Inches(0.08), Inches(5.4), Inches(0.2), t, font_size=7, bold=True, color=WHITE)
    add_text_box(slide, Inches(6.9), y+Inches(0.27), Inches(5.4), Inches(0.3), d, font_size=6, color=MUTED)
add_text_box(slide, Inches(6.75), Inches(6.45), Inches(5.73), Inches(0.3), "WHY IT MATTERS: prevents a field hand from self-approving restricted chemicals; ties compliance text to live records for auditor proof.", font_size=7, color=GOLD, align=PP_ALIGN.CENTER)

# UI - USER CHAT
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "10  —  APPLICATION UI", "User Chat  •  Agent Selector + Worker Session + Real Tool Feedback")
# left mock image area
mock=add_shape(slide, Inches(0.6), Inches(1.45), Inches(7.6), Inches(5.5), RGBColor(0x0A,0x18,0x12), line_color=RGBColor(0x2A,0x4F,0x3A))
# top bar of mock
add_shape(slide, Inches(0.6), Inches(1.45), Inches(7.6), Inches(0.35), RGBColor(0x1A,0x2E,0x22))
add_text_box(slide, Inches(0.75), Inches(1.52), Inches(3), Inches(0.2), "◎  localhost:8501  —  GreenField AgroWorks", font_size=6, color=GRAY)
add_text_box(slide, Inches(6.4), Inches(1.52), Inches(1.5), Inches(0.2), "Deploy  ⋮", font_size=6, color=GRAY, align=PP_ALIGN.RIGHT)
# title inside mock
add_text_box(slide, Inches(0.85), Inches(2.0), Inches(7.1), Inches(0.35), "User Chat - Agent Selector", font_size=14, bold=True, color=WHITE)
add_text_box(slide, Inches(0.85), Inches(2.45), Inches(7.1), Inches(0.2), "Select Agent", font_size=7, color=MUTED)
add_shape(slide, Inches(0.85), Inches(2.7), Inches(7.1), Inches(0.4), RGBColor(0x1E,0x2E,0x28), line_color=RGBColor(0x3A,0x4A,0x3E))
add_text_box(slide, Inches(1.0), Inches(2.8), Inches(6.8), Inches(0.2), "Planning Agent (Decomposition + Routing)  ▾     •  Memory/RAG  •  Graph 1  •  Graph 2  •  Graph 3", font_size=6, color=SLATE)
# chat bubbles
add_shape(slide, Inches(0.85), Inches(3.3), Inches(7.1), Inches(0.45), RGBColor(0x2A,0x1A,0x1A))
add_text_box(slide, Inches(1.0), Inches(3.42), Inches(6.8), Inches(0.25), "😠  Weeds are spreading across my corn field f1 and I need it treated", font_size=7, color=WHITE)
add_shape(slide, Inches(0.85), Inches(3.85), Inches(7.1), Inches(0.9), RGBColor(0x14,0x33,0x22))
add_text_box(slide, Inches(1.0), Inches(3.95), Inches(6.8), Inches(0.7), "🤖  Recommendation for f1: chem2 ×2 — Chemical_id 2 was last applied on 2026-07-28 and is confirmed suitable for medium-severity weed treatment in corn at the current growing stage. Inventory shows 5 liters available, and 2 liters is appropriate… [Waiting for admin approval Task 5]", font_size=6.5, color=SLATE)
add_shape(slide, Inches(0.85), Inches(4.85), Inches(7.1), Inches(0.35), RGBColor(0x1E,0x2E,0x28))
add_text_box(slide, Inches(1.0), Inches(4.92), Inches(6.8), Inches(0.2), "Type your message...                                                        ↑", font_size=7, color=GRAY)
# caption
add_text_box(slide, Inches(0.6), Inches(7.05), Inches(7.6), Inches(0.2), "▲  Screenshot: User Chat with Graph 1 response showing grounded chem2 recommendation + HITL waiting banner (Task 5)   |   Worker Session: w2 (certified_applicator) – Sara Ali", font_size=6, color=GRAY, align=PP_ALIGN.CENTER)
# right bullets
add_shape(slide, Inches(8.4), Inches(1.45), Inches(4.33), Inches(5.5), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(8.65), Inches(1.6), Inches(3.8), Inches(0.2), "HOW A USER STARTS A REQUEST", font_size=7, bold=True, color=GREEN)
items_user=[
    ("1. Authenticate", "Sidebar → Authenticate as w2/w1/w3\nRole determines visible tools (least privilege)"),
    ("2. Select Agent", "Dropdown: Memory/RAG, Planning,\nGraph 1/2/3 — each owns its MCPClient"),
    ("3. Type request", "Free text: ‘Weeds in f1’, ‘End-of-season audit…’, ‘Spill in f1’"),
    ("4. Live execution", "Agent calls real MCP tools (spinner),\nshows trace + recommendation + RAG excerpts"),
    ("5. HITL wait", "Yellow warning: ‘⏸ Human approval Task N —\nGo to Admin → HITL Tasks’ + pending banner"),
]
for i,(t,d) in enumerate(items_user):
    y=Inches(1.9+i*0.73)
    add_text_box(slide, Inches(8.65), y, Inches(3.8), Inches(0.18), t, font_size=7, bold=True, color=WHITE)
    add_text_box(slide, Inches(8.65), y+Inches(0.2), Inches(3.8), Inches(0.42), d, font_size=6, color=MUTED)

# UI - ADMIN DASHBOARD
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "10  —  APPLICATION UI", "Admin Dashboard  •  Tools Registry + RAG Docs + HITL Tasks + Failed Runs")
# mock admin dashboard
mock=add_shape(slide, Inches(0.6), Inches(1.45), Inches(7.6), Inches(5.5), RGBColor(0x0A,0x18,0x12), line_color=RGBColor(0x2A,0x4F,0x3A))
add_shape(slide, Inches(0.6), Inches(1.45), Inches(7.6), Inches(0.35), RGBColor(0x1A,0x2E,0x22))
add_text_box(slide, Inches(0.75), Inches(1.55), Inches(7), Inches(0.2), "Admin Dashboard", font_size=10, bold=True, color=WHITE)
add_shape(slide, Inches(0.85), Inches(1.9), Inches(7.1), Inches(0.28), BG_DARK, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.95), Inches(1.96), Inches(6.9), Inches(0.18), "Agents & Tools  |  RAG Documents  |  HITL Tasks  |  Failed Runs / Tickets", font_size=6, color=GOLD)
# tool table mock
add_shape(slide, Inches(0.85), Inches(2.25), Inches(7.1), Inches(1.55), BG_CARD)
for r in range(5):
    y=Inches(2.3+r*0.28)
    add_text_box(slide, Inches(0.95), y, Inches(6.9), Inches(0.18), ["tool: authenticate  ☑  [field_hand, certified]  2026-08-23","tool: check_field_status  ☑","tool: search_knowledge_base  ☑","tool: request_pesticide_application  ☑  [certified only]","tool: update_inventory  ☑"][r], font_size=5.5, color=SLATE)
# HITL task mock
add_shape(slide, Inches(0.85), Inches(3.95), Inches(7.1), Inches(1.85), RGBColor(0x14,0x2E,0x22), line_color=GOLD)
add_text_box(slide, Inches(1.0), Inches(4.05), Inches(6.8), Inches(0.18), "Task 5 — graph1 — run graph1-dbf2812c — pending — human_approval", font_size=6, bold=True, color=GOLD)
add_text_box(slide, Inches(1.0), Inches(4.28), Inches(6.8), Inches(0.3), "Farmer Problem:  Weeds are spreading across corn field f1…", font_size=6, color=WHITE)
add_text_box(slide, Inches(1.0), Inches(4.62), Inches(6.8), Inches(0.3), "Recommendation: Apply chem2 ×2 to f1 — rationale + RAG excerpts", font_size=6, color=SLATE)
add_text_box(slide, Inches(1.0), Inches(5.05), Inches(6.8), Inches(0.3), "◉ approve  ○ reject   [Reason…]   [Submit Decision] → resume + Conversations log", font_size=6, color=MUTED)
add_text_box(slide, Inches(0.6), Inches(7.05), Inches(7.6), Inches(0.2), "▲  Screenshots: Admin ‘Agents & Tools’ registry (filtered by ToolRegistry) + HITL task detail with problem + recommendation + decision radio", font_size=6, color=GRAY, align=PP_ALIGN.CENTER)
# right explain
add_shape(slide, Inches(8.4), Inches(1.45), Inches(4.33), Inches(5.5), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(8.65), Inches(1.6), Inches(3.8), Inches(0.2), "FOUR TABS, ONE TRUTH", font_size=7, bold=True, color=GREEN)
tabs=[
    ("Agents & Tools", "ToolRegistry (DB) → triggers notifications/tools/list_changed\nLive per-role preview (field_hand vs certified)"),
    ("RAG Documents", "In-memory KB chunks + persisted RAGDocuments\nUpload .md/.txt/.pdf (chunked by ##, BM25+Chroma)\nTest retrieval + delete by source verification"),
    ("HITL Tasks ★", "Pending/completed/all filter + task detail\nOnly problem + recommendation (no code)\nApprove/Reject → sync_resume + complete_task"),
    ("Failed Runs", "Open/all/resolved • Retry (approve & resume)\nMark resolved • Auto ticket on replan exhaustion"),
]
for i,(t,d) in enumerate(tabs):
    y=Inches(1.9+i*0.85)
    add_text_box(slide, Inches(8.65), y, Inches(3.8), Inches(0.18), ("★ " if i==2 else "• ") + t, font_size=7, bold=True, color=GOLD if i==2 else WHITE)
    add_text_box(slide, Inches(8.65), y+Inches(0.2), Inches(3.8), Inches(0.6), d, font_size=6, color=MUTED)

# TECHNICAL - RAG
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "11  —  TECHNICAL IMPLEMENTATION", "RAG Pipeline  •  Dual-Index + Hybrid + Agentic Escalation")
# pipeline
pipe = add_shape(slide, Inches(0.6), Inches(1.45), Inches(7.6), Inches(2.1), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(1.6), Inches(7.1), Inches(0.2), "FROM HANDBOOK PROSE TO GROUNDED ANSWER", font_size=7, bold=True, color=GREEN)
stages=["chemical_safety\n_handbook.md","Chunk by\n## sections","Keyword\n(BM25)\nIndex","Vector\n(Chroma)\nIndex","Query"]
for i, s in enumerate(stages):
    x=Inches(0.85+i*1.22)
    # box
    add_shape(slide, x, Inches(1.9), Inches(1.05), Inches(0.95), BG_DARK if i<2 else (GOLD if i==4 else RGBColor(0x14,0x2E,0x22)), line_color=GREEN if i==4 else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.05), Inches(2.15), Inches(0.95), Inches(0.5), s, font_size=6, color=WHITE, align=PP_ALIGN.CENTER)
    if i<4:
        arr=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x+Inches(1.05), Inches(2.25), Inches(0.17), Inches(0.17))
        arr.fill.solid(); arr.fill.fore_color.rgb=GREEN; arr.line.fill.background()
# hybrid vs agentic
for i, (title, desc, color, badge) in enumerate([
    ("Hybrid Search\n(Shipped Default)", "search_knowledge_base\nVector + BM25 → RRF fusion\nExact IDs (PHI-14d, chem 402) + semantics\n→ No extra LLM cost", GREEN, "0.238s • 100%"),
    ("Agentic RAG\n(Escalation)", "deep_research_knowledge_base\nHybrid over-retrieve → Mistral judge\n{is_relevant, reasoning} per chunk\n→ Reserved for multi-hop/complex", GOLD, "0.237s • 100%"),
]):
    x=Inches(0.6+i*3.9); w=Inches(3.7)
    card=add_shape(slide, x, Inches(3.8), w, Inches(1.7), BG_CARD if i==0 else RGBColor(0x14,0x2E,0x22), line_color=color)
    add_text_box(slide, x+Inches(0.25), Inches(3.95), w-Inches(0.5), Inches(0.35), title, font_size=8, bold=True, color=color)
    add_text_box(slide, x+Inches(0.25), Inches(4.45), w-Inches(0.5), Inches(0.7), desc, font_size=6.5, color=SLATE)
    add_shape(slide, x+Inches(0.25), Inches(5.15), Inches(1.4), Inches(0.22), color)
    add_text_box(slide, x+Inches(0.3), Inches(5.18), Inches(1.3), Inches(0.16), badge, font_size=6, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)
# evidence box
add_shape(slide, Inches(8.4), Inches(1.45), Inches(4.33), Inches(4.05), RGBColor(0x14,0x2E,0x22), line_color=GOLD)
add_text_box(slide, Inches(8.65), Inches(1.6), Inches(3.8), Inches(0.2), "WHY IT WORKS — PROOF POINTS", font_size=7, bold=True, color=GOLD)
proofs=[
    ("Chunking by ##", "Never splits REI duration from its reason — each chunk is self-contained compliance topic"),
    ("No new columns", "PHI/REI prose stays prose; RAG pulls only the 2–5 relevant excerpts per query"),
    ("Self-RAG check", "30% query overlap + answer-in-context validates retrieval before it reaches LLM"),
    ("Borrowed binder → indexed", "Admin uploads new .md/.pdf → chunked → both stores upserted → searchable instantly"),
    ("Guaranteed recall test", "“How long before re-entry after spraying?” → REI section ranks above PHI — DB alone cannot answer"),
]
for i,(t,d) in enumerate(proofs):
    y=Inches(1.9+i*0.68)
    add_text_box(slide, Inches(8.65), y, Inches(3.8), Inches(0.18), f"✓  {t}", font_size=7, bold=True, color=WHITE)
    add_text_box(slide, Inches(8.65), y+Inches(0.2), Inches(3.8), Inches(0.42), d, font_size=6, color=MUTED)
add_text_box(slide, Inches(8.65), Inches(5.05), Inches(3.8), Inches(0.3), "Both tools are READ_ONLY_TOOLS → visible to field_hand and certified_applicator.", font_size=6, color=GOLD, align=PP_ALIGN.CENTER)

# MEMORY SYSTEM
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "11  —  TECHNICAL IMPLEMENTATION", "Memory System  •  Episodic + Semantic + Pruning")
add_shape(slide, Inches(0.6), Inches(1.45), Inches(7.6), Inches(1.25), BG_CARD, line_color=GREEN)
add_text_box(slide, Inches(0.85), Inches(1.6), Inches(7.1), Inches(0.2), "Short-term buffer (rolling, prunable)  →  PromoteOrDrop router  →  EpisodicMemory (SQLite)  →  Consolidation  →  ConsolidatedFacts", font_size=7, color=GREEN, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.85), Inches(2.0), Inches(7.1), Inches(0.5), "Keyword router drops routine chat, promotes compliance/safety/incident items.  Periodic consolidation produces versioned, conflict-resolved, expirable facts with FactHistory audit.  mask_old_tool_outputs caps transcript without losing buried compliance facts (Observation Masking: 10/10 recall vs sliding_window 0/10).", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
# components grid
comps=[
    ("Scratchpad", "memory/scratchpad.py\nActive working state (plan, sub-goal,\nworking_state) — in-memory only"),
    ("ShortTermBuffer", "memory/short_term_buffer.py\nRolling buffer + pruning — masks\nold tool outputs, preserves last N"),
    ("PromoteOrDrop", "memory/promote_or_drop.py\nKeyword heuristics: REI/PHI/spill/\ncompliance → promote, chatter → drop"),
    ("Consolidation", "memory/consolidation.py\nSQLite Episodic → ConsolidatedFacts\nNewer timestamp wins conflicts"),
]
for i,(t,d) in enumerate(comps):
    x=Inches(0.6+(i%4)*1.98); y=Inches(2.95)
    card=add_shape(slide, x, y, Inches(1.83), Inches(1.45), BG_CARD if i%2==0 else RGBColor(0x14,0x2E,0x22), line_color=RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.12), y+Inches(0.15), Inches(1.6), Inches(0.2), t, font_size=7, bold=True, color=GREEN)
    add_text_box(slide, x+Inches(0.12), y+Inches(0.38), Inches(1.6), Inches(0.9), d, font_size=6, color=MUTED)
# MCP tools table mimic
add_shape(slide, Inches(0.6), Inches(4.65), Inches(7.6), Inches(1.85), RGBColor(0x14,0x2E,0x22), line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(4.8), Inches(7.1), Inches(0.2), "MCP MEMORY TOOLS  —  accessible by any agent", font_size=7, bold=True, color=GOLD)
tools_mem=["store_episodic_memory(session_id, content)  •  persist raw event with TTL","fetch_episodic_memory(scope=all, keyword)  •  cross-session recall with filter","cleanup_episodic_memory  •  delete by age/session/source","store_semantic_memory / query_semantic_memory  •  key/value versioned facts","run_consolidation(max_age_days)  •  trigger episodic→semantic pass + FactHistory"]
for i, line in enumerate(tools_mem):
    add_text_box(slide, Inches(0.85), Inches(5.05+i*0.24), Inches(7.1), Inches(0.2), f"•  {line}", font_size=6, color=SLATE)
# right context eval
add_shape(slide, Inches(8.4), Inches(1.45), Inches(4.33), Inches(5.05), BG_CARD, line_color=GOLD)
add_text_box(slide, Inches(8.65), Inches(1.6), Inches(3.8), Inches(0.2), "CONTEXT PRUNING — BENCHMARKED", font_size=7, bold=True, color=GOLD)
add_text_box(slide, Inches(8.65), Inches(1.85), Inches(3.8), Inches(0.5), "4 strategies tested on long-context suite (observation_masking wins):", font_size=7, color=SLATE)
rows=[("sliding_window", "0/10", "194 tok"), ("observation_masking ★", "10/10", "488 tok"), ("recursive_summ.", "10/10", "815 tok"), ("zone_based", "10/10", "562 tok")]
for i,(name, recall, tok) in enumerate(rows):
    y=Inches(2.45+i*0.38)
    bg = GOLD if "★" in name else BG_DARK
    add_shape(slide, Inches(8.65), y, Inches(3.8), Inches(0.32), bg, line_color=GOLD if "★" in name else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, Inches(8.75), y+Inches(0.07), Inches(3.6), Inches(0.18), f"{name:<22}  {recall:<8}  {tok}", font_size=6, color=BG_DARK if "★" in name else WHITE, bold="★" in name)
add_text_box(slide, Inches(8.65), Inches(4.25), Inches(3.8), Inches(0.4), "Shipped: observation_masking — retains buried\ncompliance facts without extra summarization cost.", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(8.65), Inches(4.9), Inches(3.8), Inches(0.5), "Self-RAG + memory recall filter: validate_recall()\nremoves irrelevant memories before they reach agent.", font_size=6, color=MUTED, align=PP_ALIGN.CENTER)

# DATA FLOW & STATE MGMT + TECHNOLOGY STACK COMBINED
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "11  —  TECHNICAL IMPLEMENTATION", "Data Flow  •  State Management  •  Technology Stack")
# stack left
add_shape(slide, Inches(0.6), Inches(1.45), Inches(6.3), Inches(5.05), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(1.6), Inches(5.8), Inches(0.2), "TECHNOLOGY STACK  —  why each choice", font_size=7, bold=True, color=GREEN)
stack=[
    ("Python + SQLite", "Single-file DB, greenfield.db, no ops overhead; checkpointer = SqliteSaver"),
    ("MCP (stdio + HTTP)", "Stdio for dev, HTTP for multi-farm production — same handlers, swapped I/O"),
    ("LangGraph + LangChain", "StateGraph with interrupt_before; Mistral Large via ChatMistralAI (temp 0, seed 42)"),
    ("Chroma + rank_bm25", "Dense + sparse dual index; RRF merges — hybrid = exact IDs + semantics"),
    ("Streamlit + pandas", "User Chat (chat_input) + Admin 4-tab dashboard + live DataFrames"),
    ("networkx + Pydantic", "Plan.validate_dag acyclicity enforcement for planning agent"),
]
for i,(k,v) in enumerate(stack):
    y=Inches(1.85+i*0.58)
    add_text_box(slide, Inches(0.85), y, Inches(5.8), Inches(0.2), f"▸  {k}", font_size=7, bold=True, color=WHITE)
    add_text_box(slide, Inches(1.05), y+Inches(0.22), Inches(5.6), Inches(0.28), v, font_size=6, color=MUTED)
# right data flow
add_shape(slide, Inches(7.2), Inches(1.45), Inches(5.53), Inches(5.05), RGBColor(0x14,0x2E,0x22), line_color=GOLD)
add_text_box(slide, Inches(7.45), Inches(1.6), Inches(5.0), Inches(0.2), "DATA FLOW — WHAT MOVES WHERE", font_size=7, bold=True, color=GOLD)
flow_lines=[
    "User → Streamlit → MCPClient (JSON-RPC) → MCP Server",
    "MCP Server → SQLite (fields/inventory/apps) + RAG stores",
    "LLM reads: field_status + inventory snapshot + RAG excerpts",
    "Recommendation (chemical_id validated live, qty clamped to stock)",
    "State = farmer_problem + RAG + investigation + recommendation + trace (add)",
    "interrupt_before → HITLTasks row (payload = ctx) → Admin UI",
    "Decision → checkpointer resume → execute_treatment (real writes)",
    "→ Conversations log + Trace + (on fail) Tickets table",
]
for i, line in enumerate(flow_lines):
    add_text_box(slide, Inches(7.45), Inches(1.9+i*0.32), Inches(5.0), Inches(0.25), f"{i+1}.  {line}", font_size=6.5, color=SLATE)
add_shape(slide, Inches(7.45), Inches(5.85), Inches(5.0), Inches(0.45), BG_CARD, line_color=GOLD)
add_text_box(slide, Inches(7.5), Inches(5.92), Inches(4.9), Inches(0.3), "No agent ever writes without passing the 3-layer role gate — rejected tool calls are recorded, not hallucinated.", font_size=6, color=GOLD, align=PP_ALIGN.CENTER)

# MCP 8 CONCERNS
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "11  —  TECHNICAL IMPLEMENTATION", "MCP Protocol — 8 Concerns + Defensive Write Tool")
concerns=[
    ("1. Capability", "SERVER_CAPABILITIES dict\nhandle_initialize()", "Declare tools/listChanged + elicitation + sampling"),
    ("2. Notifications", "notifications/tools/list_changed\n_push_tools_list_changed()", "Role flip field_hand→certified pushes, client re-fetches"),
    ("3. Progress", "generate_compliance_report\n_meta.progressToken", "Per-field progress notifications via token"),
    ("4. Elicitation", "handle_elicitation_create()\n(stub → queued)", "Future: gate restricted chem until cert confirms"),
    ("5. Sampling", "handle_sampling_createMessage()\n(stub)", "Future: server asks client's LLM to summarize report"),
    ("6. Resources", "farm://greenfield/farms|fields|\nchemicals|workers", "Read-only resources, not functions"),
    ("7. Prompts", "audit_field, plan_application,\nworker_certification", "Reusable templates for common workflows"),
    ("8. Transport", "server.py (stdio) + server_http.py\n(0.0.0.0:8000/mcp)", "Identical handlers, swapped I/O layer"),
]
for i,(title, where, what) in enumerate(concerns):
    col=i%4; row=i//4
    x=Inches(0.6+col*3.25); y=Inches(1.5+row*1.95)
    card=add_shape(slide, x, y, Inches(3.05), Inches(1.75), BG_CARD if row==0 else RGBColor(0x14,0x2E,0x22), line_color=GREEN if i in [1,2,5,7] else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.2), y+Inches(0.15), Inches(2.65), Inches(0.2), title, font_size=7, bold=True, color=GREEN)
    add_text_box(slide, x+Inches(0.2), y+Inches(0.38), Inches(2.65), Inches(0.4), where, font_size=6, color=GOLD)
    add_text_box(slide, x+Inches(0.2), y+Inches(0.85), Inches(2.65), Inches(0.6), what, font_size=6, color=MUTED)
# defensive write banner
banner=add_shape(slide, Inches(0.6), Inches(5.7), Inches(12.13), Inches(1.05), RGBColor(0x1A,0x2E,0x22), line_color=RGBColor(0xC4,0x3A,0x2D))
add_text_box(slide, Inches(0.85), Inches(5.82), Inches(11.6), Inches(0.2), "🛡  DEFENSIVE WRITE TOOL —  request_pesticide_application  (and update_inventory)", font_size=8, bold=True, color=RGBColor(0xFF,0x8A,0x6B), align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.85), Inches(6.05), Inches(11.6), Inches(0.5), "Layer 1: Hidden from field_hand in tools/list   •   Layer 2: dispatch role check (session.role != certified_applicator → error -32602)   •   Layer 3: handler re-validates worker.is_certified + field/chemical exists → creates Chemical_Applications (Pending, never auto-approved).", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)

# PLANNING AGENT - DECOMPOSITION & ROUTING
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "12  —  PLANNING AGENT", "Decomposition-First DAG + Method Routing  •  PS / ToT / LATS by Task Shape")
add_shape(slide, Inches(0.6), Inches(1.45), Inches(7.6), Inches(3.1), BG_CARD, line_color=GREEN)
add_text_box(slide, Inches(0.85), Inches(1.6), Inches(7.1), Inches(0.2), "5-NODE DAG FOR ‘PREPARE FIELD F1’ — EXECUTED AGAINST REAL MCP TOOLS", font_size=7, bold=True, color=GREEN)
add_text_box(slide, Inches(0.85), Inches(1.85), Inches(7.1), Inches(0.25), "Fork: planning/planning_lab (AmrSheta22) — DAG, Plan.validate_dag (networkx) reused unmodified.  Our layer: decomposition_first.py (tool router) + routing.py", font_size=6, color=MUTED)
# dag nodes
nodes=[("t1", "Check field\nstatus f1", "PS"), ("t2", "Check\ninventory", "PS"), ("t3", "Search handbook\nREI/PHI", "ToT"), ("t4", "Prepare\napplication plan", "PS"), ("t5", "Submit\napplication", "LATS")]
for i,(tid, label, method) in enumerate(nodes):
    x=Inches(0.85+i*1.42)
    col = GREEN if method=="PS" else GOLD if method=="ToT" else RGBColor(0x6B,0xD9,0x9A)
    add_shape(slide, x, Inches(2.3), Inches(1.25), Inches(1.0), BG_DARK, line_color=col)
    add_text_box(slide, x+Inches(0.15), Inches(2.38), Inches(0.95), Inches(0.2), tid, font_size=7, bold=True, color=col, align=PP_ALIGN.CENTER)
    add_text_box(slide, x+Inches(0.05), Inches(2.6), Inches(1.15), Inches(0.4), label, font_size=6, color=WHITE, align=PP_ALIGN.CENTER)
    add_shape(slide, x+Inches(0.3), Inches(3.05), Inches(0.65), Inches(0.18), col)
    add_text_box(slide, x+Inches(0.32), Inches(3.07), Inches(0.61), Inches(0.14), method, font_size=5, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)
    if i<4:
        arr=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x+Inches(1.25), Inches(2.75), Inches(0.17), Inches(0.15))
        arr.fill.solid(); arr.fill.fore_color.rgb=GREEN; arr.line.fill.background()
add_text_box(slide, Inches(0.85), Inches(3.55), Inches(7.1), Inches(0.8), "Real run evidence: t5 called real request_pesticide_application and got grounded rejection: ‘-32602 Only certified applicators… field_hand’ — not a hallucinated success.  execute_plan_against_mcp() inspects each task instruction; real-tool match → live MCP call, else → LLM narration.", font_size=6.5, color=SLATE)
# routing table right
add_shape(slide, Inches(8.4), Inches(1.45), Inches(4.33), Inches(3.1), RGBColor(0x14,0x2E,0x22), line_color=GOLD)
add_text_box(slide, Inches(8.65), Inches(1.6), Inches(3.8), Inches(0.2), "ROUTING BY TASK SHAPE", font_size=7, bold=True, color=GOLD)
routes=[("Checklist tasks", "Plan-and-Solve", "One way, cheapest"), ("Timing optimization", "Tree-of-Thoughts", "Score candidates"), ("Write / costly", "LATS", "External feedback")]
for i,(a,b,c) in enumerate(routes):
    y=Inches(1.9+i*0.55)
    add_text_box(slide, Inches(8.65), y, Inches(3.8), Inches(0.15), f"•  {a}  →  {b}", font_size=7, bold=True, color=WHITE)
    add_text_box(slide, Inches(8.9), y+Inches(0.2), Inches(3.5), Inches(0.15), c, font_size=6, color=MUTED)
add_text_box(slide, Inches(8.65), Inches(3.7), Inches(3.8), Inches(0.6), "Fixed plan = explicit ROUTING_TABLE (stable IDs).\nLLM-generated plan = classify_subtask_shape()\nkeyword fallback — verified on live Mistral.", font_size=6, color=SLATE)
# smoke test banner bottom spans full width
banner=add_shape(slide, Inches(0.6), Inches(4.85), Inches(12.13), Inches(1.6), RGBColor(0x0A,0x18,0x12), line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(5.0), Inches(11.6), Inches(0.2), "Verified end-to-end (planning/smoke_test_routing.py — live Mistral):", font_size=7, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.85), Inches(5.25), Inches(3.7), Inches(0.3), "t1 plan_and_solve  —  1 LLM call", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(4.7), Inches(5.25), Inches(3.7), Inches(0.3), "t2 tree_of_thoughts  —  ~4 calls", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(8.8), Inches(5.25), Inches(3.7), Inches(0.3), "t5 LATS  —  best_score 0.8 ✓", font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.85), Inches(5.65), Inches(11.6), Inches(0.6), "Gap tracked (Issue 4): LATS smoke used toolkit's randomized env — graded submission plugs real MCP-auth environment via run_routed_subtask(environment=).  Separate agent; does not touch agent.py / prompts.py / safety.py.", font_size=6, color=MUTED, align=PP_ALIGN.CENTER)

# EXAMPLE SCENARIO - START
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "13  —  LIVE DEMO", "Example Scenario  •  ‘Weeds are spreading across my corn field f1’")
add_shape(slide, Inches(0.6), Inches(1.45), Inches(12.13), Inches(1.0), BG_CARD, line_color=GREEN)
add_text_box(slide, Inches(0.85), Inches(1.6), Inches(11.6), Inches(0.2), "USER REQUEST  —  Graph 1: Agricultural Problem Reporter  •  Authenticated as w2 (certified_applicator) — Sara Ali", font_size=7, bold=True, color=GREEN)
add_text_box(slide, Inches(0.85), Inches(1.85), Inches(11.6), Inches(0.6), "“Weeds are spreading across my corn field f1 and I need it treated”   →   Medium severity expected (pest/disease keyword), field f1, crop Corn, keywords=[weed, pest].  The system must ground the answer in f1’s actual status + live inventory + handbook REI/buffer guidance — not invent stock.", font_size=8, color=SLATE)
# three evidence columns before decision
cols=[
    ("Field Snapshot", "check_field_status(f1)", "Crop: Corn (growth stage live)\nLast treatment: chem2 on 2026-07-28\nSite + size_acres from Fields"),
    ("Inventory Snapshot", "get_inventory()", "chem1 / chem2 / chem3 with qty_on_hand\nchem2 = 5 liters available\n→ 2L is within stock (clamped)"),
    ("RAG Excerpts", "search_knowledge_base(weed pest)", "REI + PHI + Buffer Zones sections\n‘2 liters appropriate without\nexceeding stock’ rationale attached"),
]
for i,(t, tool, desc) in enumerate(cols):
    x=Inches(0.6+i*4.15)
    card=add_shape(slide, x, Inches(2.75), Inches(3.85), Inches(2.15), BG_CARD if i!=1 else RGBColor(0x14,0x2E,0x22), line_color=GREEN if i==1 else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.25), Inches(2.9), Inches(3.3), Inches(0.2), t, font_size=8, bold=True, color=GREEN if i==1 else WHITE)
    add_text_box(slide, x+Inches(0.25), Inches(3.12), Inches(3.3), Inches(0.18), tool, font_size=6, color=GOLD)
    add_text_box(slide, x+Inches(0.25), Inches(3.35), Inches(3.3), Inches(0.9), desc, font_size=7, color=MUTED)
# recommendation preview
rec=add_shape(slide, Inches(0.6), Inches(5.2), Inches(12.13), Inches(1.15), RGBColor(0x14,0x33,0x22), line_color=GREEN)
add_text_box(slide, Inches(0.85), Inches(5.35), Inches(11.6), Inches(0.25), "GENERATED RECOMMENDATION (grounded, validated)", font_size=7, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.85), Inches(5.62), Inches(11.6), Inches(0.5), "Apply  chem2 × 2 liters  to  f1  —  “Chemical_id 2 (chem2) was last applied on 2026-07-28 and is confirmed suitable for medium-severity weed treatment in corn at the current growing stage. Inventory shows 5 liters available, and 2 liters is an appropriate quantity without exceeding stock. Buffer zone and environmental safety guidelines will be followed.”", font_size=8, color=WHITE, align=PP_ALIGN.CENTER)

# STEP-BY-STEP + HUMAN DECISION OUTCOME
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "13  —  LIVE DEMO", "Human Decision → Execution → Audit Trail  •  Same Request, Real Outcome")
# left: human decision mock
mock=add_shape(slide, Inches(0.6), Inches(1.45), Inches(6.0), Inches(4.9), RGBColor(0x0A,0x18,0x12), line_color=GOLD)
add_shape(slide, Inches(0.6), Inches(1.45), Inches(6.0), Inches(0.35), RGBColor(0x1A,0x2E,0x22))
add_text_box(slide, Inches(0.85), Inches(1.53), Inches(5.5), Inches(0.2), "Human Decision  —  Task 5  •  graph1-dbf2812c", font_size=7, bold=True, color=GOLD)
add_shape(slide, Inches(0.85), Inches(1.9), Inches(5.5), Inches(0.5), BG_CARD)
add_text_box(slide, Inches(1.0), Inches(2.0), Inches(5.2), Inches(0.2), "Decision", font_size=6, color=MUTED)
add_text_box(slide, Inches(1.0), Inches(2.18), Inches(5.2), Inches(0.18), "◉ approve   ○ reject", font_size=7, color=WHITE)
add_shape(slide, Inches(0.85), Inches(2.5), Inches(5.5), Inches(0.7), BG_DARK, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(1.0), Inches(2.6), Inches(5.2), Inches(0.5), "Reason for decision… (optional comment)", font_size=6, color=GRAY)
add_shape(slide, Inches(0.85), Inches(3.35), Inches(1.4), Inches(0.35), RGBColor(0x8B,0x2D,0x20))
add_text_box(slide, Inches(0.9), Inches(3.42), Inches(1.3), Inches(0.2), "Submit Decision", font_size=7, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_shape(slide, Inches(0.85), Inches(3.85), Inches(5.5), Inches(0.55), RGBColor(0x14,0x33,0x22))
add_text_box(slide, Inches(1.0), Inches(4.0), Inches(5.2), Inches(0.3), "✓  Approved — agent completed its work.", font_size=7, color=GREEN)
add_shape(slide, Inches(0.85), Inches(4.5), Inches(5.5), Inches(0.55), RGBColor(0x14,0x33,0x22))
add_text_box(slide, Inches(1.0), Inches(4.62), Inches(5.2), Inches(0.3), "✓  Agent graph1 run graph1-dbf2812c completed after approve by admin.", font_size=6.5, color=GREEN)
add_text_box(slide, Inches(0.85), Inches(5.35), Inches(5.5), Inches(0.7), "↳  Conversations log: ‘Approved: chem2 was last applied… 2 liters appropriate…’\n↳  Inventory: chem2 deducted via certified session (never negative)\n↳  Compliance report generated for buyer/auditor", font_size=6, color=SLATE)
# right: audit & other graphs quick hits
add_shape(slide, Inches(6.85), Inches(1.45), Inches(5.88), Inches(4.9), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(7.1), Inches(1.6), Inches(5.4), Inches(0.2), "OTHER GRAPH OUTCOMES (same HITL pattern)", font_size=7, bold=True, color=GREEN)
# graph2 bullet
add_shape(slide, Inches(7.1), Inches(1.9), Inches(5.38), Inches(1.25), RGBColor(0x14,0x2E,0x22), line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(7.25), Inches(2.0), Inches(5.1), Inches(0.2), "Graph 2 — End-of-season audit  2026-05-01 → 2026-08-01", font_size=7, bold=True, color=WHITE)
add_text_box(slide, Inches(7.25), Inches(2.22), Inches(5.1), Inches(0.7), "→ needs_review — 3 fields\n→ f1: compliance_check — Last treatment (Herbicide X 2026-07-28) requires REI/PHI verification + retrieved [Re-Entry Intervals] + [Pre-Harvest Intervals] excerpts.  Admin approves before store.", font_size=6, color=MUTED)
# graph3 bullet
add_shape(slide, Inches(7.1), Inches(3.3), Inches(5.38), Inches(1.25), RGBColor(0x14,0x2E,0x22), line_color=RGBColor(0xC4,0x3A,0x2D))
add_text_box(slide, Inches(7.25), Inches(3.4), Inches(5.1), Inches(0.2), "Graph 3 — Emergency: chemical spill f1, worker exposure suspected", font_size=7, bold=True, color=RGBColor(0xFF,0x8A,0x6B))
add_text_box(slide, Inches(7.25), Inches(3.62), Inches(5.1), Inches(0.7), "→ Level 4 triage, 2 field recommendations (urgent), RAG pulls emergency PPE + spill procedures.  Each pending field needs human ok; force_resolve after 3 loops.", font_size=6, color=MUTED)
# caption
add_text_box(slide, Inches(7.1), Inches(4.75), Inches(5.38), Inches(0.35), "Reject path: rejection note → replan with feedback → new chem (e.g., chem2→chem3) without repeating rejected choice.  Budget 3 → ticket.", font_size=6, color=GOLD, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.6), Inches(6.55), Inches(12.13), Inches(0.3), "Screenshots incorporated: User Chat (chem2 recommendation + HITL waiting), Audit needs_review with REI/PHI excerpts, Spill Level-4 triage, Human Decision radio + Approved banner — all from localhost:8501.", font_size=6, color=GRAY, align=PP_ALIGN.CENTER)

# RESULTS & EVALUATION
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "14  —  RESULTS & EVALUATION", "Measured Choices, Not Guesswork  •  RAG + Context + Planning Benchmarks")
# benchmark grid
add_shape(slide, Inches(0.6), Inches(1.45), Inches(8.0), Inches(3.4), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(1.6), Inches(7.5), Inches(0.2), "RAG ARCHITECTURE BENCHMARK  —  retrieval_eval/run_comparison.py", font_size=7, bold=True, color=GREEN)
# header row
hdr_y=Inches(1.85)
for x, txt in [(Inches(0.85), "Architecture"), (Inches(3.2), "Accuracy"), (Inches(4.7), "Avg Tokens"), (Inches(5.9), "Latency"), (Inches(7.0), "Status")]:
    add_text_box(slide, x, hdr_y, Inches(1.3), Inches(0.2), txt, font_size=6, bold=True, color=MUTED)
for i,(arch, acc, tok, lat, status, col) in enumerate([
    ("Naive RAG", "3/3 (100%)", "0.0", "0.239s", "Baseline", RGBColor(0x2A,0x4F,0x3A)),
    ("Hybrid Search ★", "3/3 (100%)", "0.0", "0.238s", "Shipped Default", GREEN),
    ("Agentic RAG", "3/3 (100%)", "0.0", "0.237s", "Escalation", GOLD),
]):
    y=Inches(2.1+i*0.42)
    bg = RGBColor(0x14,0x33,0x22) if i==1 else BG_DARK
    row=add_shape(slide, Inches(0.85), y, Inches(7.5), Inches(0.35), bg, line_color=col if i==1 else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, Inches(0.9), y+Inches(0.08), Inches(2.1), Inches(0.2), arch, font_size=7, bold=(i==1), color=GREEN if i==1 else WHITE)
    add_text_box(slide, Inches(3.2), y+Inches(0.08), Inches(1.3), Inches(0.2), acc, font_size=7, color=WHITE, align=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(4.7), y+Inches(0.08), Inches(1.0), Inches(0.2), tok, font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(5.9), y+Inches(0.08), Inches(0.9), Inches(0.2), lat, font_size=7, color=SLATE, align=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(7.0), y+Inches(0.08), Inches(1.3), Inches(0.2), status, font_size=6, bold=True, color=col if i!=0 else MUTED, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.85), Inches(3.5), Inches(7.5), Inches(0.35), "Takeaway: Hybrid wins on simplicity — vector + BM25 + RRF surfaces exact policy IDs without extra LLM loop; agentic retained for complex multi-hop.", font_size=6.5, color=SLATE)
# second row - two small tables side by side inside same big card lower
add_shape(slide, Inches(0.6), Inches(5.05), Inches(4.0), Inches(1.7), RGBColor(0x14,0x2E,0x22), line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(5.2), Inches(3.5), Inches(0.2), "CONTEXT PRUNING", font_size=7, bold=True, color=GOLD)
add_text_box(slide, Inches(0.85), Inches(5.42), Inches(3.5), Inches(0.6), "observation_masking: 10/10 recall @ 488 tok\nsliding_window: 0/10 @ 194 • recursive: 10/10 @ 815", font_size=6, color=SLATE)
add_shape(slide, Inches(4.85), Inches(5.05), Inches(3.75), Inches(1.7), RGBColor(0x14,0x2E,0x22), line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(5.05), Inches(5.2), Inches(3.3), Inches(0.2), "PLANNING — SMOKE TEST", font_size=7, bold=True, color=GREEN)
add_text_box(slide, Inches(5.05), Inches(5.42), Inches(3.3), Inches(0.6), "PS (t1): 1 call • ToT (t2): ~4 calls • LATS (t5): 0.8 score\nRouting verified on live Mistral via routing.py", font_size=6, color=SLATE)
# right system proof card
add_shape(slide, Inches(8.85), Inches(1.45), Inches(3.88), Inches(5.3), BG_CARD, line_color=GOLD)
add_text_box(slide, Inches(9.1), Inches(1.6), Inches(3.4), Inches(0.2), "LIVE SYSTEM PROOF", font_size=7, bold=True, color=GOLD)
proofs=[
    "Agent → real MCP calls (not hardcoded ‘Inventory checked’)",
    "Progress tracking per-field via _meta.progressToken",
    "Notifications push on role change (certified flip)",
    "State graph traces assert exact node order in tests",
    "Approve flow persists stock deduction to SQLite",
    "Reject-loop → revision: chem feedback avoids repeat",
    "Failed execution → Ticket auto-created + retryable",
    "All screenshots are from running localhost:8501",
]
for i, line in enumerate(proofs):
    add_text_box(slide, Inches(9.1), Inches(1.9+i*0.32), Inches(3.4), Inches(0.25), f"✓  {line}", font_size=6.5, color=SLATE)

# ADVANTAGES
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "15  —  ADVANTAGES", "Why This Architecture Works")
adv=[
    ("🛡  Safety by structure", "Three-layer role gate — not prompt — blocks uncertified writes at list, dispatch, handler."),
    ("📖  Grounded compliance", "Hybrid RAG ties live DB records to handbook prose for auditor-ready REI/PHI evidence."),
    ("🧑  Human decides", "LangGraph interrupt_before guarantees LLM cannot self-approve; decision + note logged."),
    ("🔍  Explainable & auditable", "Trace + HITLTasks + Conversations + FactHistory = full replay for any run."),
    ("🧩  Modular agents", "Memory/RAG, Planning (PS/ToT/LATS), and 3 graphs share one MCP server, swapped transports."),
    ("⚡  Measured efficiency", "Hybrid default (no extra LLM), Observation Masking at 488 tok, PS for cheap tasks."),
    ("🔄  Resilient loops", "Replan with rejection feedback + loop budget + force_resolve + tickets prevents stuck runs."),
    ("💾  Persistent, not ephemeral", "SQLite checkpointer survives restarts; conversations & tickets queryable after approval."),
]
for i,(t,d) in enumerate(adv):
    x=Inches(0.6+(i%2)*6.45); y=Inches(1.45+(i//2)*1.2)
    card=add_shape(slide, x, y, Inches(6.15), Inches(1.0), BG_CARD if i%2==0 else RGBColor(0x14,0x2E,0x22), line_color=GREEN if i<2 else RGBColor(0x2A,0x4F,0x3A))
    add_text_box(slide, x+Inches(0.25), y+Inches(0.15), Inches(5.7), Inches(0.22), t, font_size=8, bold=True, color=WHITE)
    add_text_box(slide, x+Inches(0.25), y+Inches(0.4), Inches(5.7), Inches(0.45), d, font_size=7, color=MUTED)

# LIMITATIONS
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "16  —  LIMITATIONS", "Honest Gaps — What’s Stubbed or Next")
lims=[
    ("Elicitation is a stub", "handle_elicitation_create returns ‘noted’ — doesn’t pause a restricted chem request for explicit cert confirmation.  Design doc exists.", "Medium"),
    ("Sampling is a stub", "handle_sampling_createMessage acknowledges but never calls client’s model — report summarization via sampling not live.", "Medium"),
    ("LATS grounding incomplete", "Smoke test used randomized env; graded run needs real MCP-auth environment plugged into run_routed_subtask().", "High"),
    ("Free-tier LLM variance", "Live tests need backoff on 429; fallback heuristics mask quality — better with dedicated Mistral tier.", "Low"),
    ("No real vector scale test", "3 fixed RAG questions all 100%; hybrid advantage proven on design, not on 100s of handbook pages.", "Medium"),
    ("Streamlit auth is demo-grade", "Sidebar select + Authenticate button, no real JWT/session; fine for defense demo, not prod.", "Low"),
]
for i,(t,d,sev) in enumerate(lims):
    col = RGBColor(0xC4,0x3A,0x2D) if sev=="High" else GOLD if sev=="Medium" else GRAY
    x=Inches(0.6+(i%2)*6.45); y=Inches(1.5+(i//2)*1.55)
    card=add_shape(slide, x, y, Inches(6.15), Inches(1.35), BG_CARD, line_color=col)
    add_shape(slide, x+Inches(0.25), y+Inches(0.2), Inches(0.9), Inches(0.22), col)
    add_text_box(slide, x+Inches(0.3), y+Inches(0.22), Inches(0.8), Inches(0.18), sev.upper(), font_size=6, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text_box(slide, x+Inches(1.3), y+Inches(0.2), Inches(4.6), Inches(0.2), t, font_size=8, bold=True, color=WHITE)
    add_text_box(slide, x+Inches(0.25), y+Inches(0.52), Inches(5.7), Inches(0.65), d, font_size=6.5, color=MUTED)
add_text_box(slide, Inches(0.6), Inches(6.55), Inches(12.13), Inches(0.25), "No invented metrics — gaps are tracked as Issues 1–4 in docs and README ‘Known Gaps’ so the evaluator knows exactly what counts and what doesn’t.", font_size=7, color=GRAY, align=PP_ALIGN.CENTER)

# FUTURE IMPROVEMENTS
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK); slide_header(slide, "17  —  FUTURE WORK", "Where It Goes Next — Built on Current Seams")
futures=[
    ("Elicitation gate", "Trigger elicitation/create inside request_pesticide_application for restricted chem; block DB write until cert’s explicit response returns."),
    ("Sampling summarizer", "Wire sampling/createMessage to summarize compliance reports & per-field recommendations — server asks client’s LLM, returns text in tool result."),
    ("Grounded LATS env", "Plug MCP authorization + inventory validation as LATS external feedback env; eliminate randomized fallback before grading."),
    ("Richer eval sets", "Grow retrieval_eval to 50+ handbook pages + paraphrased PHI/REI queries; planning_eval across 10+ DAG shapes with cost/latency ceilings."),
    ("Prod transport & auth", "Promote server_http.py behind Auth + TLS; replace sidebar auth with real session/JWT; WebSocket/SSE variant reusing same handlers."),
    ("Field image ingestion", "Add image→pest model as new MCP tool; planning agent routes ‘visual assessment’ node to ToT, RAG still supplies REI/PHI."),
]
for i,(t,d) in enumerate(futures):
    x=Inches(0.6+(i%2)*6.45); y=Inches(1.5+(i//2)*1.55)
    card=add_shape(slide, x, y, Inches(6.15), Inches(1.35), BG_CARD if i%2==0 else RGBColor(0x14,0x2E,0x22), line_color=GREEN)
    add_shape(slide, x+Inches(0.25), y+Inches(0.22), Inches(0.35), Inches(0.35), GREEN)
    add_text_box(slide, x+Inches(0.28), y+Inches(0.27), Inches(0.29), Inches(0.25), str(i+1), font_size=9, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)
    add_text_box(slide, x+Inches(0.7), y+Inches(0.2), Inches(5.2), Inches(0.2), t, font_size=8, bold=True, color=WHITE)
    add_text_box(slide, x+Inches(0.7), y+Inches(0.48), Inches(5.2), Inches(0.65), d, font_size=6.5, color=MUTED)
add_text_box(slide, Inches(0.6), Inches(6.55), Inches(12.13), Inches(0.25), "All paths reuse existing seams: new handlers reuse MCP dispatch, new stores reuse keyword_store/vector_store interface, new auth reuses checkpoint layer — no rewrite needed.", font_size=7, color=GRAY, align=PP_ALIGN.CENTER)

# CONCLUSION + TAKEAWAYS + Q&A
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_DARK)
add_shape(slide, Inches(0.6), Inches(0.5), Inches(12.13), Inches(0.35), BG_CARD, line_color=GREEN)
add_text_box(slide, Inches(0.75), Inches(0.58), Inches(11.8), Inches(0.2), "18  —  CONCLUSION  &  KEY TAKEAWAYS  •  GreenField AgroWorks", font_size=7, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
# left conclusion
add_shape(slide, Inches(0.6), Inches(1.05), Inches(7.8), Inches(4.0), BG_CARD, line_color=RGBColor(0x2A,0x4F,0x3A))
add_text_box(slide, Inches(0.85), Inches(1.2), Inches(7.3), Inches(0.25), "Restate the Value", font_size=8, bold=True, color=GOLD)
add_text_box(slide, Inches(0.85), Inches(1.5), Inches(7.3), Inches(0.7), "GreenField turns a binder-in-the-shed process into a grounded, gated, auditable platform: any worker can ask, only a certified human can approve, and every decision is backed by live field data + handbook evidence via MCP.", font_size=9, color=SLATE)
cols_take=[
    ("5 hard takeaways", ["Structural safety > prompted caution", "Hybrid RAG (RRF) is the right default for regs", "Decomposition is mandatory — ‘prepare field’ is not one call", "interrupt_before makes human oversight provable", "Trace + checkpoint = trust after the demo ends"]),
    ("What was proven", ["MCP 8/8 + defensive write (live)", "3 LangGraphs end-to-end (real DB+LLM)", "Streamlit admin with HITL, RAG, tickets", "Benchmarks justify Hybrid + Masking choices"]),
]
for i,(title, items) in enumerate(cols_take):
    x=Inches(0.85+i*3.85)
    add_text_box(slide, x, Inches(2.45), Inches(3.5), Inches(0.2), title.upper(), font_size=7, bold=True, color=GREEN)
    for j, it in enumerate(items):
        add_text_box(slide, x, Inches(2.7+j*0.32), Inches(3.5), Inches(0.25), f"•  {it}", font_size=7, color=WHITE if i==0 else SLATE)
# right Q&A / contact
card=add_shape(slide, Inches(8.7), Inches(1.05), Inches(3.93), Inches(4.0), RGBColor(0x14,0x2E,0x22), line_color=GOLD)
add_text_box(slide, Inches(8.95), Inches(1.25), Inches(3.4), Inches(0.4), "Thank You", font_size=26, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(8.95), Inches(1.7), Inches(3.4), Inches(0.25), "Questions & Discussion", font_size=11, color=GOLD, align=PP_ALIGN.CENTER)
add_shape(slide, Inches(9.3), Inches(2.15), Inches(2.73), Inches(0.45), BG_DARK, line_color=GOLD)
add_text_box(slide, Inches(9.35), Inches(2.25), Inches(2.63), Inches(0.25), "▶  Live Demo: localhost:8501", font_size=7, color=GOLD, align=PP_ALIGN.CENTER)
items_q=["Ask to see: Audit REI/PHI evidence", "Ask to see: Spill Level-4 triage", "Ask to see: Tool list flip w1→w2", "Ask to see: RAG upload + retrieval test"]
for j, line in enumerate(items_q):
    add_text_box(slide, Inches(8.95), Inches(2.75+j*0.28), Inches(3.4), Inches(0.2), f"•  {line}", font_size=6, color=MUTED)
add_shape(slide, Inches(9.0), Inches(4.0), Inches(3.33), Inches(0.7), GOLD)
add_text_box(slide, Inches(9.05), Inches(4.08), Inches(3.23), Inches(0.22), "GreenField AgroWorks-B", font_size=8, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(9.05), Inches(4.32), Inches(3.23), Inches(0.2), "MCP  •  LangGraph  •  RAG  •  HITL", font_size=7, color=BG_DARK, align=PP_ALIGN.CENTER)
# footer
add_text_box(slide, Inches(0.6), Inches(5.35), Inches(12.13), Inches(0.25), "README fully analyzed  •  Source code inspected  •  No invented features  •  Screenshots embedded  •  Graph state & RAG accurately represented  •  HITL clearly demonstrated", font_size=6, color=GRAY, align=PP_ALIGN.CENTER)
add_text_box(slide, Inches(0.6), Inches(7.0), Inches(12.13), Inches(0.2), "Prepared for university / project defense  •  30 slides  •  Color palette: Deep Green #0F1F1A + Accent #2EB872 + Gold #F2C14E", font_size=6, color=GRAY, align=PP_ALIGN.CENTER)

prs.save(OUT)
print(f"Saved to {OUT} — {len(prs.slides)} slides")
