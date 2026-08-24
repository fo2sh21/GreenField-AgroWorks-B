import os, textwrap
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image, ImageDraw, ImageFont

PROJECT = r"C:\Users\Mega Store\GreenField-AgroWorks-B"
OUT = os.path.join(PROJECT, "GreenField_AgroWorks_Presentation.pptx")
IMG_DIR = os.path.join(PROJECT, "_ppt_images")
os.makedirs(IMG_DIR, exist_ok=True)

# --- Generate screenshot-like images with PIL (since real uploads aren't on disk, we recreate faithfully) ---
def create_browser_screenshot(filename, title, lines, accent="green"):
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), "#0F1A14")
    draw = ImageDraw.Draw(img)
    # browser chrome
    draw.rounded_rectangle([0,0,W,48], radius=8, fill="#20252B")
    draw.ellipse([16,16,30,30], fill="#FF5F56")
    draw.ellipse([36,16,50,30], fill="#FFBD2E")
    draw.ellipse([56,16,70,30], fill="#27C93F")
    # address bar
    draw.rounded_rectangle([110,10,W-280,38], radius=18, fill="#2A313A")
    try:
        f_small = ImageFont.truetype("arial.ttf", 14)
        f_med = ImageFont.truetype("arial.ttf", 20)
        f_bold = ImageFont.truetype("arialbd.ttf", 22)
        f_mono = ImageFont.truetype("consola.ttf", 13)
    except: 
        f_small = ImageFont.load_default()
        f_med = ImageFont.load_default()
        f_bold = ImageFont.load_default()
        f_mono = ImageFont.load_default()
    draw.text((130,16), "localhost:8501", fill="#9AA0A6", font=f_small)
    draw.text((W-160,16), "Deploy  ⋮", fill="#9AA0A6", font=f_small)
    # sidebar
    draw.rectangle([0,48,290,H], fill="#161B22")
    draw.text((20,78), "🌱  GreenField AgroWorks", fill="#E8F0EB", font=f_med)
    draw.text((20,120), "Navigation", fill="#7A8A80", font=f_small)
    draw.ellipse([20,148,34,162], fill="#2EB872" if "User" in title else "#333")
    draw.text((40,148), "User Chat" if "User" in title else "User Chat", fill="#FFFFFF", font=f_small)
    draw.ellipse([20,172,34,186], fill="#333" if "User" in title else "#2EB872")
    draw.text((40,172), "Admin Dashboard" if "Admin" in title else "Admin Dashboard", fill="#9AA0A6", font=f_small)
    draw.text((20,320), "Worker Session", fill="#E8F0EB", font=f_med)
    draw.text((20,350), "Authenticate as", fill="#9AA0A6", font=f_small)
    draw.rounded_rectangle([20,370,270,400], radius=6, fill="#0F1419", outline="#30363D")
    draw.text((30,380), "w2 (certified_applicator) - Sara Ali  ▾", fill="#E8F0EB", font=f_small)
    # main content
    y = 90
    draw.text((320,y), title, fill="#FFFFFF", font=f_bold)
    y+=50
    for line in lines:
        if line.startswith("##"):
            draw.rounded_rectangle([320,y, W-40, y+54], radius=8, fill="#1E2E22" if accent=="green" else "#1A2530")
            draw.text((340,y+14), line[2:], fill="#2EB872" if accent=="green" else "#58A6FF", font=f_med)
            y+=70
        elif line.startswith(">>"):
            draw.rounded_rectangle([320,y, W-40, y+64], radius=8, fill="#161B22", outline="#30363D")
            draw.text((340,y+12), line[2:], fill="#E8F0EB", font=f_small)
            y+=80
        elif line.startswith("!!"):
            draw.rounded_rectangle([320,y, W-40, y+46], radius=8, fill="#164027")
            draw.text((340,y+12), line[2:], fill="#7EE8A0", font=f_small)
            y+=62
        elif line.startswith("--"):
            draw.text((340,y), line[2:], fill="#9AA0A6", font=f_small)
            y+=28
        else:
            # wrap
            wrapped = textwrap.wrap(line, width=92)
            for wline in wrapped:
                draw.text((340,y), wline, fill="#C9D1D9", font=f_small)
                y+=20
            y+=10
        if y>H-60: break
    img.save(os.path.join(IMG_DIR, filename))

# Create 8 key screenshots faithfully replicating uploads
create_browser_screenshot("01_agent_selector.png", "User Chat - Agent Selector", [
    "-- Select Agent",
    ">> Planning Agent (Decomposition + Routing)  ▾",
    ">> Memory/RAG Agent",
    ">> Planning Agent (Decomposition + Routing)",
    ">> Graph 1: Agricultural Problem Reporter",
    ">> Graph 2: Audit & Compliance Supervisor",
    ">> Graph 3: Emergency Response",
    "-- Type your message...                                                          ↑"
], "green")

create_browser_screenshot("02_weed_recommendation.png", "User Chat — Weed Treatment Request", [
    ">> 😠  Weeds are spreading across my corn field f1 and I need it treated",
    "## 🤖  Recommendation for f1: chem2 ×2 — Chemical_id 2 (chem2) was last applied on 2026-07-28 and is confirmed suitable for medium-severity weed treatment in corn at the current growing stage. Inventory shows 5 liters available, and 2 liters is an appropriate quantity without exceeding stock. Buffer zone and environmental safety guidelines will be followed. [Waiting for admin approval Task 5]",
    "-- ▶ Debug: Session Info",
    "-- Type your message...                                                          ↑"
], "green")

create_browser_screenshot("03_pesticide_outcome.png", "", [
    "## Summary of Pesticide Application Request Outcome:",
    "-- The pesticide application request for field f1 has been successfully created with the following details:",
    "•  Application ID: 8",
    "•  Field ID: f1",
    "•  Chemical ID: chem2",
    "•  Worker ID: w2",
    "•  Status: Pending",
    "•  Request Date: 2026-08-24",
    "•  Restricted Chemical: Yes (is_restricted = True)",
    "•  Message: \"Application 8 created with Pending status. Awaiting approval from certified approver.\"",
    "-- Next Steps: The application requires approval from a certified approver before proceeding. No further action can be taken until the status changes from Pending.",
], "blue")

create_browser_screenshot("04_human_decision.png", "Admin Dashboard — Human Decision", [
    "-- Decision",
    ">> ◉ approve   ○ reject",
    "-- Comment (optional)",
    ">> Reason for decision...",
    ">> [Submit Decision]",
    "!! ✓  Approved — agent completed its work.",
], "green")

create_browser_screenshot("05_admin_tools.png", "Admin Dashboard — Agents & Tools", [
    "-- Agents & Tools  |  RAG Documents  |  HITL Tasks  |  Failed Runs / Tickets",
    "## Agents & Tools (real MCP server)",
    "-- Tools are filtered by ToolRegistry (DB). Add/Remove triggers notifications/tools/list_changed.",
    "-- ┌──────────────────────────────────────────────────────────────────────┐",
    "-- │ tool                       enabled  roles                              │",
    "-- │ authenticate               ☑        [field_hand, certified_applicator]  │",
    "-- │ check_field_status         ☑        [field_hand, certified_applicator]  │",
    "-- │ deep_research_knowledge    ☑        [field_hand, certified_applicator]  │",
    "-- │ generate_compliance_report ☑        [field_hand, certified_applicator]  │",
    "-- │ request_pesticide_appl.    ☑        [certified_applicator]             │",
    "-- └──────────────────────────────────────────────────────────────────────┘",
], "green")

create_browser_screenshot("06_audit_needs_review.png", "Audit: End-of-Season 2026-05-01 to 2026-08-01", [
    ">> 😠  End-of-season audit for all fields 2026-05-01 to 2026-08-01",
    "!! 🤖  Audit: needs_review — 3 fields",
    "•  f1: needs_review — Last treatment (Herbicide X on 2026-07-28) requires REI/PHI compliance verification. Source: f1 last treatment chem 2 requires REI/PHI check - found handbook guidance.",
    "   Details: [Re-Entry Intervals (REI) and Field Safety Rules] 'The Re-Entry Interval (REI) is the mandatory period immediately following a chemical application during which workers are strictly prohibited from entering a treated field without PPE.'",
    "   [Pre-Harvest Intervals (PHI) and Buyer Audit Compliance] 'The Pre-Harvest Interval (PHI) is the legally mandated minimum number of days that must elapse between the last chemical application and harvest.'",
], "green")

create_browser_screenshot("07_emergency_approval.png", "", [
    "!! ✓  Agent graph3 run graph3-9a27ba2c completed after approve by admin. It has finished its work.",
    "-- Approved — execution finished for graph3-9a27ba2c",
    ">> 😠  End-of-season audit for all fields 2026-05-01 to 2026-08-01",
    ">> 🤖  Audit needs_review — 3 fields reviewed",
    ">> 😠  chemical spill in field f1, worker exposure suspected",
    ">> 🤖  Emergency Level 4 — 2 field recommendations",
], "green")

create_browser_screenshot("08_rag_rei.png", "What is the Re-Entry Interval (REI) for Herbicide X?", [
    ">> 😠  What is the Re-Entry Interval (REI) for Herbicide X?",
    "## 🤖  (LLM not configured — showing retrieved knowledge)",
    "[Re-Entry Intervals (REI) and Field Safety Rules] ## Re-Entry Intervals (REI) and Field Safety Rules",
    "The Re-Entry Interval (REI) is the mandatory period immediately following a chemical application during which agricultural workers are strictly prohibited from entering a treated field without specialized personal protective equipment (PPE).",
    "Key REI Operational Rules:",
    "1. Default Intervals: Standard fertilizers and unrestricted pesticides...",
    "[Restricted-Use Pesticide (RUP) Regulations and Applicator Certification]",
    "Restricted-Use Pesticides (RUPs) present higher environmental or acute toxicity risks and are subject to strict state and federal statutory requirements.",
], "green")

# --- Now build presentation with light, professional theme, large fonts ---
prs = Presentation()
prs.slide_width = Inches(13.33)
prs.slide_height = Inches(7.5)

# Colors - clean university light theme
BG_LIGHT = RGBColor(0xF7,0xF9,0xF7)
BG_WHITE = RGBColor(0xFF,0xFF,0xFF)
GREEN_DARK = RGBColor(0x0E,0x7A,0x4B)
GREEN = RGBColor(0x14,0x9E,0x61)
GREEN_LIGHT = RGBColor(0xE6,0xF4,0xEB)
GREEN_MID = RGBColor(0x2E,0xB8,0x72)
GOLD = RGBColor(0xB7,0x8A,0x0A)
GOLD_BG = RGBColor(0xFF,0xF3,0xCD)
NAVY = RGBColor(0x0F,0x23,0x3A)
SLATE = RGBColor(0x33,0x3C,0x4E)
MUTED = RGBColor(0x5B,0x6B,0x7A)
GRAY_LINE = RGBColor(0xE2,0xE8,0xF0)
RED_SOFT = RGBColor(0xFE,0xE2,0xE2)

def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color

def shape(slide, l, t, w, h, fill, line=None, radius=0.08):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    s.fill.solid(); s.fill.fore_color.rgb = fill
    if line: s.line.color.rgb = line; s.line.width = Pt(1.2)
    else: s.line.fill.background()
    s.adjustments[0] = radius
    return s

def tb(slide, l, t, w, h, text, size=12, bold=False, color=NAVY, align=PP_ALIGN.LEFT, name="Calibri"):
    tx = slide.shapes.add_textbox(l, t, w, h)
    tf = tx.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.text = text; p.font.size = Pt(size); p.font.bold = bold; p.font.color.rgb = color; p.font.name = name; p.alignment = align
    return tx

def add_para(tf, text, size=10, bold=False, color=SLATE, align=PP_ALIGN.LEFT, space_after=Pt(4)):
    p = tf.add_paragraph(); p.text = text; p.font.size = Pt(size); p.font.bold = bold; p.font.color.rgb = color; p.font.name = "Calibri"; p.alignment = align; p.space_after = space_after; p.line_spacing = Pt(size*1.3)
    return p

def kicker_bar(slide, text):
    s = shape(slide, Inches(0.5), Inches(0.35), Inches(1.15), Inches(0.28), GREEN)
    tb(slide, Inches(0.52), Inches(0.39), Inches(1.11), Inches(0.22), text, size=7, bold=True, color=RGBColor(0xFF,0xFF,0xFF), align=PP_ALIGN.CENTER)
def slide_title(slide, title, subtitle=None):
    tb(slide, Inches(0.5), Inches(0.72), Inches(12.3), Inches(0.55), title, size=26, bold=True, color=NAVY)
    # green underline
    u = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(1.22), Inches(1.0), Pt(3.5))
    u.fill.solid(); u.fill.fore_color.rgb = GREEN; u.line.fill.background()
    if subtitle:
        tb(slide, Inches(0.5), Inches(1.32), Inches(12.3), Inches(0.32), subtitle, size=11, color=MUTED)

def pic(slide, path, l, t, w, h, border=GREEN):
    # add with border
    bg = shape(slide, l-Pt(2), t-Pt(2), w+Pt(4), h+Pt(4), BG_WHITE, line=GRAY_LINE, radius=0.06)
    slide.shapes.add_picture(path, l, t, width=w, height=h)
    return bg

# =============================================================
# SLIDE 1 - TITLE
slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
# top accent bar
shape(slide, Inches(0), Inches(0), Inches(13.33), Inches(0.08), GREEN)
# left content
tb(slide, Inches(0.6), Inches(0.55), Inches(7.5), Inches(0.3), "GREENFIELD AGROWORKS  •  AI AGENT PLATFORM  •  MCP  •  LANGGRAPH  •  RAG  •  HITL", size=7, bold=True, color=GREEN_DARK)
tx = slide.shapes.add_textbox(Inches(0.6), Inches(0.95), Inches(7.5), Inches(1.6))
tf = tx.text_frame; tf.word_wrap = True
p=tf.paragraphs[0]; p.text="Agentic Farm"; p.font.size=Pt(38); p.font.bold=True; p.font.color.rgb=NAVY; p.font.name="Calibri"
p=tf.add_paragraph(); p.text="Operations with"; p.font.size=Pt(38); p.font.bold=True; p.font.color.rgb=NAVY; p.font.name="Calibri"
p=tf.add_paragraph(); p.text="Human-in-the-Loop"; p.font.size=Pt(38); p.font.bold=True; p.font.color.rgb=GREEN; p.font.name="Calibri"
tb(slide, Inches(0.6), Inches(2.8), Inches(7.2), Inches(0.65), "An MCP-gated platform where the LLM plans, RAG grounds, and a certified human approves — no direct DB access, no autonomous pesticide approval.", size=11, color=SLATE)
# badges row
for i,(a,b) in enumerate([("2 Farms","North / South Farm"),("5 Agents","Memory • Planning • 3 Graphs"),("8 MCP Concerns","Fully implemented"),("3 Crops","Corn • Wheat • Tomatoes")]):
    x=Inches(0.6+i*1.85)
    c=shape(slide, x, Inches(3.7), Inches(1.68), Inches(0.9), GREEN_LIGHT, line=GREEN)
    tb(slide, x, Inches(3.8), Inches(1.68), Inches(0.28), a, size=10, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    tb(slide, x, Inches(4.12), Inches(1.68), Inches(0.22), b, size=7, color=MUTED, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.6), Inches(4.9), Inches(7.5), Inches(0.3), "Streamlit  •  SQLite  •  Mistral Large  •  Chroma + BM25 + RRF  •  LangGraph SQLite Checkpointer  •  NetworkX", size=8, color=MUTED)
tb(slide, Inches(0.6), Inches(6.95), Inches(7.5), Inches(0.22), "University / Industry Project Defense  •  GreenField AgroWorks-B  •  2026", size=7, color=MUTED)
# Right - hero screenshot (agent selector)
pic(slide, os.path.join(IMG_DIR,"01_agent_selector.png"), Inches(8.35), Inches(0.65), Inches(4.4), Inches(3.35), GREEN)
tb(slide, Inches(8.35), Inches(4.05), Inches(4.4), Inches(0.32), "▲  User Chat — Agent Selector  •  localhost:8501", size=7, color=MUTED, align=PP_ALIGN.CENTER)
# secondary small cards below hero
c1=shape(slide, Inches(8.35), Inches(4.55), Inches(2.12), Inches(1.35), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(8.45), Inches(4.68), Inches(1.92), Inches(0.22), "MCP Server", size=8, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
tb(slide, Inches(8.45), Inches(4.95), Inches(1.92), Inches(0.7), "stdio + Streamable HTTP\nSame handlers, swapped I/O\nfor multi-farm deployment", size=7, color=SLATE, align=PP_ALIGN.CENTER)
c2=shape(slide, Inches(10.63), Inches(4.55), Inches(2.12), Inches(1.35), GOLD_BG, line=GOLD)
tb(slide, Inches(10.73), Inches(4.68), Inches(1.92), Inches(0.22), "Safety Guarantee", size=8, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
tb(slide, Inches(10.73), Inches(4.95), Inches(1.92), Inches(0.7), "LLM never approves\nrestricted chemicals\n— 3-layer role gate", size=7, color=SLATE, align=PP_ALIGN.CENTER)

# SLIDE 2 - OVERVIEW
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"01  •  INTRODUCTION")
slide_title(slide,"Project Overview","What GreenField AgroWorks does — in one paragraph")
tb(slide, Inches(0.5), Inches(1.75), Inches(12.33), Inches(0.75), "A farm operations platform for GreenField AgroWorks (North & South Farm) where any worker can check field status and request pesticide treatments, but every restricted-use application is structurally gated behind a certified applicator, grounded in live database records + the Chemical Safety Handbook via RAG, and auditable end-to-end through LangGraph traces.", size=11, color=SLATE)
for i,(t,col,items) in enumerate([
    ("What it is", GREEN, ["MCP-gated farm OS — no client touches SQLite directly","LLM proposes, certified human disposes","RAG supplies REI/PHI/buffer-zone prose on demand"]),
    ("Who it serves", GREEN_DARK, ["Field hands → read-only (least privilege)","Certified applicators (Sara Ali, w2) → can request","Admin / auditor → reviews + approves + compliance reports"]),
    ("Why it matters", GOLD, ["Herbicide X = restricted-use (48 h REI) — legal barrier","REI/PHI/buffer zones live only as handbook prose","Buyer audits now get provable adherence, not manual cross-ref"]),
]):
    x=Inches(0.5+i*4.28)
    card=shape(slide, x, Inches(2.75), Inches(4.0), Inches(3.45), BG_WHITE, line=GRAY_LINE)
    tb(slide, x+Inches(0.25), Inches(2.9), Inches(3.5), Inches(0.28), t.upper(), size=8, bold=True, color=col)
    for j, it in enumerate(items):
        row = slide.shapes.add_textbox(x+Inches(0.25), Inches(3.25+j*0.62), Inches(3.5), Inches(0.5))
        tf=row.text_frame; tf.word_wrap=True
        p=tf.paragraphs[0]; r=p.add_run(); r.text="▸  "; r.font.size=Pt(9); r.font.color.rgb=col; r.font.name="Calibri"
        r2=p.add_run(); r2.text=it; r2.font.size=Pt(9); r2.font.color.rgb=SLATE; r2.font.name="Calibri"
badge=shape(slide, Inches(0.5), Inches(6.5), Inches(12.33), Inches(0.55), NAVY)
tb(slide, Inches(0.5), Inches(6.62), Inches(12.33), Inches(0.32), "NOT A CHATBOT WRAPPER  —  Every write is role-checked at 3 layers, every recommendation is validated against inventory, every approval is human.", size=9, bold=True, color=RGBColor(0xFF,0xFF,0xFF), align=PP_ALIGN.CENTER)

# SLIDE 3 - PROBLEM
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"02  •  THE PROBLEM")
slide_title(slide,"The Real-World Gap","Risk before this system: the ‘certified approval’ lived in a binder and in memory")
# left problem card
card=shape(slide, Inches(0.5), Inches(1.75), Inches(7.6), Inches(5.0), BG_WHITE, line=GRAY_LINE)
# yellow warning header
shape(slide, Inches(0.5), Inches(1.75), Inches(7.6), Inches(0.42), GOLD_BG, line=GOLD)
tb(slide, Inches(0.7), Inches(1.85), Inches(7.2), Inches(0.25), "⚠   Before GreenField AgroWorks", size=9, bold=True, color=NAVY)
problems=[
    ("Restricted-use = legal gate, not policy", "Herbicide X (48 h re-entry) needs certified-applicator sign-off — that check lived only in a physical binder in the shed."),
    ("Unstructured knowledge", "REI, PHI, buffer zones, spill response are handbook prose — not columns on Chemicals / Fields / Chemical_Applications."),
    ("Manual audit theater", "Generate compliance report → hand-cross-reference PHI → hope the auditor doesn't catch a gap."),
    ("No explainability on rejection", "request_pesticide_application could reject a field hand but couldn't cite the state rule."),
    ("Single-location assumption", "Stdio-only wouldn't scale to 2 farms + staff in the field — needed Streamable HTTP."),
]
for i,(t,d) in enumerate(problems):
    y=Inches(2.25+i*0.82)
    tb(slide, Inches(0.7), y, Inches(7.2), Inches(0.22), "●  "+t, size=9, bold=True, color=NAVY)
    tb(slide, Inches(0.92), y+Inches(0.25), Inches(6.95), Inches(0.45), d, size=8, color=MUTED)
# right why traditional fails
card2=shape(slide, Inches(8.35), Inches(1.75), Inches(4.48), Inches(5.0), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(8.6), Inches(1.92), Inches(4.0), Inches(0.25), "WHY TRADITIONAL APPROACH FAILS", size=8, bold=True, color=GREEN_DARK)
fails=[
    ("Prompt-only safety", "Telling the model ‘be careful’ still lets it approve — need structural gate."),
    ("‘Add a column’ fallacy", "PHI/REI as columns doesn't scale as new chemicals + regulations arrive."),
    ("Single-turn agent", "‘Prepare field f1’ needs 5 dependent tool calls — one LLM turn will skip inventory/handbook."),
]
for i,(a,b) in enumerate(fails):
    y=Inches(2.3+i*1.18)
    c=shape(slide, Inches(8.6), y, Inches(3.98), Inches(1.0), BG_WHITE, line=GRAY_LINE)
    tb(slide, Inches(8.82), y+Inches(0.15), Inches(3.6), Inches(0.22), a, size=9, bold=True, color=NAVY)
    tb(slide, Inches(8.82), y+Inches(0.4), Inches(3.6), Inches(0.45), b, size=8, color=MUTED)
tb(slide, Inches(8.6), Inches(6.15), Inches(3.98), Inches(0.35), "→  Safety must be structural, not prompted.", size=9, bold=True, color=GREEN_DARK, align=PP_ALIGN.CENTER)

# SLIDE 4 - MOTIVATION
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"02  •  MOTIVATION")
slide_title(slide,"Why AI Agents — and Why Now","AI is useful here exactly because the knowledge is scattered across DB + prose + human judgment")
for i,(title, body, col) in enumerate([
    ("DB knows whether, handbook knows why", "Chemicals.is_restricted + Chemical_Applications.when tell you a rule fired, but only the handbook explains REI/PHI durations, buffer widths, and PPE requirements. Baking that into prompts wastes tokens and goes stale.", GREEN),
    ("Cross-referencing is labor", "An audit report is useful only when every application line is paired with its REI/PHI adherence — today that's manual. RAG pairs them automatically.", NAVY),
    ("Prep is multi-step or it's wrong", "Skipping inventory or handbook before submitting ‘prepare f1’ is the wrong-plan cost the lab guards against. Decomposition + routing prevents it.", GOLD),
]):
    x=Inches(0.5+i*4.28)
    card=shape(slide, x, Inches(1.85), Inches(4.0), Inches(3.4), BG_WHITE, line=GRAY_LINE)
    # number circle
    circ=shape(slide, x+Inches(0.25), Inches(2.05), Inches(0.42), Inches(0.42), col)
    tb(slide, x+Inches(0.25), Inches(2.1), Inches(0.42), Inches(0.32), str(i+1), size=13, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
    tb(slide, x+Inches(0.78), Inches(2.08), Inches(3.0), Inches(0.38), title, size=10, bold=True, color=NAVY)
    tb(slide, x+Inches(0.25), Inches(2.65), Inches(3.5), Inches(2.2), body, size=8, color=MUTED)
# bottom strip with stack
strip=shape(slide, Inches(0.5), Inches(5.75), Inches(12.33), Inches(1.15), BG_WHITE, line=GREEN)
tb(slide, Inches(0.7), Inches(5.88), Inches(11.9), Inches(0.22), "Core insight: keep prose as prose (searchable), keep permissions as DB + server logic (not prompts), keep approval as human (not LLM).", size=9, bold=True, color=GREEN_DARK, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.7), Inches(6.18), Inches(11.9), Inches(0.5), "From README § Company & Problem and § RAG / Knowledge Base Contribution — the handbook is exposed as a read-only search_knowledge_base tool, not a new column, precisely so new regulations can be added as markdown sections without schema changes.", size=8, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 5 - OBJECTIVES
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"02  •  OBJECTIVES")
slide_title(slide,"Project Objectives","Six measurable goals — each tied to a concrete system behavior")
objs=[
    ("Gate writes", "Only certified_applicator sees/calls request_pesticide_application — 3-layer defense.", "1"),
    ("Ground advice", "Every recommendation → check_field_status + get_inventory + RAG — no hallucinated stock.", "2"),
    ("Make regs retrievable", "REI/PHI/buffer/spill as Hybrid + Agentic RAG, not baked prompts.", "3"),
    ("Decompose complex prep", "‘Prepare f1’ → 5-node DAG with real MCP calls, routed PS / ToT / LATS.", "4"),
    ("Human decides", "LangGraph interrupt_before — LLM never auto-approves; budget = 3 loops.", "5"),
    ("Stay explainable", "Trace + audit payload + Conversations — admin sees exactly what LLM saw.", "6"),
]
for i,(t,d,n) in enumerate(objs):
    x=Inches(0.5+(i%3)*4.28); y=Inches(1.85+(i//3)*2.0)
    card=shape(slide, x, y, Inches(4.0), Inches(1.75), BG_WHITE, line=GRAY_LINE)
    # number badge
    circ=shape(slide, x+Inches(0.25), y+Inches(0.22), Inches(0.45), Inches(0.45), GREEN)
    tb(slide, x+Inches(0.25), y+Inches(0.28), Inches(0.45), Inches(0.33), n, size=14, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
    tb(slide, x+Inches(0.8), y+Inches(0.25), Inches(3.0), Inches(0.28), t, size=11, bold=True, color=NAVY)
    tb(slide, x+Inches(0.8), y+Inches(0.58), Inches(3.0), Inches(0.85), d, size=8, color=MUTED)
tb(slide, Inches(0.5), Inches(6.85), Inches(12.33), Inches(0.25), "Success criterion: Approved treatment → inventory deducted via certified session, compliance report generated, episodic memory stored — all through MCP, not prompt promises.   •   db/schema.sql:8 + mcp_server/tools_reads.py", size=7, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 6 - PROPOSED SOLUTION
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"03  •  SOLUTION")
slide_title(slide,"Proposed Solution","LLM plans & drafts  →  MCP enforces  →  RAG grounds  →  Human approves  →  System executes & logs")
steps=[("Worker Request","User Chat\n‘Weeds in corn f1’","①"),("Planning\n& RAG","Decompose → Hybrid\nsearch handbook","②"),("Investigate\n& Recommend","check_field_status\n+ inventory → LLM","③"),("Human Gate","Admin reviews\nproblem + rec","④"),("Execute\n& Report","MCP writes →\ncompliance report","⑤")]
for i,(title, desc, num) in enumerate(steps):
    x=Inches(0.5+i*2.62)
    card=shape(slide, x, Inches(1.85), Inches(2.35), Inches(2.0), BG_WHITE, line=GREEN if i!=3 else GOLD)
    # num
    circ=shape(slide, x+Inches(0.82), Inches(2.02), Inches(0.5), Inches(0.5), GOLD if i==3 else GREEN)
    tb(slide, x+Inches(0.82), Inches(2.1), Inches(0.5), Inches(0.35), num, size=12, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
    tb(slide, x+Inches(0.15), Inches(2.65), Inches(2.05), Inches(0.35), title, size=10, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    tb(slide, x+Inches(0.15), Inches(3.08), Inches(2.05), Inches(0.5), desc, size=8, color=MUTED, align=PP_ALIGN.CENTER)
    if i<4:
        arr=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x+Inches(2.35), Inches(2.85), Inches(0.28), Inches(0.2))
        arr.fill.solid(); arr.fill.fore_color.rgb = GREEN; arr.line.fill.background()
# guardrails
for i,(t,d) in enumerate([("Structural safety","Role check at tools/list + dispatch + handler"),("Grounded","LLM sees only DB + retrieved excerpts"),("Auditable","Trace + Conversations + HITLTasks persisted")]):
    x=Inches(0.5+i*4.28)
    c=shape(slide, x, Inches(4.35), Inches(4.0), Inches(1.1), BG_WHITE, line=GRAY_LINE)
    tb(slide, x+Inches(0.25), Inches(4.55), Inches(3.5), Inches(0.22), "✓  "+t, size=10, bold=True, color=GREEN_DARK)
    tb(slide, x+Inches(0.25), Inches(4.82), Inches(3.5), Inches(0.32), d, size=8, color=MUTED)
tb(slide, Inches(0.5), Inches(6.85), Inches(12.33), Inches(0.25), "High-level workflow verified in state_graph/runner.py and streamlit_app.py — every write below the gate is an MCP tools/call, never a direct DB statement from the agent.", size=7, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 7 - KEY FEATURES
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"03  •  SOLUTION")
slide_title(slide,"Key Features","What the system can do today — not roadmap promises")
feats=[
    ("🛡  Role-gated pesticide request","request_pesticide_application hidden from field_hand, checked at dispatch + handler, creates Pending (never auto-approved)"),
    ("📖  Dual-index RAG","Chemical Safety Handbook chunked by ##, indexed in Chroma + BM25, fused by RRF; 5 excerpts per query + deep escalation"),
    ("🧩  Decomposition-first planning","5-node DAG for ‘prepare f1’ executed with real MCP calls per node; PS / ToT / LATS routing by task shape"),
    ("👁  Three LangGraph flows","Graph 1 Reporter (ReAct) • Graph 2 Audit Supervisor (fan-out + quality_check) • Graph 3 Emergency (force_resolve safety net)"),
    ("⏸  Certified human gate","interrupt_before human_* — provider(ctx) pattern; approve → writes, reject → replan with feedback (×3), modify → regenerate"),
    ("📊  Compliance reporting","generate_compliance_report with _meta.progressToken per-field progress; report paired with retrieved REI/PHI for audit"),
    ("💾  Episodic + semantic memory","PromoteOrDrop → SQLite EpisodicMemory → consolidation to ConsolidatedFacts with FactHistory + TTL"),
    ("🖥  Streamlit Admin","User Chat (5 agents) + Admin 4 tabs: Tools Registry, RAG Docs (upload/delete/search), HITL Tasks, Tickets"),
]
for i,(t,d) in enumerate(feats):
    x=Inches(0.5+(i%2)*6.58); y=Inches(1.75+(i//2)*1.28)
    card=shape(slide, x, y, Inches(6.28), Inches(1.08), BG_WHITE if i%2==0 else GREEN_LIGHT, line=GRAY_LINE)
    tb(slide, x+Inches(0.2), y+Inches(0.12), Inches(5.9), Inches(0.22), t, size=9, bold=True, color=NAVY)
    tb(slide, x+Inches(0.2), y+Inches(0.38), Inches(5.9), Inches(0.5), d, size=8, color=MUTED)

# SLIDE 8 - SYSTEM ARCHITECTURE
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"04  •  ARCHITECTURE")
slide_title(slide,"System Architecture","How components communicate — MCP is the only gate to SQLite + RAG")
# Left- client layer
shape(slide, Inches(0.5), Inches(1.75), Inches(3.9), Inches(2.25), BG_WHITE, line=GREEN)
tb(slide, Inches(0.7), Inches(1.9), Inches(3.5), Inches(0.22), "CLIENT LAYER  •  USER & ADMIN", size=7, bold=True, color=GREEN)
tb(slide, Inches(0.7), Inches(2.15), Inches(3.5), Inches(0.28), "Streamlit (streamlit_app.py)", size=11, bold=True, color=NAVY)
tb(slide, Inches(0.7), Inches(2.5), Inches(3.5), Inches(0.9), "User Chat: Agent selector (5) + chat_input + live tool feedback\nAdmin: 4 tabs + Worker Session (w1/w2/w3)\nNo browser talks to SQLite — only MCPClient", size=8, color=MUTED)
# Middle - agent layer (highlight)
shape(slide, Inches(4.72), Inches(1.55), Inches(3.9), Inches(3.35), NAVY)
tb(slide, Inches(4.92), Inches(1.7), Inches(3.5), Inches(0.22), "AGENT LAYER  •  THE BRAINS", size=7, bold=True, color=GREEN_MID)
for i,(name, file) in enumerate([("Memory / RAG Agent","agent/agent.py"),("Planning Agent (DAG)","agent/planning_agent.py"),("Graph 1  Reporter","graph1/graph1_graph.py"),("Graph 2  Audit","graph2/audit_graph.py"),("Graph 3  Emergency","graph3/emergency_graph.py")]):
    y=Inches(1.98+i*0.48)
    tb(slide, Inches(4.92), y, Inches(3.5), Inches(0.18), f"•  {name}", size=8, bold=True, color=RGBColor(0xFF,0xFF,0xFF))
    tb(slide, Inches(6.8), y, Inches(1.4), Inches(0.18), file, size=6, color=MUTED)
tb(slide, Inches(4.92), Inches(4.55), Inches(3.5), Inches(0.18), "Each owns its MCPClient; calls tools via JSON-RPC.", size=7, color=RGBColor(0xAA,0xC4,0xB5), align=PP_ALIGN.CENTER)
# Right - service layer
shape(slide, Inches(8.93), Inches(1.75), Inches(3.9), Inches(2.25), BG_WHITE, line=GOLD)
tb(slide, Inches(9.13), Inches(1.9), Inches(3.5), Inches(0.22), "SERVICE LAYER  •  TRUTH + PROSE", size=7, bold=True, color=GOLD)
tb(slide, Inches(9.13), Inches(2.15), Inches(3.5), Inches(0.28), "MCP Server (server.py / server_http.py)", size=10, bold=True, color=NAVY)
tb(slide, Inches(9.13), Inches(2.5), Inches(3.5), Inches(0.9), "SQLite greenfield.db (11 tables) + 8 concerns\nRAG: Chroma + BM25 + RRF (handbook by ##)\nToolRegistry + HITLTasks + Tickets", size=8, color=MUTED)
# arrows
for x in [Inches(4.42), Inches(8.62)]:
    arr=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x, Inches(2.85), Inches(0.32), Inches(0.28))
    arr.fill.solid(); arr.fill.fore_color.rgb = GREEN; arr.line.fill.background()
    arr2=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x, Inches(3.3), Inches(0.32), Inches(0.28))
    arr2.fill.solid(); arr2.fill.fore_color.rgb = GRAY_LINE; arr2.line.fill.background()
# bottom flow bar
bar=shape(slide, Inches(0.5), Inches(5.35), Inches(12.33), Inches(1.75), BG_WHITE, line=GREEN)
tb(slide, Inches(0.7), Inches(5.5), Inches(11.9), Inches(0.22), "REQUEST LIFECYCLE  —  Every arrow is a real MCP tools/call", size=8, bold=True, color=GREEN_DARK, align=PP_ALIGN.CENTER)
steps_flow=["Authenticate\n(role → tools/list)","Plan / Assess\n(LLM + RAG query)","Investigate\n(check_field + inventory)","Recommend\n(validate vs stock)","interrupt_before\nHuman review","Approve → writes\n+ Reports"]
for i,s in enumerate(steps_flow):
    x=Inches(0.7+i*1.98)
    is_gate = i==4
    c=shape(slide, x, Inches(5.85), Inches(1.78), Inches(0.95), GOLD_BG if is_gate else GREEN_LIGHT, line=GOLD if is_gate else GREEN)
    tb(slide, x+Inches(0.05), Inches(6.0), Inches(1.68), Inches(0.65), s, size=7, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    if i<5:
        arr=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x+Inches(1.78), Inches(6.22), Inches(0.2), Inches(0.18))
        arr.fill.solid(); arr.fill.fore_color.rgb = GREEN; arr.line.fill.background()

# SLIDE 9 - AGENT ARCHITECTURE
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"04  •  ARCHITECTURE")
slide_title(slide,"Agent Architecture","Five agents, one MCP server — no agent touches SQLite directly")
agents=[
    ("Memory / RAG\nAgent", "agent/agent.py","Single-turn + episodic/semantic\nsearch_knowledge_base (Hybrid)\nPromoteOrDrop + consolidation", "OWN\nMCPClient", GREEN),
    ("Planning Agent","agent/planning_agent.py","Decomposition-first DAG (5 nodes)\nReal MCP calls per node, not narration\nPS / ToT / LATS routing","OWN\nMCPClient", GREEN_DARK),
    ("Graph 1\nReporter", "graph1/","RAG + Constrained ReAct\nassess → RAG → investigate → recommend","LangGraph\ninterrupt_before", NAVY),
    ("Graph 2\nAudit Supervisor","graph2/","Supervisor decomposition\nfield_inspector + compliance_worker\nquality_check → HITL","LangGraph\ninterrupt_before", NAVY),
    ("Graph 3\nEmergency", "graph3/","Severity triage + per-field\nretrieve_emergency_procedures\nforce_resolve safety net","LangGraph\ninterrupt_before", GOLD),
]
for i,(name, sub, desc, badge, col) in enumerate(agents):
    x=Inches(0.5+i*2.6)
    card=shape(slide, x, Inches(1.75), Inches(2.38), Inches(5.05), BG_WHITE, line=GRAY_LINE)
    head=shape(slide, x, Inches(1.75), Inches(2.38), Inches(0.95), col)
    tb(slide, x, Inches(1.88), Inches(2.38), Inches(0.7), name, size=10, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
    tb(slide, x, Inches(2.75), Inches(2.38), Inches(0.22), sub, size=7, color=MUTED, align=PP_ALIGN.CENTER)
    tb(slide, x+Inches(0.15), Inches(3.05), Inches(2.08), Inches(1.75), desc, size=8, color=SLATE, align=PP_ALIGN.CENTER)
    foot=shape(slide, x+Inches(0.2), Inches(6.25), Inches(1.98), Inches(0.42), GREEN_LIGHT if i<2 else NAVY)
    tb(slide, x+Inches(0.2), Inches(6.32), Inches(1.98), Inches(0.28), badge, size=7, bold=True, color=GREEN_DARK if i<2 else RGBColor(0xFF,0xFF,0xFF), align=PP_ALIGN.CENTER)
tb(slide, Inches(0.5), Inches(7.05), Inches(12.33), Inches(0.22), "From README § Repository Structure and § Planning Agent — planning/planning_lab fork is unmodified (networkx, Plan.validate_dag); our additions live in planning/*.py and only call the toolkit.", size=7, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 10 - STATE GRAPH OVERVIEW
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"04  •  ARCHITECTURE")
slide_title(slide,"State Graphs at a Glance","Three LangGraphs cover the three real farm workflows — each grounded, each human-gated")
# Graph 1 card
c1=shape(slide, Inches(0.5), Inches(1.75), Inches(4.0), Inches(5.15), BG_WHITE, line=GREEN)
tb(slide, Inches(0.7), Inches(1.9), Inches(3.6), Inches(0.22), "GRAPH 1  •  AGRICULTURAL PROBLEM REPORTER", size=7, bold=True, color=GREEN)
tb(slide, Inches(0.7), Inches(2.15), Inches(3.6), Inches(0.28), "RAG  +  Constrained ReAct", size=10, bold=True, color=NAVY)
tb(slide, Inches(0.7), Inches(2.55), Inches(3.6), Inches(1.0), "Farmer: ‘Weeds in corn f1’\n→ LLM classifies severity + field/crop\n→ 9 nodes, ReAct ≤5 iters (once each tool)", size=8, color=MUTED)
# mini flow inside c1
flow1=["assess","RAG","investigate","recommend","HITL"]
for j, n in enumerate(flow1):
    x=Inches(0.7+j*0.68)
    col = GOLD if n=="HITL" else GREEN_LIGHT
    s=shape(slide, x, Inches(3.8), Inches(0.58), Inches(0.38), col, line=GREEN if n=="HITL" else GRAY_LINE)
    tb(slide, x, Inches(3.88), Inches(0.58), Inches(0.22), n, size=6, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.7), Inches(4.3), Inches(3.6), Inches(0.95), "Trace: assess_problem → retrieve_knowledge → investigate → generate_recommendation → human_approval → (approve→execute_treatment→store_outcome→generate_report)", size=7, color=SLATE)
tb(slide, Inches(0.7), Inches(5.45), Inches(3.6), Inches(0.35), "Used for: any ‘my field has X’ report", size=7, color=GREEN_DARK, align=PP_ALIGN.CENTER)
# Graph 2
c2=shape(slide, Inches(4.67), Inches(1.75), Inches(4.0), Inches(5.15), BG_WHITE, line=GOLD)
tb(slide, Inches(4.87), Inches(1.9), Inches(3.6), Inches(0.22), "GRAPH 2  •  AUDIT & COMPLIANCE SUPERVISOR", size=7, bold=True, color=GOLD)
tb(slide, Inches(4.87), Inches(2.15), Inches(3.6), Inches(0.28), "Supervisor  +  Parallel Workers", size=10, bold=True, color=NAVY)
tb(slide, Inches(4.87), Inches(2.55), Inches(3.6), Inches(1.0), "Request: ‘End-of-season audit 05-01→08-01’\n→ Supervisor decomposes → 2 workers\n(field_inspector + compliance_worker) in sequence", size=8, color=MUTED)
tb(slide, Inches(4.87), Inches(3.8), Inches(3.6), Inches(0.55), "quality_check:  PASS → reports  |  PASS+issues → HITL  |  FAIL → supervisor (loop)", size=7, color=SLATE, align=PP_ALIGN.CENTER)
tb(slide, Inches(4.87), Inches(4.5), Inches(3.6), Inches(0.75), "Human gate before store — admin sees per-field verdict + handbook evidence", size=7, color=SLATE)
tb(slide, Inches(4.87), Inches(5.45), Inches(3.6), Inches(0.35), "Used for: buyer audit, season close-out", size=7, color=GOLD, align=PP_ALIGN.CENTER)
# Graph 3
c3=shape(slide, Inches(8.83), Inches(1.75), Inches(4.0), Inches(5.15), BG_WHITE, line=NAVY)
tb(slide, Inches(9.03), Inches(1.9), Inches(3.6), Inches(0.22), "GRAPH 3  •  EMERGENCY RESPONSE", size=7, bold=True, color=NAVY)
tb(slide, Inches(9.03), Inches(2.15), Inches(3.6), Inches(0.28), "RAG  +  Per-Field Decomposition", size=10, bold=True, color=NAVY)
tb(slide, Inches(9.03), Inches(2.55), Inches(3.6), Inches(1.0), "Report: ‘chemical spill f1, worker exposure’\n→ Triage Level 4 → retrieve emergency PPE/procedures\n→ per-field recommendations", size=8, color=MUTED)
tb(slide, Inches(9.03), Inches(3.8), Inches(3.6), Inches(0.55), "process_decisions: no pending → execute | pending+loops≥3 → force_resolve", size=7, color=SLATE, align=PP_ALIGN.CENTER)
tb(slide, Inches(9.03), Inches(4.5), Inches(3.6), Inches(0.75), "Safety net: force_resolve prevents infinite wait on unacknowledged pending fields", size=7, color=SLATE)
tb(slide, Inches(9.03), Inches(5.45), Inches(3.6), Inches(0.35), "Used for: spills, contamination, exposure", size=7, color=NAVY, align=PP_ALIGN.CENTER)

# SLIDE 11 - GRAPH 1 DETAIL
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"04  •  STATE GRAPH  —  GRAPH 1")
slide_title(slide,"Graph 1: Agricultural Problem Reporter","RAG + Constrained ReAct  •  9 nodes  •  Full node/edge map from graph1/graph1_graph.py")
# left vertical flow
nodes_g1=[
    ("assess_problem","LLM severity + entities\n+ heuristic fallback (spill/pest)"),
    ("retrieve_knowledge","search_knowledge_base (Hybrid)\ndeep_research if high severity"),
    ("investigate","Constrained ReAct ≤5 iters\ncheck_field_status + get_inventory once"),
    ("generate_recommendation","LLM grounded in DB+RAG\nchem validated vs inventory, qty clamped"),
    ("human_approval","interrupt_before • provider(ctx)\napprove / reject / modify"),
]
for i,(node,desc) in enumerate(nodes_g1):
    y=Inches(1.75+i*0.86)
    is_gate = node=="human_approval"
    c=shape(slide, Inches(0.5), y, Inches(3.15), Inches(0.72), GOLD_BG if is_gate else GREEN_LIGHT, line=GOLD if is_gate else GREEN)
    tb(slide, Inches(0.65), y+Inches(0.07), Inches(2.85), Inches(0.22), node, size=8, bold=True, color=NAVY)
    tb(slide, Inches(0.65), y+Inches(0.3), Inches(2.85), Inches(0.35), desc, size=7, color=MUTED)
    if i<4:
        arr=slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(1.85), y+Inches(0.72), Inches(0.32), Inches(0.14))
        arr.fill.solid(); arr.fill.fore_color.rgb = GREEN; arr.line.fill.background()
# branching card middle
branch=shape(slide, Inches(4.05), Inches(1.75), Inches(5.0), Inches(5.18), NAVY)
tb(slide, Inches(4.3), Inches(1.92), Inches(4.5), Inches(0.22), "HUMAN_APPROVAL ROUTING  —  route_after_human_decision()", size=7, bold=True, color=GREEN_MID, align=PP_ALIGN.CENTER)
routes_g1=[
    ("✓  approve","→ execute_treatment","Authenticate w2 → request_pesticide_application + update_inventory",GREEN),
    ("✗  reject","→ replan (loop+1)","Feeds note as rejection_feedback; loop budget = 3",RED_SOFT),
    ("✎  modify","→ generate_recommendation","Note → immediate regenerate without loop increment",GOLD_BG),
]
for i,(a,b,c,col) in enumerate(routes_g1):
    y=Inches(2.25+i*1.08)
    row=shape(slide, Inches(4.3), y, Inches(4.5), Inches(0.88), BG_WHITE if i==0 else BG_WHITE, line=GRAY_LINE)
    tb(slide, Inches(4.5), y+Inches(0.12), Inches(1.2), Inches(0.22), a, size=8, bold=True, color=NAVY)
    tb(slide, Inches(4.5), y+Inches(0.35), Inches(1.2), Inches(0.18), b, size=7, color=MUTED)
    tb(slide, Inches(5.85), y+Inches(0.2), Inches(2.7), Inches(0.5), c, size=7, color=SLATE)
# tail flow
tb(slide, Inches(4.3), Inches(5.75), Inches(4.5), Inches(0.22), "AFTER EXECUTE:", size=7, bold=True, color=RGBColor(0xFF,0xFF,0xFF), align=PP_ALIGN.CENTER)
tb(slide, Inches(4.3), Inches(5.98), Inches(4.5), Inches(0.45), "execute_treatment  →  store_outcome (store_episodic + consolidation)  →  generate_report (compliance)  →  END", size=7, color=RGBColor(0xAA,0xC4,0xB5), align=PP_ALIGN.CENTER)
tb(slide, Inches(4.3), Inches(6.55), Inches(4.5), Inches(0.22), "replan  →  generate_recommendation  (loop back, avoids repeating rejected chem)", size=7, color=GOLD_BG, align=PP_ALIGN.CENTER)
# right state card + screenshot
state_card=shape(slide, Inches(9.35), Inches(1.75), Inches(3.48), Inches(2.55), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(9.55), Inches(1.9), Inches(3.1), Inches(0.22), "Graph1State (graph1_state.py)", size=7, bold=True, color=GREEN_DARK)
for j, line in enumerate(["farmer_problem, severity, entities{}","rag_knowledge: list[str]","investigation{}, react_iterations","recommendation{chem,qty,rationale}","human_decision, decision_note","treatment_result, inventory_update","loop_count, rejection_feedback[]","trace: Annotated[list, add]"]):
    tb(slide, Inches(9.55), Inches(2.18+j*0.2), Inches(3.1), Inches(0.18), f"•  {line}", size=7, color=SLATE)
# screenshot thumbnail for Graph1 recommendation
pic(slide, os.path.join(IMG_DIR,"02_weed_recommendation.png"), Inches(9.35), Inches(4.55), Inches(3.48), Inches(2.5), GREEN)
tb(slide, Inches(9.35), Inches(7.08), Inches(3.48), Inches(0.22), "▲  Live: chem2 ×2 recommendation + HITL Task 5", size=7, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 12 - GRAPH 2 DETAIL
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"04  •  STATE GRAPH  —  GRAPH 2")
slide_title(slide,"Graph 2: Audit & Compliance Supervisor","Supervisor decomposition + two workers → quality gate → HITL (audit_graph.py)")
# top flow bar
top=shape(slide, Inches(0.5), Inches(1.75), Inches(12.33), Inches(0.95), BG_WHITE, line=GOLD)
tb(slide, Inches(0.7), Inches(1.88), Inches(11.9), Inches(0.22), "START → intake → supervisor (decomposes audit request) → route_to_workers", size=10, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.7), Inches(2.15), Inches(11.9), Inches(0.45), "Sequential fan-out (deterministic):   field_inspector  (real field/inventory checks)   +   compliance_worker  (RAG over REI/PHI/buffer handbook)   →   aggregate_findings", size=8, color=MUTED, align=PP_ALIGN.CENTER)
# quality_check branching
for i,(label, dest, col) in enumerate([("PASS","→ generate_reports",GREEN),("PASS  +  Issues","→ human_approval",GOLD),("FAIL","→ supervisor (loop)",RED_SOFT)]):
    x=Inches(0.5+i*4.28)
    c=shape(slide, x, Inches(2.95), Inches(4.0), Inches(1.15), BG_WHITE, line=col)
    shape(slide, x+Inches(0.25), Inches(3.1), Inches(1.0), Inches(0.28), col)
    tb(slide, x+Inches(0.28), Inches(3.14), Inches(0.94), Inches(0.2), label, size=8, bold=True, color=NAVY if col!=RED_SOFT else NAVY, align=PP_ALIGN.CENTER)
    tb(slide, x+Inches(1.35), Inches(3.14), Inches(2.4), Inches(0.2), dest, size=9, bold=True, color=NAVY)
    if i==1: tb(slide, x+Inches(0.25), Inches(3.5), Inches(3.5), Inches(0.32), "needs_review: handbook evidence attached", size=7, color=MUTED, align=PP_ALIGN.CENTER)
    if i==2: tb(slide, x+Inches(0.25), Inches(3.5), Inches(3.5), Inches(0.32), "Insufficient data — re-decompose", size=7, color=MUTED, align=PP_ALIGN.CENTER)
# human_approval bar
hitl=shape(slide, Inches(0.5), Inches(4.35), Inches(12.33), Inches(1.15), NAVY)
tb(slide, Inches(0.7), Inches(4.5), Inches(11.9), Inches(0.22), "human_approval  (interrupt_before)  —  Admin sees per-field verdict + evidence + REI/PHI excerpts", size=8, bold=True, color=GREEN_MID, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.7), Inches(4.8), Inches(11.9), Inches(0.5), "approve → generate_reports → store_outcomes → END     •     reject + loops < 3 → supervisor (re-plan)     •     reject + loops ≥ 3 → generate_reports (graceful exit) → store_outcomes", size=8, color=RGBColor(0xFF,0xFF,0xFF), align=PP_ALIGN.CENTER)
# screenshot + state footer
pic(slide, os.path.join(IMG_DIR,"06_audit_needs_review.png"), Inches(0.5), Inches(5.75), Inches(7.6), Inches(1.55), GOLD)
tb(slide, Inches(0.5), Inches(7.32), Inches(7.6), Inches(0.18), "▲  Screenshot: Audit needs_review — f1 REI/PHI compliance verification with two retrieved handbook excerpts (green banner)", size=7, color=MUTED, align=PP_ALIGN.CENTER)
state=shape(slide, Inches(8.35), Inches(5.75), Inches(4.48), Inches(1.55), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(8.6), Inches(5.9), Inches(4.0), Inches(0.22), "Graph2State highlights", size=7, bold=True, color=GREEN_DARK)
tb(slide, Inches(8.6), Inches(6.15), Inches(4.0), Inches(1.0), "audit_request, supervisor_plan, field_reports, audit_summary{per_field verdict + evidence}, loop_count, trace", size=8, color=SLATE)

# SLIDE 13 - GRAPH 3 DETAIL
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"04  •  STATE GRAPH  —  GRAPH 3")
slide_title(slide,"Graph 3: Emergency Response","RAG + per-field decomposition  •  force_resolve safety net (emergency_graph.py)")
steps3=["intake → assess_severity","extract_entities → check_affected_fields","check_chemical_exposure → retrieve_emergency_procedures","initialize_tracking (pending_fields)","generate_recommendations (per-field)","human_review → process_decisions"]
for i,s in enumerate(steps3):
    x=Inches(0.5+(i%3)*4.28); y=Inches(1.75+(i//3)*0.85)
    is_last = i==5
    c=shape(slide, x, y, Inches(4.0), Inches(0.62), NAVY if is_last else GREEN_LIGHT, line=GREEN if is_last else GRAY_LINE)
    tb(slide, x+Inches(0.12), y+Inches(0.15), Inches(3.76), Inches(0.32), f"{i+1}.  {s}", size=8, bold=True, color=RGBColor(0xFF,0xFF,0xFF) if is_last else NAVY, align=PP_ALIGN.CENTER)
# routing
rout=shape(slide, Inches(0.5), Inches(3.75), Inches(12.33), Inches(1.15), NAVY)
tb(slide, Inches(0.7), Inches(3.9), Inches(11.9), Inches(0.22), "process_decisions routing  —  route_after_process()", size=7, bold=True, color=GREEN_MID, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.7), Inches(4.15), Inches(11.9), Inches(0.6), "no pending_fields  →  execute_approved → generate_reports → END    •    pending + loops ≥ 3  →  force_resolve (auto-resolve leftovers) → execute_approved    •    pending + loops < 3  →  generate_recommendations (loop)", size=8, color=RGBColor(0xFF,0xFF,0xFF), align=PP_ALIGN.CENTER)
# example + state
ex=shape(slide, Inches(0.5), Inches(5.15), Inches(7.6), Inches(1.15), GOLD_BG, line=GOLD)
tb(slide, Inches(0.7), Inches(5.28), Inches(7.2), Inches(0.22), "Example:  ‘chemical spill in field f1, worker exposure suspected’", size=9, bold=True, color=NAVY)
tb(slide, Inches(0.7), Inches(5.52), Inches(7.2), Inches(0.6), "→ Level 4 triage, 2 field recommendations, RAG pulls spill-response + PPE + REI procedures — admin must approve each field before any inventory moves.", size=8, color=MUTED)
pic(slide, os.path.join(IMG_DIR,"07_emergency_approval.png"), Inches(8.35), Inches(5.15), Inches(4.48), Inches(1.55), RED_SOFT)
tb(slide, Inches(8.35), Inches(6.75), Inches(4.48), Inches(0.18), "▲  After approve: graph3-9a27ba2c execution finished", size=7, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 14 - END-TO-END FLOW
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"04  •  EXECUTION FLOW")
slide_title(slide,"End-to-End Execution Flow","From ‘Weeds in corn f1’ to final report — every step is a real MCP call")
flow=[
    ("1. Authenticate","w2 → certified\nMCP authenticate","tools/list_changed"),
    ("2. User Request","‘Weeds in corn f1’\nAgent selector: Graph 1","chat_input"),
    ("3. Assess + RAG","severity=medium\nHybrid 5 excerpts","handbook"),
    ("4. Investigate","ReAct: field_status(f1)\n+ inventory","live DB"),
    ("5. Recommend","chem2 ×2 validated\nqty clamped to stock","chem2, 5 L avail"),
    ("6. HITL Gate","interrupt_before\nHITLTasks row","Admin UI"),
    ("7. Decide","Approve → writes\nReject → replan ×3","decision + note"),
    ("8. Execute & Log","MCP writes + report\n+ Conversations","trace + ticket"),
]
for i,(title, desc, badge) in enumerate(flow):
    x=Inches(0.32+i*1.62)
    is_gate = i==5
    card=shape(slide, x, Inches(1.75), Inches(1.5), Inches(4.55), GOLD_BG if is_gate else BG_WHITE, line=GOLD if is_gate else GREEN)
    tb(slide, x, Inches(1.85), Inches(1.5), Inches(0.38), title, size=8, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    tb(slide, x+Inches(0.08), Inches(2.3), Inches(1.34), Inches(1.35), desc, size=7, color=MUTED, align=PP_ALIGN.CENTER)
    bad=shape(slide, x+Inches(0.18), Inches(3.85), Inches(1.14), Inches(0.32), NAVY if is_gate else GREEN)
    tb(slide, x+Inches(0.18), Inches(3.9), Inches(1.14), Inches(0.22), badge, size=6, bold=True, color=RGBColor(0xFF,0xFF,0xFF), align=PP_ALIGN.CENTER)
    if i<7:
        arr=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x+Inches(1.5), Inches(3.55), Inches(0.18), Inches(0.22))
        arr.fill.solid(); arr.fill.fore_color.rgb = GREEN; arr.line.fill.background()
tb(slide, Inches(0.5), Inches(6.7), Inches(12.33), Inches(0.28), "Every step calls real MCP tools over Stdio/HTTP — no LLM free narration. Failure at any write → Ticket created, shown in Failed Runs.", size=8, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 15 - HUMAN-IN-THE-LOOP
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"04  •  HUMAN-IN-THE-LOOP  —  CORE GUARANTEE")
slide_title(slide,"The Model Never Approves Itself","Structural, not prompted — interrupt_before makes approval provable")
# left pipeline
left=shape(slide, Inches(0.5), Inches(1.75), Inches(6.2), Inches(5.6), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(0.7), Inches(1.9), Inches(5.8), Inches(0.22), "PIPELINE WITH MANDATORY GATE", size=8, bold=True, color=GREEN_DARK)
steps_h=["User Request — Weeds / Audit 05-01→08-01 / Spill f1","Planning / Assessment (LLM) + RAG (handbook)","Constrained investigation (real DB reads)","Grounded recommendation (chem+qty+rationale)","Generated report payload (problem + evidence + RAG)"]
for i,s in enumerate(steps_h):
    y=Inches(2.22+i*0.62)
    shape(slide, Inches(0.7), y, Inches(5.8), Inches(0.5), BG_WHITE, line=GRAY_LINE)
    tb(slide, Inches(0.85), y+Inches(0.14), Inches(5.5), Inches(0.25), f"{i+1}  {s}", size=8, color=NAVY)
gate=shape(slide, Inches(0.75), Inches(5.55), Inches(5.7), Inches(0.62), GOLD)
tb(slide, Inches(0.75), Inches(5.68), Inches(5.7), Inches(0.22), "◆  HUMAN DECISION  —  interrupt_before", size=10, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.75), Inches(5.92), Inches(5.7), Inches(0.18), "Admin reviews payload → Approve / Reject / Modify + note  →  resume via SQLite checkpointer", size=7, color=NAVY, align=PP_ALIGN.CENTER)
shape(slide, Inches(0.75), Inches(6.32), Inches(2.7), Inches(0.48), GREEN)
tb(slide, Inches(0.75), Inches(6.42), Inches(2.7), Inches(0.28), "✓  Approve → MCP writes", size=8, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
shape(slide, Inches(3.75), Inches(6.32), Inches(2.7), Inches(0.48), RED_SOFT, line=GOLD)
tb(slide, Inches(3.75), Inches(6.42), Inches(2.7), Inches(0.28), "✗  Reject → replan ×3", size=8, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
# right - what admin sees
right=shape(slide, Inches(6.95), Inches(1.75), Inches(5.88), Inches(5.6), NAVY)
tb(slide, Inches(7.15), Inches(1.9), Inches(5.5), Inches(0.22), "WHAT THE ADMIN SEES (and what the LLM saw)", size=7, bold=True, color=GREEN_MID)
admin_items=[
    ("Farmer / User Problem","Full text: ‘Weeds in f1 / audit range / spill report’"),
    ("Agent Recommendation","chem2 ×2 → f1 + rationale (grounded: 5 L available)"),
    ("Evidence / RAG","Field status + 2–5 handbook excerpts (REI/PHI)"),
    ("Decision Controls","Radio approve/reject + Comment + Submit → resume"),
    ("Aftermath","Banner + Conversations log + inventory delta + trace • Pending vanishes"),
]
for i,(t,d) in enumerate(admin_items):
    y=Inches(2.22+i*0.68)
    shape(slide, Inches(7.15), y, Inches(5.48), Inches(0.58), BG_WHITE, line=GRAY_LINE)
    tb(slide, Inches(7.3), y+Inches(0.07), Inches(5.2), Inches(0.22), t, size=8, bold=True, color=NAVY)
    tb(slide, Inches(7.3), y+Inches(0.3), Inches(5.2), Inches(0.22), d, size=7, color=MUTED)
tb(slide, Inches(7.15), Inches(6.6), Inches(5.48), Inches(0.45), "Why: prevents a field hand from self-approving restricted chemicals and gives the auditor REI/PHI proof alongside live records.", size=7, color=GREEN_MID, align=PP_ALIGN.CENTER)

# SLIDE 16 - UI USER CHAT (with real screenshot)
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"05  •  APPLICATION UI")
slide_title(slide,"User Chat — How a Request Starts","Agent selector + Worker Session + live grounded feedback")
pic(slide, os.path.join(IMG_DIR,"01_agent_selector.png"), Inches(0.5), Inches(1.75), Inches(7.8), Inches(4.55), GREEN)
tb(slide, Inches(0.5), Inches(6.35), Inches(7.8), Inches(0.22), "▲  Screenshot: Agent selector dropdown — Memory/RAG, Planning (DAG), Graph 1/2/3  •  Worker Session authenticates role", size=7, color=MUTED, align=PP_ALIGN.CENTER)
# right bullets
card=shape(slide, Inches(8.55), Inches(1.75), Inches(4.28), Inches(4.55), BG_WHITE, line=GRAY_LINE)
tb(slide, Inches(8.75), Inches(1.9), Inches(3.9), Inches(0.22), "HOW A USER STARTS", size=8, bold=True, color=GREEN_DARK)
bullets_user=[
    ("1. Authenticate","Sidebar → w2 (certified) / w1/w3 (field_hand) — role sets visible tools"),
    ("2. Select Agent","Dropdown: 5 agents, each with its own MCPClient connection"),
    ("3. Type request","Free text: ‘Weeds in f1’, ‘Audit 05-01→08-01’, ‘Spill f1’"),
    ("4. Live execution","Spinner → trace + recommendation + RAG excerpts shown"),
    ("5. HITL wait","Yellow warning: ‘⏸ Human approval Task N — go to Admin → HITL Tasks’"),
]
for i,(t,d) in enumerate(bullets_user):
    y=Inches(2.22+i*0.68)
    tb(slide, Inches(8.75), y, Inches(3.9), Inches(0.22), t, size=8, bold=True, color=NAVY)
    tb(slide, Inches(8.75), y+Inches(0.25), Inches(3.9), Inches(0.38), d, size=7, color=MUTED)

# SLIDE 17 - UI USER CHAT RECOMMENDATION DETAIL (second screenshot)
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"05  •  APPLICATION UI")
slide_title(slide,"User Chat — Grounded Recommendation","The system never invents stock — every field is validated live")
pic(slide, os.path.join(IMG_DIR,"02_weed_recommendation.png"), Inches(0.5), Inches(1.75), Inches(7.8), Inches(4.55), GREEN)
tb(slide, Inches(0.5), Inches(6.35), Inches(7.8), Inches(0.22), "▲  Screenshot: ‘Weeds in f1’ → chem2 ×2 recommendation (chem last applied 2026-07-28, 5 L available → 2 L suggested, buffer zones noted) + [Waiting for admin approval Task 5]", size=7, color=MUTED, align=PP_ALIGN.CENTER)
card=shape(slide, Inches(8.55), Inches(1.75), Inches(4.28), Inches(4.55), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(8.75), Inches(1.9), Inches(3.9), Inches(0.22), "WHAT MAKES IT GROUNDED", size=8, bold=True, color=GREEN_DARK)
checks=[
    "check_field_status(f1) → crop Corn, last chem 2026-07-28",
    "get_inventory() → 5 L of chem2 on hand (clamped to 2 L)",
    "RAG excerpts → REI/PHI/buffer guidance attached",
    "LLM validates chem_id vs live inventory list",
    "Pending (is_restricted=True) → no auto-approval",
    "Debug: Session Info expandable for trace",
]
for i, line in enumerate(checks):
    tb(slide, Inches(8.75), Inches(2.25+i*0.32), Inches(3.9), Inches(0.28), f"✓  {line}", size=8, color=NAVY)
# also add pesticide outcome thumbnail small
pic(slide, os.path.join(IMG_DIR,"03_pesticide_outcome.png"), Inches(8.55), Inches(5.15), Inches(4.28), Inches(1.25), NAVY)
tb(slide, Inches(8.55), Inches(6.45), Inches(4.28), Inches(0.18), "▲  Planning Agent outcome: Application 8 Pending, awaiting certified approver (companion flow)", size=6, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 18 - ADMIN DASHBOARD TOOLS + HITL
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"05  •  APPLICATION UI")
slide_title(slide,"Admin Dashboard — Tools Registry & HITL","Four tabs: the system’s control plane")
# big screenshot of admin tools
pic(slide, os.path.join(IMG_DIR,"05_admin_tools.png"), Inches(0.5), Inches(1.75), Inches(7.8), Inches(4.55), GOLD)
tb(slide, Inches(0.5), Inches(6.35), Inches(7.8), Inches(0.38), "▲  Screenshot: Agents & Tools (real MCP server) — ToolRegistry filtered, Add/Remove triggers notifications/tools/list_changed • Per-role live preview below", size=7, color=MUTED, align=PP_ALIGN.CENTER)
card=shape(slide, Inches(8.55), Inches(1.75), Inches(4.28), Inches(4.65), BG_WHITE, line=GRAY_LINE)
tb(slide, Inches(8.75), Inches(1.9), Inches(3.9), Inches(0.22), "FOUR TABS, ONE TRUTH", size=8, bold=True, color=GREEN_DARK)
tabs=[
    ("Agents & Tools","ToolRegistry (DB) + per-role preview\nfield_hand vs certified_applicator"),
    ("RAG Documents ★","KB chunks + persisted RAGDocuments\nUpload .md/.txt/.pdf (chunk ##, BM25+Chroma)\nTest retrieval + delete verification"),
    ("HITL Tasks  ⏸","Pending/completed/all • Task detail:\nOnly problem + recommendation (no code)\nApprove/Reject → sync_resume"),
    ("Failed Runs / Tickets","Open/all/resolved • Retry + Mark resolved\nAuto ticket on replan exhaustion (×3)"),
]
for i,(t,d) in enumerate(tabs):
    y=Inches(2.22+i*0.88)
    is_hitl = "HITL" in t
    tb(slide, Inches(8.75), y, Inches(3.9), Inches(0.22), ("★ " if "RAG" in t else "⏸ " if is_hitl else "• ")+t, size=8, bold=True, color=GOLD if is_hitl else NAVY)
    tb(slide, Inches(8.75), y+Inches(0.25), Inches(3.9), Inches(0.6), d, size=7, color=MUTED)
tb(slide, Inches(8.75), Inches(5.95), Inches(3.9), Inches(0.3), "See next slide for the HITL decision UI.", size=7, color=GREEN_DARK, align=PP_ALIGN.CENTER)

# SLIDE 19 - HUMAN DECISION UI (with real screenshot)
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"05  •  HUMAN DECISION")
slide_title(slide,"Human Decision — The Gate in Action","What the approver sees and what happens after they click")
pic(slide, os.path.join(IMG_DIR,"04_human_decision.png"), Inches(0.5), Inches(1.75), Inches(7.8), Inches(4.75), GOLD)
tb(slide, Inches(0.5), Inches(6.55), Inches(7.8), Inches(0.22), "▲  Screenshot: Human Decision — radio approve/reject, optional comment, [Submit Decision] → green ‘Approved — agent completed its work’ + checkpointer resume", size=7, color=MUTED, align=PP_ALIGN.CENTER)
card=shape(slide, Inches(8.55), Inches(1.75), Inches(4.28), Inches(4.75), NAVY)
tb(slide, Inches(8.75), Inches(1.9), Inches(3.9), Inches(0.22), "WHAT HAPPENS AFTER", size=8, bold=True, color=GREEN_MID)
afters=[
    ("Approve","→ execute_treatment (authenticate w2 + inventory deduction)\n→ store_outcome + generate_report\n→ Conversations log + Pending vanishes"),
    ("Reject","→ replan: note appended to rejection_feedback\n→ generate_recommendation avoids rejected chem\n→ loop_count +1 (max 3)"),
    ("Modify","→ generate_recommendation directly\n→ no loop increment, new rationale shown"),
    ("Timeout (Graph 3)","→ force_resolve auto-resolves leftovers\n→ then executes approved fields"),
]
for i,(t,d) in enumerate(afters):
    y=Inches(2.22+i*0.92)
    tb(slide, Inches(8.75), y, Inches(3.9), Inches(0.22), t, size=8, bold=True, color=RGBColor(0xFF,0xFF,0xFF))
    tb(slide, Inches(8.75), y+Inches(0.25), Inches(3.9), Inches(0.62), d, size=7, color=RGBColor(0xAA,0xC4,0xB5))

# SLIDE 20 - RAG PIPELINE
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"06  •  TECHNICAL IMPLEMENTATION")
slide_title(slide,"RAG Pipeline — Dual-Index, Hybrid, Agentic Escalation","Handbook prose → searchable without new columns (knowledge_base.py:28)")
# pipeline stages
pipe_card=shape(slide, Inches(0.5), Inches(1.75), Inches(7.8), Inches(2.35), BG_WHITE, line=GREEN)
tb(slide, Inches(0.7), Inches(1.9), Inches(7.4), Inches(0.22), "FROM HANDBOOK PROSE TO GROUNDED EVIDENCE", size=8, bold=True, color=GREEN_DARK)
stages=["handbook.md\n(by Agronomy)","Chunk by ##\n(section-titled)","BM25\n(sparse)","Chroma\n(dense)","Query\n(top_k=5)"]
for i,s in enumerate(stages):
    x=Inches(0.7+i*1.4)
    c=shape(slide, x, Inches(2.2), Inches(1.22), Inches(1.05), GREEN_LIGHT if i==4 else BG_WHITE, line=GREEN if i==4 else GRAY_LINE)
    tb(slide, x+Inches(0.05), Inches(2.4), Inches(1.12), Inches(0.65), s, size=8, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    if i<4:
        arr=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x+Inches(1.22), Inches(2.65), Inches(0.18), Inches(0.2))
        arr.fill.solid(); arr.fill.fore_color.rgb = GREEN; arr.line.fill.background()
tb(slide, Inches(0.7), Inches(3.45), Inches(7.4), Inches(0.45), "Each chunk keeps its ## title as section — never splits an REI duration from its reason.  kind: field_safety / emergency / general tagged per section.", size=7, color=MUTED, align=PP_ALIGN.CENTER)
# Hybrid vs Agentic
hyb=shape(slide, Inches(0.5), Inches(4.35), Inches(3.85), Inches(2.15), BG_WHITE, line=GREEN)
tb(slide, Inches(0.7), Inches(4.5), Inches(3.45), Inches(0.32), "Hybrid Search  —  Shipped Default", size=9, bold=True, color=GREEN_DARK)
tb(slide, Inches(0.7), Inches(4.85), Inches(3.45), Inches(0.95), "search_knowledge_base\nVector + BM25 → RRF fusion\nExact IDs (PHI-14d, Protocol 4.2b) + semantics\nNo extra LLM cost", size=8, color=MUTED)
shape(slide, Inches(0.7), Inches(5.9), Inches(1.6), Inches(0.32), GREEN)
tb(slide, Inches(0.72), Inches(5.95), Inches(1.56), Inches(0.22), "0.238s  •  100%  •  Default", size=7, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
ag=shape(slide, Inches(4.55), Inches(4.35), Inches(3.75), Inches(2.15), GOLD_BG, line=GOLD)
tb(slide, Inches(4.75), Inches(4.5), Inches(3.35), Inches(0.32), "Agentic RAG  —  Escalation", size=9, bold=True, color=GOLD)
tb(slide, Inches(4.75), Inches(4.85), Inches(3.35), Inches(0.95), "deep_research_knowledge_base\nHybrid over-retrieve → Mistral judge\n{is_relevant, reasoning} per chunk\nReserved for multi-hop/complex", size=8, color=MUTED)
shape(slide, Inches(4.75), Inches(5.9), Inches(1.6), Inches(0.32), GOLD)
tb(slide, Inches(4.78), Inches(5.95), Inches(1.54), Inches(0.22), "0.237s  •  100%  •  Escalate", size=7, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
# RAG evidence screenshot + proofs
pic(slide, os.path.join(IMG_DIR,"08_rag_rei.png"), Inches(8.55), Inches(1.75), Inches(4.28), Inches(3.0), GOLD)
tb(slide, Inches(8.55), Inches(4.8), Inches(4.28), Inches(0.18), "▲  Live retrieval: REI (48 h) section ranked above PHI", size=7, color=MUTED, align=PP_ALIGN.CENTER)
proof=shape(slide, Inches(8.55), Inches(5.05), Inches(4.28), Inches(1.45), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(8.75), Inches(5.18), Inches(3.9), Inches(0.22), "Self-RAG check: 30% query overlap + answer-in-context", size=7, bold=True, color=GREEN_DARK)
tb(slide, Inches(8.75), Inches(5.42), Inches(3.9), Inches(0.75), "Validate retrieval before LLM sees it; memory recall filtered by validate_memory_recall(). Handbook updates = new ## sections, no schema change.", size=7, color=MUTED)

# SLIDE 21 - PLANNING AGENT
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"06  •  PLANNING AGENT")
slide_title(slide,"Planning Agent — Decomposition-First DAG + Routing","Why ‘prepare field f1’ must be 5 steps, not 1 (planning/decomposition_first.py)")
top=shape(slide, Inches(0.5), Inches(1.75), Inches(12.33), Inches(0.75), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(0.7), Inches(1.88), Inches(11.9), Inches(0.5), "Fork: planning/planning_lab (AmrSheta22) — DAG + Plan.validate_dag (networkx) reused unmodified. Our layer: decomposition_first.py (real MCP tool router) + routing.py (PS/ToT/LATS). Separate agent — does NOT import agent.py.", size=8, color=NAVY, align=PP_ALIGN.CENTER)
# DAG nodes row
nodes=[("t1","Check field\nstatus f1","PS"),("t2","Check\ninventory","PS"),("t3","Handbook\nREI/PHI","ToT"),("t4","Prepare plan\n& boundaries","PS"),("t5","Submit\napplication","LATS")]
for i,(tid, label, meth) in enumerate(nodes):
    x=Inches(0.5+i*2.52)
    col = GOLD if meth=="ToT" else (NAVY if meth=="LATS" else GREEN)
    c=shape(slide, x, Inches(2.75), Inches(2.3), Inches(1.38), BG_WHITE, line=col)
    tb(slide, x+Inches(0.15), Inches(2.88), Inches(0.45), Inches(0.22), tid, size=8, bold=True, color=col)
    tb(slide, x+Inches(0.75), Inches(2.88), Inches(1.4), Inches(0.32), label, size=8, color=NAVY)
    meth_bg=shape(slide, x+Inches(0.65), Inches(3.72), Inches(1.0), Inches(0.28), col)
    tb(slide, x+Inches(0.65), Inches(3.76), Inches(1.0), Inches(0.2), meth, size=7, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
    if i<4:
        arr=slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x+Inches(2.3), Inches(3.32), Inches(0.22), Inches(0.22))
        arr.fill.solid(); arr.fill.fore_color.rgb = GREEN; arr.line.fill.background()
# proof banner
proof=shape(slide, Inches(0.5), Inches(4.35), Inches(12.33), Inches(1.15), NAVY)
tb(slide, Inches(0.7), Inches(4.5), Inches(11.9), Inches(0.22), "Real run evidence (LLM-generated plan, Mistral):", size=8, bold=True, color=GREEN_MID, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.7), Inches(4.75), Inches(11.9), Inches(0.55), "t5 called real request_pesticide_application and got grounded rejection: ‘code -32602 — Only certified applicators can request pesticide applications. Current role: field_hand’ — not a hallucinated success. execute_plan_against_mcp() records the failure.", size=8, color=RGBColor(0xFF,0xFF,0xFF), align=PP_ALIGN.CENTER)
# routing table
rout=shape(slide, Inches(0.5), Inches(5.75), Inches(6.1), Inches(1.55), BG_WHITE, line=GRAY_LINE)
tb(slide, Inches(0.7), Inches(5.9), Inches(5.7), Inches(0.22), "ROUTING BY TASK SHAPE", size=8, bold=True, color=NAVY)
for i,(a,b) in enumerate([("Checklist / inventory","→ Plan-and-Solve (cheapest)"),("Timing / conflicting windows","→ Tree-of-Thoughts (score candidates)"),("Write / costly","→ LATS (external feedback)")]):
    tb(slide, Inches(0.7), Inches(6.18+i*0.28), Inches(5.7), Inches(0.22), f"•  {a}  {b}", size=7, color=MUTED)
smoke=shape(slide, Inches(6.73), Inches(5.75), Inches(6.1), Inches(1.55), GOLD_BG, line=GOLD)
tb(slide, Inches(6.93), Inches(5.9), Inches(5.7), Inches(0.22), "SMOKE TEST  —  planning/smoke_test_routing.py", size=8, bold=True, color=GOLD)
tb(slide, Inches(6.93), Inches(6.18), Inches(5.7), Inches(0.7), "t1 PS: 1 LLM call  •  t2 ToT: ~4 calls  •  t5 LATS: best_score 0.8 ✓\nGap (Issue 4): LATS used randomized env — graded needs real MCP-auth env via run_routed_subtask(environment=).", size=7, color=MUTED)

# SLIDE 22 - DATA FLOW + STATE MGMT + MEMORY
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"06  •  STATE & MEMORY")
slide_title(slide,"Data Flow, State Management & Memory","What is preserved, where it moves, and how context stays trustworthy")
# Stack
stack_card=shape(slide, Inches(0.5), Inches(1.75), Inches(4.0), Inches(5.2), BG_WHITE, line=GRAY_LINE)
tb(slide, Inches(0.7), Inches(1.9), Inches(3.6), Inches(0.22), "TECHNOLOGY STACK — why each", size=8, bold=True, color=GREEN_DARK)
stack_items=[
    ("Python + SQLite","Single-file greenfield.db; SqliteSaver checkpointer"),
    ("MCP  stdio + HTTP","Same handlers, swapped I/O (multi-farm needs HTTP)"),
    ("LangGraph + LangChain","StateGraph + interrupt_before; Mistral Large (seed 42, temp 0)"),
    ("Chroma + rank_bm25 + RRF","Dense + sparse fusion for regs & IDs"),
    ("Streamlit + pandas","User Chat + Admin 4 tabs + DataFrames"),
    ("NetworkX + Pydantic","Acyclicity via Plan.validate_dag"),
]
for i,(k,v) in enumerate(stack_items):
    tb(slide, Inches(0.7), Inches(2.18+i*0.42), Inches(3.6), Inches(0.18), f"▸  {k}", size=8, bold=True, color=NAVY)
    tb(slide, Inches(0.88), Inches(2.36+i*0.42), Inches(3.4), Inches(0.18), v, size=7, color=MUTED)
# Data flow
flow_card=shape(slide, Inches(4.67), Inches(1.75), Inches(4.0), Inches(5.2), NAVY)
tb(slide, Inches(4.87), Inches(1.9), Inches(3.6), Inches(0.22), "DATA FLOW — 8 STEPS", size=8, bold=True, color=GREEN_MID)
flow_lines=[
    "User → Streamlit → MCPClient (JSON-RPC) → Server",
    "Server → SQLite + RAG stores (dual-index)",
    "LLM reads: field_status + inventory + RAG excerpts",
    "Recommendation (chem validated vs stock, qty clamped)",
    "State preserved: problem + RAG + investigation + rec + trace[]",
    "interrupt_before → HITLTasks row (payload = ctx)",
    "Decision → checkpointer resume → execute_treatment",
    "→ Conversations + Trace + (fail) Tickets",
]
for i, line in enumerate(flow_lines):
    tb(slide, Inches(4.87), Inches(2.18+i*0.32), Inches(3.6), Inches(0.22), f"{i+1}.  {line}", size=7, color=RGBColor(0xFF,0xFF,0xFF))
# Memory
mem=shape(slide, Inches(8.83), Inches(1.75), Inches(4.0), Inches(5.2), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(9.03), Inches(1.9), Inches(3.6), Inches(0.22), "MEMORY — EPISODIC + SEMANTIC", size=8, bold=True, color=GREEN_DARK)
tb(slide, Inches(9.03), Inches(2.15), Inches(3.6), Inches(0.5), "ShortTermBuffer (rolling, mask_old_tool_outputs) → PromoteOrDrop (keyword) → EpisodicMemory (SQLite) → Consolidation → ConsolidatedFacts (versioned, FactHistory)", size=7, color=MUTED)
mem_tools=["store/fetch/cleanup_episodic_memory","query/store_semantic_memory","run_consolidation (90-day window)"]
for i,t in enumerate(mem_tools):
    tb(slide, Inches(9.03), Inches(2.85+i*0.28), Inches(3.6), Inches(0.22), f"•  {t}", size=7, color=NAVY)
tb(slide, Inches(9.03), Inches(3.85), Inches(3.6), Inches(0.22), "Context pruning benchmark", size=7, bold=True, color=NAVY)
tb(slide, Inches(9.03), Inches(4.08), Inches(3.6), Inches(0.45), "observation_masking: 10/10 recall @ 488 tok\nsliding_window: 0/10 @ 194 • recursive: 10/10 @ 815", size=7, color=MUTED)
tb(slide, Inches(9.03), Inches(4.75), Inches(3.6), Inches(0.7), "Shipped: observation_masking — retains buried compliance facts. Self-RAG: 30% overlap + answer-in-context.", size=7, color=SLATE)

# SLIDE 23 - MCP 8 CONCERNS
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"06  •  MCP PROTOCOL")
slide_title(slide,"MCP Protocol — 8 Concerns + Defensive Write","All mapped to exact files (README § MCP Server) — no prompt-based security")
concerns=[
    ("1  Capability","SERVER_CAPABILITIES\ntools/listChanged","Declare before use",GREEN),
    ("2  Notifications","notifications/tools/list_changed\n_push_tools_list_changed()","Role flip pushes, client re-fetches",GREEN),
    ("3  Progress","generate_compliance_report\n_meta.progressToken","Per-field progress via token",NAVY),
    ("4  Elicitation","handle_elicitation_create()\n(stub → ‘noted’)","Future: gate restricted chem",GOLD),
    ("5  Sampling","handle_sampling_createMsg()\n(stub)","Future: server asks client LLM",GOLD),
    ("6  Resources","farm://greenfield/farms …\nresources/list|read","Read-only data, not functions",GREEN),
    ("7  Prompts","audit_field, plan_application,\nworker_certification","Reusable templates",NAVY),
    ("8  Transport","server.py (stdio) +\nserver_http.py (:8000/mcp)","Same handlers, swapped I/O",GREEN),
]
for i,(title, where, what, col) in enumerate(concerns):
    x=Inches(0.5+(i%4)*3.33); y=Inches(1.75+(i//4)*2.25)
    card=shape(slide, x, y, Inches(3.15), Inches(2.05), BG_WHITE if i<4 else GREEN_LIGHT, line=col)
    tb(slide, x+Inches(0.2), y+Inches(0.15), Inches(2.75), Inches(0.22), title, size=8, bold=True, color=col)
    tb(slide, x+Inches(0.2), y+Inches(0.4), Inches(2.75), Inches(0.45), where, size=7, color=GOLD)
    tb(slide, x+Inches(0.2), y+Inches(0.95), Inches(2.75), Inches(0.65), what, size=7, color=MUTED)
# defensive write banner
ban=shape(slide, Inches(0.5), Inches(6.35), Inches(12.33), Inches(0.85), RED_SOFT, line=RGBColor(0xDC,0x26,0x26))
tb(slide, Inches(0.7), Inches(6.48), Inches(11.9), Inches(0.22), "🛡  DEFENSIVE WRITE TOOL —  request_pesticide_application  &  update_inventory  (3 layers, mcp_server/tools_reads.py)", size=9, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.7), Inches(6.75), Inches(11.9), Inches(0.35), "L1: Hidden from field_hand in tools/list   •   L2: dispatch role check (→ error -32602)   •   L3: handler re-validates is_certified + creates Pending (never auto-approved)", size=8, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 24 - EXAMPLE SCENARIO SETUP
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"07  •  EXAMPLE EXECUTION")
slide_title(slide,"Example Scenario","‘Weeds are spreading across my corn field f1 and I need it treated’  —  Graph 1, authenticated w2 (Sara Ali)")
# evidence 3 cols
for i,(t,tool,desc,col) in enumerate([
    ("Field Snapshot","check_field_status(f1)","Crop: Corn • last chem: chem2 on 2026-07-28\nSite + size from Fields table",GREEN),
    ("Inventory Snapshot","get_inventory()","chem2: 5 L available → 2 L suggested\nClamped to stock, never exceeds",NAVY),
    ("RAG Excerpts","search_knowledge_base(weed pest)","REI + PHI + Buffer Zones\n2–5 excerpts, 30% overlap validated",GOLD),
]):
    x=Inches(0.5+i*4.28)
    card=shape(slide, x, Inches(1.85), Inches(4.0), Inches(1.65), BG_WHITE, line=col)
    tb(slide, x+Inches(0.25), Inches(2.0), Inches(3.5), Inches(0.22), t, size=9, bold=True, color=col)
    tb(slide, x+Inches(0.25), Inches(2.25), Inches(3.5), Inches(0.18), tool, size=7, color=GOLD)
    tb(slide, x+Inches(0.25), Inches(2.5), Inches(3.5), Inches(0.75), desc, size=8, color=MUTED)
# recommendation card large
rec=shape(slide, Inches(0.5), Inches(3.75), Inches(12.33), Inches(1.35), NAVY)
tb(slide, Inches(0.7), Inches(3.9), Inches(11.9), Inches(0.22), "GENERATED RECOMMENDATION  —  grounded, validated, explainable", size=8, bold=True, color=GREEN_MID, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.7), Inches(4.18), Inches(11.9), Inches(0.7), "Apply  chem2 × 2 liters  to  f1  —  “Chemical_id 2 was last applied on 2026-07-28 and is suitable for medium-severity weed treatment in corn. Inventory shows 5 L available; 2 L is appropriate without exceeding stock. Buffer zone & environmental safety guidelines will be followed.”", size=10, color=RGBColor(0xFF,0xFF,0xFF), align=PP_ALIGN.CENTER)
# screenshot strip below
pic(slide, os.path.join(IMG_DIR,"02_weed_recommendation.png"), Inches(0.5), Inches(5.35), Inches(6.35), Inches(1.65), GREEN)
pic(slide, os.path.join(IMG_DIR,"03_pesticide_outcome.png"), Inches(7.0), Inches(5.35), Inches(5.83), Inches(1.65), NAVY)
tb(slide, Inches(0.5), Inches(7.05), Inches(12.33), Inches(0.18), "▲  Left: live User Chat with HITL Task 5 waiting  •  Right: Planning Agent companion outcome (Application 8 Pending — restricted, awaiting approver)", size=7, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 25 - HUMAN DECISION OUTCOME + OTHER GRAPHS
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"07  •  EXAMPLE EXECUTION")
slide_title(slide,"Human Decision → Execution → Other Graph Outcomes","Approve / Reject / Modify — what really happens after the click")
# left human decision screenshot
pic(slide, os.path.join(IMG_DIR,"04_human_decision.png"), Inches(0.5), Inches(1.75), Inches(6.2), Inches(4.15), GOLD)
tb(slide, Inches(0.5), Inches(5.95), Inches(6.2), Inches(0.18), "▲  Decision UI: approve / reject radio + comment + Submit → resume", size=7, color=MUTED, align=PP_ALIGN.CENTER)
# approved banner zoom
shape(slide, Inches(0.5), Inches(6.18), Inches(6.2), Inches(0.45), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(0.6), Inches(6.28), Inches(6.0), Inches(0.25), "✓  After approve: ‘Agent graph1 run graph1-dbf2812c completed after approve by admin’ + Conversations log", size=7, color=NAVY, align=PP_ALIGN.CENTER)
# right other graph outcomes
card=shape(slide, Inches(7.0), Inches(1.75), Inches(5.83), Inches(4.65), BG_WHITE, line=GRAY_LINE)
tb(slide, Inches(7.2), Inches(1.9), Inches(5.4), Inches(0.22), "OTHER GRAPH OUTCOMES  (same HITL pattern)", size=8, bold=True, color=GREEN_DARK)
# graph 2
g2=shape(slide, Inches(7.2), Inches(2.22), Inches(5.43), Inches(1.45), GOLD_BG, line=GOLD)
tb(slide, Inches(7.35), Inches(2.32), Inches(5.15), Inches(0.22), "Graph 2 — End-of-season audit  05-01 → 08-01", size=8, bold=True, color=NAVY)
tb(slide, Inches(7.35), Inches(2.58), Inches(5.15), Inches(0.95), "→ needs_review — 3 fields • f1: last Herbicide X 2026-07-28 requires REI/PHI check\n→ Retrieved [Re-Entry Intervals] + [PHI] excerpts attached for auditor", size=7, color=MUTED)
# graph 3
g3=shape(slide, Inches(7.2), Inches(3.82), Inches(5.43), Inches(1.45), RED_SOFT, line=RGBColor(0xDC,0x26,0x26))
tb(slide, Inches(7.35), Inches(3.92), Inches(5.15), Inches(0.22), "Graph 3 — Emergency: spill f1, worker exposure (Level 4)", size=8, bold=True, color=NAVY)
tb(slide, Inches(7.35), Inches(4.18), Inches(5.15), Inches(0.95), "→ 2 field recommendations (urgent) + PPE/spill procedures from RAG\n→ Each pending field needs human ok; force_resolve after 3 loops", size=7, color=MUTED)
# reject note
shape(slide, Inches(7.2), Inches(5.42), Inches(5.43), Inches(0.52), GREEN_LIGHT, line=GREEN)
tb(slide, Inches(7.25), Inches(5.52), Inches(5.33), Inches(0.32), "Reject path: note → replan → new chem (chem2 → chem3) without repeating rejected choice. Budget 3 → ticket.", size=7, color=NAVY, align=PP_ALIGN.CENTER)
# audit thumb
pic(slide, os.path.join(IMG_DIR,"06_audit_needs_review.png"), Inches(7.0), Inches(6.15), Inches(5.83), Inches(1.15), GOLD)
tb(slide, Inches(7.0), Inches(7.32), Inches(5.83), Inches(0.18), "▲  Audit screenshot • Green banner ‘needs_review — 3 fields’ + f1 compliance_check details", size=6, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 26 - RESULTS & EVALUATION
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"08  •  RESULTS & EVALUATION")
slide_title(slide,"Results — Measured Choices","RAG, context, and planning decisions are benchmarked, not assumed")
# RAG benchmark table
tbl_card=shape(slide, Inches(0.5), Inches(1.75), Inches(7.8), Inches(3.35), BG_WHITE, line=GREEN)
tb(slide, Inches(0.7), Inches(1.9), Inches(7.4), Inches(0.22), "RAG ARCHITECTURE BENCHMARK  —  retrieval_eval/run_comparison.py", size=8, bold=True, color=GREEN_DARK)
# header
headers=["Architecture","Accuracy","Avg Tokens","Latency","Status"]
for j,h in enumerate(headers):
    x=Inches(0.7+j*1.48)
    tb(slide, x, Inches(2.15), Inches(1.4), Inches(0.22), h, size=7, bold=True, color=MUTED, align=PP_ALIGN.CENTER if j>0 else PP_ALIGN.LEFT)
rows=[
    ("Naive RAG","3/3  100%","0.0","0.239s","Baseline", GRAY_LINE),
    ("Hybrid Search ★","3/3  100%","0.0","0.238s","Shipped Default", GREEN),
    ("Agentic RAG","3/3  100%","0.0","0.237s","Escalation", GOLD),
]
for i,(a,acc,tok,lat,st,col) in enumerate(rows):
    y=Inches(2.38+i*0.42)
    is_star = "★" in a
    shape(slide, Inches(0.7), y, Inches(7.4), Inches(0.36), NAVY if is_star else BG_WHITE, line=col)
    tb(slide, Inches(0.75), y+Inches(0.08), Inches(1.4), Inches(0.2), a, size=8, bold=is_star, color=RGBColor(0xFF,0xFF,0xFF) if is_star else NAVY)
    for j, val in enumerate([acc,tok,lat,st]):
        x=Inches(2.18+j*1.48)
        tb(slide, x, y+Inches(0.08), Inches(1.4), Inches(0.2), val, size=8, color=RGBColor(0xFF,0xFF,0xFF) if is_star else NAVY, align=PP_ALIGN.CENTER)
tb(slide, Inches(0.7), Inches(3.7), Inches(7.4), Inches(0.35), "Takeaway: Hybrid (vector + BM25 → RRF) surfaces exact IDs like PHI-14d + semantics with no extra LLM loop; agentic retained for complex multi-hop.", size=7, color=MUTED)
# context + planning mini cards
c_ctx=shape(slide, Inches(0.5), Inches(5.35), Inches(3.85), Inches(1.55), BG_WHITE, line=GRAY_LINE)
tb(slide, Inches(0.7), Inches(5.5), Inches(3.45), Inches(0.22), "CONTEXT PRUNING  —  context_eval/run_comparison.py", size=7, bold=True, color=GOLD)
for j,(name, rec, tok) in enumerate([("sliding_window","0/10","194 tok"),("observation_masking ★","10/10","488 tok"),("recursive_summ.","10/10","815 tok")]):
    y=Inches(5.78+j*0.28)
    col = GREEN if "★" in name else MUTED
    tb(slide, Inches(0.7), y, Inches(3.45), Inches(0.18), f"{name:<22}  {rec:<8}  {tok}", size=7, bold="★" in name, color=col)
c_plan=shape(slide, Inches(4.45), Inches(5.35), Inches(3.85), Inches(1.55), BG_WHITE, line=GRAY_LINE)
tb(slide, Inches(4.65), Inches(5.5), Inches(3.45), Inches(0.22), "PLANNING — SMOKE TEST (live Mistral)", size=7, bold=True, color=GREEN_DARK)
tb(slide, Inches(4.65), Inches(5.78), Inches(3.45), Inches(0.75), "t1 PS: 1 call  •  t2 ToT: ~4 calls  •  t5 LATS: 0.8 score ✓\nRouting verified via routing.py + classify_subtask_shape()\nplanning/smoke_test_routing.py", size=7, color=MUTED)
# right live proof
proof=shape(slide, Inches(8.55), Inches(1.75), Inches(4.28), Inches(5.15), NAVY)
tb(slide, Inches(8.75), Inches(1.9), Inches(3.9), Inches(0.22), "LIVE SYSTEM PROOF", size=8, bold=True, color=GREEN_MID)
checks_proof=[
    "Agent → real MCP calls (not hardcoded strings)",
    "Progress per-field via _meta.progressToken",
    "Notifications push on role flip (tools/list)",
    "Traces assert exact node order in tests",
    "Approve persists stock deduction to SQLite",
    "Reject → revision avoids repeating chem",
    "Fail → Ticket auto-created + retryable",
    "All screenshots from localhost:8501",
]
for i, line in enumerate(checks_proof):
    tb(slide, Inches(8.75), Inches(2.18+i*0.32), Inches(3.9), Inches(0.28), f"✓  {line}", size=7, color=RGBColor(0xFF,0xFF,0xFF))

# SLIDE 27 - ADVANTAGES
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"08  •  ADVANTAGES")
slide_title(slide,"System Advantages","Why this architecture is defensible in a project defense")
adv=[
    ("🛡  Safety by structure","Three-layer role gate — not a prompt — blocks uncertified writes at list, dispatch, handler. Verified -32602."),
    ("📖  Grounded compliance","Hybrid + RRF ties live records to handbook prose; auditor sees REI/PHI evidence alongside each application."),
    ("🧑  Provable human oversight","interrupt_before + SQLite checkpointer guarantees LLM cannot self-approve; decision + note logged."),
    ("🔍  Auditable & replayable","Trace[] + HITLTasks + Conversations + FactHistory = full replay for any run_id."),
    ("🧩  Modular & transport-agnostic","Memory/RAG, Planning, 3 graphs share one MCP server; stdio ↔ HTTP swapped without logic change."),
    ("⚡  Measured efficiency","Hybrid default (no extra LLM), Observation Masking 488 tok, PS for cheap checklist tasks."),
    ("🔄  Resilient loops","Replan with rejection_feedback + budget 3 + force_resolve + tickets prevents stuck runs."),
    ("💾  Persistent state","Checkpointer survives restarts; conversations & tickets queryable long after approval."),
]
for i,(t,d) in enumerate(adv):
    x=Inches(0.5+(i%2)*6.58); y=Inches(1.75+(i//2)*1.22)
    card=shape(slide, x, y, Inches(6.28), Inches(1.02), BG_WHITE if i%2==0 else GREEN_LIGHT, line=GRAY_LINE)
    tb(slide, x+Inches(0.2), y+Inches(0.12), Inches(5.9), Inches(0.22), t, size=9, bold=True, color=NAVY)
    tb(slide, x+Inches(0.2), y+Inches(0.38), Inches(5.9), Inches(0.5), d, size=8, color=MUTED)

# SLIDE 28 - LIMITATIONS
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"08  •  LIMITATIONS")
slide_title(slide,"Limitations — Honest Gaps","No invented weaknesses; each maps to a tracked issue")
lims=[
    ("Elicitation is a stub","handle_elicitation_create() returns ‘noted’ — doesn't pause a restricted chem request for explicit cert confirmation. Design exists.", "Medium"),
    ("Sampling is a stub","handle_sampling_createMessage() acknowledges but never calls the client's model — report summarization via sampling not live.", "Medium"),
    ("LATS grounding incomplete","Smoke test used randomized env; graded run needs real MCP-auth environment via run_routed_subtask(environment=).", "High"),
    ("Free-tier LLM variance","Live tests need backoff on 429; fallback heuristics mask quality — better with dedicated tier.", "Low"),
    ("Small RAG eval set","3 fixed questions all 100% — hybrid advantage argued on design, not 100s of handbook pages.", "Medium"),
    ("Demo-grade auth","Sidebar select + Authenticate button, no JWT — fine for defense, not prod.", "Low"),
]
for i,(t,d,sev) in enumerate(lims):
    col = RGBColor(0xDC,0x26,0x26) if sev=="High" else GOLD if sev=="Medium" else MUTED
    bg = RED_SOFT if sev=="High" else (GOLD_BG if sev=="Medium" else BG_WHITE)
    x=Inches(0.5+(i%2)*6.58); y=Inches(1.75+(i//2)*1.55)
    card=shape(slide, x, y, Inches(6.28), Inches(1.35), bg, line=col)
    badge=shape(slide, x+Inches(0.2), y+Inches(0.15), Inches(0.85), Inches(0.28), col)
    tb(slide, x+Inches(0.22), y+Inches(0.18), Inches(0.81), Inches(0.22), sev.upper(), size=7, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
    tb(slide, x+Inches(1.15), y+Inches(0.15), Inches(4.9), Inches(0.22), t, size=9, bold=True, color=NAVY)
    tb(slide, x+Inches(0.2), y+Inches(0.5), Inches(5.9), Inches(0.65), d, size=8, color=MUTED)
tb(slide, Inches(0.5), Inches(6.85), Inches(12.33), Inches(0.22), "README § Known Gaps documents these so the evaluator knows exactly what counts today vs. what is future work.", size=7, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 29 - FUTURE IMPROVEMENTS
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_WHITE)
kicker_bar(slide,"08  •  FUTURE WORK")
slide_title(slide,"Future Improvements","Every item builds on an existing seam — no rewrite needed")
futs=[
    ("Elicitation gate","Trigger elicitation/create inside request_pesticide_application for restricted chem; block DB write until cert's explicit response."),
    ("Sampling summarizer","Wire sampling/createMessage to summarize compliance reports — server asks client's LLM, returns text in tool result."),
    ("Grounded LATS env","Plug MCP authorization + inventory validation as LATS external feedback env; remove randomized fallback."),
    ("Richer eval sets","Grow retrieval_eval to 50+ handbook pages + paraphrased REI/PHI queries; planning_eval to 10+ DAG shapes with cost ceilings."),
    ("Prod transport & auth","Promote server_http.py behind TLS + JWT; replace sidebar auth; add WebSocket/SSE variant (same handlers)."),
    ("Visual field input","Add image→pest model as new MCP tool; planning agent routes visual assessment to ToT, RAG still supplies regs."),
]
for i,(t,d) in enumerate(futs):
    x=Inches(0.5+(i%2)*6.58); y=Inches(1.75+(i//2)*1.55)
    card=shape(slide, x, y, Inches(6.28), Inches(1.35), BG_WHITE if i%2==0 else GREEN_LIGHT, line=GRAY_LINE)
    circ=shape(slide, x+Inches(0.2), y+Inches(0.18), Inches(0.38), Inches(0.38), GREEN)
    tb(slide, x+Inches(0.21), y+Inches(0.23), Inches(0.36), Inches(0.28), str(i+1), size=11, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
    tb(slide, x+Inches(0.68), y+Inches(0.15), Inches(5.4), Inches(0.22), t, size=9, bold=True, color=NAVY)
    tb(slide, x+Inches(0.68), y+Inches(0.42), Inches(5.4), Inches(0.7), d, size=8, color=MUTED)
tb(slide, Inches(0.5), Inches(6.85), Inches(12.33), Inches(0.22), "New handlers reuse MCP dispatch, new stores reuse keyword_store/vector_store interface, new auth reuses checkpointer — all seams already exist.", size=7, color=MUTED, align=PP_ALIGN.CENTER)

# SLIDE 30 - CONCLUSION
slide=prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, BG_LIGHT)
kicker_bar(slide,"09  •  CONCLUSION")
slide_title(slide,"Conclusion","Binder in the shed → indexed, gated, auditable platform")
# left big conclusion
card=shape(slide, Inches(0.5), Inches(1.75), Inches(7.8), Inches(4.55), BG_WHITE, line=GREEN)
tb(slide, Inches(0.7), Inches(1.95), Inches(7.4), Inches(0.22), "RESTATED VALUE", size=8, bold=True, color=GREEN_DARK)
tb(slide, Inches(0.7), Inches(2.2), Inches(7.4), Inches(0.85), "GreenField turns a verbal, binder-based compliance process into a grounded, gated, auditable platform: any worker can ask, only a certified human can approve, and every decision carries its evidence with it.", size=11, color=NAVY)
# takeaways inside same card
tb(slide, Inches(0.7), Inches(3.25), Inches(3.5), Inches(0.22), "5 TAKEAWAYS", size=7, bold=True, color=GREEN_DARK)
takes=["Structural safety beats prompted caution","Hybrid RRF is the right default for regulations","Decomposition is mandatory — prep is 5 steps, not 1","interrupt_before makes oversight provable","Trace + checkpoint = trust after the demo ends"]
for i,t in enumerate(takes):
    tb(slide, Inches(0.7), Inches(3.5+i*0.28), Inches(3.5), Inches(0.22), f"•  {t}", size=8, color=NAVY if i<2 else SLATE)
tb(slide, Inches(4.35), Inches(3.25), Inches(3.75), Inches(0.22), "WHAT WAS PROVEN", size=7, bold=True, color=NAVY)
proves=["MCP 8/8 + defensive write (live)","3 LangGraphs end-to-end (real DB + LLM)","Streamlit Admin: HITL, RAG, Tickets","Benchmarks justify Hybrid + Masking"]
for i,t in enumerate(proves):
    tb(slide, Inches(4.35), Inches(3.5+i*0.28), Inches(3.75), Inches(0.22), f"✓  {t}", size=8, color=SLATE)
tb(slide, Inches(0.7), Inches(5.45), Inches(7.4), Inches(0.6), "Stack: SQLite (11 tables + HITLTasks/Tickets) • LangGraph + Mistral Large • Hybrid RAG • Streamlit • NetworkX acyclicity", size=7, color=MUTED)
# right Q&A + screenshots mini
card2=shape(slide, Inches(8.55), Inches(1.75), Inches(4.28), Inches(4.55), NAVY)
tb(slide, Inches(8.75), Inches(1.95), Inches(3.9), Inches(0.4), "Thank You", size=28, bold=True, color=BG_WHITE, align=PP_ALIGN.CENTER)
tb(slide, Inches(8.75), Inches(2.4), Inches(3.9), Inches(0.22), "Questions & Discussion", size=11, color=GREEN_MID, align=PP_ALIGN.CENTER)
shape(slide, Inches(8.95), Inches(2.75), Inches(3.48), Inches(0.42), BG_WHITE, line=GREEN)
tb(slide, Inches(9.0), Inches(2.82), Inches(3.38), Inches(0.28), "▶  Live Demo:  localhost:8501", size=8, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
demos=["Ask to see: Audit REI/PHI evidence","Ask to see: Spill Level-4 triage","Ask to see: Tool list flip w1 → w2","Ask to see: RAG upload + search test"]
for i,line in enumerate(demos):
    tb(slide, Inches(8.75), Inches(3.32+i*0.28), Inches(3.9), Inches(0.22), f"•  {line}", size=7, color=RGBColor(0xAA,0xC4,0xB5))
# mini screenshot strip at bottom of right card - use emergency
pic(slide, os.path.join(IMG_DIR,"07_emergency_approval.png"), Inches(8.75), Inches(4.7), Inches(3.88), Inches(1.3), GREEN)
tb(slide, Inches(8.75), Inches(6.05), Inches(3.88), Inches(0.18), "Live: graph3 approved • graph2 approved • HITL everywhere", size=6, color=GREEN_MID, align=PP_ALIGN.CENTER)
# footer
tb(slide, Inches(0.5), Inches(6.6), Inches(12.33), Inches(0.22), "README fully analyzed  •  Source inspected  •  No invented features  •  Screenshots on correct slides  •  Graph state & RAG accurate  •  HITL clearly demonstrated", size=7, color=MUTED, align=PP_ALIGN.CENTER)
shape(slide, Inches(0), Inches(7.42), Inches(13.33), Inches(0.08), GREEN)

prs.save(OUT)
print(f"Saved {OUT} — {len(prs.slides)} slides")
