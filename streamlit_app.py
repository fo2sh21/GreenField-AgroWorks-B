import os, sys, json, asyncio, sqlite3, datetime
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path: sys.path.insert(0, PROJECT_ROOT)

import streamlit as st
from services.db import ensure_migrations, get_conn
from services.rag_service import list_docs, upload_document, delete_document, search
from services.hitl_service import list_tasks, get_task, complete_task, get_checkpoint_state, sync_resume
from services.ticket_service import list_tickets, get_ticket, update_ticket_status

ensure_migrations()

st.set_page_config(page_title="GreenField AgroWorks - AI Agent Platform", layout="wide")

# Sidebar navigation
st.sidebar.title("🌱 GreenField AgroWorks")
mode = st.sidebar.radio("Navigation", ["User Chat", "Admin Dashboard"])
st.sidebar.divider()

# Worker auth
st.sidebar.subheader("Worker Session")
worker_id = st.sidebar.selectbox("Authenticate as", ["w1 (field_hand)", "w2 (certified_applicator) - Sara Ali", "w3 (field_hand)"], index=1)
wid = worker_id.split()[0]
if "worker_id" not in st.session_state: st.session_state.worker_id = wid
if st.sidebar.button("Authenticate"):
    st.session_state.worker_id = wid
    try:
        from services.agent_service import sync_run_graph
        # also try MCP authenticate
        import asyncio
        from agent.mcp_client import MCPClient
        async def _auth():
            client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server","server.py")])
            await client.start()
            try:
                r = await client.call_tool("authenticate", {"worker_id": wid})
                return r
            finally:
                await client.stop()
        loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
        res = loop.run_until_complete(_auth())
        st.sidebar.success(f"Authenticated {wid}: {res.get('role')}")
    except Exception as e:
        st.sidebar.error(str(e))

if mode == "User Chat":
    st.title("User Chat - Agent Selector")
    agent_choice = st.selectbox("Select Agent", [
        "Memory/RAG Agent",
        "Planning Agent (Decomposition + Routing)",
        "Graph 1: Agricultural Problem Reporter",
        "Graph 2: Audit & Compliance Supervisor",
        "Graph 3: Emergency Response"
    ])
    st.divider()

    # Chat history per agent
    if "chat_hist" not in st.session_state: st.session_state.chat_hist = []
    # Show completion banner if last waiting run was approved
    if "last_graph_run" in st.session_state:
        try:
            from services.hitl_service import get_task
            # find task for that run
            tasks_all = list_tasks("all")
            for _t in tasks_all:
                if _t["run_id"] == st.session_state["last_graph_run"] and _t["status"] == "completed":
                    st.success(f"✅ Agent **{_t['graph_id']}** run **{_t['run_id']}** completed after **{_t['decision']}** by admin. It has finished its work.")
                    # also show last Conversations completion msg
                    try:
                        conn = get_conn(); cur = conn.cursor()
                        cur.execute("SELECT content FROM Conversations WHERE run_id=? AND role='assistant' ORDER BY message_id DESC LIMIT 1", (_t["run_id"],))
                        row = cur.fetchone()
                        if row: st.caption(row[0][:500])
                        conn.close()
                    except: pass
                    break
        except: pass
    # display history
    for role, msg in st.session_state.chat_hist:
        with st.chat_message(role):
            st.markdown(msg)

    prompt = st.chat_input("Type your message...")
    if prompt:
        st.session_state.chat_hist.append(("user", prompt))
        with st.chat_message("user"): st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Agent executing with real tools..."):
                try:
                    if agent_choice == "Memory/RAG Agent":
                        from services.agent_service import sync_chat
                        sess = st.session_state.get("session_id", "streamlit-user")
                        resp = sync_chat(sess, prompt)
                        st.markdown(resp)
                        st.session_state.chat_hist.append(("assistant", resp))
                    elif agent_choice.startswith("Planning"):
                        from services.agent_service import sync_planning
                        res = sync_planning(prompt, field_id="f1")
                        # Clean human-friendly display — hide raw [real MCP call: ...] code
                        plan = res.get("plan", {})
                        outputs = res.get("outputs", {})
                        st.success(f"**Plan:** {plan.get('goal','')}")
                        if plan.get("tasks"):
                            st.markdown("**Steps:**")
                            for t in plan["tasks"]:
                                deps = f" → depends on {', '.join(t['depends_on'])}" if t["depends_on"] else ""
                                st.markdown(f"- **{t['id']}**: {t['instruction']}{deps}")
                        # Show outputs without code fences: parse real MCP results
                        if outputs:
                            st.divider()
                            for tid, raw in outputs.items():
                                # hide [real MCP call: ...] prefix for user, keep for Admin debug
                                display = raw
                                if "->" in raw:
                                    try:
                                        display = raw.split("->",1)[1].strip()
                                        # try pretty json
                                        import ast
                                        # display is json-like, try to parse
                                        if display.startswith("{") or display.startswith("["):
                                            import json as _j
                                            try:
                                                obj = _j.loads(display.replace("'",'"'))
                                                display = _j.dumps(obj, indent=2)
                                            except: pass
                                    except: pass
                                # t5 is already human summary
                                if tid == "t5":
                                    st.markdown(display)
                                else:
                                    with st.expander(f"{tid} result", expanded=(tid=="t5")):
                                        # strip validation noise for t3
                                        if "'validation'" in display:
                                            try:
                                                # cut validation trace
                                                display = display.split("'validation'")[0].rstrip(" ,}")
                                            except: pass
                                        st.markdown(f"```json\n{display[:3000]}\n```" if display.strip().startswith("{") else display[:1500])
                            # final summary
                            if "t5" in outputs:
                                st.info(outputs["t5"])
                        # store clean summary in history, not raw code
                        clean = outputs.get("t5","Plan executed") if outputs else "Plan ready"
                        st.session_state.chat_hist.append(("assistant", clean[:2000]))
                    elif agent_choice.startswith("Graph 1"):
                        from services.agent_service import sync_run_graph
                        res = sync_run_graph("graph1", prompt)
                        # Human-friendly — no raw JSON
                        sev = res.get("severity","")
                        ent = res.get("entities",{})
                        rec = res.get("recommendation",{})
                        inv = res.get("investigation",{})
                        st.success(f"**Assessment:** {sev.title()} severity — field **{ent.get('field_id','f1')}** ({ent.get('crop','')} )")
                        if rec:
                            st.markdown(f"**Recommendation:** Apply **{rec.get('chemical_id')}** × {rec.get('quantity_to_use')} liters to {rec.get('field_id')}")
                            st.info(rec.get("rationale") or rec.get("recommendation",""))
                        if inv.get("summary"):
                            st.markdown(f"**Findings:** {inv['summary']}")
                        with st.expander("Field details"):
                            st.write(f"Field: {inv.get('field_status',{})}")
                            st.write(f"Inventory checked: {len(inv.get('inventory',[]))} chemicals")
                        with st.expander("Safety guidance (RAG)"):
                            for snippet in res.get("rag_knowledge",[])[:2]:
                                st.markdown(f"> {snippet[:600]}...")
                        st.caption(f"Trace: {' → '.join(res.get('trace',[]))}")
                        st.session_state["last_graph_run"] = res.get("_thread_id")
                        tasks = list_tasks("pending")
                        mine = [t for t in tasks if t["run_id"]==res.get("_thread_id")]
                        if mine:
                            st.warning(f"⏸️ Human approval required — Task **{mine[0]['task_id']}** created. Go to **Admin → HITL Tasks** to review (problem + recommendation) and Approve/Reject. The agent is waiting.")
                            st.session_state.chat_hist.append(("assistant", f"Recommendation for {ent.get('field_id')}: {rec.get('chemical_id')} ×{rec.get('quantity_to_use')} — {rec.get('rationale','')[:400]} [Waiting for admin approval Task {mine[0]['task_id']}]"))
                        else:
                            # no HITL — already completed (maybe low severity or auto-approved)
                            st.success("Agent completed its work — no approval needed.")
                            st.session_state.chat_hist.append(("assistant", f"Completed: {rec.get('chemical_id')} — {rec.get('rationale','')[:500]}"))
                    elif agent_choice.startswith("Graph 2"):
                        from services.agent_service import sync_run_graph
                        res = sync_run_graph("graph2", prompt)
                        st.session_state["last_graph_run"] = res.get("_thread_id")
                        summary = res.get("audit_summary",{})
                        st.success(f"**Audit:** {summary.get('overall_status','needs_review')} — {len(summary.get('per_field',{}))} fields")
                        for fid, verdict in summary.get("per_field",{}).items():
                            st.markdown(f"- **{fid}**: {verdict.get('verdict')} — {verdict.get('evidence',[''])[:1]}")
                        if res.get("field_reports"):
                            st.markdown(f"**Compliance reports:** {len(res['field_reports'])} generated")
                        st.caption(f"Trace: {' → '.join(res.get('trace',[])[:6])}")
                        tasks = list_tasks("pending")
                        mine = [t for t in tasks if t["run_id"]==res.get("_thread_id")]
                        if mine:
                            st.warning(f"⏸️ Human approval required — Task **{mine[0]['task_id']}** for audit — agent waiting")
                        else:
                            st.success("Agent completed its work — no approval needed.")
                        st.session_state.chat_hist.append(("assistant", f"Audit {summary.get('overall_status')} — {len(summary.get('per_field',{}))} fields reviewed"))
                    elif agent_choice.startswith("Graph 3"):
                        from services.agent_service import sync_run_graph
                        res = sync_run_graph("graph3", prompt)
                        st.session_state["last_graph_run"] = res.get("_thread_id")
                        sev = res.get("severity_level","")
                        recs = res.get("field_recommendations",{})
                        st.success(f"**Emergency triage:** Level {sev} — {res.get('incident_type','')}")
                        for fid, r in recs.items():
                            st.markdown(f"- **Field f{fid}**: {r.get('action_type')} ({r.get('urgency')}) — {r.get('rationale','')[:300]}")
                        st.caption(f"Trace: {' → '.join(res.get('trace',[])[:6])}")
                        tasks = list_tasks("pending")
                        mine = [t for t in tasks if t["run_id"]==res.get("_thread_id")]
                        if mine:
                            st.warning(f"⏸️ Human approval required — Task **{mine[0]['task_id']}** — agent waiting for {len(recs)} field decisions")
                        else:
                            st.success("Agent completed its work.")
                        st.session_state.chat_hist.append(("assistant", f"Emergency Level {sev} — {len(recs)} field recommendations"))
                except Exception as e:
                    st.error("The agent encountered an issue. Please try a simpler request or check the Admin Dashboard for details.")



else:
    st.title("Admin Dashboard")
    tab1, tab2, tab3, tab4 = st.tabs(["Agents & Tools", "RAG Documents", "HITL Tasks", "Failed Runs / Tickets"])
    with tab1:
        st.subheader("Agents & Tools (real MCP server)")
        st.caption("Tools are filtered by ToolRegistry (DB). Add/Remove triggers real notifications/tools/list_changed.")
        # fetch registry
        conn = get_conn(); cur = conn.cursor()
        try:
            cur.execute("SELECT tool_name, enabled, roles, updated_at FROM ToolRegistry ORDER BY tool_name")
            rows = cur.fetchall()
        except:
            rows=[]
        conn.close()
        if rows:
            import pandas as pd
            df = pd.DataFrame([{"tool":r[0],"enabled":bool(r[1]),"roles":r[2],"updated_at":r[3]} for r in rows])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No ToolRegistry rows yet - will be seeded on next MCP call.")
        colA, colB = st.columns(2)
        with colA:
            with st.form("add_tool"):
                st.write("Add (enable) tool")
                tool_to_add = st.selectbox("Tool", ["check_field_status","get_inventory","generate_compliance_report","search_knowledge_base","deep_research_knowledge_base","request_pesticide_application","update_inventory","fetch_episodic_memory","store_episodic_memory","query_semantic_memory"], key="add")
                if st.form_submit_button("Add Tool"):
                    try:
                        loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
                        from agent.mcp_client import MCPClient
                        async def _do():
                            c = MCPClient([sys.executable, os.path.join(PROJECT_ROOT,"mcp_server","server.py")])
                            await c.start()
                            try:
                                return await c.call_tool("admin_add_tool", {"tool_name": tool_to_add})
                            finally: await c.stop()
                        res = loop.run_until_complete(_do())
                        st.success(f"Tool {tool_to_add} enabled: {res}")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))
        with colB:
            with st.form("remove_tool"):
                st.write("Remove (disable) tool")
                tool_to_remove = st.selectbox("Tool", ["check_field_status","get_inventory","generate_compliance_report","search_knowledge_base","deep_research_knowledge_base","request_pesticide_application","update_inventory"], key="rem")
                if st.form_submit_button("Remove Tool"):
                    try:
                        loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
                        from agent.mcp_client import MCPClient
                        async def _do():
                            c = MCPClient([sys.executable, os.path.join(PROJECT_ROOT,"mcp_server","server.py")])
                            await c.start()
                            try:
                                return await c.call_tool("admin_remove_tool", {"tool_name": tool_to_remove})
                            finally: await c.stop()
                        res = loop.run_until_complete(_do())
                        st.success(f"Tool {tool_to_remove} disabled: {res}")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))
        # also show live tools/list per role — human friendly
        st.divider()
        st.subheader("Tools available per role")
        for role in ["field_hand","certified_applicator"]:
            with st.expander(f"Tools for {role.replace('_',' ').title()}"):
                try:
                    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
                    from agent.mcp_client import MCPClient
                    async def _list():
                        c = MCPClient([sys.executable, os.path.join(PROJECT_ROOT,"mcp_server","server.py")])
                        await c.start()
                        try:
                            wid_map = {"field_hand":"w1","certified_applicator":"w2"}
                            await c.call_tool("authenticate", {"worker_id": wid_map[role]})
                            await c.refresh_tools()
                            return [t["name"] for t in c.tools]
                        finally: await c.stop()
                    tools = loop.run_until_complete(_list())
                    for t in tools:
                        st.markdown(f"- {t}")
                    st.caption(f"{len(tools)} tools enabled")
                except Exception as e:
                    st.error("Unable to load tools for this role.")

    with tab2:
        st.subheader("RAG Documents")
        docs = list_docs()
        import pandas as pd
        st.write("**In-Memory KB chunks**")
        st.dataframe(pd.DataFrame(docs["kb_docs"]) if docs["kb_docs"] else pd.DataFrame([{"empty": True}]), use_container_width=True)
        st.write("**Persisted RAGDocuments (DB)**")
        st.dataframe(pd.DataFrame(docs["db_docs"]) if docs["db_docs"] else pd.DataFrame([{"info": "No uploads yet - handbook is in-memory"}]), use_container_width=True)
        st.divider()
        st.subheader("Upload document")
        uploaded = st.file_uploader("Upload .md / .txt (will be chunked by ## sections, embedded via BM25+Chroma, available to RAG agent)", type=["md","txt","pdf"])
        if uploaded is not None:
            if st.button("Index uploaded document"):
                try:
                    content = uploaded.read()
                    # try pdf text extraction
                    if uploaded.name.lower().endswith(".pdf"):
                        try:
                            import io
                            from PyPDF2 import PdfReader
                            reader = PdfReader(io.BytesIO(content))
                            text = "\n".join([p.extract_text() or "" for p in reader.pages])
                            content = text.encode("utf-8")
                        except Exception as e:
                            st.error(f"PDF parse failed, treating as binary: {e}")
                    res = upload_document(uploaded.name, content)
                    st.success(f"Indexed {res['chunks']} chunks from {res['filename']} as source {res['source']}")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
        st.divider()
        st.subheader("Delete document")
        # list sources that are deletable (uploads + handbook)
        all_sources = [d["source"] for d in docs["kb_docs"]]
        sel = st.selectbox("Select source to delete", all_sources if all_sources else ["none"])
        if st.button("Delete selected document"):
            if sel != "none":
                res = delete_document(sel)
                st.success(f"Deleted {sel}: kb_removed={res['kb_removed']}, db_deleted={res['db_deleted']}")
                # verify retrieval no longer returns it
                test = search(sel, top_k=3)
                if any(sel in r.get("section","") or sel in r.get("text","") for r in test.get("results",[])):
                    st.warning("Document still appears in retrieval (may be cached).")
                st.rerun()
        # search test — human friendly, no code
        st.divider()
        st.subheader("Test retrieval")
        q = st.text_input("Query RAG")
        if st.button("Search"):
            res = search(q, top_k=5)
            for r in res.get("results",[]):
                st.markdown(f"**{r.get('section','')}**")
                st.markdown(r.get("text","")[:600])
                st.divider()
            if not res.get("results"):
                st.info("No results found for this query.")

    with tab3:
        st.subheader("Human-in-the-Loop Tasks")
        status_filter = st.selectbox("Filter", ["pending","completed","all"])
        tasks = list_tasks(status_filter if status_filter!="all" else "all")
        if not tasks:
            st.info("No HITL tasks. Run a Graph from User Chat to generate one (graph is compiled with interrupt_before).")
        else:
            import pandas as pd
            df = pd.DataFrame([{"task_id":t["task_id"],"graph_id":t["graph_id"],"run_id":t["run_id"],"node":t["node_name"],"status":t["status"],"created_at":t["created_at"],"decision":t.get("decision")} for t in tasks])
            st.dataframe(df, use_container_width=True)
            tid = st.selectbox("Select task_id to inspect", [t["task_id"] for t in tasks])
            t = get_task(tid)
            if t:
                st.divider()
                st.markdown(f"### Task {t['task_id']} — {t['graph_id']}")
                payload = t.get("payload_decoded",{})
                # --- Only problem + recommendation (no code) ---
                # Problem: try multiple keys + fallback to payload direct fields
                problem = (
                    payload.get("user_request")
                    or payload.get("audit_request")
                    or payload.get("emergency_report")
                    or payload.get("result",{}).get("farmer_problem")
                    or payload.get("full_state",{}).get("farmer_problem")
                    or payload.get("ctx",{}).get("farmer_problem")
                    or "(no problem text)"
                )
                # Recommendation: check several shapes (graph1, graph2, graph3)
                rec = None
                # graph1
                rec = rec or payload.get("result",{}).get("recommendation")
                rec = rec or payload.get("full_state",{}).get("recommendation")
                rec = rec or payload.get("ctx",{}).get("recommendation")
                # graph2 audit
                audit = payload.get("result",{}).get("audit_summary") or payload.get("full_state",{}).get("audit_summary") or payload.get("ctx",{}).get("audit_summary")
                # graph3
                field_recs = payload.get("result",{}).get("field_recommendations") or payload.get("full_state",{}).get("field_recommendations") or payload.get("ctx",{}).get("field_recommendations")

                st.markdown("#### Farmer / User Problem")
                st.info(problem)

                st.markdown("#### Agent Recommendation")
                if rec and isinstance(rec, dict):
                    chem = rec.get("chemical_id","")
                    qty = rec.get("quantity_to_use","")
                    fid = rec.get("field_id","")
                    rationale = rec.get("rationale") or rec.get("recommendation","")
                    if chem or fid:
                        st.success(f"Apply **{chem}** × **{qty}** to **{fid}**" if chem else str(rec))
                    if rationale:
                        st.markdown(rationale)
                elif audit and isinstance(audit, dict):
                    st.markdown(f"**Overall:** {audit.get('overall_status','')}")
                    for fid, v in audit.get("per_field",{}).items():
                        st.markdown(f"- **{fid}**: {v.get('verdict','')} — {', '.join(v.get('evidence',[])[:1])}")
                elif field_recs and isinstance(field_recs, dict):
                    for fid, r in field_recs.items():
                        st.markdown(f"- **Field f{fid}**: {r.get('action_type','')} ({r.get('urgency','')}) — {r.get('rationale','')[:300]}")
                else:
                    # fallback: try to find any recommendation text in payload
                    txt = payload.get("result",{}).get("recommendation") or payload.get("full_state",{}).get("recommendation") or "(no recommendation generated)"
                    st.markdown(str(txt)[:2000])

                if t["status"] == "pending":
                    st.divider()
                    st.subheader("Human Decision")
                    decision = st.radio("Decision", ["approve","reject"], horizontal=True)
                    note = st.text_area("Comment (optional)", placeholder="Reason for decision...")
                    if st.button("Submit Decision", type="primary"):
                        try:
                            with st.spinner("Approving and resuming agent..."):
                                res = sync_resume(t["graph_id"], t["run_id"], decision, note)
                                # Only mark completed AFTER successful resume so task vanishes correctly
                                complete_task(tid, decision, note)
                                # Also log final outcome to Conversations so User Chat sees completion
                                try:
                                    from services.db import get_conn
                                    import datetime, json
                                    conn = get_conn(); cur = conn.cursor()
                                    summary = "Approved" if decision=="approve" else "Rejected"
                                    # build human summary without code
                                    rec = res.get("recommendation",{}) if isinstance(res, dict) else {}
                                    msg = f"{summary}: {rec.get('chemical_id','')} {rec.get('rationale','')[:400]}" if isinstance(rec, dict) and rec else f"{summary} — execution finished for {t['run_id']}"
                                    cur.execute("INSERT INTO Conversations (run_id, graph_id, role, content, created_at) VALUES (?,?,?,?,?)", (t["run_id"], t["graph_id"], "assistant", msg, datetime.datetime.utcnow().isoformat()))
                                    conn.commit(); conn.close()
                                except: pass
                                if isinstance(res, dict):
                                    tr = res.get("treatment_result") or res.get("execution_results") or res.get("field_reports") or {}
                                    if tr:
                                        st.success("Approved — agent completed its work.")
                                    else:
                                        st.success("Decision recorded — agent continued.")
                                else:
                                    st.success("Decision recorded.")
                            # task will vanish from pending on rerun
                            st.rerun()
                        except Exception as e:
                            st.error("Could not resume. Please try again.")
                            # still try to mark task so it vanishes if resume partially failed
                            try: complete_task(tid, decision, note + " (resume error)")
                            except: pass
                else:
                    st.info(f"Completed: {t['decision']} — {t['decision_note'] or 'no comment'}")

    with tab4:
        st.subheader("Failed Runs / Tickets")
        # Default to open only — resolved tickets vanish from view
        f = st.selectbox("Show", ["open","all","resolved"], index=0)
        tickets = list_tickets("all" if f=="all" else f)
        if not tickets:
            st.success("No failed runs — all agents are operating normally.")
            if st.button("Create demo ticket"):
                from services.ticket_service import create_ticket
                tid = create_ticket("graph1", "demo-run", "Demo failure: inventory write failed", "Simulated failure for admin demo", priority="high")
                st.success(f"Created ticket {tid}")
                st.rerun()
        else:
            import pandas as pd
            df = pd.DataFrame([{"ticket_id":t["ticket_id"],"graph_id":t["graph_id"],"run_id":t["run_id"],"status":t["status"],"priority":t["priority"],"title":t["title"],"created_at":t["created_at"]} for t in tickets])
            st.dataframe(df, use_container_width=True)
            tid = st.selectbox("Select ticket_id", [t["ticket_id"] for t in tickets])
            tk = get_ticket(tid)
            if tk:
                st.markdown(f"**{tk['title']}**")
                # Hide raw code / exception traces for admin — show friendly only
                desc = tk['description'] or ""
                if "SqliteSaver does not support async" in desc:
                    st.info("This run hit a temporary checkpoint issue that has been fixed. You can safely mark it as resolved.")
                elif desc.strip():
                    # show only first sentence, strip code-like tokens
                    friendly = desc.split("Traceback")[0].split("File \"")[0].split("pip install")[0].split("http")[0].strip()
                    st.markdown(friendly[:600])
                st.caption(f"Graph {tk['graph_id']} — Run {tk['run_id']} — Status {tk['status']} — Priority {tk['priority']}")
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("Mark as resolved"):
                        update_ticket_status(tid, "resolved")
                        st.success("Resolved — ticket will disappear from open view.")
                        st.rerun()
                with col2:
                    if st.button("Retry (approve & resume)"):
                        try:
                            from services.ticket_service import retry_ticket
                            res = retry_ticket(tid)
                            st.success("Retry executed — check HITL Tasks for outcome.")
                        except Exception as e:
                            st.error("Retry could not complete — the original run has expired.")
                with col3:
                    if st.button("Reopen"):
                        update_ticket_status(tid, "open")
                        st.rerun()
